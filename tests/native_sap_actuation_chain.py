"""SAP internal request dispatch through real callbacks and output helpers, no call stubs."""
import argparse,hashlib,json
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_driver import get,put
from native_output_inhibit import field
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_bytes());assert ev['firmware_sha256']==SHA and rom[0xaa15:0xaa17]==bytes([20,20])
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096);seen=set();counts={};calls=[];acks=[];automatic=True
    def p(ad,v,n=1):m.put(ad,(v&((1<<(n*8))-1)).to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x2c29e,0x2c21a,0x190b6):calls.append(pc)
        if automatic and pc==0x185c4:
            mask=u.reg_read(h.mc.UC_M68K_REG_D2);old=g(0xfffe18,4)
            if old&mask:acks.append(old&mask);p(0xfffe18,old&~mask,4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init(selector,value,gate=1,override=0,blocked=0,period=1000,equal=1,valve=1,priority=2,pending=0):
        m.reset();m.put(0xfe6000,bytes(4096));p(0xfe60ef,0x5a)
        p(0xff8998,0xff9000,4);p(0xff899c,0xff9100,4);p(0xff89a0,0xff)
        m.put(0xff9100,bytes([0xcc])*8);p(0xff9003,selector);p(0xff9004,value)
        p(0xff8a40,0xa0|gate);p(0xff885a,0x2001|override,2);p(0xff8858,17,2)
        p(0xff8290,0x55|(blocked<<15),2);p(0xff8926,0x35);p(0xff88c2,0x50);p(0xff89a6,0xa4|valve)
        p(0xffffe6,period,2);p(0xffffe4,period if equal else period^1,2)
        p(0xfffe18,0x55555555,4);p(0xfffe1c,0xaaaaaaaa,4)
        mem=bytearray(m.get(0xff0000,65536));field(mem,0xfffe18,28,2,pending);field(mem,0xfffe1c,28,2,priority);m.put(0xff0000,bytes(mem))
    def run(group):
        calls.clear();acks.clear();expected=bytearray(m.get(0xff0000,65536));ext=bytearray(m.get(0xfe6000,4096));sel=get(expected,0xff9003,1);v=get(expected,0xff9004,1)
        eligible=bool(get(expected,0xff8a40,1)&1) and not get(expected,0xff885a)&0x40
        known=sel in (0x58,0x74);valid=v in (0,255);wanted=[]
        put(expected,0xff9102,0xa0,1);put(expected,0xff9103,sel,1);put(expected,0xff89a0,2,1)
        status=1 if not known else 4 if not eligible else 0 if valid else 2
        put(expected,0xff9104,status,1)
        if known and eligible:
            put(expected,0xff8858,30);put(expected,0xff8926,get(expected,0xff8926,1)|0x80,1)
            wanted.append(0x2c29e if sel==0x58 else 0x2c21a)
            if valid:
                put(expected,0xff885a,get(expected,0xff885a)|(0x400 if sel==0x58 else 0x800))
                if sel==0x58:
                    equal=get(expected,0xffffe4)==get(expected,0xffffe6)
                    if (v==255 and equal) or (v==0 and not equal):put(expected,0xff88c2,get(expected,0xff88c2,1)|2,1)
                    wanted.append(0x190b6)
                    if not get(expected,0xff8290)&0x8000:
                        put(expected,0xffffe4,0 if v else get(expected,0xffffe6))
                        field(expected,0xfffe1c,28,2,0);field(expected,0xfffe18,28,2,0)
                else:
                    old=get(expected,0xff89a6,1);new=(old&~1) if v else (old|1)
                    if old!=new:put(expected,0xff88c2,get(expected,0xff88c2,1)|1,1)
                    put(expected,0xff89a6,new,1);ext[0xef]=new
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:]};m.run(0x25106)
        actual=bytearray(m.get(0xff0000,65536));expected[0x9900:0x9c04]=actual[0x9900:0x9c04]
        assert actual==expected,(group,sel,v,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:10])
        assert m.get(0xfe6000,4096)==ext and calls==wanted,(calls,wanted)
        assert all(m.u.reg_read(r)==x for r,x in saved.items())
        counts[group]=counts.get(group,0)+1
    for sel,v,gate,override in product((0x58,0x74),range(256),range(2),(0,0x40)):
        init(sel,v,gate,override);run('all_commands_and_dispatch_gates')
    for sel,v,gate,override,blocked,period,equal,valve,priority,pending in product((0x58,0x74),(0,255),range(2),(0,0x40),range(2),(0,1,1000,65535),range(2),range(2),range(4),range(4)):
        init(sel,v,gate,override,blocked,period,equal,valve,priority,pending);run('accepted_command_boundaries')
    assert 0xfe not in rom[0x1506c:0x1506c+17*6:6]
    for v,gate,override in product((0,255),range(2),(0,0x40)):
        init(0xfe,v,gate,override);run('unknown_selector_rejection')
    # Shared complement helper: all channels and argument bytes, period boundaries.
    for ch,v,period in product(range(16),range(256),(0,1,1000,65535)):
        m.reset();p(0xffff06+16*ch,period,2);p(h.SP+4,ch|0xabcd0000,4);p(h.SP+8,v|0xabcd0000,4)
        expected=bytearray(m.get(0xff0000,65536));put(expected,0xffff04+16*ch,0 if v==255 else period-((period*v)>>8))
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:]};m.run(0x18c22)
        actual=bytearray(m.get(0xff0000,65536));expected[0x9900:0x9c0c]=actual[0x9900:0x9c0c]
        assert expected==actual and all(m.u.reg_read(r)==x for r,x in saved.items())
        counts['complement_parameter_all_bytes']=counts.get('complement_parameter_all_bytes',0)+1
    # Acknowledgement absent: request cannot finish even though callback was reached.
    automatic=False;init(0x58,255);p(h.SP,h.STOP,4);m.u.emu_start(0x25106,h.STOP,count=2000)
    pc=m.u.reg_read(h.mc.UC_M68K_REG_PC);assert pc in (0x185c4,0x185ca,0x185cc)
    assert (g(0xfffe18,4)>>28)&3==2 and g(0xff9104)==0xcc
    negative=dict(instruction_budget=2000,stopped_pc=f'{pc:08x}',response_status_not_completed=True,pending_channel14_request=2)
    coverage=[]
    for entry in ('00025106','0002c29e','0002c21a','000190b6','00018c22'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen]
        allowed={'0002c29e':['0002c32e','0002c330','0002c334'],'0002c21a':['0002c296','0002c298','0002c29c']}.get(entry,[])
        assert missing==allowed,(entry,missing)
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins)-len(missing),excluded=missing,reason='Canonical AA15/AA16 both20; unavailable branch unreachable without ROM modification.' if missing else None))
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,call_stubs=[],negative_control=negative,executed_addresses=[f'{x:08x}' for x in sorted(seen)],limits=['Dispatcher onward only, not serial transport or ECU hardware.','TPU pending bits cleared only at original185C4 read; portFE60EF passive.','Return0 means software request accepted, not physical pump or valve success.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in out.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
