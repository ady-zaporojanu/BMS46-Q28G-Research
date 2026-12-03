"""Original Q28G intake temperature and throttle processing with documented diagnostic boundary."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA
from native_lambda_parameters import lookup
from native_coolant_signals import filtered

def model(memory,ev,entry,answer):
    out=bytearray(memory);calls=[];c=ev['constants']
    g=lambda ad,n=1:int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    if entry==0x17BB0:
        sensor=g(0xFFF3CE,2);p(0xFF831E,sensor,2);value=lookup(ev['table'],sensor);p(0xFF8320,value,2)
        reason=2 if sensor<c['00008576'] else 1 if sensor>c['00008578'] else 0 if g(0xFF9621)&32 else None
        if reason is not None:calls.append([0x15,reason,1])
        if reason is not None and answer&255:
            coarse=c['0000857A'];p(0xFF8322,coarse);p(0xFF830C,coarse<<8,2)
        else:
            value=filtered(value,g(0xFF830C,2),c['00008584']);p(0xFF830C,value,2);p(0xFF8322,value>>8)
        return out,calls
    assert entry==0x182C8
    raw=g(0xFFF3D6,2);reference=g(0xFFF3D4,2);p(0xFF8490,raw,2);p(0xFF8494,reference,2)
    divisor=(141*reference)>>8
    normalized=min(65535,(raw<<15)//divisor) if divisor else raw
    p(0xFF8492,normalized if divisor else 0,2)
    a,b=g(0xFF96A4,4),g(0xFF96A8,4);state=g(0xFF8498);blocked=g(0xFF8594)&96
    if a&(1<<19) or b&2:
        relative=c['000085B7'];p(0xFF849B,0);p(0xFF8496,relative<<8,2)
        if blocked or a&(1<<20) or b&1:state=2
        else:
            threshold=c['000085BA'] if a&(1<<17) else c['000085B8'];flow=g(0xFF8372,2)
            if flow<threshold:state=1
            elif g(0xFF837C)>c['000085BF'] and g(0xFF8334)>c['000085BE']:state=4
            elif state&4:state=2
            elif state&1 and flow>=threshold+c['000085BC']:state=2
        p(0xFF8498,state);p(0xFF848F,255)
    else:
        value=filtered(normalized,g(0xFF8496,2),c['000085C0']);p(0xFF8496,value,2)
        relative=max(0,(value>>8)-(g(0xFF9802,2)>>8))
        low,high=g(0xFF8499),g(0xFF849A)
        if blocked:state=2
        elif relative>=high:state=4
        elif state&2 and relative<low-1:state=1
        elif state&1 and relative>=low:state=2
        elif state&4 and relative<high-1:state=2
        p(0xFF8498,state)
        delta=(raw-g(0xFF849E,2))>>7;p(0xFF849B,max(0,min(255,delta)))
        p(0xFF849E,g(0xFF849C,2),2);p(0xFF849C,raw,2)
        p(0xFF848F,min(254,(355*relative+128)>>8))
    p(0xFF848E,relative)
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());assert ev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();calls=[];counts={};answer=0;addresses={int(r['address'],16) for r in ev['instructions']}
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in addresses:seen.add(pc)
        if pc in (0x254CE,0x1E8F6):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            if pc==0x254CE:calls.append([g(sp+i,4) for i in (4,8,12)])
            u.reg_write(h.mc.UC_M68K_REG_D0,answer if pc==0x254CE else 0)
            u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),ev,entry,answer)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]};m.run(entry)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted and all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for sensor,ret in product(range(65536),(0,1)):
        m.reset();p(0xFFF3CE,sensor,2);p(0xFF830C,sensor^65535,2);p(0xFF9621,32 if sensor&1 else 0);answer=ret
        run('intake_full_sensor_and_return_grid',0x17BB0)
    for value in range(65536):
        m.reset();p(0xFFF3D6,value,2);p(0xFFF3D4,60000,2);p(0xFF8496,value^65535,2)
        p(0xFF9802,(value&255)<<8,2);p(0xFF8499,4);p(0xFF849A,150);p(0xFF8498,value&7)
        p(0xFF849E,value^65535,2);run('throttle_full_sensor_grid',0x182C8)
        m.reset();p(0xFFF3D6,35000,2);p(0xFFF3D4,value,2);p(0xFF8499,4);p(0xFF849A,150)
        run('throttle_reference_grid',0x182C8)
    for flow,load,speed,state,guard,constant in product((0,74,75,97,98,299,300,322,323),(235,236),(30,31),(0,1,2,4,255),(0,32,64),(0,1)):
        m.reset();p(0xFF96A4,(1<<19)|(constant<<17),4);p(0xFF8372,flow,2);p(0xFF837C,load);p(0xFF8334,speed)
        p(0xFF8498,state);p(0xFF8594,guard);run('throttle_replacement_boundaries',0x182C8)
    rng=random.Random(0x182C8)
    for entry in (0x17BB0,0x182C8):
        for _ in range(10000):
            m.reset()
            for ad in (0xFFF3CE,0xFF830C,0xFFF3D6,0xFFF3D4,0xFF8496,0xFF9802,0xFF8372,0xFF849C,0xFF849E):p(ad,rng.randrange(65536),2)
            for ad in (0xFF9621,0xFF8498,0xFF8499,0xFF849A,0xFF8594,0xFF837C,0xFF8334):p(ad,rng.randrange(256))
            p(0xFF96A4,rng.getrandbits(32),4);p(0xFF96A8,rng.getrandbits(32),4);answer=rng.getrandbits(32)
            run('random_'+hex(entry),entry)
    for word in range(65536):
        m.reset();p(0xFF8998,0xFF9100,4);p(0xFF899C,0xFF9200,4);p(0xFF9103,3)
        p(0xFF8320,word,2);p(0xFF848F,word&255);m.run(0x24830)
        assert g(0xFF9207,2)==word and g(0xFF9230)==word&255 and g(0xFF89A0)==0x46
        counts['diagnostic_serialization_grid']=counts.get('diagnostic_serialization_grid',0)+1
    coverage=[]
    for entry in ('00017bb0','000182c8','00017f0e','00015abc'):
        rs=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in rs if int(r['address'],16) not in seen]
        coverage.append(dict(function=entry,instructions=len(rs),executed=len(rs)-len(missing),missing=missing))
    assert not coverage[0]['missing'] and not coverage[1]['missing'],coverage
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        total_cases=sum(counts.values()),counts=counts,coverage=coverage,executed_addresses=[f'{v:08X}' for v in sorted(seen)],
        limits=['254CE diagnostic persistence substituted; arguments and returned low byte checked.',
                'Original15ABC and17F0E run; analog builder substitutes unrelated1E8F6 query.',
                'BEST/2 inspected, not VM-executed; synthetic sensor RAM, no hardware or timing validation.',
                'Instruction reachability is bounded, not exhaustive joint states. No ROM modification or ECU access.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',out['total_cases'],counts,coverage)

if __name__=='__main__':main()
