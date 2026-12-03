"""Integrate real Q28G startup-state writers, elapsed slice, SAP ramp and reset.

No ECU access. Selected callbacks only, synthetic capture/voltage inputs, modeled
TPU completion. Reconcile the earlier synthetic freeze witness with real writers.
"""
import argparse
import hashlib
import json
from pathlib import Path
from itertools import product
import native_machine as h
from native_lambda_parameters import lookup
from native_start_state import model as state_model

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES=(0x10400,0x108c2,0x10c26,0x1a44a,0x1b8d4,0x1be88,0x1be92,0x1f2e8,0x2b9b6,0x2c118,0x2c336)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('rom','snapshot','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest()==SHA
    root=Path(__file__).resolve().parents[1]
    prior_path=root/'research/mixture/start-state-evidence.json'
    ev=json.loads(prior_path.read_bytes());assert ev['firmware_sha256']==SHA
    rows=lambda file:[json.loads(l) for l in (a.snapshot/file).read_text(encoding='utf-8').splitlines()]
    ins=[r for r in rows('instructions.jsonl') if int(r['function'],16) in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    refs=[r for r in rows('all_references.jsonl') if r['to'] in ('00ff84a2','00ff8254')]
    writes=[r for r in refs if 'WRITE' in r['type']]
    assert {r['from'] for r in writes}=={'000108e8','0001a550','0001b92a','0001be88','0001c048'}
    tables={int(t['descriptor'],16):t for t in ev['tables']}
    # Table arrays must match ROM, not merely a prior JSON assertion.
    for ad,t in tables.items():
        n=int.from_bytes(rom[ad+8:ad+10],'big')
        assert t['x_axis']==list(rom[ad+10:ad+10+n])
        assert t['values']==list(rom[ad+10+n:ad+10+2*n])
    evidence=dict(firmware_sha256=SHA,instructions=ins,references=refs,explicit_writers=writes,
        state_tables=ev['tables'],prior_state_evidence_sha256=hashlib.sha256(prior_path.read_bytes()).hexdigest(),
        scope='Explicit references including recovered register references; bulk boot clear separately tested. Arbitrary computed aliases not exhausted.')
    ep=a.output.with_name('q28g-counter-lifecycle-evidence.json')
    ep.write_bytes((json.dumps(evidence,indent=2)+'\n').encode('utf-8'))
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
    seen=set();counts={};sessions=[];cap_hits=0;calls={}

    def p(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        nonlocal cap_hits
        seen.add(pc)
        if pc==0x2c3fe:cap_hits+=1
        if pc==0x254ce:raise AssertionError('Unexpected DTC helper')
        if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry):
        m.run(entry);key=f'{entry:08x}';calls[key]=calls.get(key,0)+1
    def count(group):counts[group]=counts.get(group,0)+1
    def elapsed():
        old=m.u.reg_read(h.mc.UC_M68K_REG_A3)
        m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff8254)
        before=g(0xff8254,2);state=g(0xff84a2)
        m.run(0x108da,0x108ea)
        m.u.reg_write(h.mc.UC_M68K_REG_A3,old)
        assert g(0xff8254,2)==(before if state else min(65535,before+1))
        calls['elapsed_slice']=calls.get('elapsed_slice',0)+1
    def update():
        expected,_=state_model(m.get(0xff0000,65536),ev,0x1be92)
        run(0x1be92)
        for ad,n in ((0xff84a2,1),(0xff84a4,2),(0xff84a6,1),(0xff9804,1),(0xff84ac,4)):
            assert m.get(ad,n)==bytes(expected[ad&65535:(ad&65535)+n])
    def base(word):
        m.reset();m.put(0xfe6000,bytes(4096))
        for ad,v,n in ((0xff830a,word,2),(0xff8316,word>>8,1),(0xff8334,20,1),
                       (0xff837c,50,1),(0xff8498,1,1),(0xffffe6,1000,2),(0xffffe4,1000,2)):
            p(ad,v,n)
        run(0x2c118)

    # Real state producer followed by real elapsed slice, all temperature bytes.
    for temp in range(256):
        threshold=lookup(tables[0x8c0c],temp)
        for speed,initial,event_count in product((0,1,threshold,threshold+1),(1,16),(0,30)):
            m.reset();p(0xff8316,temp);p(0xff8334,speed);p(0xff84a2,initial)
            p(0xff8270,event_count,4);p(0xff8254,1000,2)
            update();assert (g(0xff84a2)==0)==(speed>threshold)
            elapsed();assert g(0xff8254,2)==1000+int(speed>threshold)
            count('state_to_counter_grid')

    # Runtime reset executes real pump/inhibit helpers. It resets SAP state but
    # does not reset elapsed8254. This cannot be modeled as a harmless freeze.
    for state,acc,factor,elapsed0 in product((0,1,2,16,255),(0,1152,33760,65535),(0,128,143,255),(0,3098,65535)):
        base(23209);p(0xff84a2,state);p(0xff891c,acc,2);p(0xff8928,factor)
        p(0xff8926,0x7f);p(0xff8922,20,2);p(0xff8254,elapsed0,2)
        run(0x1b8d4)
        assert g(0xff84a2)==(state or 16)
        assert g(0xff891c,2)==0 and g(0xff8928)==128 and g(0xff8926)==0
        assert g(0xff8254,2)==elapsed0 and g(0xff8334)==0
        assert g(0xffffe4,2)==1000 and g(0xff89a6)&1 and g(0xff8276,2)&0x40
        run(0x2c336);assert g(0xff891c,2)==0
        count('runtime_reset_to_ramp')

    # Original boot clear with full range guards. It clears the counter and SAP
    # state together, unlike1B8D4. Budget enlarged only for original byte loop.
    for fill in (1,85,170,255):
        m.reset();m.put(0xff8000,bytes([fill])*0x1900)
        p(0xff7fff,0xa5);p(0xff98fd,0x5a)
        m.u.reg_write(h.mc.UC_M68K_REG_A7,h.SP);p(h.SP,h.STOP,4)
        m.u.emu_start(0x10550,0x1057c,count=100000)
        assert m.u.reg_read(h.mc.UC_M68K_REG_PC)==0x1057c
        assert m.get(0xff8000,0x18fd)==bytes(0x18fd)
        assert g(0xff7fff)==0xa5 and g(0xff98fd)==0x5a
        assert g(0xff8254,2)==g(0xff84a2)==g(0xff891c,2)==0
        count('boot_clear_range');calls['boot_clear_slice']=calls.get('boot_clear_slice',0)+1

    # Producer1A44A can enter state10 at very low computed speed. Real timer
    # getter and overflow capture path, no writes to84A2 after base reset.
    for capture in (1,12,100,1000,1560,1561,1562,2000,5000,65535):
        base(23209);p(0xff8348+12,65535,2);p(0xff8348+10,1,2);p(0xfffffc,capture,2)
        run(0x1a44a)
        period=capture*240;raw=65535 if period<=0xb72 else (0xb6ee000//period)&65535
        expected=16 if raw>>8<=rom[0x8bc7] else 0
        assert g(0xff84a2)==expected
        assert g(0xff8338,2)==raw
        if expected:update()
        elapsed();count('speed_producer_to_state_counter')

    # Real normal startup: initial bit1 from1BE88, real producer clears it at
    # speed20 for these stock temperatures, then controller can begin SAP.
    for word,kind in product((23209,25600),('state_writer_clears_injected_freeze','real_low_speed_writer','low_speed_then_runtime_reset')):
        base(word);run(0x1be88);update();assert g(0xff84a2)==0
        start=g(0xff892c,2)
        for tick in range(1,start*20):
            if tick%20==0:elapsed();run(0x2c336)
            if tick%98==0:run(0x2b9b6)
        elapsed();assert g(0xff8254,2)==start and g(0xff8926)&0x48==0x48
        if kind=='state_writer_clears_injected_freeze':
            p(0xff84a2,1) # Deliberately repeat earlier injected witness input.
        else:
            p(0xff8348+12,65535,2);p(0xff8348+10,1,2);p(0xfffffc,5000,2)
            p(0xff835a,0,2) # Synthetic capture history, not ramp/startup state.
            run(0x1a44a);assert g(0xff84a2)==16 and g(0xff8334)==1
        update()
        state_after=g(0xff84a2);assert state_after==(0 if kind=='state_writer_clears_injected_freeze' else 18)
        if kind=='low_speed_then_runtime_reset':
            run(0x1b8d4)
        target=g(0xff8930);step=g(0xff8931)
        cycles=(target*256-256+step-1)//step
        old_hits=cap_hits;peak=0
        for _ in range(cycles):
            if g(0xff84a2):update()
            p(0xff832c,170);run(0x2b9b6)
            p(0xff832c,0);run(0x2b9b6)
            elapsed();run(0x2c336);peak=max(peak,g(0xff891c,2))
        hit=cap_hits-old_hits
        assert hit==int(kind=='real_low_speed_writer'),(kind,word,hit)
        if hit:assert g(0xff891c,2)==0 and g(0xff8928)==target
        if kind=='low_speed_then_runtime_reset':assert peak==0 and g(0xff8928)==128
        sessions.append(dict(kind=kind,word=word,cycles=cycles,state_after_first_update=state_after,
            final_state=g(0xff84a2),final_elapsed=g(0xff8254,2),peak=peak,cap_hits=hit,
            final_accumulator=g(0xff891c,2),final_factor=g(0xff8928)))
        count('integrated_session')
    assert cap_hits==2 and m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in ins if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    result=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(ep.read_bytes()).hexdigest(),
        counts=counts,total_cases=sum(counts.values()),calls=calls,total_calls=sum(calls.values()),sessions=sessions,
        cap_hits=cap_hits,call_stubs=[],coverage=coverage,executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Explicit writer inventory is not all computed aliases or bootloader/debugger writes.',
                'Original selected routines and two explicit slices; full callbacks, IRQs and scheduler not executed.',
                'Real low-speed producer uses synthetic capture inputs; runtime-reset dispatch timing not modeled.',
                'Voltage input832C remains synthetic; physical ramp-cap reachability is unproved.',
                'M68020 software model; TPU completion modeled at185C4, valve port passive; no ECU access.'])
    a.output.write_bytes((json.dumps(result,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:v for k,v in result.items() if k not in ('coverage','executed_addresses')},indent=2))


if __name__=='__main__':main()
