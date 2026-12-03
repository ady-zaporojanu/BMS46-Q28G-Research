"""Native Q28G reference learning, thresholds, initialization and selected reset checks."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA
from native_lambda_parameters import lookup
from native_intake_throttle import model as throttle_model

def learn_step(target,old,weight):
    if not weight:return old
    delta=((target-old)*weight+2048)//4096
    if not delta and target!=old:delta=1 if target>old else -1
    return (old+delta)&65535

def model(memory,ev,entry,previous,mask=0):
    out=bytearray(memory);calls=[];c=ev['constants']
    g=lambda ad,n=1:int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    if entry in (0x18156,0x1813A):
        for t in ev['tables']:p(int(t['output_address'],16),lookup(t,g(int(t['input_addresses'][0],16))))
        if entry==0x1813A:
            out,_=throttle_model(out,previous,0x182C8,0)
            p(0xFF8496,g(0xFF8492,2),2);p(0xFF8498,1)
        return out,calls
    if entry==0x182C8:return throttle_model(out,previous,entry,0)
    if entry==0x2DD0C:
        assert mask&~0x80000020==0
        if mask&32:p(0xFF9802,c['000085B0']<<8,2)
        return out,calls
    assert entry==0x18172
    for val,low,high,flag,code in ((g(0xFF8494,2)>>8,c['000085B5'],c['000085B6'],0xFF962D,0x21),
                                  (g(0xFF8492,2)>>8,c['000085B3'],c['000085B4'],0xFF961F,0x13)):
        reason=2 if val<low else 1 if val>high else 0 if g(flag)&32 else None
        if reason is not None:calls.append([code,reason,1])
    if not c['000085CB']:p(0xFF9802,c['000085B0']<<8,2)
    elif not (g(0xFF96A4,4)&(1<<19) or g(0xFF96A8,4)&2):
        if g(0xFF8498)&1:
            value=learn_step(g(0xFF8496,2),g(0xFF9802,2),c['000085B2'])
            p(0xFF9802,max(c['000085B3']<<8,min(c['000085B0']<<8,value)),2)
        elif g(0xFF84A0) and not g(0xFF84A2):p(0xFF9802,g(0xFF9802,2)+(c['000085B1']<<8),2)
    p(0xFF84A0,g(0xFF84A2))
    return out,calls

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','previous-evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());prev=json.loads(a.previous_evidence.read_text());assert ev['firmware_sha256']==prev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);seen=set();calls=[];counts={};ret=0
    addresses={int(r['address'],16) for r in ev['instructions']}
    g=lambda ad,n=1:int.from_bytes(m.get(ad,n),'big')
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if pc in addresses:seen.add(pc)
        if pc in (0x254CE,0x1E8F6):
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            if pc==0x254CE:calls.append([g(sp+i,4) for i in (4,8,12)])
            u.reg_write(h.mc.UC_M68K_REG_D0,ret if pc==0x254CE else 0)
            u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(group,entry,mask=0):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),ev,entry,prev,mask)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]};m.run(entry)
        actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C0C]=actual[0x9A00:0x9C0C]
        assert actual==expected,(group,[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:8])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items()),group
        counts[group]=counts.get(group,0)+1
    for ref,position in product(range(256),repeat=2):
        m.reset();p(0xFF8494,(ref<<8)|position,2);p(0xFF8492,(position<<8)|ref,2)
        p(0xFF962D,32 if ref&1 else 0);p(0xFF961F,32 if position&1 else 0)
        p(0xFF9802,8192,2);ret=(ref<<8)|position;run('diagnostic_high_byte_grid',0x18172)
    for value in range(65536):
        for old,target,group in ((9000,value,'learning_target_grid'),(value,3000,'learning_reference_grid')):
            m.reset();p(0xFF8494,50000,2);p(0xFF8492,20000,2);p(0xFF8498,1)
            p(0xFF9802,old,2);p(0xFF8496,target,2);run(group,0x18172)
    for state,was,now,fa,fb,old in product((0,1,2,3,4,5,255),(0,1,255),(0,1,255),(0,1<<19),(0,2),(0,2303,2304,12799,12800,0xFD00,65535)):
        m.reset();p(0xFF8498,state);p(0xFF84A0,was);p(0xFF84A2,now);p(0xFF9802,old,2)
        p(0xFF96A4,fa,4);p(0xFF96A8,fb,4);p(0xFF8496,9000,2);run('gates_edges_and_wrap',0x18172)
    for speed in range(256):
        m.reset();p(0xFF8334,speed);run('threshold_all_speeds',0x18156)
        for raw,reference,fault in ((0,60000,0),(1,60000,0),(20000,60000,0),(65535,60000,0),(35000,0,0),(65535,1,0),(10000,60000,1<<19),(65535,0,1<<19)):
            m.reset();p(0xFF8334,speed);p(0xFFF3D6,raw,2);p(0xFFF3D4,reference,2)
            p(0xFF96A4,fault,4);p(0xFF9802,12800,2);p(0xFF8496,9000,2);run('initializer_with_real_children',0x1813A)
    rng=random.Random(0x18172)
    for _ in range(10000):
        m.reset()
        for ad in (0xFF8494,0xFF8492,0xFF8496,0xFF9802):p(ad,rng.randrange(65536),2)
        for ad in (0xFF8498,0xFF84A0,0xFF84A2,0xFF962D,0xFF961F):p(ad,rng.randrange(256))
        p(0xFF96A4,rng.getrandbits(32),4);p(0xFF96A8,rng.getrandbits(32),4);ret=rng.getrandbits(32)
        run('random_learning_states',0x18172)
    for case in range(128):
        m.reset();p(0xFF9802,12800,2);p(0xFFF3D4,60000,2);p(0xFFF3D6,rng.randrange(65536),2)
        run('sequential_initializer',0x1813A)
        for step in range(12):
            p(0xFF8334,(case*2+step)&255);p(0xFFF3D6,rng.randrange(65536),2);p(0xFF84A2,1 if step<2 else 0)
            for entry in (0x18156,0x182C8,0x18172):run('sequential_refresh_process_learn',entry)
    for old,mask in product((0,1,2303,2304,12799,12800,12801,32767,32768,0xFD00,65534,65535),(0,32,0x80000000,0x80000020)):
        m.reset();p(0xFF9802,old,2);p(h.SP+4,mask,4);p(h.SP+8,0,4)
        run('reset_bit5_selected_only',0x2DD0C,mask)
    for high,low in product(range(256),(0,127,255)):
        m.reset();p(0xFF8998,0xFF9100,4);p(0xFF899C,0xFF9200,4);p(0xFF9103,3)
        p(0xFF9802,(high<<8)|low,2);m.run(0x24830);assert g(0xFF9223)==high
        counts['reference_diagnostic_high_byte']=counts.get('reference_diagnostic_high_byte',0)+1
    for state in range(256):
        m.reset();p(0xFF8998,0xFF9100,4);p(0xFF899C,0xFF9200,4);p(0xFF9103,4);p(0xFF8498,state)
        m.run(0x24830);assert g(0xFF9203)&0x1C==(state&7)<<2
        counts['digital_state_bits']=counts.get('digital_state_bits',0)+1
    coverage=[]
    for entry in ('00018172','00018156','0001813a','00018006','00015a42'):
        rs=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in rs if int(r['address'],16) not in seen]
        coverage.append(dict(function=entry,instructions=len(rs),executed=len(rs)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        previous_evidence_sha256=hashlib.sha256(a.previous_evidence.read_bytes()).hexdigest(),
        counts=counts,total_cases=sum(counts.values()),coverage=coverage,executed_addresses=[f'{x:08X}' for x in sorted(seen)],
        limits=['Canonical85CB=1; disabled-learning ROM branch not executed or patched.',
                '254CE side effects substituted; call arguments checked, not DTC persistence or asynchronous fault propagation.',
                'Real18006,15A42,182C8,17F0E execute in their selected paths. Reset tests select bit5 only.',
                '1E8F6 substituted only for diagnostic serialization. BEST/2 static; no peripheral/timing/nonvolatile persistence validation.',
                'Synthetic sequential call order is not a real scheduler test. No firmware changes or ECU access.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('PASS',out['total_cases'],counts,coverage)

if __name__=='__main__':main()
