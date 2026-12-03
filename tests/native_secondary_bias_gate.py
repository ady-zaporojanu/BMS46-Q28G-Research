"""Original Q28G secondary phase-bias state machine, real curve, coupled front loop."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA, model as front_model


def model(memory,rom):
    out=bytearray(memory)
    def g(ad,n=1):return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(n*8))-1)).to_bytes(n,'big')
    flags=g(0xFF8619);trigger=g(0xFF84E5)&128;weight=g(0xFF8374)
    low_limit=int.from_bytes(rom[0x97B2:0x97B4],'big')
    high_limit=int.from_bytes(rom[0x97B4:0x97B6],'big')
    if (trigger or flags&64) and not flags&8:
        if g(0xFF8618)>rom[0x97B6] or flags&64:
            p(0xFF8619,(flags|8)&~48);p(0xFF8616,0,2)
        else:p(0xFF8618,g(0xFF8618)+1)
        return out,[]
    if flags&8 and not flags&4:
        if g(0xFF8616,2)>low_limit:p(0xFF8619,flags|4)
        else:p(0xFF8616,g(0xFF8616,2)+weight,2)
        return out,[]
    if flags&4 and not flags&1:
        flags|=2;p(0xFF8616,0,2)
        if g(0xFF84F6)&1:
            flags=(flags|1) if g(0xFF85FC)&192 or flags&64 else (flags&240)
        p(0xFF8619,flags)
        return out,[]
    if flags&1:
        if trigger:flags&=~7;p(0xFF8616,0,2)
        if not(g(0xFF85FC)&192 or flags&64) or g(0xFF85FE)&2:
            p(0xFF8619,flags&240);return out,[]
        # All five values of the original curve9882 are70. Real15A42 executes in native code.
        p(0xFF8615,70)
        if g(0xFF8616,2)>high_limit:flags=(flags&240)|32;p(0xFF8618,0)
        else:p(0xFF8616,g(0xFF8616,2)+weight,2)
        if g(0xFF8608,2)>rom[0x97B7]<<6:flags=(flags&240)|16;p(0xFF8618,0)
        p(0xFF8619,flags)
    else:p(0xFF8618,0);p(0xFF8619,flags&240)
    return out,[]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    assert list(rom[0x9891:0x9896])==[70]*5
    m=h.Machine(rom);seen=set();counts={};calls=[]
    def put(ad,v,n=1):m.put(ad,(v&((1<<(n*8))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        if 0x2B2AE<=pc<0x2B45A:seen.add(pc)
        if pc==0x254CE:
            # Only possible in the coupled front controller, not in2B2AE.
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            calls.append([get(sp+4,4),get(sp+8,4),get(sp+12,4)])
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init(flags=0,trigger=0,status=64,front=1,block=0,count=0,total=0,weight=50,signal=0,bias=23):
        m.reset()
        for ad,value,n in ((0xFF8619,flags,1),(0xFF84E5,trigger,1),(0xFF85FC,status,1),
            (0xFF84F6,front,1),(0xFF85FE,block,1),(0xFF8618,count,1),(0xFF8616,total,2),
            (0xFF8374,weight,1),(0xFF8608,signal,2),(0xFF8615,bias,1)):
            put(ad,value,n)
    def run(group,entry=0x2B2AE):
        calls.clear();expected,wanted=(model if entry==0x2B2AE else front_model)(m.get(0xFF0000,65536),rom)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(entry)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert expected==actual,[(hex(0xFF0000+i),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12]
        assert calls==wanted,(calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for flags,trigger,status,front,block in product(range(256),(0,128),(0,64,128,192),(0,1),(0,2)):
        init(flags,trigger,status,front,block,total=282);run('all_flags_and_external_gates')
    for count,flags,trigger in product(range(256),(0,8,64,72),(0,128)):
        init(flags=flags,trigger=trigger,count=count);run('arming_byte_boundaries')
    for total,weight,flags,signal in product((0,280,281,282,9999,10000,10001,65534,65535),
            (0,1,50,255),(8,12,13,15,77,79),(7871,7872,7873,65535)):
        init(flags=flags,total=total,weight=weight,signal=signal);run('weighted_counter_and_signal_boundaries')
    for weight,bias in product(range(256),(0,23,70,255)):
        init(flags=13,weight=weight,bias=bias,total=282);run('curve_input_and_retained_bias')
    rng=random.Random(0x2B2AE)
    for _ in range(10000):
        init(flags=rng.randrange(256),trigger=rng.randrange(256),status=rng.randrange(256),
             front=rng.randrange(256),block=rng.randrange(256),count=rng.randrange(256),
             total=rng.randrange(65536),weight=rng.randrange(256),signal=rng.randrange(65536),bias=rng.randrange(256))
        run('deterministic_random_states')
    traces=[]
    for scenario in ('weighted_expiry','signal_stop','front_permission_wait'):
        init();put(0xFF84F9,20);put(0xFF84FA,25);put(0xFF84FB,128);put(0xFF8519,1)
        put(0xFF8500,32768,2);put(0xFF852E,32768,2)
        samples=[];last=None
        for tick in range(250):
            put(0xFF84E5,128 if tick<5 else 0)
            put(0xFF84F6,0 if scenario=='front_permission_wait' and tick<30 else 1)
            put(0xFFF2D8,1023 if tick//20%2 else 0,2)
            put(0xFFF3E2,16000 if scenario=='signal_stop' and tick>=80 else 0,2)
            run('sequence_gate_'+scenario)
            state=(get(0xFF8619),get(0xFF8615))
            run('sequence_front_'+scenario,0x1D9CE)
            if state!=last or tick%25==0 or tick==249:
                samples.append(dict(step=tick,flags=state[0],active=bool(state[0]&1),bias=state[1],
                    weighted_count=get(0xFF8616,2),phase_word=get(0xFF850C,2),output_q15=get(0xFF8500,2),
                    front_permission=bool(get(0xFF84F6)&1),secondary_filtered=get(0xFF8608,2)))
            last=state
        traces.append(dict(scenario=scenario,explicit_order=['2B2AE','1D9CE'],samples=samples))
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],sequences=traces,
        gate_stubs=[],coupled_front_boundary='254CE hooked to record DTC args and return0; no stored faults',
        limits=['Original2B2AE and real15A42; synthetic RAM input states, not a physical engine test.',
                'Explicit coupled order is not proof of actual scheduler ordering or elapsed time.',
                'Sources of external trigger/readiness/block flags are not fully established here.',
                'No ROM modification, serial connection or ECU writes.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts)))


if __name__=='__main__':main()
