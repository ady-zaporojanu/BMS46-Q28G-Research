"""Check the inherited handle_Lambda2 label against original Q28G load-estimate behavior."""
import argparse
import hashlib
import json
import sys
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_parameters import lookup
from native_lambda_integrator import SHA
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from extract_airload_parameters import table

def filtered(target,old,weight):
    if not weight:return old
    v=((target-old)*weight+128)&65535
    signed=v if v<32768 else v-65536
    step=signed>>8
    if step==0 and target!=old:step=1 if target>old else -1
    return (old+step)&255

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ins=[r for r in map(json.loads,(a.snapshot/'instructions.jsonl').read_text().splitlines()) if r['function'] in ('0001cf5c','00017e66')]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    t=table(rom,0x8FF0,2,1);weight=rom[0x8FB6];assert weight==10
    m=h.Machine(rom);seen=set();counts={};ads={int(r['address'],16) for r in ins}
    m.u.hook_add(h.uc.UC_HOOK_CODE,lambda u,pc,size,data:seen.add(pc) if pc in ads else None)
    def put(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def case(x,y,gain,old,load,f1,f2,group):
        m.reset()
        for ad,v in ((0xFF8334,x),(0xFF848E,y),(0xFF8391,gain),(0xFF8386,old),(0xFF837C,load)):put(ad,v)
        put(0xFF96A4,f1,4);put(0xFF96A8,f2,4)
        expected=bytearray(m.get(0xFF0000,65536));estimate=lookup(t,x,y);expected[0x8379]=estimate
        if f1&(1<<19) or f2&2:target=load;result=load
        else:target=min(255,(estimate*gain+64)>>7);result=filtered(target,old,weight)
        expected[0x8385]=target;expected[0x8386]=result
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]};m.run(0x1CF5C)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(x,y,gain,old,load,f1,f2)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for x,y in product(range(256),repeat=2):case(x,y,x,y,77,0,0,'all_lookup_pairs_with_gain')
    for target,old in product(range(256),repeat=2):
        m.reset();put(h.SP+4,target,4);put(h.SP+8,old,4);put(h.SP+12,weight,4);m.run(0x17E66)
        assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&255==filtered(target,old,weight)
        counts['all_filter_target_old_pairs']=counts.get('all_filter_target_old_pairs',0)+1
    for gain,old,load,f1,f2 in product((0,128,255),(0,255),(0,100,255),(0,1<<19),(0,2)):
        case(255,255,gain,old,load,f1,f2,'fallback_priority_boundaries')
    m.reset();put(h.SP+4,200,4);put(h.SP+8,19,4);put(h.SP+12,0,4);m.run(0x17E66)
    assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&255==19;counts['filter_zero_weight']=1
    coverage=[]
    for entry in ('0001cf5c','00017e66'):
        rows=[r for r in ins if r['function']==entry];missing=[r['address'] for r in rows if int(r['address'],16) not in seen];assert not missing
        coverage.append(dict(function=entry,instructions=len(rows),executed=len(rows),missing=[]))
    out=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,table=t,weight=weight,
        instructions=ins,coverage=coverage,executed_addresses=[f'{v:08X}' for v in sorted(seen)],
        limits=['No substituted calls. Original1557E and17E66 run. Synthetic RAM only.',
                'Byte filter tested for canonical weight10 and zero hold; other weights are not newly validated.',
                'No direct downstream physical unit established for8385/8386 beyond fallback from diagnostic load837C.',
                'Name refinement describes observed computation, not recovered OEM semantics. No ROM modifications or ECU access.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',out['total_cases'],coverage)

if __name__=='__main__':main()
