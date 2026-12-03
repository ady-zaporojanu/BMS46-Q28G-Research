"""Original Q28G output submission and signed slew; memory-backed registers, not TPU hardware."""
import argparse, hashlib, json, random
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_chain import model as chain_model

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def signed(v): return v-65536 if v&32768 else v
def get(mem,a,n=2): return int.from_bytes(mem[a&65535:(a&65535)+n],'big')
def put(mem,a,v,n=2): mem[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')

def submit(mem,value,channel,minimum):
    channel &= 255; value &= 65535
    offset=get(mem,0xff84b1,1)*4
    if value:
        cap=(get(mem,0xfffffc)*240-minimum)&0xffffffff
        value=max(minimum,min(value+offset,cap,65535))
    put(mem,0xff82ac+2*((channel-6)&255),value)
    if not get(mem,0xff8274+2*channel)&0xc000:
        put(mem,0xffff02+16*channel,value>>1)
        if value>offset:put(mem,0xff82be,get(mem,0xff82be,4)+((value-offset)>>2),4)
    return value

def slew(mem,step):
    target=signed(get(mem,0xff84b4));current=signed(get(mem,0xff84b6))
    if get(mem,0xff8280)&0x4020:current=target
    elif current>target:current=max(target,current-step)
    elif current<target:current=min(target,current+step)
    put(mem,0xff84b6,current)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());assert ev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    minimum=int.from_bytes(rom[0x938a:0x938c],'big');step=rom[0x95e2]
    assert (minimum,step)==(375,10)
    m=h.Machine(rom);seen=set();counts={};sr_events=[];events=[]
    def p(ad,v,n=2):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def g(ad,n=2):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x1a2cc,0x1a2d2,0x1a328):sr_events.append((pc,(u.reg_read(h.mc.UC_M68K_REG_D0)&65535) if pc==0x1a2cc else u.reg_read(h.mc.UC_M68K_REG_SR)))
        if pc in (0x19992,0x19a1c,0x199b0):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);call=[pc,g(sp+4,4)]
            if pc==0x199b0:call.append(g(sp+8,4))
            events.append(call);u.reg_write(h.mc.UC_M68K_REG_D0,0)
            u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry,group,value=0,channel=6):
        sr_events.clear();events.clear();expected=bytearray(m.get(0xff0000,65536));wanted=[]
        if entry==0x1a250:
            p(h.SP+4,value,4);p(h.SP+8,channel,4);submit(expected,value,channel,minimum)
        elif entry==0x1a05e:slew(expected,step)
        else:
            expected,calls=chain_model(expected,ev)
            for call in calls:
                if call[0]==0x1a250:submit(expected,call[1],call[2],minimum)
                elif call[0]==0x1a05e:slew(expected,step)
                else:wanted.append(call)
        preserved=h.REGS[2:7]+h.REGS[10:12] if entry==0x1a250 else (h.REGS[2:5] if entry==0x1a05e else h.REGS[2:6]+h.REGS[10:14])
        saved={r:m.u.reg_read(r) for r in preserved}
        m.run(entry)
        if entry!=0x1a05e:
            assert len(sr_events)==(3 if entry==0x1a250 else 12)
            for i in range(0,len(sr_events),3):
                before,masked,restored=sr_events[i:i+3]
                assert [x[0] for x in (before,masked,restored)]==[0x1a2cc,0x1a2d2,0x1a328]
                assert masked[1]&0x700==0x700 and before[1]==restored[1], (before,masked,restored,g(0xff8232))
            put(expected,0xff8232,sr_events[-3][1])
        actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c10]=actual[0x9a00:0x9c10]
        assert actual==expected,(group,hex(entry),[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        assert events==wanted,(events,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    def init():
        m.reset();p(0xfffffc,65535);p(0xff82be,0xfffffff0,4)
        for ch in range(6,10):p(0xffff02+ch*16,0xdead)
    for v in range(65536):
        init();p(0xff84b1,v&255,1);run(0x1a250,'all_input_words',v,6+(v%4))
    for v,period,offset,flags,ch in product((0,1,374,375,376,65535),(0,1,2,3,4,272,273,274,65535),(0,1,255),(0,0x8000,0x4000,0xc000,0x20),range(6,10)):
        init();p(0xfffffc,period);p(0xff84b1,offset,1);p(0xff8274+ch*2,flags)
        m.u.reg_write(h.mc.UC_M68K_REG_SR,0x2000|((period%8)<<8))
        run(0x1a250,'cap_gates_channel_boundaries',v|0xabcd0000,ch|0x12340000)
    for current in range(65536):
        init();p(0xff84b6,current);run(0x1a05e,'all_signed_states_target_zero')
    for target,current,flags in product((0,1,9,10,11,32767,32768,32769,65525,65526,65535),(0,1,9,10,11,32767,32768,32769,65525,65526,65535),(0,0x20,0x4000,0x4020,0x8000)):
        init();p(0xff84b4,target);p(0xff84b6,current);p(0xff8280,flags);run(0x1a05e,'signed_targets_and_bypass_flags')
    rng=random.Random(0x1a250)
    for _ in range(2000):
        init()
        for ad in (0xff8382,0xff84a4,0xff847a,0xff84be,0xff8500,0xff97f0,0xff884a,0xff853e,0xff8514,0xff84b4,0xff84b6,0xfffffc):p(ad,rng.randrange(65536))
        for ad in (0xff84ce,0xff84b0,0xff84a2,0xff847c,0xff8926,0xff8928,0xff9804,0xff84e5,0xff84ef,0xff84e8,0xff84b1):p(ad,rng.randrange(256),1)
        for i in range(4):
            p(0xff83c4+i,rng.randrange(256),1);p(0xff85b0+2*i,rng.randrange(65536));p(0xff8280+2*i,rng.randrange(65536))
        for ad in (0xff96a4,0xff96a8,0xff82be):p(ad,rng.getrandbits(32),4)
        run(0x1c346,'integrated_chain_real_output_helpers')
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    coverage=[]
    for entry in ('0001a250','0001a05e'):
        ins=[r for r in ev['instructions'] if r['function']==entry]
        missing=[r['address'] for r in ins if int(r['address'],16) not in seen]
        assert not missing,(entry,missing)
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins),missing=missing))
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,constants=dict(minimum=minimum,signed_slew_step=step),executed_addresses=[f'{x:08x}' for x in sorted(seen)],limits=['Memory-backed peripheral registers; no TPU execution or physical time scale.','Only event helpers 19992/19A1C/199B0 are stubbed in integrated cases.','Channel scope 6..9; arbitrary other channel addresses are not validated.','SR scratch uses SR materialized by original MOVE SR instruction, with exact restoration independently checked.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
