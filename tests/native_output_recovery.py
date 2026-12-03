"""Native channel rebuild and bounded recovery loops; explicit peripheral completion."""
import argparse,hashlib,json
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_driver import get,put
from native_output_inhibit import field
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def selector(mem,ch):return (get(mem,0xfffe10 if ch<=7 else 0xfffe0c,4)>>(4*(ch&7)))&15
def rebuild(mem,ch,template):
    field(mem,0xfffe1c,2*ch,2,0)
    field(mem,0xfffe10 if ch<=7 else 0xfffe0c,4*(ch&7),4,14)
    at=(0xffff00+16*ch)&65535;mem[at:at+16]=template
    field(mem,0xfffe14,2*ch,2,1);field(mem,0xfffe18,2*ch,2,3)
    put(mem,0xfffe0a,get(mem,0xfffe0a)&~(1<<ch))
    put(mem,0xff8274+2*ch,(get(mem,0xff8274+2*ch)&~0x2000)|0x20)
def hold3(mem,ch):
    put(mem,0xff8274+2*ch,get(mem,0xff8274+2*ch)|0x8000)
    put(mem,0xffff00+16*ch,5);put(mem,0xffff02+16*ch,0)
    field(mem,0xfffe18,2*ch,2,0)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_bytes());assert ev['firmware_sha256']==SHA
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    template=bytes.fromhex(ev['template14']);m=h.Machine(rom);seen=set();counts={};sr=[];calls=[];ack=0
    starts={0x187be,0x18b5c};masked={0x187c4,0x18b62};restored={0x18846,0x18bea}
    def p(ad,v,n=2):m.put(ad,(v&((1<<(n*8))-1)).to_bytes(n,'big'))
    def g(ad,n=2):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        nonlocal ack
        seen.add(pc)
        if pc in starts:sr.append(('capture',u.reg_read(h.mc.UC_M68K_REG_D0)&65535))
        elif pc in masked:sr.append(('masked',u.reg_read(h.mc.UC_M68K_REG_SR)))
        elif pc in restored:sr.append(('restore',u.reg_read(h.mc.UC_M68K_REG_SR)))
        if pc==0x1990c:calls.append(g(u.reg_read(h.mc.UC_M68K_REG_A7)+4,4)&255)
        if pc==0x185c4:
            mask=u.reg_read(h.mc.UC_M68K_REG_D2);old=g(0xfffe18,4)
            if old&mask:p(0xfffe18,old&~mask,4);ack+=1
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init(priority,pending,flag,param,mask=0):
        m.reset();mem=bytearray(65536)
        for ad,val in ((0xfffe18,0xaaaaaaaa),(0xfffe1c,0x55555555),(0xfffe14,0xdeadbeef),(0xfffe10,0x12345678),(0xfffe0c,0x89abcdef)):put(mem,ad,val,4)
        put(mem,0xfffe0a,0xa55a)
        for ch in range(6,10):
            field(mem,0xfffe1c,2*ch,2,priority);field(mem,0xfffe18,2*ch,2,pending)
            field(mem,0xfffe10 if ch<=7 else 0xfffe0c,4*(ch&7),4,11 if mask&(1<<(ch-6)) else 14)
            put(mem,0xff8274+2*ch,flag);put(mem,0xffff06+16*ch,param)
            put(mem,0xffff00+16*ch,0x1234);put(mem,0xffff02+16*ch,0x5678)
        m.put(0xff0000,bytes(mem))
    def run(entry,group,ch=6,priority=0):
        sr.clear();calls.clear();expected=bytearray(m.get(0xff0000,65536));ret=None
        if entry==0x187ae:hold3(expected,ch)
        elif entry==0x1990c:rebuild(expected,ch,template)
        elif entry==0x186fe:ret=selector(expected,ch)
        elif entry==0x18bf0:
            field(expected,0xfffe1c,2*ch,2,priority)
            put(expected,0xff8274+2*ch,get(expected,0xff8274+2*ch)&0x7fff)
        elif entry==0x1bc7a:
            for c in range(6,10):
                flags=get(expected,0xff8274+2*c)|0x8020
                if selector(expected,c)==11:flags&=~0x4000
                put(expected,0xff8274+2*c,flags);rebuild(expected,c,template)
            m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff8274)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        p(h.SP+4,ch|0xabcd0000,4);p(h.SP+8,priority|0xabcd0000,4)
        m.run(entry,0x1bcdc if entry==0x1bc7a else h.STOP)
        if sr:
            assert len(sr)%3==0
            for i in range(0,len(sr),3):
                trip=sr[i:i+3];assert [t[0] for t in trip]==['capture','masked','restore']
                assert trip[0][1]==trip[2][1] and trip[1][1]&0x700==0x700
            put(expected,0xff8232,sr[-3][1])
        actual=bytearray(m.get(0xff0000,65536));expected[0x9900:0x9c10]=actual[0x9900:0x9c10]
        assert actual==expected,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        if entry==0x1bc7a:
            assert calls==list(range(6,10))*2,calls
            assert m.u.reg_read(h.mc.UC_M68K_REG_D2)==10 and m.u.reg_read(h.mc.UC_M68K_REG_A2)==0xff8288
            saved.pop(h.mc.UC_M68K_REG_D2);saved.pop(h.mc.UC_M68K_REG_A2)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        if ret is not None:assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==ret
        counts[group]=counts.get(group,0)+1
    for ch,priority,pending,flag,param in product(range(6,10),range(4),range(4),(0,0x4000,0x8000,0xffff),(0,100,65535)):
        init(priority,pending,flag,param);run(0x187ae,'hold_request3',ch)
    for ch,priority,pending,flag in product(range(6,10),range(4),range(4),(0,0x20,0x2000,0x4000,0x8000,0xc000,0xffff,0x5555)):
        init(priority,pending,flag,0xfeed);run(0x1990c,'rebuild_function14',ch)
    for ch,sel,pattern in product(range(16),range(16),(0,0xffffffff,0xaaaaaaaa,0x55555555)):
        m.reset();p(0xfffe10,pattern,4);p(0xfffe0c,pattern^0xffffffff,4)
        mem=bytearray(m.get(0xff0000,65536));field(mem,0xfffe10 if ch<=7 else 0xfffe0c,4*(ch&7),4,sel);m.put(0xff0000,bytes(mem));run(0x186fe,'read_function_selector',ch)
    for mask,flag,priority,pending,param in product(range(16),(0,0x2000,0x4000,0xffff),range(4),range(4),(0,65535)):
        init(priority,pending,flag,param,mask);run(0x1bc7a,'recovery_channel_loops')
        for ch in range(6,10):
            run(0x18bf0,'resume_after_recovery',ch,3)
            remaining=g(0xff8274+2*ch)&0xc000
            assert remaining==(0 if mask&(1<<(ch-6)) else flag&0x4000)
    coverage=[]
    for entry in ('000187ae','0001990c','000186fe'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen];assert not missing
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins),missing=[]))
    ins=[r for r in ev['instructions'] if 0x1bc7a<=int(r['address'],16)<0x1bcdc];assert all(int(r['address'],16) in seen for r in ins)
    coverage.append(dict(slice_start='0001bc7a',exclusive_end='0001bcdc',instructions=len(ins),executed=len(ins),missing=[]))
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,call_stubs=[],modeled_acknowledgements=ack,executed_addresses=[f'{x:08x}' for x in sorted(seen)],limits=['Recovery1BC48 tested only from1BC7A to1BCDC exclusive; preceding/following work and callers not executed.','At185C4 only selected request bits cleared; no physical TPU microcode or timing.','Original1552A busy-loop executes at argument30; not a physical duration validation.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in out.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
