"""Q28G complete1C80A body under explicit hardware-helper boundary; no ROM changes."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def model(memory,rom):
    out=bytearray(memory);calls=[]
    def g(a,n=1):return int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(n*8))-1)).to_bytes(n,'big')
    def b(a,on=0,off=0):p(a,(g(a)|on)&~off)
    def channel(v):
        calls.append([13,v]);p(0xFFFE1C,(g(0xFFFE1C,4)&~(3<<26))|(v<<26),4)
    rpm=g(0xFF8334);load=g(0xFF837C);speed=g(0xFF832D);vmax=rom[0xA3B7]
    if speed<vmax-rom[0xA3B9]:b(0xFF84ED,off=12);b(0xFF84F7,off=8)
    elif speed<vmax:b(0xFF84ED,off=8)
    elif speed>vmax+rom[0xA3B8]:b(0xFF84ED,12);b(0xFF84F7,8)
    elif speed>vmax and load>g(0xFF84E3):
        b(0xFF84ED,4);b(0xFF84F7,8)
        if g(0xFF84F1):p(0xFF84F1,g(0xFF84F1)-1)
        else:p(0xFF84F1,rom[0xA3B5]);p(0xFF84F0,min(g(0xFF84F0)+1,rom[0xA3B6]))
    if g(0xFF84ED)&4:
        p(0xFF84EF,0 if g(0xFF84ED)&8 else g(0xFF84E4))
        if g(0xFF84F1):p(0xFF84F1,g(0xFF84F1)-1)
        else:p(0xFF84F1,rom[0xA3B5]);p(0xFF84F0,min(g(0xFF84F0)+1,rom[0xA3B6]))
    else:p(0xFF84EF,128);p(0xFF84F0,0)
    #1910E is a recorded return-only hardware boundary in full-domain cases.
    if rpm>=g(0xFF84EA):
        if g(0xFFFFD4,2)==g(0xFFFFD6,2) and not g(0xFFFFD2,2):channel(0)
        if rpm>rom[0xA3AE] and not g(0xFF833B)&128 and not g(0xFF8276,2):
            if g(0xFF8338,2)>g(0xFF985C,2):p(0xFF985C,g(0xFF8338,2),2);p(0xFF9860,g(0xFF9850,2),2)
            if not g(0xFF84ED)&128:
                b(0xFF84ED,128)
                if g(0xFF985E)<255:p(0xFF985E,g(0xFF985E)+1)
        else:b(0xFF84ED,off=128)
        b(0xFF84E5,4);b(0xFF84F7,2)
    elif rpm<=g(0xFF84EA)-rom[0xA3AF] and g(0xFF84E5)&4:
        channel(1);b(0xFF84E5,off=4);b(0xFF84F7,off=2)
    if not g(0xFF84A2):
        if g(0xFF84F5):p(0xFF84F5,g(0xFF84F5)-1)
        else:b(0xFF84ED,32)
    if g(0xFF84E5)&2:
        if g(0xFF84E6):p(0xFF84E6,g(0xFF84E6)-1)
        else:b(0xFF84E5,32,2)
    low=min(255,g(0xFF84DC)+(g(0xFF84DD) if g(0xFF8359)==255 else 0));p(0xFF84E9,low)
    if not g(0xFF8498)&1 and not g(0xFF84ED)&2 and g(0xFF84ED)&1:
        b(0xFF84ED,2);p(0xFF84EC,max(0,rom[0xA3B3]-rom[0xA3B1]))
    high=min(255,low+rom[0xA3B1]+g(0xFF84EC));p(0xFF84EB,high)
    load_high=min(255,g(0xFF84DE)+rom[0xA3A8])
    external=bool(g(0xFF8594)&32)
    if external and not g(0xFF84ED)&16:b(0xFF84ED,16)
    setting=(load<g(0xFF84DE) or g(0xFF8498)&1) and rpm>high and not external and g(0xFF84ED)&32
    if setting:
        if not g(0xFF84E5)&128:
            b(0xFF84E5,130,32);p(0xFF84E6,g(0xFF84DF));b(0xFF8414,1,16);b(0xFF84ED,off=3);p(0xFF84EC,0)
    else:
        clearing=rpm<low or (not g(0xFF8498)&1 and load>load_high) or external
        if clearing:
            if g(0xFF84E5)&128:
                b(0xFF84E5,off=144);p(0xFF84E7,0)
                if not g(0xFF84E5)&64:
                    if not external:b(0xFF84E5,1)
                    b(0xFF84E5,64);b(0xFF8414,2,16);b(0xFF84ED,1)
                    p(0xFF84EC,max(0,rom[0xA3B2]-rom[0xA3B1]))
            if not g(0xFF8414)&2:b(0xFF84E5,off=64)
    if g(0xFF84E5)&128:
        if (not g(0xFF8414)&1 and g(0xFF84E5)&32) or (not external and g(0xFF84ED)&16):
            b(0xFF84E5,16);b(0xFF84ED,off=16)
    if g(0xFF84E5)&192:b(0xFF84F7,16)
    else:b(0xFF84F7,off=16)
    if g(0xFF84E5)&16:p(0xFF84E8,0)
    elif not g(0xFF84E5)&64:p(0xFF84E8,64)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);seen=set();calls=[];counts={};helper_calls=0;real_idle=False
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        nonlocal helper_calls
        if 0x1C80A<=pc<0x1CC7E:seen.add(pc)
        if pc==0x1863A:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append([get(sp+4,4),get(sp+8,4)])
        if pc==0x1910E:
            helper_calls+=1
            if not real_idle:
                sp=u.reg_read(h.mc.UC_M68K_REG_A7);u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init():
        m.reset()
        for ad,v,n in ((0xFF84DC,40,1),(0xFF84DD,10,1),(0xFF84DE,80,1),(0xFF84DF,3,1),
            (0xFF84EA,170,1),(0xFF84E3,50,1),(0xFF84E4,23,1),(0xFF84ED,32,1),(0xFF8334,100,1),
            (0xFF837C,20,1),(0xFF832D,100,1),(0xFFFE1C,0xABCDEF01,4)):
            put(ad,v,n)
    def run(group):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(0x1C80A);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        assert wanted==calls,(wanted,calls)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for rpm,load in product(range(256),repeat=2):
        init();put(0xFF8334,rpm);put(0xFF837C,load);run('all_raw_rpm_load_pairs')
    for speed,status,delay,load in product(range(256),(0,4,8,12,255),(0,1,15),(0,255)):
        init();put(0xFF832D,speed);put(0xFF84ED,status);put(0xFF84F1,delay);put(0xFF837C,load);put(0xFF84F0,255)
        run('speed_hysteresis_and_double_delay')
    for flags,st,throttle,external in product(range(256),(0,1,2,3,16,32,48,255),(0,1),(0,32)):
        init();put(0xFF84E5,flags);put(0xFF84ED,st);put(0xFF8498,throttle);put(0xFF8594,external)
        run('trigger_and_transition_flags')
    for rpm,limit,prior in product((0,1,167,168,169,170,171,187,255),(0,1,170,255),(0,4)):
        init();put(0xFF8334,rpm);put(0xFF84EA,limit);put(0xFF84E5,prior);put(0xFF8338,65535,2)
        run('rpm_limit_and_channel_boundaries')
    rng=random.Random(0x1C80A)
    byte_addrs=(0xFF8334,0xFF837C,0xFF832D,0xFF84DC,0xFF84DD,0xFF84DE,0xFF84DF,0xFF84EA,
        0xFF84E3,0xFF84E4,0xFF84ED,0xFF84F1,0xFF84F0,0xFF84E5,0xFF84F7,0xFF84E6,0xFF84E7,0xFF84E8,
        0xFF84EC,0xFF84A2,0xFF84F5,0xFF8359,0xFF8498,0xFF8594,0xFF8414,0xFF833B,0xFF985E)
    for _ in range(10000):
        init()
        for ad in byte_addrs:put(ad,rng.randrange(256))
        for ad in (0xFF8338,0xFF985C,0xFF9850,0xFF8276,0xFFFFD2,0xFFFFD4,0xFFFFD6):put(ad,rng.randrange(65536) if rng.randrange(2) else 0,2)
        put(0xFFFE1C,rng.getrandbits(32),4);run('deterministic_random_states')
    real_idle=True
    for rpm,flags in product(range(188),(0,4,128,255)):
        init();put(0xFF8334,rpm);put(0xFF84E5,flags);run('real1910E_quiescent_path')
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],helper1910E_calls=helper_calls,
        calibration={f'{ad:08X}':rom[ad] for ad in range(0xA3A8,0xA3BA)},
        boundaries=['1910E return-only hook for full-domain cases; full hardware effects not validated.',
            '752 cases execute original1910E quiescent path (8334<=187,8276.bit13clear).',
            '1863A executes real bitfield writes to emulated RAM atFFFE1C; no physical peripheral effects.'],
        limits=['Original1C80A body, fixed canonical calibration; synthetic states, not engine validation.',
                'Not exhaustive path coverage; constant calibration makes some branches unreachable.',
                'No firmware edits, serial communication, or ECU writes.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts,instructions=len(seen))))


if __name__=='__main__':main()
