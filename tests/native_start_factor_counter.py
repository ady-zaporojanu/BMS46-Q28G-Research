"""Bounded original-code checks of startup factor consumption and event counter."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_start_state import model as start_model
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def counter_model(memory,entry):
    out=bytearray(memory);calls=[]
    g=lambda a,n=1:int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def tick():
        p(0xff8270,g(0xff8270,4)+1,4)
        for i in range(4):
            slot=0xff8258+6*i;remaining=g(slot+4,2)
            if not remaining:continue
            remaining-=1;p(slot+4,remaining,2)
            if remaining:continue
            descriptor=g(slot,4);calls.append([0x11300,descriptor])
            if g(descriptor+5)&2:p(slot+4,g(descriptor+6,2),2)
            else:p(slot,0,4)
    if entry==0x1149c:
        p(0xff8270,0,4)
        for i in range(4):p(0xff8258+6*i,0,4);p(0xff825c+6*i,0,2)
    elif entry==0x115a2:tick()
    elif entry==0x10dbc:
        phase=g(0xffff14,2);mode=phase>>8;low=phase&255
        if mode==0:
            nxt=low+15
            if nxt>=120:nxt-=120
            p(0xffff14,nxt,2)
            index=0
            while low>15:low-=15;index+=1
            index=(index+7)&7
            p(0xff8348+2*index,g(0xffff10,2),2)
            if index&1:tick()
        elif mode==1:calls.append([0x1bd1c])
        else:calls.append([0x1b9c8])
    else:raise ValueError(entry)
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','start-evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());start=json.loads(a.start_evidence.read_text())
    assert ev['firmware_sha256']==start['firmware_sha256']==SHA
    m=h.Machine(rom);seen=set();calls=[];counts={}
    addresses={int(r['address'],16) for r in ev['instructions']}
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    g=lambda ad,n=1:int.from_bytes(m.get(ad,n),'big')
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in addresses:seen.add(pc)
        if pc in (0x11300,0x1bd1c,0x1b9c8):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append([pc,g(sp+4,4)] if pc==0x11300 else [pc])
            u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry):
        calls.clear();before=m.get(0xff0000,65536)
        expected,wanted=start_model(before,start,entry) if entry==0x1be92 else counter_model(before,entry)
        m.run(entry);actual=bytearray(m.get(0xff0000,65536))
        expected[0x9a00:0x9c0c]=actual[0x9a00:0x9c0c]
        assert expected==actual,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted,(group,calls,wanted)
        counts[group]=counts.get(group,0)+1
    def prefix(group):
        before=m.get(0xff0000,65536)
        base=(ev['constants']['0000938C']*g(0xff8382,2))>>7
        base=((base*g(0xff84ce))&0xffffffff)>>7
        factor,shift=(g(0xff84a4,2),8) if g(0xff84a2) else (g(0xff84b0),7)
        expected=((base*factor)&0xffffffff)>>shift
        p(h.SP,h.STOP,4);m.u.reg_write(h.mc.UC_M68K_REG_A7,h.SP)
        m.u.emu_start(0x1c346,0x1c390,count=100)
        assert m.u.reg_read(h.mc.UC_M68K_REG_PC)==0x1c390
        assert m.u.reg_read(h.mc.UC_M68K_REG_A7)==h.SP-32
        assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==expected
        after=m.get(0xff0000,65536);assert before[:0x9be0]==after[:0x9be0] and before[0x9c04:]==after[0x9c04:]
        counts[group]=counts.get(group,0)+1
        return expected
    for factor in range(65536):
        m.reset();p(0xff8382,65535,2);p(0xff84ce,255);p(0xff84a2,1);p(0xff84a4,factor,2);prefix('all_start_factor_words')
    for state,load,factor in product((0,1,2,16,255),(0,1,127,128,32768,65535),(0,1,127,128,255)):
        m.reset();p(0xff84a2,state);p(0xff8382,load,2);p(0xff84ce,128);p(0xff84b0,factor);p(0xff84a4,256,2)
        result=prefix('normal_vs_start_selection')
        if state:assert result==load
    rng=random.Random(0x8270)
    for _ in range(2000):
        m.reset()
        for ad,n in ((0xff8382,2),(0xff84ce,1),(0xff84a2,1),(0xff84b0,1),(0xff84a4,2)):p(ad,rng.randrange(1<<(8*n)),n)
        prefix('random_prefix_arithmetic')
    for value in (0,1,0x7fffffff,0xffffffff):
        m.reset();p(0xff8270,value,4);m.put(0xff8258,bytes(range(24)));run('scheduler_initializer',0x1149c)
    for mode,low,count in product((0,1,2,255),range(256),(0,0xffffffff)):
        m.reset();p(0xffff14,(mode<<8)|low,2);p(0xffff10,0xabcd,2);p(0xff8270,count,4)
        run('channel_modes_and_phases',0x10dbc)
    for remaining,repeat,reload in product((0,1,2,65535),(0,2,255),(0,1,5,65535)):
        m.reset();p(0xff8270,0xffffffff,4)
        for i in range(4):
            desc=0xff9000+i*8;slot=0xff8258+i*6
            p(slot,desc,4);p(slot+4,remaining,2);p(desc+5,repeat);p(desc+6,reload,2)
        run('four_slots_expiry_and_reload',0x115a2)
    trajectories=[]
    for initial_phase,total_ticks,first_transition in ((0,40,48),(1,32,59)):
        m.reset();p(0xff84a2,1);p(0xff8316,117);p(0xffff14,initial_phase,2)
        trajectory=[]
        for step in range(1,65):
            run('sequential_channel_counter',0x10dbc)
            run('sequential_startup_consumer',0x1be92)
            trajectory.append(dict(channel_calls=step,phase=g(0xffff14,2),counter=g(0xff8270,4),counter_byte=g(0xff84a6),state=g(0xff84a2)))
        assert g(0xff8270,4)==total_ticks and g(0xff84a6)==total_ticks//2 and g(0xff84a2)==10
        first=next(x for x in trajectory if x['state']&8)
        assert first['counter']==30 and first['channel_calls']==first_transition
        trajectories.append(dict(initial_phase=initial_phase,steps=trajectory))
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        start_evidence_sha256=hashlib.sha256(a.start_evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),
        executed_addresses=[f'{x:08X}' for x in sorted(seen)],trajectories=trajectories,
        limits=['Consumer executes only1C346..1C38E, stopping before1C390; remaining final-output chain is not native-validated.',
                'Queue11300 and CH1 mode callbacks1BD1C/1B9C8 are returning stubs. Timer slot bookkeeping and default-mode handler execute original code.',
                'Memory-supplied CH1 registers; no TPU hardware or event-to-seconds conversion.',
                'Startup1BE92 and lookup/timer getters execute original instructions in explicit sequential tests.',
                'No physical ECU access or modified firmware output.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print(json.dumps(dict(status='PASS',counts=counts,total_cases=out['total_cases']),indent=2))
if __name__=='__main__':main()
