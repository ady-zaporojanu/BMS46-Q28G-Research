"""Q28G original watchdog producers, selected CH0 paths and countdown integration."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES=(0x1a820,0x1b3e6,0x1b636,0x1b6c8,0x1bc48,0x17c92,0x11842)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(x) for x in (a.snapshot/f).read_text(encoding='utf-8').splitlines()]
    ins=[r for r in rows('instructions.jsonl') if int(r['function'],16) in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    refs=[r for r in rows('all_references.jsonl') if r['to'] in ('00ff8360','00ff82d8','00ff833b')]
    sites={r['from'] for r in refs}
    ref_ins=[r for r in rows('instructions.jsonl') if r['address'] in sites]
    ep=a.output.with_name('q28g-watchdog-reload-evidence.json')
    ep.write_bytes((json.dumps(dict(firmware_sha256=SHA,instructions=ins,references=refs,reference_instructions=ref_ins,
        reference_scope='Explicit static references including register-derived references. Bulk clears and arbitrary computed aliases are not an exhaustive write inventory.',
        functions=[dict(address=r['address'],name=r['current_name'],callers=r['callers'],callees=r['callees']) for r in rows('functions.jsonl') if int(r['address'],16) in ENTRIES]),indent=2)+'\n').encode('utf-8'))
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
    seen=set();trace=[];calls={};counts={};sessions=[];reloads=[];low_speed_inputs=[]
    def p(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x1bc48,0x1b3e6,0x1a8c4,0x1a9bc,0x1b61c):trace.append(pc)
        if pc==0x1b5f2:low_speed_inputs.append((g(0xff8334),g(0xff8359),g(0xff84a2)))
        if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry):
        m.run(entry);key=f'{entry:08x}';calls[key]=calls.get(key,0)+1
    def count(group):counts[group]=counts.get(group,0)+1
    def base():
        m.reset();m.put(0xfe6000,bytes(4096));trace.clear();low_speed_inputs.clear()
        p(0xff891c,33760,2);p(0xff8928,143);p(0xff8926,0x5f);p(0xff8254,3098,2)
        p(0xffffe6,1000,2)
    def sap_reset():
        assert g(0xff891c,2)==0 and g(0xff8928)==128 and g(0xff8926)&127==0
        assert g(0xff8254,2)==3098

    # First entry saves a timestamp, without reloading8360. Next entry uses
    # unsigned 32-bit timestamp difference *250. Following entries use capture*2.
    for flags,timer,now in product((0x80,0x82),(0,1,120,255),(0,1,0xffffffff)):
        base();p(0xff833b,flags);p(0xff8360,timer);p(0xff822c,now,4);p(0xff8276,0xffff,2)
        run(0x1b3e6)
        assert g(0xff833b)==flags|32 and g(0xff8360)==timer and g(0xff8366,4)==now
        assert not g(0xff8276,2)&64 and 0x1bc48 not in trace
        count('first_timestamp_stage')

    deltas=(0,1,8,9,524,525,2097,2098,0x1000000,0xffffffff)
    for prior,delta,established in product((0,0xfffffff0),deltas,(False,True)):
        base();p(0xff833b,0xe0 if established else 0xa0);p(0xff84a2,1)
        p(0xff8366,prior,4);p(0xff822c,(prior+delta)&0xffffffff,4)
        period=(delta*250)&0xffffffff
        run(0x1b3e6)
        assert g(0xff8362,4)==period and g(0xff8366,4)==(prior+delta)&0xffffffff
        assert g(0xff8360)==((period>>11)+4)&255
        assert (0x1bc48 in trace)==(established and period>0x1ffff)
        if 0x1bc48 in trace:sap_reset()
        count('timestamp_period_reload')

    # All 256 possible reload bytes and their neighbouring capture values,
    # plus 32-bit wrap and firmware's 0x1ffff period comparison boundary.
    captures=sorted({0,1,65535,65536,0x7fffffff,0x80000000,0xffffffff}|
                    {max(0,(i<<10)+off) for i in range(256) for off in (-1,0,1)})
    for capture,established in product(captures,(False,True)):
        base();p(0xff833b,0xf0 if established else 0xb0);p(0xff84a2,1)
        p(0xffff08,capture>>16,2);p(0xffff0a,capture&65535,2)
        period=(capture*2)&0xffffffff
        run(0x1b3e6)
        assert g(0xff8362,4)==period and g(0xff8360)==((period>>11)+4)&255
        assert g(0xffff08,2)==0
        assert (0x1bc48 in trace)==(established and period>0x1ffff)
        if 0x1bc48 in trace:sap_reset()
        count('capture_reload_boundaries')
        if capture in (65535,65536,258048,0x80000000):
            reloads.append(dict(capture=capture,established=established,period=period,reload=g(0xff8360),reset=0x1bc48 in trace))

    # Upper-status/established path immediately leaves the special state;
    # startup state blocks that exit. No counter refresh in the exit branch.
    for high,established,startup in product((0x1d00,0x1e00,0xff00),(False,True),(0,1,16)):
        base();p(0xff833b,0xc0 if established else 0x80);p(0xff84a2,startup)
        p(0xffff18,high,2);p(0xff8360,73)
        run(0x1b3e6)
        exit_path=high>=0x1e00 and established and startup==0
        assert (0x1bc48 in trace)==exit_path and g(0xff8360)==73
        assert g(0xff833b)==(1 if exit_path else (0xe0 if established else 0xa0))
        if exit_path:sap_reset()
        count('status_exit_gate')

    # Qualification window and speed/deceleration branch after actual1A44A.
    # Expected reset uses the states actually produced by that speed routine.
    for capture,previous_speed,startup,window,inputbit in product((32767,65535),(0,6000),(0,1),(55,56,60,61),(0,1)):
        base();p(0xff833b,0xf0);p(0xff84a2,startup);p(0xffff0a,capture,2)
        p(0xffff12,window,2);p(0xffff00,inputbit,2);p(0xff835c,previous_speed,2)
        p(0xff8352,65535,2);p(0xff8354,1,2) # ring indices5/6 summed by1A44A
        run(0x1b3e6)
        reset=0x1bc48 in trace
        assert len(low_speed_inputs)==1
        speed,slope,state=low_speed_inputs[0]
        assert reset==(speed<7 and slope>=128 and state==0)
        if reset:sap_reset();assert g(0xff833b)==0
        else:assert bool(g(0xff833b)&2)==(56<=window<=60)
        assert g(0xff8360)==(((capture*2)>>11)+4)&255
        count('qualification_and_low_speed_paths')

    # Initial CH0 entry: actual battery high-byte producer, strict > ROM85C3,
    # full recovery before fixed120 reload, followed by actual1B3E6 first stage.
    assert rom[0x85c3]==63
    for voltage,mode,permit in product((0,62,63,64,255),(0,16),(0,128)):
        base();p(0xff96a8,mode,4);p(0xff980c,permit);p(0xfff3d2,voltage<<8,2)
        p(0xff8276,96,2);p(0xff8360,17)
        run(0x1a820)
        enters=bool(mode and permit and voltage>63)
        assert (0x1a8c4 in trace)==enters and (0x1bc48 in trace)==enters
        assert g(0xff8360)==(120 if enters else 17)
        assert g(0xff833b)==(0xa0 if enters else 0)
        if enters:
            sap_reset();assert trace.index(0x1bc48)<trace.index(0x1a8c4)<trace.index(0x1b3e6)
        count('ch0_entry_voltage_gate')

    # Existing special mode exits when request bit4 clears AND all four
    # channel6..9 records have bit15 set. Whole CH0 path, no register patches.
    for mask,request in product(range(16),(0,16)):
        base();p(0xff833b,128);p(0xff96a8,request,4);p(0xff8276,96,2)
        for channel in range(4):p(0xff8280+2*channel,0x8000 if mask&(1<<channel) else 0,2)
        run(0x1a820);exits=request==0 and mask==15
        assert (0x1bc48 in trace)==exits and g(0xff833b)==(0 if exits else 0xa0)
        if exits:sap_reset()
        count('ch0_existing_mode_exit')

    # Integrate producer then watchdog, without reloading during countdown.
    for capture in (0,1023,1024,65535):
        base();p(0xff833b,0xf0);p(0xff84a2,1);p(0xffff0a,capture,2)
        run(0x1b3e6);n=g(0xff8360);assert 0x1bc48 not in trace
        trace.clear()
        for _ in range(n):run(0x1b636);assert 0x1bc48 not in trace
        run(0x1b636);assert trace.count(0x1bc48)==1;sap_reset()
        sessions.append(dict(kind='capture_then_expiry',capture=capture,reload=n,watchdog_calls=n+1))
        count('producer_watchdog_session')
    base();p(0xff96a8,16,4);p(0xff980c,128);p(0xfff3d2,64<<8,2);p(0xff8276,96,2)
    run(0x1a820);assert g(0xff8360)==120;trace.clear()
    for _ in range(120):run(0x1b636);assert 0x1bc48 not in trace
    run(0x1b636);assert trace.count(0x1bc48)==1;sap_reset()
    sessions.append(dict(kind='ch0_fixed120_then_expiry',watchdog_calls=121));count('producer_watchdog_session')

    # Repeated real producer callbacks refresh the counter and prevent expiry
    # in this explicit ordering. This is not an assertion about IRQ timing.
    base();p(0xff833b,0xf0);p(0xff84a2,1)
    for _ in range(300):
        p(0xffff0a,1024,2);p(0xffff18,0,2);run(0x1b3e6)
        assert g(0xff8360)==5;run(0x1b636);assert g(0xff8360)==4
        assert 0x1bc48 not in trace
    sessions.append(dict(kind='refresh_before_each_tick',iterations=300,remaining=4,resets=0));count('producer_watchdog_session')

    # Actual CH1 setup loads255 but sets the watchdog-inhibit bit6 too.
    # Actual dispatcher (FFFF13=0, normal mode/priorities) releases that inhibit.
    base();run(0x1b6c8);assert g(0xff82d8)==255 and g(0xff8276,2)&64
    run(0x1b636);assert g(0xff82d8)==255 and 0x1bc48 not in trace
    p(0xffff13,0);run(0x1b7d6);assert not g(0xff8276,2)&64
    for _ in range(255):run(0x1b636);assert 0x1bc48 not in trace
    run(0x1b636);assert trace.count(0x1bc48)==1;sap_reset()
    sessions.append(dict(kind='ch1_setup_dispatch_expiry',reload=255,inhibited_tick=True,enabled_watchdog_calls=256));count('producer_watchdog_session')

    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in ins if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    assert all(not r['missing'] for r in coverage if int(r['function'],16) in (0x1b3e6,0x1b636,0x17c92,0x11842))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(ep.read_bytes()).hexdigest(),
        counts=counts,total_cases=sum(counts.values()),calls=calls,total_calls=sum(calls.values()),
        reload_examples=reloads,sessions=sessions,coverage=coverage,call_stubs=[],
        executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Selected whole-routine invocations and actual callees; CH0 and1B3E6 have incomplete path coverage.',
                'Only selected TPU request bits acknowledged at185C4; registers and ports are passive memory.',
                'Synthetic register/RAM inputs; CPU M68020, not physical CPU32/TPU. No real IRQ scheduling.',
                'Counts are callback invocations, not milliseconds. No ECU access or firmware changes.',
                'Boot-region writers recorded separately; overlapping RAM addresses do not imply same variable lifetime.',
                'Remaining CH0 entry path1A976 and runtime channel event sequences are not fully covered.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:v for k,v in out.items() if k not in ('executed_addresses','coverage')},indent=2))


if __name__=='__main__':main()
