"""Original Q28G reset dispatcher, watchdog and complete channel reset; no call stubs."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES=(0x1b7d6,0x1b636,0x1bc48,0x1b8d4,0x18674,0x1b6c8,0x1a7ee,0x1a6e8,0x1b8b2,0x2c336)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda name:[json.loads(l) for l in (a.snapshot/name).read_text(encoding='utf-8').splitlines()]
    ins=[r for r in rows('instructions.jsonl') if int(r['function'],16) in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    ep=a.output.with_name('q28g-reset-dispatch-evidence.json')
    ep.write_bytes((json.dumps(dict(firmware_sha256=SHA,instructions=ins,
        functions=[dict(address=r['address'],name=r['current_name'],callers=r['callers'],callees=r['callees'])
                   for r in rows('functions.jsonl') if int(r['address'],16) in ENTRIES]),indent=2)+'\n').encode('utf-8'))
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
    seen=set();counts={};outcomes={};sessions=[];calls={};resets=[]
    expected=[];actual=[];ack=True;dispatch=False
    def p(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def decision(channel):
        ign=bool(g(0xff8a40)&1);mode=bool(g(0xff8682)&128)
        priority=(g(0xfffe1c,4)>>(channel*2))&3
        if mode:return 'local' if ign and priority==0 else 'none'
        return ('global' if g(0xff980d)&128 else 'local') if priority else 'none'
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc==0x185c4 and ack:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
        if pc==0x1bc48:resets.append(dict(elapsed=g(0xff8254,2),accumulator=g(0xff891c,2)))
        if not dispatch:return
        if pc in (0x1b7ec,0x1b832):
            stage=1 if pc==0x1b7ec else 0
            choice=decision(stage)
            if choice!='none':expected.append((stage,choice))
        if pc in (0x1b824,0x1b82c,0x1b866,0x1b86e):
            actual.append({0x1b824:(1,'global'),0x1b82c:(1,'local'),0x1b866:(0,'global'),0x1b86e:(0,'local')}[pc])
        if pc==0x1b874:
            flags=g(0xff8276,2)
            if flags&32 and not g(0xff833b)&128 and g(0xffff13)==0:expected.append((2,'resume'))
        if pc==0x1b898:actual.append((2,'resume'))
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry):
        m.run(entry);key=f'{entry:08x}';calls[key]=calls.get(key,0)+1
    def count(group):counts[group]=counts.get(group,0)+1
    def base():
        m.reset();m.put(0xfe6000,bytes(4096));resets.clear();expected.clear();actual.clear()
        for ad,v,n in ((0xffffe6,1000,2),(0xff891c,33760,2),(0xff8928,143,1),
                       (0xff8926,0x5f,1),(0xff8922,20,2),(0xff8254,3098,2),
                       (0xff8930,143,1),(0xff8931,15,1),(0xff8932,26,1),
                       (0xff892c,3000,2),(0xff892e,4100,2)):
            p(ad,v,n)
    def cleared():
        assert g(0xff891c,2)==0 and g(0xff8928)==128 and g(0xff8926)&127==0
        assert g(0xff8254,2)==3098 and g(0xff89a6)&1 and g(0xffffe4,2)==1000

    # Actual complete recovery across channel function11/14/other selections.
    for fn,ign,mode,priorstate in product((0,11,14),(0,1),(0,128),(0,1,16)):
        base();p(0xff8a40,ign);p(0xff8682,mode);p(0xff84a2,priorstate)
        p(0xfffe0e,0xffff,2) # Initial priority/function data is synthetic.
        # Function selector registers: four bits per channel, mirrored layout
        # confirmed by get_timer_function_for_ch186FE.
        for ad in (0xfffe0c,0xfffe0e,0xfffe10,0xfffe12):p(ad,fn*0x1111,2)
        run(0x1bc48);cleared();assert len(resets)==1
        assert g(0xff84a2)==(priorstate or 16)
        run(0x2c336);cleared();count('complete_reset_variants')

    # Both channel checks execute real priority reader and all chosen children.
    # Stage2 prediction uses its actual incoming state after stage1 side effects.
    dispatch=True
    for ign,mode,history,q1,q0,flags,bit7,reg in product((0,1),(0,128),(0,128),range(4),range(4),(0,32,64,96),(0,128),(0,1,255)):
        base();p(0xff8a40,ign);p(0xff8682,mode);p(0xff980d,history)
        p(0xfffe1c,(q1<<2)|q0,4);p(0xff8276,flags,2);p(0xff833b,bit7);p(0xffff13,reg)
        run(0x1b7d6);assert expected==actual,(ign,mode,history,q1,q0,flags,bit7,reg,expected,actual)
        if resets:cleared()
        else:assert g(0xff891c,2)==33760
        key=';'.join(f'{a}:{b}' for a,b in actual) or 'no_call'
        outcomes[key]=outcomes.get(key,0)+1
        count('channel_dispatch_grid')
    dispatch=False

    # Watchdog branch precedence and byte saturation. No mocked reset child.
    for bit7,flags,timer1,timer2,errors in product((0,128),(0,32,64,96),(0,1,2,255),(0,1,255),(0,254,255)):
        base();p(0xff833b,bit7);p(0xff8276,flags,2);p(0xff8360,timer1);p(0xff82d8,timer2)
        p(0xff82ce,errors);p(0xff9847,errors)
        should_reset=(timer1==0) if bit7 else bool(flags&32 and not flags&64 and timer2==0)
        run(0x1b636);assert bool(resets)==should_reset
        if should_reset:cleared()
        else:
            assert g(0xff891c,2)==33760
            assert g(0xff8360)==(timer1-1 if bit7 and timer1 else timer1)
            want=timer2-1 if not bit7 and flags&32 and not flags&64 and timer2 else timer2
            assert g(0xff82d8)==want
        counted=not bit7 and should_reset
        assert g(0xff82ce)==g(0xff9847)==(min(255,errors+1) if counted else errors)
        count('watchdog_boundaries')

    # A decrement-to-zero invocation does not itself reset. The next does.
    for path,n in product(('bit7','fallback'),(0,1,2,20,255)):
        base();p(0xff833b,128 if path=='bit7' else 0);p(0xff8276,0 if path=='bit7' else 32,2)
        p(0xff8360 if path=='bit7' else 0xff82d8,n)
        for i in range(n):
            run(0x1b636);assert not resets and g(0xff891c,2)==33760
        run(0x1b636);assert len(resets)==1;cleared()
        run(0x2c336);cleared()
        sessions.append(dict(path=path,initial_count=n,reset_call=n+1,elapsed_retained=3098,accumulator_after=0))
        count('watchdog_countdown_session')

    # Without modeled request completion, reset may stall before SAP cleanup.
    base();p(0xfffe1c,0xffffffff,4);ack=False
    m.u.reg_write(h.mc.UC_M68K_REG_A7,h.SP);p(h.SP,h.STOP,4)
    m.u.emu_start(0x1bc48,h.STOP,count=3000)
    pc=m.u.reg_read(h.mc.UC_M68K_REG_PC)
    assert pc in (0x185c4,0x185ca,0x185cc),hex(pc)
    assert g(0xff891c,2)==33760 and g(0xff8928)==143
    negative=dict(stopped_pc=f'{pc:08x}',instruction_budget=3000,accumulator_retained=33760,sap_cleanup_not_reached=True)
    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in ins if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(ep.read_bytes()).hexdigest(),counts=counts,
        total_cases=sum(counts.values()),calls=calls,total_calls=sum(calls.values()),outcomes=outcomes,sessions=sessions,
        coverage=coverage,negative_control=negative,call_stubs=[],executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Real selected routines and callees, synthetic RAM and register states; no full scheduler or IRQ timing.',
                'Selected request bits cleared at185C4 to model TPU completion. Negative control retains pending request.',
                'The two-bit18674 result is channel priority, not proof of physical sensor status.',
                'Countdown duration is number of calls, not seconds; physical capture/voltage trajectory unproved.',
                'Other1BC48 callers and complete10C26 parent remain outside these tests. No ECU access.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:v for k,v in out.items() if k not in ('coverage','executed_addresses','outcomes')},indent=2))


if __name__=='__main__':main()
