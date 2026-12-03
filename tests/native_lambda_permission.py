"""Original Q28G lambda permission/state routine, with captured DTC helper calls."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import smooth, SHA, model as controller_model

B=0xFF84F6


def model(memory,rom):
    out=bytearray(memory);calls=[]
    def g(ad,n=1):return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(n*8))-1)).to_bytes(n,'big')
    def flag(mask,on=True):p(B+14,(g(B+14)|mask) if on else (g(B+14)&~mask))
    state=g(B);inhibit=g(B+1);coolant=g(0xFF8316);throttle=g(0xFF837C)
    signal=g(B+0x28,2)>>8
    if signal>g(B+0x30):p(B+0x30,signal)
    elif signal<g(B+0x2F):p(B+0x2F,signal)
    p(B+0x32,smooth(signal<<8,g(B+0x32,2),rom[0x97AA]),2)
    filtered=g(B+0x32,2)>>8
    if g(0xFF8736)&2:p(0xFF8531,rom[0x9318]);p(0xFF8736,g(0xFF8736)&~2)
    if ((g(0xFF8498)&4 and g(0xFF8334)>rom[0x917F]) or g(0xFF84A2) or
        g(0xFF9804)&1 or g(0xFF8926)&4):inhibit|=32
    elif g(0xFF881E)&4 or g(0xFF8531) or g(B+14)&32:inhibit|=128
    elif throttle>g(B+13):
        if g(B+0x1B)>=rom[0x917E]:inhibit|=64
        else:p(B+0x1B,g(B+0x1B)+1)
    else:inhibit&=31;p(B+0x1B,0)
    if g(0xFF8531):p(0xFF8531,g(0xFF8531)-1)
    phase=state>>4
    if phase==1:
        if g(B+14)&8 and g(0xFF97EE,2)>rom[0x931D]<<8:
            if g(B+0x34)>=rom[0x931E]:
                flag(4);calls.append([0x19,4,1]);p(0xFF85EB,g(0xFF85EB)|4)
            else:p(B+0x34,g(B+0x34)+1)
        else:p(B+0x34,0)
        if signal>rom[0x9185] or signal<rom[0x9186]:
            state=(state&~16)|32;p(B+15,0)
    elif phase==2:
        if g(B+15)>=rom[0x9187]:state=(state&~32)|64
        p(B+15,g(B+15)+1)
    elif phase==4:
        if rom[0x9186]<signal<rom[0x9185]:state=(state&~64)|128;p(B+16,0)
    elif phase==8:
        if signal>rom[0x9185] or signal<rom[0x9186]:state=(state&~128)|64
        else:
            if g(B+16)>=rom[0x9188]:state=(state&~128)|16
            p(B+16,g(B+16)+1)
    if inhibit or g(0xFF8334)<=rom[0x97AC] or throttle<g(0xFF8603):
        p(B+0x31,0);p(B+0x12,0,2)
    faults1=g(0xFF96A4,4);faults2=g(0xFF96A8,4);faults3=g(0xFF96AC,4)
    monitor=(g(0xFF85E4)&4 and not faults3&32 and not faults1&0x40000 and
             not faults1&0x600FF and not faults2&0x1F87E000 and coolant>rom[0x9182]+rom[0x9184])
    if monitor:
        if g(B+0x14,2)>=rom[0x9181]<<5:
            if g(B+0x31)>rom[0x92C7]:flag(8)
            else:flag(8,False);p(B+0x31,g(B+0x31)+1)
        else:p(B+0x14,g(B+0x14,2)+1,2)
    else:flag(8,False);p(B+0x14,0,2);p(B+0x31,0)
    if state&64 and g(B+14)&8:
        if filtered>rom[0x92C4]:
            if g(B+0x12,2)>=rom[0x9180]:
                flag(1);calls.append([0x19,1,1]);p(0xFF85EB,g(0xFF85EB)|4)
            elif g(B+10,2)<0x689C:p(B+0x12,g(B+0x12,2)+1,2)
            flag(16)
        elif filtered<rom[0x918D]:
            if g(B+0x12,2)>=rom[0x9180]:
                flag(2);calls.append([0x19,2,1]);p(0xFF85EB,g(0xFF85EB)|4)
            elif g(B+10,2)>0x970A:p(B+0x12,g(B+0x12,2)+1,2)
            flag(16)
        else:
            p(B+0x12,0,2);p(B+14,g(B+14)&0xE8)
            if g(0xFF9625)&32:calls.append([0x19,0,1])
            p(0xFF85EB,g(0xFF85EB)|4)
    boundary=rom[0x9183] if g(0xFF8498)&1 else rom[0x9182]
    if coolant>boundary:state|=4
    elif coolant<boundary-rom[0x9184]:state&=~4
    channel_stop=any(g(0xFF8280+2*i,2)&0x8000 for i in range(4))
    inhibited=bool(faults1&0x20000FF or faults2&0x1F81E000 or not rom[0x85D4]&4 or channel_stop)
    state=(state|8) if inhibited else (state&~8)
    state=(state|2) if state&4 and state&0xC0 else (state&~2)
    enabled=not inhibit and state&2 and not state&8
    state=(state|1) if enabled else (state&~1)
    p(0xFF852C,(g(0xFF852C,2)|256) if enabled else (g(0xFF852C,2)&~256),2)
    p(B,state);p(B+1,inhibit)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);seen=set();calls=[];counts={};observed_calls=set()
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        if 0x1D552<=pc<0x1D9CE or 0x19A94<=pc<0x19AC4:seen.add(pc)
        if pc==0x254CE:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);rd=lambda ad:get(ad,4)
            call=[rd(sp+4),rd(sp+8),rd(sp+12)];calls.append(call);observed_calls.add(tuple(call))
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,rd(sp));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init():
        m.reset();put(B,0x44);put(0xFF8316,165);put(0xFF8334,50);put(0xFF837C,50);put(B+13,100)
        put(B+0x28,200<<8,2);put(B+0x32,200<<8,2);put(B+10,32768,2)
        put(0xFF85E4,4);put(B+0x14,5024,2);put(B+0x31,26)
    def run(group,entry=0x1D552):
        calls.clear();before=m.get(0xFF0000,65536)
        expected,wanted=(model if entry==0x1D552 else controller_model)(before,rom)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(entry)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert expected==actual,[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:15]
        assert calls==wanted,(calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for state,coolant,mode in product(range(256),(110,111,112,116,117,118,123,124,255),(0,1)):
        init();put(B,state);put(0xFF8316,coolant);put(0xFF8498,mode);run('thermal_hysteresis_and_state_bits')
    for state,signal,counter in product((0x10,0x20,0x40,0x80),(0,60,61,62,125,126,127,255),(0,9,10,11,249,250,251,255)):
        init();put(B,state);put(B+0x28,signal<<8,2);put(B+15,counter);put(B+16,counter);run('signal_phase_boundaries')
    for state,old,trigger in product((0x14,0x44,0x84),range(256),range(7)):
        init();put(B,state);put(B+1,old)
        if trigger==0:put(0xFF8498,4)
        if trigger==1:put(0xFF84A2,1)
        if trigger==2:put(0xFF9804,1)
        if trigger==3:put(0xFF8926,4)
        if trigger==4:put(0xFF881E,4)
        if trigger==5:put(B+14,32)
        if trigger==6:put(B+13,49);put(B+0x1B,15)
        run('inhibit_latch_priority')
    for bank,bit in product((0xFF96A4,0xFF96A8,0xFF96AC),range(32)):
        init();put(bank,1<<bit,4);run('fault_mask_bits')
    for counter,old in product(range(256),(0,64)):
        init();put(B+13,49);put(B+0x1B,counter);put(B+1,old)
        run('throttle_inhibit_counter')
    for flags in range(256):
        init();put(B+14,flags);put(0xFF9625,32)
        run('in_range_monitor_flag_mask')
    for mask in range(16):
        init()
        for i in range(4):put(0xFF8280+2*i,0x8000 if mask&(1<<i) else 0x7FFF,2)
        run('real_channel_mask_helper')
        before=bytearray(m.get(0xFF0000,65536));m.run(0x19A94)
        assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&65535==mask<<6
        after=bytearray(m.get(0xFF0000,65536));before[0x9A00:0x9C04]=after[0x9A00:0x9C04]
        assert before==after
        counts['standalone_channel_mask_result']=counts.get('standalone_channel_mask_result',0)+1
    for phase,signal,timer,monitor_count,dtc_count,output in product((0x10,0x40),(0,3,4,241,242,255),
            (5023,5024),(25,26),(249,250),(26779,26780,38666,38667)):
        init();put(B,phase);put(B+0x28,signal<<8,2);put(B+0x32,signal<<8,2)
        put(B+0x14,timer,2);put(B+0x31,monitor_count);put(B+0x12,dtc_count,2);put(B+10,output,2)
        put(B+14,8);put(0xFF97EE,17921,2);put(B+0x34,250);put(0xFF9625,32)
        run('monitor_dtc_and_clear_thresholds')
    rng=random.Random(0x1D552)
    for k in range(12000):
        init()
        m.put(0xFF84F6,bytes(rng.randrange(256) for _ in range(60)))
        for ad in (0xFF8316,0xFF8334,0xFF837C,0xFF8498,0xFF84A2,0xFF8736,0xFF9804,0xFF8926,0xFF881E,0xFF85E4,0xFF8603,0xFF9625):
            put(ad,rng.randrange(256) if k%3 else 0)
        put(0xFF97EE,rng.randrange(65536),2)
        if k%2:
            for ad in (0xFF96A4,0xFF96A8,0xFF96AC):put(ad,rng.getrandbits(32),4)
        run('deterministic_random_states')
    # Explicit ordering is synthetic, not a recovered scheduler timebase.
    traces=[]
    for scenario in ('warmup','inhibit_and_release','channel_stop_and_release'):
        init();put(B,0x40);put(B+3,20);put(B+4,25);put(B+5,128);put(B+0x28,0,2)
        samples=[]
        for tick in range(240):
            coolant=105+tick//10 if scenario=='warmup' else 165
            put(0xFF8316,coolant);put(0xFFF2D8,0 if tick//20%2 else 1023,2)
            if scenario=='inhibit_and_release':put(0xFF84A2,1 if 60<=tick<100 else 0)
            if scenario=='channel_stop_and_release':put(0xFF8280,0x8000 if 60<=tick<100 else 0,2)
            run('sequence_permission_'+scenario);run('sequence_controller_'+scenario,0x1D9CE)
            if tick%10==0 or tick in (59,60,99,100,239):
                samples.append(dict(step=tick,coolant_raw=coolant,state=get(B),inhibit=get(B+1),
                    enabled=bool(get(B)&1),output_q15=get(B+10,2),status_mirror=bool(get(0xFF852C,2)&256)))
        traces.append(dict(scenario=scenario,explicit_order=['1D552','1D9CE'],samples=samples))
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],observed_dtc_calls=[list(x) for x in sorted(observed_calls)],
        sequences=traces,stubs=[dict(address='000254CE',behavior='Record arguments; return0; no fault storage or downstream mutation')],
        limits=['Original code/calibrations; real17F0E filter and19A94 channel-bit helper.',
                'Synthetic RAM and explicit call ordering; no physical sensor response or scheduler timebase.',
                'DTC requests verified, stored fault lifecycle not tested. No ECU connection or ROM modifications.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts,dtc_calls=result['observed_dtc_calls'])))


if __name__=='__main__':main()
