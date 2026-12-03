"""Native Q28G startup state and shutdown dispatch, with explicit call boundaries."""
import argparse, hashlib, json, random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_parameters import lookup
from native_throttle_adaptation import model as learn_model

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def model(memory,ev,entry):
    out=bytearray(memory);calls=[]
    g=lambda a,n=1:int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    tables={int(t['descriptor'],16):t for t in ev['tables']}
    def curve(ad):
        t=tables[ad];v=lookup(t,g(int(t['input_addresses'][0],16)))
        p(int(t['output_address'],16),v);return v
    if entry==0x1be88:
        p(0xff84a2,g(0xff84a2)|1);return out,calls
    if entry==0x1c6a8:
        flags,count,speed,adc=g(0xff8a40),g(0xff8a41),g(0xff8334),g(0xfff3c6,2)
        if adc>=0x3f40:flags|=1
        elif adc<=0x2a40:flags=(flags&~1)|4;count=ev['constants']['000080CC']
        if count:count-=1
        else:flags&=~4
        if not flags&1:
            if flags&2:calls.append([0x199da,8]);flags&=~2
            elif speed==0:calls.append([0x13126])
        elif not flags&2:
            if speed==0:calls.append([0x13126])
            else:calls.append([0x19a1c,8]);flags|=2
        elif flags&4 and speed==0:calls.append([0x13126])
        p(0xff8a40,flags);p(0xff8a41,count);return out,calls
    assert entry==0x1be92
    state,flags,speed=g(0xff84a2),g(0xff9804),g(0xff8334)
    if g(0xff82bb) and not state&16:flags|=24
    elapsed=min(255,g(0xff8270,4)>>1);p(0xff84a6,elapsed)
    if not state&16:
        threshold=curve(0x8bfe)
        if speed>threshold and not state&2:state=(state|6)&~1
        if elapsed>ev['constants']['00008BCA'] and not state&2:state=(state|10)&~1
    value=256*curve(0x8bcc)
    if flags&64 and elapsed<=ev['constants']['00008BCB']:value=(value*curve(0x8c22))>>8
    if not state&2 and state&16:p(0xff9806,g(0xff8316));flags&=~6
    if state&18:
        state|=2
        value=(value*curve(0x8be2))&0xffffffff
        value=(value*curve(0x8bf0))&0xffffffff
    value>>=3
    if state&2:value>>=16
    p(0xff84a4,value,2)
    if speed>curve(0x8c0c) and state&2:
        state=0;p(0xff84ac,g(0xff822c,4),4)
        for ad in (0x8d3a,0x8d54,0x8d26,0x8c4a):curve(ad)
        p(0xff847c,g(0xff847c)|8);flags|=1
        p(0xff84be,(g(0xff84c4,2)>>7)+256,2)
    p(0xff84a2,state);p(0xff9804,flags)
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','learning-evidence','intake-evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());learning=json.loads(a.learning_evidence.read_text());intake=json.loads(a.intake_evidence.read_text())
    assert ev['firmware_sha256']==learning['firmware_sha256']==intake['firmware_sha256']==SHA
    for row in ev['instructions']:
        ad=int(row['address'],16);assert rom[ad:ad+row['length']].hex()==row['bytes']
    m=h.Machine(rom);seen=set();counts={};calls=[]
    selected={int(row['address'],16) for row in ev['instructions']}
    g=lambda ad,n=1:int.from_bytes(m.get(ad,n),'big')
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in selected:seen.add(pc)
        if pc in (0x13126,0x199da,0x19a1c,0x254ce):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            if pc==0x13126:calls.append([pc])
            elif pc!=0x254ce:calls.append([pc,g(sp+4,4)])
            else:calls.append([g(sp+i,4) for i in (4,8,12)])
            u.reg_write(h.mc.UC_M68K_REG_D0,0)
            u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry):
        calls.clear();before=m.get(0xff0000,65536)
        expected,wanted=learn_model(before,learning,entry,intake) if entry==0x18172 else model(before,ev,entry)
        m.run(entry)
        actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c0c]=actual[0x9a00:0x9c0c]
        assert actual==expected,(group,hex(entry),[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted,(group,calls,wanted)
        counts[group]=counts.get(group,0)+1
    for state in range(256):
        m.reset();put(0xff84a2,state);run('initial_bit0_preserves_other_bits',0x1be88)
    for temp,speed,state,timer,flags in product(range(256),(0,9,10,11,12,18,19,22,23,24,255),(1,16),(0,30), (0,64)):
        m.reset();put(0xff8316,temp);put(0xff8334,speed);put(0xff84a2,state)
        put(0xff8270,timer,4);put(0xff9804,flags);run('temperature_speed_state_grid',0x1be92)
    for state,timer,flags in product(range(256),(0,1,27,28,29,30,63,64,65,66,510,511,512,0xffffffff),(0,255)):
        m.reset();put(0xff8316,117);put(0xff8334,11);put(0xff84a2,state)
        put(0xff8270,timer,4);put(0xff9804,flags);put(0xff82bb,1);run('flag_and_timer_boundaries',0x1be92)
    rng=random.Random(0x1be92)
    for _ in range(3000):
        m.reset()
        for ad in (0xff8316,0xff8334,0xff84a2,0xff9804,0xff82bb,0xff847c):put(ad,rng.randrange(256))
        for ad in (0xff8270,0xff822c):put(ad,rng.getrandbits(32),4)
        put(0xff84c4,rng.randrange(65536),2);run('random_complete_state',0x1be92)
    trajectories=[]
    for temp,oldref,fault in product((0,88,117,255),(3000,0xfd00),(0,1<<19)):
        m.reset();put(0xff8316,temp);put(0xff84a2,1);put(0xff84a0,1)
        put(0xff9802,oldref,2);put(0xff8498,2);put(0xff8494,50000,2);put(0xff8492,20000,2)
        put(0xff96a4,fault,4)
        steps=[]
        for speed in (0,10,15,24,30):
            put(0xff8334,speed);run('coupled_start_state',0x1be92);run('coupled_reference_update',0x18172)
            steps.append(dict(speed=speed,state=g(0xff84a2),reference=g(0xff9802,2),history=g(0xff84a0)))
        assert g(0xff9802,2)==(oldref if fault else (oldref+768)&65535)
        trajectories.append(dict(temperature_raw=temp,initial_reference=oldref,fault=fault,steps=steps))
    for flags,speed,adc,count in product(range(256),(0,1),(0,0x2a40,0x2a41,0x3f3f,0x3f40,65535),(0,1,250)):
        m.reset();put(0xff8a40,flags);put(0xff8a41,count);put(0xff8334,speed);put(0xfff3c6,adc,2)
        run('shutdown_dispatch_boundaries',0x1c6a8)
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        learning_evidence_sha256=hashlib.sha256(a.learning_evidence.read_bytes()).hexdigest(),
        intake_evidence_sha256=hashlib.sha256(a.intake_evidence.read_bytes()).hexdigest(),
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],trajectories=trajectories,
        limits=['1BE92,1BE88,1C6A8 execute original instructions. Lookup15A42 and timer getters11602/11842 execute original instructions.',
                'Shutdown13126 and event helpers199DA/19A1C return through explicit stubs. Dispatch verified, not hardware shutdown.',
                'Coupled18172 uses diagnostic254CE stub; real fault side effects and task cadence unverified.',
                'Timer counts and ADC raw thresholds have no physical time/voltage units assigned.',
                '1B8D4 and1A44A writer links inspected statically here; other consumers and indirect aliases not exhaustively proven.',
                'No ECU access, ROM edits or output firmware.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',counts=counts,total_cases=result['total_cases']),indent=2))

if __name__=='__main__':main()
