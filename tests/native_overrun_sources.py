"""Q28G overrun calibration sources, threshold selector and ASC inhibit producers."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA
from native_lambda_parameters import table,lookup

CURVES=(0xA40E,0xA420,0xA432,0xA444,0xA456,0xA47A,0xA468)


def model(memory,rom,entry,packet,status,answer):
    out=bytearray(memory);calls=[]
    def g(a,n=1):return int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def b(a,on=0,off=0):p(a,(g(a)|on)&~off)
    if entry==0x1CD5E:
        for ad in CURVES:
            t=table(rom,ad,1);p(int(t['output_address'],16),lookup(t,g(int(t['input_addresses'][0],16))))
        p(0xFF84F2,max(0,g(0xFF8422)-g(0xFF84E2)))
    elif entry==0x1CDCC:
        p(0xFF84E8,64);p(0xFF84EA,rom[0xA3AD]);b(0xFF84ED,off=32);p(0xFF84F5,150)
    elif entry==0x1CDF0:
        if g(0xFF8334)>rom[0xA488] and not g(0xFF84E5)&4 and g(0xFF837C)>rom[0xA48B]:
            if g(0xFF832D)<rom[0xA48A]:
                p(0xFF84F4,0)
                if g(0xFF84F3)<rom[0xA489]:p(0xFF84F3,g(0xFF84F3)+1)
                else:calls.append([31,8,1])
            else:
                p(0xFF84F3,0)
                if g(0xFF84F4)<rom[0xA489]:p(0xFF84F4,g(0xFF84F4)+1)
                elif g(0xFF962B)&32:calls.append([31,0,1])
        else:p(0xFF84F3,0);p(0xFF84F4,0)
        p(0xFF84EA,100 if g(0xFF96A8,4)&8 and g(0xFF8276,2)&1 else rom[0xA3B0] if g(0xFF96A4,4)&(1<<31) else rom[0xA3AD])
    elif entry==0x20E54:
        if g(0xFF96A4,4)&0xC000000:
            b(0xFF85C8,64)
            if not g(0xFF85C7):b(0xFF8594,off=32)
        else:b(0xFF85C8,off=64)
        value=rom[0x9A5A];origin=0
        if g(0xFF85C8)&49 and value>g(0xFF859B):value=g(0xFF859B);origin=1
        if g(0xFF85C4)&128:value=rom[0x9A5A]
        if value>g(0xFF85C6):value=g(0xFF85C6);origin=2
        if value>g(0xFF88EA):value=g(0xFF88EA);origin=4
        if g(0xFF8594)&32 and value<g(0xFF85C7):value=g(0xFF85C7)
        p(0xFF8598,value)
        if value<g(0xFF859C) and rom[0x85CA] and not g(0xFF84A2):
            b(0xFF8594,128)
            if origin==1:b(0xFF8594,64)
            else:
                b(0xFF8594,off=64)
                if origin==2:b(0xFF8594,16)
                else:
                    b(0xFF8594,off=16)
                    if origin==4:b(0xFF8594,8)
                    else:b(0xFF8594,off=8)
        else:b(0xFF8594,off=216)
    elif entry==0x33634:
        if not g(0xFF9020):
            b(0xFF9805,4)
            if status&12 and g(0xFF9626)&32:calls.append([26,0,1])
            if g(0xFF96A4,4)&(1<<26):return out,calls
            b(0xFF85C8,off=32)
            b(0xFF85C8,on=packet[0]&3,off=(~packet[0])&3)
            b(0xFF8734,on=128 if packet[1]&2 else 0,off=0 if packet[1]&2 else 128)
            v=(rom[0x9A5A]*(packet[3]+1))>>8;floor=(rom[0x9A5A]*(packet[4]+1))>>8
            mode=packet[0]&3
            valid=(mode==1 and v<rom[0x9A5A] and floor==0) or (mode==2 and v!=floor and floor!=0) or (mode==0 and v>=rom[0x9A5A] and floor==0)
            if not valid:b(0xFF85C8,16);calls.append([27,8,1]);return out,calls
            b(0xFF85C8,off=16)
            if g(0xFF9627)&32:calls.append([27,0,1])
            b(0xFF8594,on=32 if mode&2 else 0,off=0 if mode&2 else 32)
            p(0xFF859B,v);p(0xFF85C7,floor)
        else:
            p(0xFF9020,0)
            if g(0xFF9805)&4 and not g(0xFF885E):
                calls.append([26,8 if g(0xFF89A8,2)&8 else 4,1])
                if not answer:return out,calls
            b(0xFF85C8,32,1);b(0xFF8594,off=32);b(0xFF8734,off=128)
    else:raise AssertionError(entry)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);seen=set();calls=[];counts={};packet=bytes(8);status=0;answer=0
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        if 0x1CD5E<=pc<0x1CECC or 0x20E54<=pc<0x20F68 or 0x33634<=pc<0x3383C:seen.add(pc)
        if pc not in (0x32ED2,0x259EE,0x254CE):return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        if pc==0x32ED2:m.put(get(sp+4,4),packet)
        elif pc==0x259EE:u.reg_write(h.mc.UC_M68K_REG_D0,status)
        else:
            calls.append([get(sp+i,4) for i in (4,8,12)]);u.reg_write(h.mc.UC_M68K_REG_D0,answer)
        u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init():
        m.reset();put(0xFF9006,0xFF9020,4)
        for ad,v in ((0xFF8334,120),(0xFF837C,100),(0xFF8316,100),(0xFF8358,20),(0xFF8374,40),
            (0xFF85C6,130),(0xFF88EA,130),(0xFF859C,131),(0xFF85C8,0)):
            put(ad,v)
    def run(group,entry):
        put(h.SP+4,0xFF9000,4);calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom,entry,packet,status,answer)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]}
        m.run(entry);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,hex(entry),[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for x,y in product(range(256),repeat=2):
        init();put(0xFF8334,x);put(0xFF8316,y);put(0xFF8358,(x+y)&255);put(0xFF8374,(x+2*y)&255);put(0xFF8422,y)
        run('seven_curve_raw_grid',0x1CD5E)
    for fill in (0,1,85,170,255):
        m.reset();m.put(0xFF0000,bytes([fill])*65536);run('selective_initializer',0x1CDCC)
    for n,l,v,count,flags,errors in product((112,113,114),(94,95,96),(9,10,11),(0,69,70,255),(0,4),(0,1,2,3,4,5,6,7)):
        init();put(0xFF8334,n);put(0xFF837C,l);put(0xFF832D,v);put(0xFF84F3,count);put(0xFF84F4,count);put(0xFF84E5,flags)
        put(0xFF96A8,8 if errors&1 else 0,4);put(0xFF8276,errors>>1&1,2);put(0xFF96A4,(1<<31) if errors&4 else 0,4);put(0xFF962B,32)
        run('threshold_selector_boundaries',0x1CDF0)
    for mode,v,floor in product(range(4),range(256),range(256)):
        # Complete packet-byte grid, including post-scaling equalities.
        init();packet=bytes([mode,2,0,v,floor,0,0,0]);put(0xFF8594,255);put(0xFF85C8,255)
        run('asc_packet_modes_and_values',0x33634)
    for missing,equipment,delay,reason,answer in product((1,255),(0,4),(0,1),(0,8),(0,1)):
        init();put(0xFF9020,missing);put(0xFF9805,equipment);put(0xFF885E,delay);put(0xFF89A8,reason,2);put(0xFF8594,255);put(0xFF85C8,255)
        run('asc_missing_message_and_diagnostic_return',0x33634)
    for status,blocked,old_fault,mode in product((0,4,8,12),(0,1),(0,32),range(4)):
        init();packet=bytes([mode,0,0,127,1,0,0,0]);put(0xFF96A4,blocked<<26,4);put(0xFF9626,old_fault);put(0xFF9627,old_fault)
        run('asc_status_and_fault_clear_requests',0x33634)
    for flags,statusword,floor,old in product(range(256),(0,1<<26,1<<27),(0,1,129),(0,32,255)):
        init();put(0xFF85C8,flags);put(0xFF96A4,statusword,4);put(0xFF85C7,floor);put(0xFF8594,old);put(0xFF859B,80)
        run('asc_intervention_flag_grid',0x20E54)
    rng=random.Random(0x1CD5E)
    for entry in (0x1CD5E,0x1CDF0,0x20E54,0x33634):
        for _ in range(3000):
            init();packet=bytes(rng.randrange(256) for _ in range(8));status=rng.randrange(16);answer=rng.randrange(2)
            for ad in (0xFF8334,0xFF8316,0xFF8358,0xFF8374,0xFF837C,0xFF832D,0xFF8422,0xFF84F3,0xFF84F4,0xFF84E5,0xFF962B,
                0xFF8594,0xFF85C8,0xFF85C7,0xFF859B,0xFF85C4,0xFF85C6,0xFF88EA,0xFF859C,0xFF84A2,0xFF9805,0xFF885E,0xFF9626,0xFF9627):put(ad,rng.randrange(256))
            for ad in (0xFF96A4,0xFF96A8):put(ad,rng.getrandbits(32),4)
            put(0xFF9020,rng.randrange(2));put(0xFF8276,rng.randrange(65536),2);put(0xFF89A8,rng.randrange(65536),2)
            run('random_'+hex(entry),entry)
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],tables=[table(rom,x,1) for x in CURVES],
        boundaries=['32ED2 replaced by supplied8-byte packet; no CAN peripheral emulation.',
            '259EE status query and254CE diagnostic persistence replaced by controlled returns; call arguments checked.',
            '15A42 curve lookup executes original instructions;1CD5E,1CDCC,20E54 have no substituted calls.'],
        limits=['Whole non-stack RAM and preserved registers checked in synthetic states, not hardware.',
            'Raw axes; physical units and upstream measurements not newly established.',
            'Instruction reachability is not exhaustive paths; no ROM modification or ECU access.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts,instructions=len(seen))))


if __name__=='__main__':main()
