"""Original SAP system-test dispatch/init/read/stop with real tables and pump helper."""
import argparse,hashlib,json
from itertools import product
from pathlib import Path
import native_machine as h
from native_output_driver import get,put
from native_output_inhibit import field
from native_coolant_signals import interpolate
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ROUTES={'start':0x252da,'stop':0x2537c,'read':0x2541e}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('rom','evidence','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_bytes());assert ev['firmware_sha256']==SHA and ev['gate85d4']&16
    for r in ev['instructions']:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    ts={int(t['descriptor'],16):t for t in ev['tables']};m=h.Machine(rom);m.u.mem_map(0xfe6000,4096);seen=set();counts={};calls=[];acks=[];automatic=True
    def p(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x25068,0x250ae,0x250cc,0x2d936,0x2c118,0x190b6):calls.append(pc)
        if automatic and pc==0x185c4:
            mask=u.reg_read(h.mc.UC_M68K_REG_D2);old=g(0xfffe18,4)
            if old&mask:acks.append(old&mask);p(0xfffe18,old&~mask,4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init(state=5,result=0xa5,arg=0,gate=1,override=0,selector=2,coolant=0,blocked=0,valve=0,equal=0):
        m.reset();m.put(0xfe6000,bytes(4096));p(0xfe60ef,0x5a)
        p(0xff8998,0xff9000,4);p(0xff899c,0xff9100,4);m.put(0xff9100,bytes([0xcc])*8);p(0xff89a0,0xff)
        p(0xff9003,selector);p(0xff9004,arg);p(0xff8a40,gate|0xa0);p(0xff885a,0x2c01|override,2);p(0xff8858,17,2)
        p(0xff88b0,state);p(0xff88b1,result)
        for ad in (0xff8926,0xff8927,0xff8928,0xff8929,0xff892a,0xff85ef,0xff8952,0xff8953,0xff8954,0xff8958,0xff8959):p(ad,0xff)
        for ad in (0xff8922,0xff891c,0xff8934):p(ad,0xa55a,2)
        p(0xff830a,coolant,2);p(0xff8316,coolant>>8);p(0xff88c2,0x50);p(0xff89a6,0xa4|valve)
        p(0xff8290,0x55|(blocked<<15),2);p(0xffffe6,1000,2);p(0xffffe4,1000 if equal else 0,2)
        p(0xfffe18,0x15555555,4);p(0xfffe1c,0xaaaaaaaa,4)
    def run(route,group):
        calls.clear();acks.clear();expected=bytearray(m.get(0xff0000,65536));ext=bytearray(m.get(0xfe6000,4096));wanted=[]
        state=get(expected,0xff88b0,1);result=get(expected,0xff88b1,1);sel=get(expected,0xff9003,1)
        known=sel==2;eligible=bool(get(expected,0xff8a40,1)&1) and not get(expected,0xff885a)&0x40
        put(expected,0xff9102,0xa0,1);put(expected,0xff89a0,2 if route=='read' else 1,1)
        if not known or not eligible:
            put(expected,0xff9103,1 if not known else 4,1)
            if route=='read':put(expected,0xff9104,0,1)
        else:
            put(expected,0xff8858,30);wanted.append({'start':0x25068,'stop':0x250ae,'read':0x250cc}[route])
            if route=='read':
                put(expected,0xff9103,state,1);put(expected,0xff9104,result,1)
                if state in (6,7):put(expected,0xff88b0,5,1);put(expected,0xff88b1,0,1)
            elif route=='stop':
                for ad,v in ((0xff8929,0),(0xff892a,0),(0xff88b0,5),(0xff88b1,0),(0xff9103,0)):put(expected,ad,v,1)
            elif state==0:put(expected,0xff9103,4,1)
            else:
                wanted.extend((0x2d936,0x2c118,0x190b6))
                for ad in (0xff8952,0xff8953,0xff8954,0xff8958,0xff8959):put(expected,ad,0,1)
                put(expected,0xff85ef,get(expected,0xff85ef,1)&~1,1)
                put(expected,0xff8927,get(expected,0xff8927,1)&~1,1)
                shadow=get(expected,0xff89a6,1)
                if not shadow&1:put(expected,0xff88c2,get(expected,0xff88c2,1)|1,1)
                shadow|=1;put(expected,0xff89a6,shadow,1);ext[0xef]=shadow
                if get(expected,0xffffe6)!=get(expected,0xffffe4):put(expected,0xff88c2,get(expected,0xff88c2,1)|2,1)
                if not get(expected,0xff8290)&0x8000:
                    put(expected,0xffffe4,get(expected,0xffffe6));field(expected,0xfffe18,28,2,0);field(expected,0xfffe1c,28,2,0)
                put(expected,0xff8926,get(expected,0xff8926,1)&0x80,1);put(expected,0xff8928,128,1)
                for ad in (0xff8922,0xff891c,0xff8934):put(expected,ad,0)
                for t in ts.values():put(expected,t['output'],interpolate(t,get(expected,t['input'],t['width'])),t['width'])
                for ad,v in ((0xff8929,1),(0xff892a,1),(0xff88b0,0),(0xff9103,0)):put(expected,ad,v,1)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:]};m.run(ROUTES[route])
        actual=bytearray(m.get(0xff0000,65536));expected[0x9900:0x9c04]=actual[0x9900:0x9c04]
        assert actual==expected,(group,route,state,[(hex(i+0xff0000),expected[i],actual[i]) for i in range(65536) if expected[i]!=actual[i]][:12])
        assert ext==m.get(0xfe6000,4096) and calls==wanted,(calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items());counts[group]=counts.get(group,0)+1
    for route,state,arg,gate,override,selector in product(ROUTES,range(8),(0,1,255),range(2),(0,0x40),(2,0xfe)):
        init(state=state,arg=arg,gate=gate,override=override,selector=selector,coolant=0x8080);run(route,'routes_states_and_gates')
    for temp,low,blocked,valve,equal in product(range(256),(0,1,127,255),range(2),range(2),range(2)):
        init(coolant=(temp<<8)|low,blocked=blocked,valve=valve,equal=equal);run('start','start_with_real_initialization')
    for state,result in product(range(256),repeat=2):
        init(state=state,result=result);run('read','all_state_result_pairs')
        if state in (6,7):run('read','second_read_after_consumption')
    for state in range(256):
        init(state=state,coolant=0xabcd);run('start','all_start_state_bytes');run('stop','stop_after_start_attempt');run('read','read_after_stop')
    automatic=False;init();p(h.SP,h.STOP,4);m.u.emu_start(ROUTES['start'],h.STOP,count=2000)
    pc=m.u.reg_read(h.mc.UC_M68K_REG_PC);assert pc in (0x185c4,0x185ca,0x185cc)
    assert g(0xff9103)==0xcc and g(0xff88b0)==5 and g(0xff8929)==g(0xff892a)==0
    negative=dict(stopped_pc=f'{pc:08x}',instruction_budget=2000,response_unfinished=True,start_request_not_committed=True)
    coverage=[]
    for entry in ('000252da','0002537c','0002541e','00025068','000250ae','000250cc','0002c118','0002d936'):
        ins=[r for r in ev['instructions'] if r['function']==entry];missing=[r['address'] for r in ins if int(r['address'],16) not in seen]
        assert missing==(['000250a8','000250aa','000250ac'] if entry=='00025068' else []),(entry,missing)
        coverage.append(dict(function=entry,instructions=len(ins),executed=len(ins)-len(missing),excluded=missing))
    assert m.get(0,len(rom))==rom and hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),coverage=coverage,call_stubs=[],negative_control=negative,executed_addresses=[f'{x:08x}' for x in sorted(seen)],limits=['No controller progression, serial transport, physical ECU or scheduler interleavings.','TPU completion only at original185C4; outputFE60EF passive.','Read tests include all byte states, not proof all states reachable.','Start initializer coolant words sampled at four low-byte values per high byte.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in out.items() if k!='executed_addresses'},indent=2))
if __name__=='__main__':main()
