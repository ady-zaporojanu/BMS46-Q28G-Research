"""Original target/offset producer and bounded original period arithmetic slices."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_parameters import lookup
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def model(mem,ev):
    out=bytearray(mem);ts={int(t['descriptor'],16):t for t in ev['tables']}
    g=lambda a,n=1:int.from_bytes(out[a&65535:(a&65535)+n],'big')
    def p(a,v,n=1):out[a&65535:(a&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def calc(ad):
        t=ts[ad];v=lookup(t,*[g(int(x,16)) for x in t['input_addresses']]);p(int(t['output_address'],16),v);return v
    flags=g(0xff8498)
    if flags&1:calc(0x95c6 if g(0xff96a4,4)&0x20000 else 0x953e)
    else:calc(0x93b8 if flags&4 and g(0xff8334)>ev['constants']['0000917F'] else 0x9454)
    if g(0xff84a2):p(0xff84b2,ev['constants']['00009391'])
    elif flags&1:calc(0x93e2)
    else:
        a=calc(0x93f8);b=calc(0x9568);p(0xff84b2,a+b-128)
    delta=max(-47,min(47,g(0xff84b2)-128));p(0xff84b8,delta,2)
    target=delta+ev['constants']['00009390'];p(0xff84ba,target,2);p(0xff84b4,target,2)
    calls=[[g(0xff84b6,2),ch,0] for ch in range(6,10)]
    calc(0x940e)
    return out,calls
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());assert ev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();calls=[];counts={}
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc==0x19f96:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append([g(sp+4,4)&65535,g(sp+8,4)&255,g(sp+12,4)])
            u.reg_write(h.mc.UC_M68K_REG_D0,0);u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group):
        calls.clear();expected,wanted=model(m.get(0xff0000,65536),ev);m.run(0x1c052)
        actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c04]=actual[0x9a00:0x9c04]
        assert actual==expected,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted,(calls,wanted)
        for reg in h.REGS[2:8]+h.REGS[10:14]:assert m.u.reg_read(reg)==h.REG_VALUES[h.REGS.index(reg)]
        counts[group]=counts.get(group,0)+1
    for flags in (0,1,4,5):
        for x,y in product(range(256),repeat=2):
            m.reset();p(0xff8498,flags);p(0xff8334,x);p(0xff837c,y);p(0xff8316,(x+y)&255);p(0xff832a,(x-y)&255);p(0xff84b6,x*256+y,2)
            p(0xff96a4,0x20000 if flags==5 else 0,4);run('all_axis_pairs_four_selections')
    for startup,flags,rpm,temp,voltage in product((0,1,255),(0,1,4,5),(14,15,16),(0,24,52,171,255),(0,74,96,128,147,170,255)):
        m.reset();p(0xff84a2,startup);p(0xff8498,flags);p(0xff8334,rpm);p(0xff8316,temp);p(0xff832a,voltage);run('startup_and_threshold_boundaries')
    rng=random.Random(0x1c052)
    for _ in range(2000):
        m.reset()
        for ad in (0xff84a2,0xff8498,0xff8334,0xff837c,0xff8316,0xff832a):p(ad,rng.randrange(256))
        p(0xff84b6,rng.randrange(65536),2);p(0xff96a4,rng.getrandbits(32),4);run('random_producer_states')
    # Exact original divide/store slice; upstream synchronization is not executed.
    for period in range(0x20000):
        m.reset();m.u.reg_write(h.mc.UC_M68K_REG_D3,period)
        m.run(0x1b500,0x1b50e)
        expected=bytearray(65536);expected[0xfffc:0xfffe]=(period//120).to_bytes(2,'big')
        actual=bytearray(m.get(0xff0000,65536));expected[0x9c00:0x9c04]=actual[0x9c00:0x9c04];assert actual==expected
        counts['period_divide_store_slice']=counts.get('period_divide_store_slice',0)+1
    for high,low in product((0,1,32767,32768,65535),(0,1,32767,32768,65535)):
        m.reset();p(0xffff08,high,2);p(0xffff0a,low,2);p(0xffff04,0x1234,2)
        m.run(0x1b474,0x1b49e);wanted=(((high<<16)|low)*2)&0xffffffff
        assert m.u.reg_read(h.mc.UC_M68K_REG_D3)==wanted and g(0xff8362,4)==wanted and g(0xffff08,2)==0
        assert m.u.reg_read(h.mc.UC_M68K_REG_D4)&65535==0x1234
        counts['capture_word_assembly_slice']=counts.get('capture_word_assembly_slice',0)+1
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    coverage=[]
    for entry in ('0001c052','00015a42','0001557e'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen]
        if entry=='0001c052':assert missing==['0001c112'],missing
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins)-len(missing),missing=missing))
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,executed_addresses=[f'{pc:08x}' for pc in sorted(seen)],limits=['19F96 phase/channel callback is returning stub; arguments checked.','Complete1C052 with real lookup helpers; one lower-clamp instruction excluded by canonical table bounds.','1B3E6 only selected arithmetic slices, not synchronization lifecycle.','No clock/electrical timing inferred from synthetic register words.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
