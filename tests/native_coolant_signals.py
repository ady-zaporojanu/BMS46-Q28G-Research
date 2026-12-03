"""Run Q28G coolant handler/initializer with real lookup/filter and a diagnostic boundary."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def interpolate(table,x):
    xs,ys=table['axis'],table['values']
    if x<=xs[0]:return ys[0]
    if x>=xs[-1]:return ys[-1]
    i=next(i for i in range(len(xs)-1) if xs[i]<=x<xs[i+1])
    width=xs[i+1]-xs[i]
    step=((x-xs[i])*abs(ys[i+1]-ys[i])+width//2)//width
    return ys[i]+step if ys[i+1]>=ys[i] else ys[i]-step


def filtered(target,old,weight):
    if not weight:return old
    delta=((target-old)*weight)//256 # arithmetic shift floors negatives
    if delta==0 and target!=old:delta=1 if target>old else -1
    return (old+delta)&65535


def model(memory,rom,table,entry,answer):
    out=bytearray(memory);calls=[]
    def g(ad,n=1):return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def put(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def r(ad,n=1):return int.from_bytes(rom[ad:ad+n],'big')
    def translate():
        adc=g(0xFFF3CC,2);put(0xFF8312,adc,2)
        value=interpolate(table,adc);put(0xFF8314,value,2)
        return adc,value
    def handler():
        adc,value=translate();reason=None;bad=False
        ref=max(0,(g(0xFF831C,2)>>8)-r(0x8554))
        if adc<r(0x854E,2):reason=2
        elif adc>r(0x8550,2):
            if g(0xFF8256,2)<r(0x8574):bad=True
            else:reason=1
        elif value>>8<ref:reason=8
        elif g(0xFF9622)&32:reason=0
        if reason is not None:calls.append([0x16,reason,1]);bad=bool(answer&255)
        if bad:
            backup=g(0xFF831C,2)>>8
            coarse=r(0x8553) if backup>=r(0x8557) else backup
            put(0xFF8316,coarse);put(0xFF8319,255);put(0xFF830A,coarse<<8,2)
            return
        f=filtered(value,g(0xFF830A,2),r(0x8583));coarse=f>>8
        put(0xFF830A,f,2);put(0xFF8316,coarse);put(0xFF8319,coarse)
        on=bool(g(0xFF8A40)&1)
        if on and coarse>r(0x8552) and ((g(0xFF8256,2)>=15 and not g(0xFF84A2)) or g(0xFF9806)>r(0x8552)):
            put(0xFF8318,1)
        elif not on or coarse<r(0x8552)-r(0x85C2):put(0xFF8318,0)
    if entry==0x17A10:
        adc,value=translate();coarse=value>>8
        put(0xFF830A,value,2);put(0xFF8316,coarse)
        if not g(0xFF96A4,4)&(1<<22) and r(0x854E,2)<adc<r(0x8550,2):
            backup=min(coarse,r(0x8557))
        elif not g(0xFF96A4,4)&(1<<21) and r(0x8576,2)<g(0xFF831E,2)<r(0x8578,2):
            backup=g(0xFF8322) # comparison with8557 does not branch or clamp
        else:backup=r(0x8556)
        put(0xFF831C,backup<<8,2);handler();put(0xFF831A,g(0xFF8316))
    elif entry==0x1786E:handler()
    else:raise AssertionError(entry)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text(encoding='utf-8'));assert ev['firmware_sha256']==SHA
    for row in ev['instructions']:
        off=int(row['address'],16);assert rom[off:off+row['length']].hex()==row['bytes']
    table=ev['table'];m=h.Machine(rom);seen=set();counts={};calls=[];answer=0
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if 0x1786E<=pc<=0x17AE0 or 0x15ABC<=pc<=0x15B3A or 0x17F0E<=pc<=0x17F5E:seen.add(pc)
        if pc not in (0x254CE,0x1E8F6):return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        if pc==0x254CE:calls.append([g(sp+i,4) for i in (4,8,12)])
        u.reg_write(h.mc.UC_M68K_REG_D0,answer if pc==0x254CE else 0)
        u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom,table,entry,answer)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]}
        m.run(entry);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,hex(entry),[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if actual[i]!=expected[i]][:10])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for adc in range(65536):
        m.reset();put(0xFFF3CC,adc,2);put(0xFF830A,(adc*17)&65535,2);put(0xFF831C,(adc*61)&65535,2)
        put(0xFF8256,50,2);answer=adc&1
        run('coolant_adc_u16_grid',0x1786E)
    for adc in range(65536):
        m.reset();put(0xFFF3CC,adc,2);put(0xFF831E,32000,2);put(0xFF8322,adc&255)
        put(0xFF8256,50,2);answer=(adc>>1)&1
        run('initializer_adc_u16_grid',0x17A10)
    for adc,elapsed,backup,answer,oldfault in product((1919,1920,1921,32000,64959,64960,64961),(0,44,45),(0,26,27,138,139,255),(0,1,256,257),(0,32)):
        m.reset();put(0xFFF3CC,adc,2);put(0xFF8256,elapsed,2);put(0xFF831C,backup<<8,2)
        put(0xFF9622,oldfault);put(0xFF8318,0xA5);put(0xFF830A,0x8080,2)
        run('fault_boundaries_and_return_low_byte',0x1786E)
    for flags,adc,other_adc,other in product((0,1<<21,1<<22,3<<21),(1920,1921,32000,64959,64960),(1280,1281,64511,64512),(0,138,139,255)):
        m.reset();put(0xFFF3CC,adc,2);put(0xFF96A4,flags,4);put(0xFF831E,other_adc,2);put(0xFF8322,other)
        answer=1;run('initializer_backup_selection',0x17A10)
    # Choose previous word and sensor result to land on both sides of hot-state hysteresis.
    for old,adc,on,elapsed,mode,initial,previous in product((227,228,229,230,231,255),(2624,4160,32000),(0,1),(14,15),(0,1),(230,231),(0,1,0xA5)):
        m.reset();put(0xFFF3CC,adc,2);put(0xFF830A,old<<8,2);put(0xFF8A40,on);put(0xFF8256,elapsed,2)
        put(0xFF84A2,mode);put(0xFF9806,initial);put(0xFF8318,previous);answer=0
        run('hot_state_hysteresis',0x1786E)
    rng=random.Random(0x1786E)
    for entry in (0x1786E,0x17A10):
        for _ in range(5000):
            m.reset()
            for ad in (0xFFF3CC,0xFF830A,0xFF831C,0xFF8256,0xFF831E):put(ad,rng.randrange(65536),2)
            for ad in (0xFF8322,0xFF8318,0xFF8319,0xFF8A40,0xFF84A2,0xFF9806,0xFF9622):put(ad,rng.randrange(256))
            put(0xFF96A4,rng.getrandbits(32),4);answer=rng.getrandbits(32)
            run('random_'+hex(entry),entry)
    # Standalone real filter: all byte weights and small-difference/word endpoints.
    for target,old,weight in product((0,1,255,256,32768,65534,65535),(0,1,255,256,32768,65534,65535),range(256)):
        m.reset();put(h.SP+4,target,4);put(h.SP+8,old,4);put(h.SP+12,weight,4)
        m.run(0x17F0E);assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&65535==filtered(target,old,weight)
        counts['filter_weight_boundary_grid']=counts.get('filter_weight_boundary_grid',0)+1
    for word in range(65536):
        m.reset();put(0xFF8998,0xFF9100,4);put(0xFF899C,0xFF9200,4);put(0xFF9103,3)
        put(0xFF8314,word,2);put(0xFF837C,word&255);put(0xFF8372,word^65535,2);m.run(0x24830)
        assert g(0xFF9205,2)==word and g(0xFF9209)==word&255 and g(0xFF9215,2)==word^65535 and g(0xFF89A0)==0x46
        counts['analog_temperature_load_airflow_grid']=counts.get('analog_temperature_load_airflow_grid',0)+1
    coverage=[]
    for entry in ('0001786e','00017a10','00017f0e','00015abc'):
        rows=[r for r in ev['instructions'] if r['function']==entry]
        missing=[r['address'] for r in rows if int(r['address'],16) not in seen]
        coverage.append(dict(function=entry,instructions=len(rows),executed=len(rows)-len(missing),missing=missing))
    assert all(not c['missing'] for c in coverage[:2]),coverage
    assert coverage[2]['missing']==['00017f52','00017f54'],coverage
    assert coverage[3]['missing']==['00015b06'],coverage
    # Canonical table is strictly ascending in X and descending in Y.
    # Zero-width guard is excluded by those actual bytes. In the filter, a
    # negative nonzero difference times nonzero weight cannot ASR to zero;
    # its decrement fallback is therefore unreachable, unlike the +1 branch.
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        total_cases=sum(counts.values()),counts=counts,coverage=coverage,table=table,
        executed_addresses=[f'{v:08X}' for v in sorted(seen)],
        diagnostic_formulas=[dict(ram='FF8314',offsets=[5,6],factor_literal='0.0029297',offset_literal='-48',unit_literal='Grad C'),
            dict(ram='FF837C',offsets=[9],factor_literal='3.0',offset_literal='0',unit_literal='mg/AS/Zylinder'),
            dict(ram='FF8372',offsets=[21,22],factor_literal='0.2',offset_literal='0',unit_literal='kg/h')],
        limits=['254CE diagnostic persistence is replaced; arguments and returned low-byte effects checked.',
            'Real15ABC lookup and17F0E filter; sensor registerFFF3CC supplied as RAM, no analog hardware emulation.',
            'Full analog builder uses unrelated1E8F6 query stub; BEST/2 conversion inspected rather than VM-executed.',
            'FF8316 is filtered/substituted control temperature, unlike diagnostic FF8314.',
            '1CFE8 load producer not executed here; FF8374 flow scaling remains conditional on its static packing paths.',
            'Instruction reachability is not exhaustive path coverage; no ECU access or firmware modification.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',out['total_cases'],'cases;',coverage)


if __name__=='__main__':main()
