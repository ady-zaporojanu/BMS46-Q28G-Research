"""Q28G front lambda controller: original body and filters, modelled RAM, DTC-call boundary."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
BASE=0xFF84F6


def signed(v,bits):
    return v-(1<<bits) if v&(1<<(bits-1)) else v


def smooth(target,old,gain):
    if not gain: return old
    delta=((target-old)*gain)>>8
    if delta==0 and target!=old: delta=1 if target>old else -1
    return (old+delta)&65535


def model(memory,rom):
    out=bytearray(memory); calls=[]
    def get(ad,n=1): return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def put(ad,v,n=1): out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def b(off): return get(BASE+off)
    def w(off): return get(BASE+off,2)
    def sb(off): return signed(b(off),8)
    def sw(off): return signed(w(off),16)
    def pb(off,v): put(BASE+off,v)
    def pw(off,v): put(BASE+off,v,2)
    pw(0x28,smooth((get(0xFFF2D8,2)<<6)&65535,w(0x28),rom[0x918C]))
    put(0xFF8608,smooth(get(0xFFF3E2,2),get(0xFF8608,2),rom[0x918C]),2)
    pb(0x1A,min(255,b(0x1A)+1))
    if not b(0)&1 or not rom[0x85D4]&4:
        pw(8,0); pw(6,0); pw(10,32768); pb(12,128)
        pw(0x26,b(3)); pw(0x24,b(4)<<4)
        pw(0x18,0); pb(2,0); pb(0x2E,b(0x2E)&127)
    else:
        pb(0x22,b(0x23))
        transition=False
        if b(0x1A)>b(0x21):
            if w(0x28)>>8 >= rom[0x9189]:
                pb(0x23,255)
                transition=sb(0x22)>0
                if transition:
                    pb(0x11,0); pb(0x1A,0)
                    if b(0x2C):
                        pb(0x2D,(b(0x2B)*64)//b(0x2C));pb(0x2B,0);pb(0x2C,0)
                    quality=rom[0x92C5]<b(0x2D)<rom[0x92C6]
                    pb(0x2E,(b(0x2E)|128) if quality else (b(0x2E)&127))
            else:
                pb(0x23,1);transition=sb(0x22)<=0
                if transition: pb(0x11,0);pb(0x1A,0)
            if transition and b(2)==0:
                pw(0x26,b(3));pw(0x24,b(4)<<3)
                correction=get(0xFF8615) if get(0xFF8619)&1 else 0
                pw(0x16,b(5)-128+correction+get(0xFF8612,2))
        phase=sw(0x16); counter=sw(0x18); current=sb(0x23); previous=sb(0x22)
        delayed=((previous>=0 and current<0) if phase>=0 else (previous<0 and current>=0)) or b(2)!=0
        if delayed:
            done=counter>=phase if phase>=0 else counter<=phase
            if done:
                pb(2,0);pw(0x18,0)
                integral_delta=current*w(0x26);pw(6,current*w(0x24))
                off=0x2B if phase>=0 else 0x2C
                pb(off,b(off)+1)
            else:
                integral_delta=0;pw(0x18,counter+(1 if phase>=0 else -1))
                pw(6,w(0x24)*(1 if phase>=0 else -1));pb(2,255)
        else:
            integral_delta=current*w(0x26);pw(6,current*w(0x24))
            off=0x2C if current>0 else 0x2B
            pb(off,b(off)+1)
        if b(0x11)>=200: pb(0x2E,b(0x2E)&127)
        else: pb(0x11,b(0x11)+1)
        candidate=(w(6)+w(8)+integral_delta+32768)&65535
        lower=rom[0x918B]<<8;upper=rom[0x918A]<<8
        if candidate<lower or candidate>upper:
            low=candidate<lower;pw(10,lower if low else upper)
            if w(0x1C)>=rom[0x917C]<<8:
                pb(14,b(14)|(128 if low else 64))
                if not(get(0xFF96A4,4)&0x122000 or get(0xFF96A8,4)&0x60001):
                    calls.append([0x29,2 if low else 1,1])
            else: pw(0x1C,w(0x1C)+1)
        else:
            pw(8,w(8)+integral_delta);pw(10,candidate);pw(0x1C,0);pb(14,b(14)&63)
        pb(12,w(10)>>8)
    put(0xFF852E,smooth(w(10),get(0xFF852E,2),rom[0x92B2]),2)
    return out,calls


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);seen=set();calls=[];counts={}
    def hook(u,pc,size,data):
        if 0x1D9CE<=pc<0x1DD7C or 0x17F0E<=pc<0x17F60:seen.add(pc)
        if pc==0x254CE:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            rd=lambda ad:int.from_bytes(m.get(ad,4),'big')
            calls.append([rd(sp+4),rd(sp+8),rd(sp+12)])
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,rd(sp));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def init(**kw):
        m.reset()
        vals=dict(enable=1,adc=0,adc2=0,filtered=0,rear_filtered=0,delay=0,timer=0,
            direction=1,hold=0,phase=0,phase_count=0,i_step=20,p_step=200,
            config_i=20,config_p=25,config_phase=128,accumulator=0,output=32768,
            limit_timer=0,limit_flags=0,quiet_timer=0,negative_count=0,positive_count=0,
            ratio=64,quality=0,feedback=32768,rear_enable=0,rear_bias=0,rear_phase=0,faults1=0,faults2=0)
        vals.update(kw)
        mapping={'enable':(BASE,1),'adc':(0xFFF2D8,2),'adc2':(0xFFF3E2,2),'filtered':(BASE+0x28,2),
            'rear_filtered':(0xFF8608,2),'delay':(BASE+0x21,1),'timer':(BASE+0x1A,1),'direction':(BASE+0x23,1),
            'hold':(BASE+2,1),'phase':(BASE+0x16,2),'phase_count':(BASE+0x18,2),
            'i_step':(BASE+0x26,2),'p_step':(BASE+0x24,2),'config_i':(BASE+3,1),
            'config_p':(BASE+4,1),'config_phase':(BASE+5,1),'accumulator':(BASE+8,2),'output':(BASE+10,2),
            'limit_timer':(BASE+0x1C,2),'limit_flags':(BASE+14,1),'quiet_timer':(BASE+0x11,1),
            'negative_count':(BASE+0x2B,1),'positive_count':(BASE+0x2C,1),'ratio':(BASE+0x2D,1),
            'quality':(BASE+0x2E,1),'feedback':(0xFF852E,2),'rear_enable':(0xFF8619,1),
            'rear_bias':(0xFF8615,1),'rear_phase':(0xFF8612,2),'faults1':(0xFF96A4,4),'faults2':(0xFF96A8,4)}
        for key,(ad,n) in mapping.items():put(ad,vals[key],n)
    def run(group):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(0x1D9CE)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert expected==actual,[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:15]
        assert calls==wanted,(calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    # Both filters, 10-bit ADC boundary/wrap input and inactive neutralization.
    for adc,old,enable in product(range(1024),(0,32768,65535),(0,1)):
        init(adc=adc,adc2=adc*64,filtered=old,rear_filtered=65535-old,enable=enable,
             feedback=old,hold=255,phase_count=5,accumulator=12000)
        run('adc_filter_and_enable_sweep')
    for adc in (1024,32767,65535):
        init(adc=adc);run('word_shift_wrap')
    for phase,counter,direction,hold,delay in product((-32768,-5,-1,0,1,5,32767),
            (-6,-5,-1,0,1,5,6),(-1,0,1),(0,255),(0,255)):
        for adc in (0,1023):
            init(adc=adc,filtered=adc<<6,phase=phase,phase_count=counter,direction=direction,hold=hold,
                 delay=delay,timer=254,config_phase=128,negative_count=7,positive_count=9)
            run('phase_switch_and_hold_boundaries')
    for accumulator,timer,flags,faults in product((0,65535,0x6600-32768,0x6600-32768-1,
            0x9A00-32768,0x9A00-32768+1,32767,32768),(6399,6400,6401,65535),(0,63,64,128,255),(0,0xFFFFFFFF)):
        init(delay=255,direction=0,i_step=0,p_step=0,accumulator=accumulator,
             limit_timer=timer,limit_flags=flags,faults1=faults)
        run('clamp_debounce_and_dtc_boundary')
    for negative,positive,ratio in product((0,1,63,64,65,127,255),(0,1,64,255),(38,39,40,64,88,89,90)):
        init(adc=1023,filtered=65535,direction=1,negative_count=negative,positive_count=positive,ratio=ratio,quality=255)
        run('switch_ratio_and_quality')
    for old in range(256):
        init(delay=255,quiet_timer=old,quality=255);run('quality_timeout')
    for bit,low,bank in product(range(32),(False,True),(1,2)):
        init(delay=255,direction=0,i_step=0,p_step=0,accumulator=(-7000 if low else 7000),limit_timer=6400,
             **{'faults'+str(bank):1<<bit})
        run('each_dtc_inhibit_mask_bit')
    rng=random.Random(0xD9CE)
    for k in range(10000):
        init(enable=rng.randrange(2),adc=rng.randrange(65536),adc2=rng.randrange(65536),filtered=rng.randrange(65536),
            rear_filtered=rng.randrange(65536),delay=rng.randrange(256),timer=rng.randrange(256),direction=rng.choice([0,1,255]),
            hold=rng.choice([0,255]),phase=rng.randrange(65536),phase_count=rng.randrange(65536),
            i_step=rng.randrange(65536),p_step=rng.randrange(65536),config_i=rng.randrange(256),config_p=rng.randrange(256),
            config_phase=rng.randrange(256),accumulator=rng.randrange(65536),output=rng.randrange(65536),
            limit_timer=rng.randrange(65536),limit_flags=rng.randrange(256),quiet_timer=rng.randrange(256),
            negative_count=rng.randrange(256),positive_count=rng.randrange(256),ratio=rng.randrange(256),quality=rng.randrange(256),
            feedback=rng.randrange(65536),rear_enable=rng.randrange(2),rear_bias=rng.randrange(256),rear_phase=rng.randrange(65536),
            faults1=rng.getrandbits(32) if k%2 else 0,faults2=rng.getrandbits(32) if k%3 else 0)
        run('deterministic_random_states')
    traces=[]
    for scenario in ('alternating','steady_high','steady_low','disable_reenable'):
        init();samples=[];first_dtc=None;dtc_count=0
        ticks=7200 if scenario in ('steady_high','steady_low') else 800
        for tick in range(ticks):
            adc=1023 if scenario=='steady_high' or (scenario!='steady_low' and tick//40%2) else 0
            put(0xFFF2D8,adc,2)
            put(BASE,0 if scenario=='disable_reenable' and 300<=tick<400 else 1)
            run('sequential_'+scenario)
            if calls:
                dtc_count+=len(calls)
                if first_dtc is None:first_dtc=tick
            if tick%(400 if ticks>800 else 40)==0 or tick in (299,300,399,400,ticks-1) or tick==first_dtc:
                rd=lambda ad,n=1:int.from_bytes(m.get(ad,n),'big')
                samples.append(dict(tick=tick,adc=adc,filtered=rd(BASE+0x28,2),direction=signed(rd(BASE+0x23),8),
                    output_q15=rd(BASE+10,2),feedback_q15=rd(0xFF852E,2),integral_signed=signed(rd(BASE+8,2),16),
                    hold=rd(BASE+2),limit_timer=rd(BASE+0x1C,2),dtc_calls=list(calls)))
        traces.append(dict(scenario=scenario,steps=ticks,first_dtc_step=first_dtc,dtc_request_count=dtc_count,samples=samples))
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{pc:08X}' for pc in sorted(seen)],sequences=traces,
        stubs=[dict(address='000254CE',behavior='Record three stack arguments, return0; no DTC state/storage/debounce execution')],
        limits=['Original ROM and real17F0E filters; native CPU32-compatible subset, not a full hardware emulator.',
                'Synthetic ADC/RAM states; call counts are not elapsed seconds or measured lambda/AFR.',
                'Upstream parameter scheduling, physical sensor calibration and nonvolatile persistence are not tested.',
                'No serial connection, ECU writes or firmware edits.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts)))


if __name__=='__main__':main()
