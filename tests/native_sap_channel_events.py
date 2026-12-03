"""Q28G channel-event recovery callers, executed offline with original callees."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES=(0x1b9c8,0x1964e,0x10dbc,0x18792,0x18766,0x187ae,0x1884c,0x11842,0x1bc48,0x1b8d4)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(s) for s in (a.snapshot/f).read_text(encoding='utf-8').splitlines()]
    ins=[r for r in rows('instructions.jsonl') if int(r['function'],16) in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    ep=a.output.with_name('q28g-channel-events-evidence.json')
    ep.write_bytes((json.dumps(dict(firmware_sha256=SHA,instructions=ins,
        reference_channel_selector=dict(address='00014b36',value=rom[0x14b36]),
        functions=[dict(address=r['address'],name=r['current_name'],callers=r['callers'],callees=r['callees']) for r in rows('functions.jsonl') if int(r['address'],16) in ENTRIES]),indent=2)+'\n').encode('utf-8'))
    assert rom[0x14b36]==3
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
    seen=set();trace=[];dtc=[];calls={};counts={};sessions=[];race=False;captured=[]
    def p(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in ENTRIES or pc in (0x1968e,0x196c4,0x196dc):trace.append(pc)
        if pc==0x254ce:
            sp=u.reg_read(h.mc.UC_M68K_REG_A7)
            dtc.append([g(sp+i,4) for i in (4,8,12)])
        if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
        if race and pc==0x1ba04:p(0xfffe20,g(0xfffe20,2)|2,2)
        if pc==0x1ba20:captured.append(dict(live=g(0xffff14,2),snapshot=u.reg_read(h.mc.UC_M68K_REG_D4)&65535))
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry,*args):
        for i,v in enumerate(args):p(h.SP+4+4*i,v,4)
        m.run(entry);key=f'{entry:08x}';calls[key]=calls.get(key,0)+1
    def count(name):counts[name]=counts.get(name,0)+1
    def base():
        nonlocal race
        m.reset();m.put(0xfe6000,bytes(4096));trace.clear();dtc.clear();captured.clear();race=False
        for ad,v,n in ((0xff891c,33760,2),(0xff8928,143,1),(0xff8926,0x5f,1),
                       (0xff8254,3098,2),(0xffffe6,1000,2),(0xff8a40,1,1)):
            p(ad,v,n)
    def sap(reset):
        if reset:assert (g(0xff891c,2),g(0xff8928),g(0xff8926)&127)==(0,128,0)
        else:assert (g(0xff891c,2),g(0xff8928),g(0xff8926))==(33760,143,0x5f)
        assert g(0xff8254,2)==3098
    def event(code,startup=0,flags=0,speed=21,counter=0,irq=0,phase=0,reference=0,entry=0x1b9c8):
        base()
        for ad,v,n in ((0xffff14,code<<8|0x5a,2),(0xffff18,0xab00|phase,2),(0xffff54,reference<<8,2),
                       (0xff84a2,startup,1),(0xff835e,flags,1),(0xff8334,speed,1),(0xfffe20,irq,2)):
            p(ad,v,n)
        m.put(0xff82c4,bytes((11,22,33,44,55)))
        for ad in (0xff9844,0xff9845,0xff9846,0xff82ca,0xff82cb,0xff82cc,0xff82cd):p(ad,counter)
        p(0xff82d9,19)
        local=bool(flags&128 and not flags&16)
        reset=(code==0x81 or code==0x82 and not(startup and local) or
               code==0x83 and startup!=0 and not(reference-2<=phase%30<=reference+3) or
               code==0x84 and not local)
        run(entry)
        assert (0x1bc48 in trace)==reset,(code,startup,flags,phase,reference,trace)
        assert (0x1b8d4 in trace)==reset
        sap(reset)
        assert dtc==([[0x24,8,1]] if reset and code in (0x82,0x83) else []),(code,dtc)
        assert m.get(0xff82c4,5)==bytes((code,11,22,33,44))
        assert g(0xff88cb)==255
        selected={0x81:0xff82ca,0x82:0xff82cb,0x83:0xff82cc,0x84:0xff82cd}.get(code)
        for ad in (0xff82ca,0xff82cb,0xff82cc,0xff82cd):assert g(ad)==(min(counter+1,255) if ad==selected else counter)
        extra={0x82:0xff9846,0x83:0xff9844,0x84:0xff9845}.get(code)
        increment=extra is not None and speed>20 and startup==0 and counter<255
        for ad in (0xff9844,0xff9845,0xff9846):assert g(ad)==(counter+1 if increment and ad==extra else counter)
        assert g(0xff82d9)==(255 if increment else 19)
        if code in (0x82,0x83):assert g(0xff8276,2)&16
        assert captured==[dict(live=(code<<8|0x5a) if irq else 0x5a,snapshot=code<<8|0x5a)]

    for code in range(256):event(code);count('all_status_bytes')
    for args in product((0x81,0x82,0x83,0x84),(0,1,16),(0,16,128,144),(0,20,21,255),(0,254,255),(0,2)):
        event(*args);count('event_gate_counter_grid')
    for phase,reference in product(range(256),(0,1,2,10,27,29,30,255)):
        event(0x83,startup=1,phase=phase,reference=reference);count('phase_window_grid')
    for low,high,startup in product((0,59,60,61,119,255),(0,0xab00,0xff00),(0,16)):
        base();p(0xffff14,0x845a,2);p(0xffff18,high|17,2);p(0xffff1a,high|low,2);p(0xff835e,128);p(0xff84a2,startup)
        run(0x1b9c8);assert 0x1bc48 not in trace;sap(False)
        assert g(0xffff18,2)==high|59 and g(0xffff1a,2)==high|(59 if low<=60 else 119)
        count('local_repair_boundaries')
    for code in (2,0x55,0x81,0x82,0x83,0x84,255):
        event(code,entry=0x10dbc);assert 0x1b9c8 in trace;count('whole_event_dispatch')
    for arrival in (False,True):
        base();p(0xffff14,0x025a,2);race=arrival;run(0x1b9c8)
        assert captured==[dict(live=0x835a if arrival else 0x5a,snapshot=0x025a)]
        assert g(0xff82c4)==2 and 0x1bc48 not in trace and not dtc;sap(False)
        sessions.append(dict(kind='modeled_irq_arrival',arrival=arrival,observation=captured.copy(),dispatched_status=2))
        count('irq_snapshot_race')
    base();states=[]
    for k in range(1,6):
        trace.clear();dtc.clear();p(0xffff14,0x825a,2);run(0x10dbc)
        assert 0x1bc48 in trace and dtc==[[0x24,8,1]];sap(True)
        assert g(0xff96a8,4)==(16 if k==5 else 0)
        states.append(dict(call=k,mask=g(0xff96a8,4),counter=g(0xff8886),startup=g(0xff84a2)))
    sessions.append(dict(kind='channel_event_dtc_commit',events=states));count('event_dtc_session')

    pairs=((0,0),(0,1),(1,0),(1,1),(0xffffffff,0xffffffff))
    for channel,word,ticks,gate in product(range(2,6),(0,0x8000,1,0x8001,32,0x8020,0x7fff,0xffff),pairs,(0,128)):
        base();old,now=ticks;slot=0xff829c+4*(channel-2);ad=0xff8274+2*channel
        p(ad,word,2);p(slot,old,4);p(0xff822c,now,4);p(0xff833b,gate);p(0xff829a,1000,2);p(0xfffe0a,65535,2)
        run(0x1964e,channel);reset=old==now and not gate
        assert (0x1bc48 in trace)==reset and (0x1b8d4 in trace)==reset;sap(reset)
        # Recovery itself can call the same helpers for other channels;
        # these call sites identify the selected handler's own transitions.
        assert (0x1968e in trace)==bool(word&32767 and not word&32768)
        assert (0x196c4 in trace)==(word==32768)
        assert (0x196dc in trace)==bool(word&32)
        assert g(slot,4)==now
        if not reset:
            expected=word|32768 if word&32767 else 0
            assert g(ad,2)==expected,(channel,word,g(ad,2),expected)
            assert g(0xfffe0a,2)==(65535&~(1<<channel) if word&32 else 65535)
            if word==32768:assert g(0xffff02+channel*16,2)==500
        count('channel_2_to_5_tick_grid')
    for channel in range(2,6):
        base();p(0xff822c,1234,4);events=[]
        for k in (1,2):
            trace.clear();run(0x1964e,channel)
            assert (0x1bc48 in trace)==(k==2)
            events.append(dict(call=k,stored_ticks=g(0xff829c+4*(channel-2),4),reset=0x1bc48 in trace))
        sessions.append(dict(kind='duplicate_tick_sequence',channel=channel,events=events));count('duplicate_tick_sequence')

    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in ins if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(ep.read_bytes()).hexdigest(),
        counts=counts,total_cases=sum(counts.values()),calls=calls,total_calls=sum(calls.values()),sessions=sessions,coverage=coverage,
        call_stubs=[],executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Synthetic RAM/capture registers and M68020 engine, not full CPU32/TPU or interrupt scheduling.',
                'TPU request completion modeled at185C4; one explicit IRQ-arrival experiment sets pending bit at1BA04.',
                'Status81..84 remain raw event codes; physical fault causes not established.',
                'Only nonzero/non-one event paths of10DBC tested; scheduler/normal capture paths remain open.',
                'Equal sampled ticks demonstrated, not a physical inactivity duration or mechanical timing claim.',
                'No firmware modification, ECU connection, flashing or physical actuator measurement.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:out[k] for k in ('status','counts','total_cases','total_calls','coverage')},indent=2))


if __name__=='__main__':main()
