"""Original inhibit transitions with real helpers and explicit modeled request completion."""
import argparse,hashlib,json
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_driver import get,put
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def field(mem,ad,shift,width,value):put(mem,ad,(get(mem,ad,4)&~(((1<<width)-1)<<shift))|(value<<shift),4)
def stop(mem,ch,mode):
    param=0xffff06+16*ch;phase=param-2
    if get(mem,param)==0:put(mem,param,100)
    put(mem,phase,get(mem,param) if mode&255 else 0)
    field(mem,0xfffe18,2*ch,2,0);field(mem,0xfffe1c,2*ch,2,0)
    put(mem,0xff8274+2*ch,get(mem,0xff8274+2*ch)|0x8000)
def configure(mem,ch,template):
    field(mem,0xfffe1c,2*ch,2,0)
    put(mem,0xff8274+2*ch,get(mem,0xff8274+2*ch)|0x4000)
    field(mem,0xfffe10 if ch<=7 else 0xfffe0c,4*(ch&7),4,11)
    addr=(0xffff00+16*ch)&65535;mem[addr:addr+16]=template
    field(mem,0xfffe14,2*ch,2,0);field(mem,0xfffe18,2*ch,2,2)
    put(mem,0xfffe0a,get(mem,0xfffe0a)&~(1<<ch))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text());assert ev['firmware_sha256']==SHA and ev['channel_map']==[0,1,2,3]
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    template=bytes.fromhex(ev['template']);m=h.Machine(rom);seen=set();counts={};sr=[];completions=[];automatic=True
    def p(ad,v,n=2):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def g(ad,n=2):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x18b5c,0x18b62,0x18bea):sr.append((pc,(u.reg_read(h.mc.UC_M68K_REG_D0)&65535) if pc==0x18b5c else u.reg_read(h.mc.UC_M68K_REG_SR)))
        if automatic and pc==0x185c4:
            mask=u.reg_read(h.mc.UC_M68K_REG_D2);old=g(0xfffe18,4)
            if old&mask:completions.append(old&mask);p(0xfffe18,old&~mask,4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init(ch,priority=0,pending=0,flag=0,param=0):
        m.reset();p(0xfffe18,0xaaaaaaaa,4);p(0xfffe1c,0x55555555,4);p(0xfffe14,0xdeadbeef,4);p(0xfffe10,0x12345678,4);p(0xfffe0c,0x89abcdef,4);p(0xfffe0a,0xffff)
        for c in range(6,10):p(0xff8274+2*c,flag);p(0xffff06+16*c,param);p(0xffff04+16*c,0xbeef)
        mem=bytearray(m.get(0xff0000,65536));field(mem,0xfffe1c,2*ch,2,priority);field(mem,0xfffe18,2*ch,2,pending);m.put(0xff0000,bytes(mem))
    def run(entry,group,arg=6,mode=0):
        sr.clear();completions.clear();expected=bytearray(m.get(0xff0000,65536));ch=arg&255;ret=None
        if entry==0x18b4e:stop(expected,ch,mode)
        elif entry==0x18bf0:
            field(expected,0xfffe1c,2*ch,2,mode&255);put(expected,0xff8274+2*ch,get(expected,0xff8274+2*ch)&0x7fff)
        elif entry==0x1989c:
            for c in range(6,10):configure(expected,c,template)
        elif entry==0x19bc0:
            ch=6+(arg&255);bits=get(expected,0xff8298);ret=1
            if bits&(1<<ch):
                put(expected,0xff8298,bits&~(1<<ch));stop(expected,ch,1);configure(expected,ch,template)
                if get(expected,0xff8298)==0:field(expected,0xfffe1c,2,2,3)
                ret=0
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:14]}
        p(h.SP+4,arg,4);p(h.SP+8,mode,4);m.run(entry)
        if sr:
            assert len(sr)==3 and [x[0] for x in sr]==[0x18b5c,0x18b62,0x18bea]
            assert sr[1][1]&0x700==0x700 and sr[0][1]==sr[2][1];put(expected,0xff8232,sr[0][1])
        actual=bytearray(m.get(0xff0000,65536));expected[0x9a00:0x9c10]=actual[0x9a00:0x9c10]
        assert actual==expected,(group,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:10])
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        if ret is not None:assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&255==ret
        counts[group]=counts.get(group,0)+1
    for ch,priority,pending,param,mode,flag in product(range(6,10),range(4),range(4),(0,100,65535),(0,1),(0,0x4000,0x8000,0xc055)):
        init(ch,priority,pending,flag,param);run(0x18b4e,'controlled_stop',ch|0xabcd0000,mode)
    for ch,priority,flag in product(range(6,10),range(4),(0,0x4000,0x8000,0xc055)):
        init(ch,3,2,flag,100);run(0x18bf0,'resume_clear_8000',ch,priority|0xabcd0000)
    for bits,index,flag,param,priority,pending in product(range(16),range(4),(0,0x4000,0x8000,0xc055),(0,100,65535),range(4),range(4)):
        init(6+index,priority,pending,flag,param);p(0xff8298,bits<<6);run(0x19bc0,'mapped_channel_transition',index)
    for seed in range(256):
        init(6,seed&3,(seed>>2)&3,seed*257,seed*257);run(0x1989c,'four_channel_setup')
    for flag in range(65536):
        m.reset();p(0xff8280,flag);m.u.reg_write(h.mc.UC_M68K_REG_A2,0xff8280);m.run(0x1bc96,0x1bc9a)
        actual=bytearray(m.get(0xff0000,65536));expected=bytearray(65536);put(expected,0xff8280,flag&~0x4000);expected[0x9c00:0x9c04]=actual[0x9c00:0x9c04];assert expected==actual
        counts['clear_4000_instruction']=counts.get('clear_4000_instruction',0)+1
    # Bounded negative control: original helper never completes without selected request clearance.
    automatic=False;negative=[]
    for ch in (6,9):
        init(ch,3,2);p(h.SP,h.STOP,4);p(h.SP+4,ch,4)
        m.u.emu_start(0x185a8,h.STOP,count=2000)
        pc=m.u.reg_read(h.mc.UC_M68K_REG_PC);assert pc in (0x185c4,0x185ca,0x185cc)
        assert (g(0xfffe18,4)>>(2*ch))&3==2
        negative.append(dict(channel=ch,instruction_budget=2000,stopped_pc=f'{pc:08x}',request_still_pending=True))
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    coverage=[]
    for entry in ('00018b4e','00018bf0','00019bc0','0001989c'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen];assert not missing,(entry,missing)
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins),missing=[]))
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,negative_controls=negative,executed_addresses=[f'{x:08x}' for x in sorted(seen)],call_stubs=[],hardware_model='At original wait read185C4, clear only selected channel request bits in FFFE18. Explicit immediate completion, not TPU timing.',limits=['Main transitions complete, clear4000 only a single original instruction, not full recovery.','Selected channel6..9 and priority0..3.','No real hardware, asynchronous interrupts, TPU microcode or electrical timing.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
