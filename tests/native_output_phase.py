"""Complete original phase routine, and real producer integration without call stubs."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_sources import model as source_model
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def phase(mem,value,channel,force,ev):
    channel &= 255;value &= 65535
    signed=value-65536 if value&32768 else value
    result=(ev['bases'][ev['channel_map'][channel-6]]-128*signed)%30720
    g=lambda a,n=2:int.from_bytes(mem[a&65535:(a&65535)+n],'big')
    addr=0xffff04+16*channel
    distance=abs((g(addr)>>8)-(g(0xffff1a)&255))
    write=bool(force&255) or (not g(0xff8274+2*channel)&0x4000 and distance>ev['distance_threshold'])
    if write:mem[addr&65535:(addr&65535)+2]=result.to_bytes(2,'big')
    return result,write
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','sources','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());sources=json.loads(a.sources.read_text())
    assert ev['firmware_sha256']==sources['firmware_sha256']==SHA
    assert ev['channel_map']==[0,1,2,3] and ev['bases']==[256,23296,7936,15616] and ev['distance_threshold']==30
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();counts={}
    def p(ad,v,n=2):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):seen.add(pc)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,value=0,channel=6,force=0,integrated=False):
        expected=bytearray(m.get(0xff0000,65536))
        if integrated:
            expected,calls=source_model(expected,sources)
            for v,ch,f in calls:phase(expected,v,ch,f,ev)
            entry=0x1c052
        else:
            phase(expected,value,channel,force,ev);p(h.SP+4,value,4);p(h.SP+8,channel,4);p(h.SP+12,force,4);entry=0x19f96
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        m.run(entry);actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c10]=actual[0x9a00:0x9c10]
        assert actual==expected,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    # Entire signed input domain, rotating channels; force path isolates wrapping.
    for value in range(65536):
        m.reset();run('all_signed_input_words',value,6+(value%4),1)
    # Full unsigned byte-distance domain: includes distance30,31 and extreme wrap-looking pairs.
    for oldhi,ref in product(range(256),repeat=2):
        m.reset();ch=6+(oldhi%4);p(0xffff04+ch*16,(oldhi<<8)|((ref*17)&255));p(0xffff1a,0xab00|ref)
        run('all_gate_byte_pairs',98,ch)
    for value,ch,force,flags,oldhi,ref in product((0,1,2,239,240,241,32767,32768,65535),range(6,10),(0,1,255,256),(0,0x4000,0x8000),(0,30,31,255),(0,255)):
        m.reset();p(0xff8274+2*ch,flags);p(0xffff04+ch*16,(oldhi<<8)|0x7f);p(0xffff1a,0x8000|ref)
        run('wrap_force_and_flag_boundaries',value|0xabcd0000,ch|0x12340000,force)
    rng=random.Random(0x19f96)
    for _ in range(2000):
        m.reset()
        for ad in (0xff84a2,0xff8498,0xff8334,0xff837c,0xff8316,0xff832a):p(ad,rng.randrange(256),1)
        p(0xff96a4,rng.getrandbits(32),4);p(0xff84b6,rng.randrange(65536));p(0xffff1a,rng.randrange(65536))
        for ch in range(6,10):p(0xff8274+2*ch,rng.randrange(65536));p(0xffff04+16*ch,rng.randrange(65536))
        run('integrated_producer_real_phase',integrated=True)
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    ins=[r for r in ev['instructions'] if r['function']=='00019f96'];assert len(ins)==67
    missing=[r['address'] for r in ins if int(r['address'],16) not in seen];assert not missing,missing
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),sources_sha256=hashlib.sha256(a.sources.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=dict(function='00019f96',instructions=67,executed=67,missing=[]),executed_addresses=[f'{pc:08x}' for pc in sorted(seen)],stubs=[],limits=['Memory-backed peripheral words; no TPU microcode or electrical output simulation.','Only channels6..9; arbitrary channel inputs not validated.','Instruction reachability is not exhaustive state-space proof.','Physical phase units and cylinder mapping remain unverified.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
