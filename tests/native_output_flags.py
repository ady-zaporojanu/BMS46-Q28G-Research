"""Original mask helpers, reference slices and no-stub producer/output sequences."""
import argparse,hashlib,json,random
from pathlib import Path
import native_machine as h
from native_output_sources import model as source_model
from native_output_chain import model as chain_model
from native_output_driver import get,put,submit,slew
from native_output_phase import phase
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def flags(mem,entry,mask,index=0):
    mask &= 65535
    channels=range(6,10) if entry!=0x199b0 else [6+(index&255)]
    for ch in channels:
        ad=0xff8274+2*ch;old=get(mem,ad)
        put(mem,ad,old&~mask if entry==0x19a1c else old|mask)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','sources','chain','phase','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());se=json.loads(a.sources.read_text());ce=json.loads(a.chain.read_text());pe=json.loads(a.phase.read_text())
    for e in (ev,se,ce,pe):assert e['firmware_sha256']==SHA
    assert ev['channel_map']==[0,1,2,3]
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();counts={};sr=[]
    def p(ad,v,n=2):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x1a2cc,0x1a2d2,0x1a328):sr.append((pc,(u.reg_read(h.mc.UC_M68K_REG_D0)&65535) if pc==0x1a2cc else u.reg_read(h.mc.UC_M68K_REG_SR)))
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def check(expected,entry,end=h.STOP):
        sr.clear();saved={r:m.u.reg_read(r) for r in h.REGS[2:6]+h.REGS[10:14]} if end==h.STOP else {}
        m.run(entry,end)
        if sr:
            assert len(sr)==12
            for i in range(0,12,3):
                before,masked,restored=sr[i:i+3]
                assert [x[0] for x in (before,masked,restored)]==[0x1a2cc,0x1a2d2,0x1a328]
                assert masked[1]&0x700==0x700 and before[1]==restored[1]
            put(expected,0xff8232,sr[-3][1])
        actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c10]=actual[0x9a00:0x9c10]
        assert expected==actual,(hex(entry),[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
    def inc(k):counts[k]=counts.get(k,0)+1
    for entry in (0x19992,0x19a1c):
        for mask in range(65536):
            m.reset()
            for ch,val in zip(range(6,10),(0,65535,0xaaaa,0x5555)):p(0xff8274+ch*2,val)
            expected=bytearray(m.get(0xff0000,65536));flags(expected,entry,mask);p(h.SP+4,mask|0xabcd0000,4)
            check(expected,entry);inc('all_masks_set_clear_four_channels')
    for index in range(4):
        for bit in range(16):
            m.reset()
            for ch in range(6,10):p(0xff8274+2*ch,0x55aa)
            mask=1<<bit;expected=bytearray(m.get(0xff0000,65536));flags(expected,0x199b0,mask,index)
            p(h.SP+4,mask|0x12340000,4);p(h.SP+8,index|0xabcd0000,4);check(expected,0x199b0);inc('single_channel_mapping_bits')
    for old in range(65536):
        m.reset();p(0xffff1a,old);new=(old^0xa5)&255;m.u.reg_write(h.mc.UC_M68K_REG_D2,0xdead0000|new)
        expected=bytearray(m.get(0xff0000,65536));put(expected,0xffff1a,(old&0xff00)|new)
        check(expected,0x1ab00,0x1ab16);inc('reference_low_byte_replacement_slice')
        m.reset();p(0xffff1a,old);expected=bytearray(m.get(0xff0000,65536));put(expected,0xffff1a,(old&0xff00)|(119 if old&255>60 else 59))
        check(expected,0x1baaa,0x1bad2);inc('reference_59_119_selection_slice')
    for start,addr in ((0x1b558,0xff9808),(0x1b576,0xff980a)):
        for high in range(256):
            for low in (0,1,127,255):
                m.reset();p(addr,(high<<8)|low);p(0xffff1a,0xbeef)
                expected=bytearray(m.get(0xff0000,65536));put(expected,0xffff1a,high)
                check(expected,start,0x1b586);inc('reference_learned_word_high_byte_slices')
    rng=random.Random(0x19992)
    for n in range(1000):
        m.reset()
        for ad in (0xff8498,0xff8334,0xff837c,0xff8316,0xff832a,0xff84ce,0xff84e5,0xff847c,0xff8926,0xff8928,0xff9804):p(ad,rng.randrange(256),1)
        p(0xff84a2,0 if n%2==0 else 1,1);p(0xff84ef,(0,128,255)[n%3],1);p(0xff84e8,(0,64,255)[n%3],1)
        for ad in (0xff8382,0xff84b6,0xff84a4,0xff847a,0xff84be,0xff8500,0xff97f0,0xff884a,0xff853e,0xff8514,0xfffffc,0xffff1a):p(ad,rng.randrange(65536))
        for ad in (0xff96a4,0xff96a8,0xff82be):p(ad,rng.getrandbits(32),4)
        for i in range(4):
            p(0xff83c4+i,rng.randrange(256),1);p(0xff85b0+2*i,rng.randrange(65536));p(0xff8280+2*i,rng.randrange(65536));p(0xffff64+16*i,rng.randrange(65536))
        # Producer -> correction/submission -> producer: original state advances between submissions.
        for entry in (0x1c052,0x1c346,0x1c052):
            memory=bytearray(m.get(0xff0000,65536))
            if entry==0x1c052:
                expected,calls=source_model(memory,se)
                for v,ch,f in calls:phase(expected,v,ch,f,pe)
            else:
                expected,calls=chain_model(memory,ce)
                for call in calls:
                    if call[0] in (0x19992,0x19a1c,0x199b0):flags(expected,*call)
                    elif call[0]==0x1a250:submit(expected,call[1],call[2],375)
                    elif call[0]==0x1a05e:slew(expected,10)
                    else:raise AssertionError(call)
            check(expected,entry)
        inc('three_call_pipeline_no_stubs')
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    coverage=[]
    for entry in ('00019992','00019a1c','000199b0'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen];assert not missing
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins),missing=[]))
    result=dict(status='PASS',firmware_sha256=SHA,inputs_sha256={k:hashlib.sha256(getattr(a,k).read_bytes()).hexdigest() for k in ('evidence','sources','chain','phase')},counts=counts,total_cases=sum(counts.values()),coverage=coverage,executed_addresses=[f'{x:08x}' for x in sorted(seen)],stubs=[],limits=['1000 pipeline scenarios each execute three original calls; case count is scenarios, not instruction count.','Only selected reference-writer slices; their parent lifecycle is not validated.','Memory-backed peripherals, no TPU clocks or physical outputs.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
