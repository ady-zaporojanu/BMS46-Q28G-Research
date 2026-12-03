"""Complete native 1C346 arithmetic/control checks with real word lookup."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_parameters import lookup
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def model(memory,ev):
    out=bytearray(memory);calls=[];c=ev['constants']
    g=lambda a,n=1:int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=2):out[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    mul=lambda v,f,s:((v*f)&0xffffffff)>>s
    v=(c['0000938C']*g(0xff8382,2))>>7;v=mul(v,g(0xff84ce),7)
    v=mul(v,g(0xff84a4,2),8) if g(0xff84a2) else mul(v,g(0xff84b0),7)
    if g(0xff847c)&1:v=mul(v,g(0xff847a,2),8)
    if g(0xff8926)&33:v=mul(v,g(0xff8928),7)
    if g(0xff9804)&1:v=mul(v,g(0xff84be,2),8)
    if c['000085C4']:v=mul(v,g(0xff8500,2),15)
    if c['000085C5']&1:v=mul(v,g(0xff97f0,2),15)
    if c['000085CC']:v=mul(v,g(0xff884a,2),8)
    if not c['000085CF'] or not (g(0xff96a4,4)&0x1a20ff or g(0xff96a8,4)&0x1f81e003):v=mul(v,g(0xff853e,2),15)
    if c['000085C5']&2:
        correction=signed(g(0xff8514,2),16)
        absolute=(signed((-correction)&65535,16) if correction<0 else correction)&0xffffffff
        if v>absolute:v=(v+correction)&0xffffffff
    if g(0xff84e5)&4:v=0;calls.append([0x19992,2])
    else:calls.append([0x19a1c,2])
    if g(0xff84ef):calls.append([0x19a1c,4]);v=mul(v,g(0xff84ef),7)
    if c['000085C9']:
        if not g(0xff84e8):v=0;calls.append([0x19992,1])
        else:calls.append([0x19a1c,1]);v=mul(v,g(0xff84e8),6)
    v=min(v,65535);p(0xff84cc,v);p(0xff84da,v)
    if v<ev['conversion']['x_axis'][-1]:converted=lookup(ev['conversion'],v)
    else:converted=(signed(v*ev['linear_scale'],32)>>15)&65535
    p(0xff84ca,converted)
    for channel in (3,2,1,0):
        value=converted
        if not g(0xff84ef) and channel in (1,2):value=0;calls.append([0x199b0,4,channel])
        value=mul(value,g(0xff83c4+channel),7)
        if c['000085CA']:value=mul(value,g(0xff85b0+2*channel,2),14)
        value=min(value,65535);p(0xff84d2+2*channel,value)
        calls.append([0x1a250,value,(ev['channels'][channel]+6)&255])
    calls.append([0x1a05e])
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());assert ev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();calls=[];counts={}
    selected={int(r['address'],16) for r in ev['instructions']}
    g=lambda ad,n=1:int.from_bytes(m.get(ad,n),'big')
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in selected:seen.add(pc)
        if pc in (0x19992,0x19a1c,0x199b0,0x1a250,0x1a05e):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            if pc==0x1a05e:calls.append([pc])
            elif pc==0x1a250:calls.append([pc,g(sp+4,4),g(sp+8,4)&255])
            elif pc==0x199b0:calls.append([pc,g(sp+4,4),g(sp+8,4)])
            else:calls.append([pc,g(sp+4,4)])
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def initialize():
        m.reset()
        for ad,val,n in ((0xff84ce,128,1),(0xff84b0,128,1),(0xff84a4,256,2),(0xff847a,256,2),(0xff8928,128,1),(0xff84be,256,2),(0xff8500,32768,2),(0xff97f0,32768,2),(0xff884a,256,2),(0xff853e,32768,2),(0xff84ef,128,1),(0xff84e8,64,1)):p(ad,val,n)
        for i in range(4):p(0xff83c4+i,128);p(0xff85b0+2*i,16384,2)
    def run(group):
        calls.clear();expected,wanted=model(m.get(0xff0000,65536),ev)
        saved={reg:m.u.reg_read(reg) for reg in h.REGS[2:6]+h.REGS[10:14]}
        m.run(0x1c346);actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c0c]=actual[0x9a00:0x9c0c]
        assert actual==expected,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(k)==v for k,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for value in range(65536):
        initialize();p(0xff8382,value,2);run('all_base_words_conversion')
    for base,offset in product((0,1,127,128,32767,32768,65535),(0,1,127,128,32767,32768,32769,65408,65535)):
        initialize();p(0xff8382,base,2);p(0xff8514,offset,2);run('signed_offset_boundaries')
    for state,flags,feedback,exitflags,cut,partial,gate in product((0,1),(0,1),(0,1,32,33),(0,1),(0,4),(0,128,255),(0,64,255)):
        initialize();p(0xff8382,5000,2)
        for ad,v in ((0xff84a2,state),(0xff847c,flags),(0xff8926,feedback),(0xff9804,exitflags),(0xff84e5,cut),(0xff84ef,partial),(0xff84e8,gate)):p(ad,v)
        for ad,v,n in ((0xff84a4,512,2),(0xff847a,300,2),(0xff8928,150,1),(0xff84be,280,2)):p(ad,v,n)
        run('gates_and_factor_combinations')
    for bank,mask in ((0xff96a4,0x1a20ff),(0xff96a8,0x1f81e003)):
        for bit in range(32):
            initialize();p(0xff8382,9000,2);p(0xff853e,16384,2);p(bank,1<<bit,4);run('fault_mask_bits')
    rng=random.Random(0x1c346)
    for _ in range(10000):
        initialize()
        for ad in (0xff8382,0xff84a4,0xff847a,0xff84be,0xff8500,0xff97f0,0xff884a,0xff853e,0xff8514):p(ad,rng.randrange(65536),2)
        for ad in (0xff84ce,0xff84b0,0xff84a2,0xff847c,0xff8926,0xff8928,0xff9804,0xff84e5,0xff84ef,0xff84e8):p(ad,rng.randrange(256))
        for i in range(4):p(0xff83c4+i,rng.randrange(256));p(0xff85b0+2*i,rng.randrange(65536),2)
        for ad in (0xff96a4,0xff96a8):p(ad,rng.getrandbits(32),4)
        run('random_full_chain')
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        total_cases=sum(counts.values()),counts=counts,executed_addresses=[f'{x:08X}' for x in sorted(seen)],
        limits=['Full1C346 and real lookup15ABC execute; callbacks19992/19A1C/199B0/1A250/1A05E are returning stubs.',
                'Output calls compare low channel byte consumed by1A250, not unused upper argument bits.',
                'Exact integer behavior, not physical output/TPU timing or real callback side effects.',
                'Synthetic extreme inputs are not validated tuning ranges. No ECU access or changed ROM.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print(json.dumps(dict(status='PASS',counts=counts,total_cases=out['total_cases']),indent=2))
if __name__=='__main__':main()
