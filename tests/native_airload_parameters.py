"""Execute Q28G parameter loader, stopped-sensor check and coupled load calculation offline."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA
from native_lambda_parameters import lookup
from native_airload import model as load_model

def loader_model(memory,ev):
    out=bytearray(memory)
    for t in ev['tables']:
        width=t['width'];args=[int.from_bytes(out[int(ad,16)&65535:(int(ad,16)&65535)+width],'big') for ad in t['input_addresses']]
        value=lookup(t,*args);ad=int(t['output_address'],16)&65535;out[ad:ad+width]=value.to_bytes(width,'big')
    return out

def stopped_model(memory,ev):
    out=bytearray(memory);calls=[]
    u=lambda ad,n=1:int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    if not u(0xFF8338,2) and not u(0xFF83A0)&4 and not u(0xFF8276,2)&4096:
        sensor=u(0xFF836E,2);c=ev['stopped_thresholds'];reason=None
        if sensor<c['0000912A']:reason=2
        elif sensor>c['00009128']:reason=1
        elif u(0xFF9620)&32:reason=0
        if reason is not None:calls.append([0x14,reason,1])
        out[0x83A0]&=~4
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','load-evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());lev=json.loads(a.load_evidence.read_text())
    assert ev['firmware_sha256']==lev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();calls=[];answer=0;counts={}
    addresses={int(r['address'],16) for r in ev['instructions']}
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in addresses:seen.add(pc)
        if pc==0x254CE:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append([get(sp+i,4) for i in (4,8,12)])
            assert get(0xFF83A0)&4
            u.reg_write(h.mc.UC_M68K_REG_D0,answer);u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry,expected,wanted=()):
        calls.clear();saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]}
        m.run(entry);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if actual[i]!=expected[i]][:8])
        assert calls==list(wanted),(calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    def loader(group):run(group,0x1D388,loader_model(m.get(0xFF0000,65536),ev))
    for x,y in product(range(256),repeat=2):
        m.reset();put(0xFF8322,x);put(0xFF8378,y);put(0xFF8334,x);put(0xFF848E,y)
        put(0xFF8316,(x+y)&255);put(0xFF8336,((x<<8)|y),2);loader('all_byte_axis_pairs')
    for speed in range(65536):
        m.reset();put(0xFF8336,speed,2);put(0xFF8316,speed&255);put(0xFF8322,(speed>>8));loader('all_word_speed_values')
    for sensor in range(65536):
        m.reset();put(0xFF836E,sensor,2);put(0xFF9620,32 if sensor&1 else 0);answer=sensor
        expected,wanted=stopped_model(m.get(0xFF0000,65536),ev);run('all_stopped_sensor_values',0x1D3E8,expected,wanted)
    lo=ev['stopped_thresholds']['0000912A'];hi=ev['stopped_thresholds']['00009128']
    for sensor,speed,flags,gate,fault in product((lo-1,lo,lo+1,hi-1,hi,hi+1),(0,1,12800,65535),(0,4,255),(0,4096,65535),(0,32)):
        m.reset();put(0xFF836E,sensor,2);put(0xFF8338,speed,2);put(0xFF83A0,flags);put(0xFF8276,gate,2);put(0xFF9620,fault)
        expected,wanted=stopped_model(m.get(0xFF0000,65536),ev);run('stopped_gates_and_endpoints',0x1D3E8,expected,wanted)
    rng=random.Random(0x1D388)
    for i in range(5000):
        m.reset()
        for ad in (0xFF8322,0xFF8378,0xFF8334,0xFF848E,0xFF8316):put(ad,rng.randrange(256))
        put(0xFF8336,rng.randrange(65536),2);loader('independent_random_inputs')
        if i<2048:
            # Keep the freshly computed parameters; compare a complete subsequent consumer.
            put(0xFF8338,rng.randrange(1,65536),2);put(0xFF8398,rng.randrange(50000),4);put(0xFF83A2,rng.randrange(1,100),2)
            put(0xFF8498,rng.randrange(2));put(0xFF84A2,int(i%7==0));put(0xFF96A4,(1<<20) if i%5==0 else 0,4)
            put(0xFF8430,rng.randrange(65536),2);put(0xFF837A,rng.randrange(65536),2)
            expected,wanted=load_model(m.get(0xFF0000,65536),rom,lev,0x1CFE8)
            run('loader_then_real_load_consumer',0x1CFE8,expected,wanted)
    coverage=[]
    for entry in ('0001d388','0001d3e8','00015a42','00015abc','0001557e'):
        rows=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in rows if int(r['address'],16) not in seen]
        if entry in ('0001d388','0001d3e8'):assert not missing
        coverage.append(dict(function=entry,instructions=len(rows),executed=len(rows)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
             load_evidence_sha256=hashlib.sha256(a.load_evidence.read_bytes()).hexdigest(),
             total_cases=sum(counts.values()),counts=counts,coverage=coverage,executed_addresses=[f'{v:08X}' for v in sorted(seen)],
             limits=['All eight native lookups execute; no lookup/filter substitution.',
                     '254CE diagnostic persistence substituted; checked arguments and guard bit, controlled return.',
                     'Synthetic RAM and sequential calls; no sensor hardware, asynchronous scheduling or timing proof.',
                     'Coverage is bounded instruction reachability; shared helpers also used by coupled consumer.',
                     'No firmware modification, hardware writes or ECU access.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',out['total_cases'],counts,coverage)

if __name__=='__main__':main()
