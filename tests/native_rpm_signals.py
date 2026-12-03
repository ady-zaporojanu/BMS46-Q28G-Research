"""Execute original Q28G RPM producers; independently model packing and signed change."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def model(memory,rom,entry,now):
    out=bytearray(memory)
    def g(ad,n=1):return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def pack(w):
        p(0xFF8338,w,2)
        p(0xFF8336,(w+(32 if w<65408 else 0))>>6,2)
        p(0xFF8334,(w+(128 if w<65408 else 0))>>8)
    if entry==0x1A44A:
        ix=(g(0xFF8346)*2+6)&7
        period=g(0xFF8348+ix*2,2)+g(0xFF8348+((ix+7)&7)*2,2)
        if period>65535:
            p(0xFF8276,g(0xFF8276,2)|2,2)
            if g(0xFF833A)&128 and not g(0xFF833B)&128:
                period=((now-g(0xFF82D0,4))*1000)&0xFFFFFFFF
            else:period=g(0xFFFFFC,2)*240
        else:p(0xFF8276,g(0xFF8276,2)&~2,2)
        p(0xFF82D0,now,4)
        raw=65535 if period<=0xB72 else (0xB6EE000//period)&65535
        if not g(0xFF84A2) and (raw>>8)<=rom[0x8BC7]:p(0xFF84A2,16)
        smooth=(raw+g(0xFF835A,2))//2 if g(0xFF835A,2) else raw
        delta=max(-254,min(255,(smooth>>2)-(g(0xFF835C,2)>>2)))
        p(0xFF835A,raw,2);p(0xFF835C,smooth,2)
        p(0xFF8358,delta if delta>=0 else -delta-1)
        p(0xFF8359,1 if delta>=0 else 255)
        pack(smooth)
    elif entry==0x1A5FE:
        if g(0xFF8276,2)&32:
            period=(g(0xFFFFFC,2)*8)&65535
            raw=0 if g(0xFF8276,2)&4 else 65535 if period<=97 else (0x619000//period)&65535
            p(0xFF835A,raw,2);pack(raw)
            for i in range(8):p(0xFF8348+2*i,65535,2)
    else:raise AssertionError(entry)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    evidence=json.loads(a.evidence.read_text(encoding='utf-8'));assert evidence['firmware_sha256']==SHA
    for row in evidence['instructions']:
        off=int(row['address'],16);assert rom[off:off+row['length']].hex()==row['bytes']
    m=h.Machine(rom);now=0;seen=set();counts={};timer_calls=0
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        nonlocal timer_calls
        if 0x1A44A<=pc<=0x1A6C8:seen.add(pc)
        if pc==0x11842:timer_calls+=1
        if pc!=0x1E8F6:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        u.reg_write(h.mc.UC_M68K_REG_D0,0)
        u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry):
        put(0xFF822C,now,4)
        expected=model(m.get(0xFF0000,65536),rom,entry,now)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]}
        m.run(entry);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,hex(entry),[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if actual[i]!=expected[i]][:12])
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for period in range(65536):
        m.reset();now=123456;put(0xFF8348+12,period,2)
        put(0xFF835A,(period*17)&65535,2);put(0xFF835C,(period*61)&65535,2)
        run('normal_period_u16_grid',0x1A44A)
    for counter in range(65536):
        m.reset();put(0xFFFFFC,counter,2);put(0xFF8276,32,2)
        run('fallback_counter_u16_grid',0x1A5FE)
    for flags,counter in product((0,4,32,36,65535),(0,1,12,13,8191,8192,65535)):
        m.reset();m.put(0xFF8334,bytes([0xA5])*40);put(0xFF8276,flags,2);put(0xFFFFFC,counter,2)
        run('fallback_enable_zero_retention',0x1A5FE)
    for fa,fb,counter,elapsed in product((0,128),(0,128),(0,1,12,13,65535),(0,1,2,3,100,0xFFFFFFFF)):
        m.reset();now=100;put(0xFF82D0,now-elapsed,4);put(0xFF833A,fa);put(0xFF833B,fb)
        put(0xFFFFFC,counter,2);put(0xFF8348+12,65535,2);put(0xFF8348+10,1,2)
        run('overflow_period_alternatives',0x1A44A)
    # Quarter-unit boundaries and -1 encoding, with new filtered word exactly 32000.
    for previous in (0,30976,30980,31995,31996,31999,32000,32003,32004,32007,33012,33016,65535):
        m.reset();put(0xFF8348+12,6000,2) # integer reciprocal =31969
        raw=0xB6EE000//6000
        put(0xFF835A,64000-raw,2);put(0xFF835C,previous,2)
        run('signed_delta_boundaries',0x1A44A)
    rng=random.Random(0x1A44A)
    for _ in range(8000):
        m.reset();now=rng.getrandbits(32)
        for ad in (0xFF8346,0xFF833A,0xFF833B,0xFF84A2):put(ad,rng.randrange(256))
        for ad in (0xFF835A,0xFF835C,0xFF8276,0xFFFFFC):put(ad,rng.randrange(65536),2)
        for i in range(8):put(0xFF8348+2*i,rng.randrange(65536),2)
        put(0xFF82D0,rng.getrandbits(32),4)
        run('random_ring_filter_fallback',0x1A44A)
    # Original complete analog response builder; unrelated gear-query helper stubbed.
    for word in range(65536):
        m.reset();put(0xFF8998,0xFF9100,4);put(0xFF899C,0xFF9200,4);put(0xFF9103,3)
        put(0xFF8338,word,2);m.run(0x24830)
        assert g(0xFF9203,2)==word and g(0xFF89A0)==0x46
        counts['analog_response_u16_grid']=counts.get('analog_response_u16_grid',0)+1
    coverage=[]
    for entry in ('0001a44a','0001a5fe'):
        rows=[r for r in evidence['instructions'] if r['function']==entry]
        missing=[r['address'] for r in rows if int(r['address'],16) not in seen]
        assert not missing,(entry,missing)
        coverage.append(dict(function=entry,instructions=len(rows),executed=len(rows),missing=missing))
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        total_cases=sum(counts.values()),counts=counts,coverage=coverage,real_timer_helper_calls=timer_calls,
        executed_addresses=[f'{v:08X}' for v in sorted(seen)],
        diagnostic_scale=dict(source='STATUS_MOTORDREHZAHL',ram='00FF8338',response_offsets=[3,4],factor='0.15625',offset=0,unit='1/min'),
        coarse_scale=dict(ram='00FF8334',nominal_factor=40,rounding='(word+128)>>8 below65408; word>>8 at/above65408'),
        selector_nominal_rpm=[dict(raw=t,nominal=t*40,first_entry_word=256*t-128,first_entry_rpm=(256*t-128)*0.15625) for t in (100,140,157)],
        limits=['Both RPM producers execute without helper substitution; real11842 reads suppliedRAM FF822C. Timestamp generation and capture hardware not modeled.',
                'Peripheral wordFFFFFC supplied as RAM with24-bit alias.',
                'Analog24830 response builder runs with unrelated1E8F6 query returning0; BEST/2 conversion inspected, not VM-executed.',
                'Whole non-stack RAM and preserved registers compared for producers; diagnostic tests check RPM field and response length.',
                'Reachability is not exhaustive path coverage; nominal40rpm scaling is quantized, not an exact equality with diagnostic RPM.',
                'No confirmed elapsed time for delta; do not label8358 rpm/s. Other axes remain separate work.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('PASS',result['total_cases'],'cases;',coverage)


if __name__=='__main__':main()
