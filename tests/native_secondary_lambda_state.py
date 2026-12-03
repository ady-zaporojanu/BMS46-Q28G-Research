"""Complete original Q28G secondary-lambda status producer and initializer."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_parameters import table,lookup
from native_lambda_integrator import SHA


def model(memory,rom,initialize=False):
    out=bytearray(memory);calls=[]
    def g(a,n=1):return int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(n*8))-1)).to_bytes(n,'big')
    def bits(a,on=0,off=0):p(a,(g(a)|on)&~off)
    def rw(a):return int.from_bytes(rom[a:a+2],'big')
    if initialize:
        p(0xFF85FC,16);p(0xFF85FD,248);p(0xFF8610,32768,2)
        p(0xFF863A,rom[0x9189]);p(0xFF863B,rom[0x9189])
        return out,calls
    for a in (0x97CA,0x97DC):
        t=table(rom,a,1);p(int(t['output_address'],16),lookup(t,g(0xFF8334)))
    state=g(0xFF85FC);reason=g(0xFF85FD);signal=g(0xFF8608,2)
    signal=255 if signal>=0x3FF0 else (signal>>6)&255
    if signal>g(0xFF863B):p(0xFF863B,signal)
    elif signal<g(0xFF863A):p(0xFF863A,signal)
    x,y=g(0xFF8334),g(0xFF837C)
    s0,s1,s2=(g(a,4) for a in (0xFF96A4,0xFF96A8,0xFF96AC))
    if not g(0xFF8603)<=y<=g(0xFF8604):reason|=128
    elif not rom[0x97AC]<=x<=rom[0x97AD]:reason|=64
    elif s0&(1<<20) or s1&1:reason|=32
    elif s2&32 or s0&(1<<18):reason|=16
    elif s2&64 or s1&(1<<21):reason|=8
    elif s0&255 or s1&0x1FA7E000 or s2&192:reason|=2
    else:reason=0
    phase=state>>4
    if phase==1:
        if g(0xFF85FE)&8:
            bits(0xFF85FE,4)
            f=g(0xFF8619)
            if not f&192:bits(0xFF8619,64)
            elif f&64:
                if not f&1 and f&128:
                    bits(0xFF8619,off=64);calls.append([39,4,1])
                elif f&1:bits(0xFF8619,128)
            elif f&128:calls.append([39,4,1])
            bits(0xFF85EB,8)
        if not rom[0x97A7]<=signal<=rom[0x97A6]:
            state=(state&~16)|32;p(0xFF85FF,0);bits(0xFF8619,off=192)
    elif phase==2:
        if g(0xFF85FF)>=rom[0x97A3]:state=(state&~32)|64
        p(0xFF85FF,g(0xFF85FF)+1)
    elif phase==4:
        if rom[0x97A7]<signal<rom[0x97A6]:
            state=(state&~64)|128;p(0xFF8600,0,2)
    elif phase==8:
        if not rom[0x97A7]<=signal<=rom[0x97A6]:state=(state&~128)|64
        else:
            if g(0xFF8600,2)>=rom[0x97A4]<<4:state=(state&~128)|16
            p(0xFF8600,g(0xFF8600,2)+1,2)
    if g(0xFF84A2) or g(0xFF8619)&1:
        p(0xFF860A,0,2);state&=~8
    elif g(0xFF860A,2)>rw(0x97AE):state|=8
    else:p(0xFF860A,g(0xFF860A,2)+g(0xFF8374),2)
    state=(state|4) if g(0xFF87F2,2)>rw(0x97B0) else state&~4
    if g(0xFF84F6)&1:
        if g(0xFF860C)>=rom[0x97AB]:state|=2
        else:p(0xFF860C,g(0xFF860C)+1)
    else:p(0xFF860C,0);state&=~2
    blocked=bool(s0&0x400FF or s1&0x1FA7E080 or s2&0xE0)
    enabled=not blocked and not reason and ((state&0x4E)==0x4E or (state&0x8E)==0x8E)
    state=(state|1) if enabled else state&~1
    if reason or (state&14)!=14:p(0xFF8630,0);p(0xFF8602,0)
    monitor=bool(g(0xFF85E4)&64) and not(s2&64 or s1&(1<<21) or s0&255 or s1&0x1FA7E000 or s2&192)
    if monitor:
        if g(0xFF8606,2)>=rom[0x97A2]<<3:
            if g(0xFF8630)>rom[0x97C8]:bits(0xFF85FE,8)
            else:bits(0xFF85FE,off=8);p(0xFF8630,g(0xFF8630)+1)
        else:p(0xFF8606,g(0xFF8606,2)+1,2)
    else:bits(0xFF85FE,off=8);p(0xFF8606,0,2);p(0xFF8630,0)
    bits(0xFF85FE,on=128 if blocked else 0,off=0 if blocked else 128)
    if state&64 and g(0xFF85FE)&8:
        if signal>rom[0x97A8]:
            if g(0xFF8602)>=rom[0x97A5]:bits(0xFF85FE,1);calls.append([39,1,1]);bits(0xFF85EB,8)
            else:p(0xFF8602,g(0xFF8602)+1)
        elif signal<rom[0x97A9]:
            if g(0xFF8602)>=rom[0x97A5]:bits(0xFF85FE,2);calls.append([39,2,1]);bits(0xFF85EB,8)
            else:p(0xFF8602,g(0xFF8602)+1)
        else:
            bits(0xFF85FE,off=7);p(0xFF8602,0)
            if g(0xFF9633)&32:calls.append([39,0,1])
            bits(0xFF85EB,8)
    p(0xFF85FC,state);p(0xFF85FD,reason)
    bits(0xFF8632,on=16 if g(0xFF8322)>rom[0x97C0] else 0,off=0 if g(0xFF8322)>rom[0x97C0] else 16)
    bits(0xFF8632,on=8 if g(0xFF87F2,2)>rw(0x97BE) else 0,off=0 if g(0xFF87F2,2)>rw(0x97BE) else 8)
    other=bool(s0&0x37C2000 or s1&0x1FA1E083 or s2&0xEC)
    bits(0xFF8632,on=128 if other else 0,off=0 if other else 128)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);seen=set();counts={};calls=[];dtc_counts={}
    def put(ad,v,n=1):m.put(ad,(v&((1<<(n*8))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        if 0x2ACE4<=pc<0x2B212:seen.add(pc)
        if pc==0x254CE:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);args=[get(sp+i,4) for i in (4,8,12)]
            calls.append(args);key=','.join(map(str,args));dtc_counts[key]=dtc_counts.get(key,0)+1
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init():
        m.reset()
        for ad,v,n in ((0xFF8334,50,1),(0xFF837C,74,1),(0xFF8374,50,1),(0xFF85FC,0x4E,1),
             (0xFF8608,0,2),(0xFF860A,114,2),(0xFF87F2,28673,2),(0xFF84F6,1,1),
             (0xFF860C,50,1),(0xFF85E4,64,1),(0xFF8606,1008,2),(0xFF8630,11,1),(0xFF8602,40,1)):
            put(ad,v,n)
    def run(group,initialize=False):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom,initialize)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(0x2ACE4 if initialize else 0x2AD0A)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for fill in (0,1,85,170,255):
        m.reset();m.put(0xFF0000,bytes([fill])*65536);run('initializer_preserves_unrelated_ram',True)
    for x,y in product(range(256),repeat=2):
        init();put(0xFF8334,x);put(0xFF837C,y);run('all_raw_operating_pairs')
    for state,flags,monitor in product(range(256),range(256),(0,8)):
        # Exhaustive flag handshake, valid signal for phase1; other phases also exercised.
        init();put(0xFF85FC,state);put(0xFF8619,flags);put(0xFF85FE,monitor);put(0xFF8608,80<<6,2)
        run('state_and_bias_flags')
    for phase,signal,timer,count in product((16,32,64,128),(0,4,5,6,65,66,67,119,120,121,240,241,242,255),
            (0,1007,1008,2495,2496,65535),(0,9,10,11,39,40,255)):
        init();put(0xFF85FC,phase|14);put(0xFF8608,signal<<6,2);put(0xFF8600,timer,2)
        put(0xFF8606,timer,2);put(0xFF85FF,count);put(0xFF8602,count);put(0xFF8630,count)
        put(0xFF9633,32);run('signal_and_timer_boundaries')
    for addr,bit in product((0xFF96A4,0xFF96A8,0xFF96AC),range(32)):
        for reason in (0,255):
            init();put(addr,1<<bit,4);put(0xFF85FD,reason);run('individual_external_status_bits')
    for total,weight,inhibit,active in product((0,112,113,114,65535),(0,1,255),(0,1),(0,1)):
        init();put(0xFF860A,total,2);put(0xFF8374,weight);put(0xFF84A2,inhibit);put(0xFF8619,active)
        run('eligibility_weighted_boundaries')
    for signal,low,high in product((0,1,127,128,255),(0,128,255),(0,128,255)):
        init();put(0xFF8608,signal<<6,2);put(0xFF863A,low);put(0xFF863B,high);run('signal_extrema')
    rng=random.Random(0x2AD0A)
    for _ in range(10000):
        init()
        for ad in (0xFF8334,0xFF837C,0xFF8374,0xFF85FC,0xFF85FD,0xFF85FE,0xFF8619,0xFF85FF,
                   0xFF8602,0xFF860C,0xFF8630,0xFF84A2,0xFF84F6,0xFF85E4,0xFF85EB,0xFF9633,0xFF8322,0xFF8632):put(ad,rng.randrange(256))
        for ad in (0xFF8600,0xFF8606,0xFF8608,0xFF860A,0xFF87F2):put(ad,rng.randrange(65536),2)
        for ad in (0xFF96A4,0xFF96A8,0xFF96AC):put(ad,rng.getrandbits(32) if rng.randrange(2) else 0,4)
        run('deterministic_random_states')
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{pc:08X}' for pc in sorted(seen)],diagnostic_requests=dtc_counts,
        lookup_tables=[table(rom,x,1) for x in (0x97CA,0x97DC)],
        stubs=['254CE: record three stack arguments, return0; no diagnostic persistence'],
        limits=['Synthetic state validation, not physical sensor tests or full CPU32 emulation.',
                'Whole original2AD0A and2ACE4; lookup15A42 real, ROM unchanged.',
                'Native cases do not establish physical units or external status producers.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts,instructions=len(seen))))


if __name__=='__main__':main()
