"""Bounded Q28G SAP ramp reachability: stock tables, real initializer/controller/ramp.

The elapsed-counter slice is explicit; this is not execution of the whole callback
or a physical CPU32/TPU model. Synthetic voltage/freeze events are test inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h
from native_coolant_signals import interpolate

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES = (0x108c2, 0x2c118, 0x2b9b6, 0x2c336)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('rom', 'snapshot', 'tables', 'output'):
        ap.add_argument('--'+name, required=True, type=Path)
    a = ap.parse_args()
    rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    prior = json.loads(a.tables.read_bytes())
    assert prior['firmware_sha256'] == SHA
    tables = prior['tables']
    for t in tables:
        ad = int(t['descriptor'], 16)
        assert rom[ad:ad+len(bytes.fromhex(t['bytes']))].hex() == t['bytes']
    instructions = [json.loads(s) for s in (a.snapshot/'instructions.jsonl').read_text(encoding='utf-8').splitlines()]
    instructions = [r for r in instructions if int(r['function'], 16) in ENTRIES]
    for r in instructions:
        ad = int(r['address'], 16)
        assert rom[ad:ad+r['length']].hex() == r['bytes']
    a.output.with_name('q28g-ramp-reachability-evidence.json').write_bytes((json.dumps(dict(
        firmware_sha256=SHA, instructions=instructions, tables=tables,
        source_tables_sha256=hashlib.sha256(a.tables.read_bytes()).hexdigest()), indent=2)+'\n').encode('utf-8'))
    ts = {int(t['descriptor'],16):t for t in tables}
    bounds = {}
    # At most one ramp invocation per elapsed increment, starting at E=0.
    # Give the controller the conservative ability to reset F=128 every time.
    for word in range(65536):
        coarse = word >> 8
        target = interpolate(ts[0x9984], coarse)
        up = interpolate(ts[0x9996], coarse)
        start = interpolate(ts[0x9950], word)
        end = interpolate(ts[0x996a], word)
        if target <= 128:
            continue  # F starts at128; allowed normal resets keep that lower bound.
        n = max(0, end-max(1,start))
        bound = n*up
        minimum = target*256-256
        assert bound < minimum and bound < 32640
        rec = bounds.setdefault(coarse, dict(target=target, step=up, max_increments=0,
                                             max_accumulator=0, cap_minimum=minimum))
        if n > rec['max_increments']:
            rec.update(max_increments=n, max_accumulator=bound, witness_word=word)
    assert set(bounds) == set(range(90,109))

    m = h.Machine(rom)
    m.u.mem_map(0xfe6000,4096)
    seen, counts, sessions = set(), {}, []
    cap_hits = 0

    def p(ad,v,n=1):
        m.put(ad,v.to_bytes(n,'big'))

    def g(ad,n=1):
        return int.from_bytes(m.get(ad,n),'big')

    def hook(u,pc,size,data):
        nonlocal cap_hits
        seen.add(pc)
        if pc == 0x2c3fe:
            cap_hits += 1
        if pc == 0x254ce:
            raise AssertionError('Unexpected diagnostic call')
        if pc == 0x185c4:
            p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)

    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)

    def run(entry):
        m.run(entry)
        key = f'{entry:08x}'
        counts[key] = counts.get(key,0)+1

    def elapsed():
        before = g(0xff8254,2)
        frozen = g(0xff84a2) != 0
        old = m.u.reg_read(h.mc.UC_M68K_REG_A3)
        m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff8254)
        m.run(0x108da,0x108ea)
        m.u.reg_write(h.mc.UC_M68K_REG_A3,old)
        counts['elapsed_slice'] = counts.get('elapsed_slice',0)+1
        assert g(0xff8254,2) == (before if frozen else min(65535,before+1))

    def init(word):
        m.reset()
        m.put(0xfe6000,bytes(4096))
        for ad,v,n in ((0xff830a,word,2),(0xff8316,word>>8,1),
                       (0xffffe6,1000,2),(0xffffe4,1000,2),
                       (0xff8334,20,1),(0xff837c,50,1),(0xff8498,1,1)):
            p(ad,v,n)
        run(0x2c118)
        assert g(0xff891c,2)==0 and g(0xff8928)==128
        for t in tables:
            if t['descriptor']=='000099e2':
                continue  # Separate system-test initializer, not this initializer.
            assert g(t['output'],t['width'])==interpolate(t,g(t['input'],t['width']))

    words = sorted({(coarse<<8)|low for coarse in range(256) for low in (0,1,127,255)} | {23209})
    for word in words:
        init(word)

    # Real elapsed slice boundary behavior, including freeze and saturation.
    for counter in (0,1,3098,4100,65534,65535):
        for frozen in (0,1,255):
            p(0xff8254,counter,2)
            p(0xff84a2,frozen)
            elapsed()

    # Virtual dispatch grid from static20/98 periods. Whole scheduler/callbacks
    # are NOT executed. Both orders at coincident ticks, two input trajectories.
    for word in (23209,23296,27648):
        for cycling in (False,True):
            for controller_first in (False,True):
                init(word)
                old_hits=cap_hits
                peak=0
                control_count=0
                end=g(0xff892e,2)+200
                for tick in range(1,end*20+1):
                    actions=[]
                    if tick%20==0: actions.append('fast')
                    if tick%98==0: actions.append('control')
                    if controller_first: actions.reverse()
                    for action in actions:
                        if action=='fast':
                            elapsed()
                            run(0x2c336)
                        else:
                            control_count+=1
                            p(0xff832c,170 if cycling and control_count%2==0 else 0)
                            run(0x2b9b6)
                        peak=max(peak,g(0xff891c,2))
                assert cap_hits==old_hits and peak<=bounds[word>>8]['max_accumulator']
                sessions.append(dict(kind='progressing_counter',word=word,cycling=cycling,
                    controller_first=controller_first,elapsed=g(0xff8254,2),peak=peak,cap_hits=0))

    # Constructive synthetic witness: no writes to A/F/target/phase flags after
    # initializer. Freeze counter only after controller has started normally.
    for word,cycling in ((23209,False),(25600,False),(23209,True),(25600,True)):
        init(word)
        start=g(0xff892c,2)
        for tick in range(1,start*20):
            if tick%20==0:
                elapsed()
                run(0x2c336)
            if tick%98==0:
                run(0x2b9b6)
        assert g(0xff8254,2)==start-1 and g(0xff8926)&0x48==0x48
        elapsed()  # E=start; the first ramp invocation is below.
        p(0xff84a2,1)
        step=g(0xff8931)
        target=g(0xff8930)
        old_hits=cap_hits
        expected_calls=(target*256-256+step-1)//step
        assert g(0xff891c,2)==0
        for index in range(1,expected_calls+1):
            before=g(0xff891c,2)
            if cycling:
                p(0xff832c,170)
                run(0x2b9b6)
                assert g(0xff8928)==128 and g(0xff891c,2)==before
                p(0xff832c,0)
            run(0x2b9b6)
            assert g(0xff8926)&0x48==0x48 and g(0xff891c,2)==before
            elapsed()
            run(0x2c336)
            if not cycling:
                assert cap_hits==old_hits
            elif index<expected_calls:
                assert cap_hits==old_hits and g(0xff891c,2)==index*step
            else:
                assert cap_hits==old_hits+1 and g(0xff891c,2)==0 and g(0xff8928)==target
        assert g(0xff8254,2)==start
        if not cycling:
            assert g(0xff8928)>=target and g(0xff891c,2)<target*256-256
            sessions.append(dict(kind='frozen_without_cycling_control',word=word,elapsed=start,
                calls=expected_calls,accumulator=g(0xff891c,2),factor=g(0xff8928),cap_hits=0))
            continue
        run(0x2c336)
        assert g(0xff891c,2)==0 and g(0xff8928)==target
        sessions.append(dict(kind='synthetic_frozen_counter',word=word,elapsed=start,
            target=target,step=step,cycles=expected_calls,accumulator_before_cap=before,
            cap_comparison_value=before+step,accumulator_after=0,factor_after=target,cap_hits=1))

    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in instructions if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,arithmetic_words_checked=65536,
        initializer_cases=len(words),counter_boundary_cases=18,bounds=bounds,sessions=sessions,
        native_calls=counts,total_native_calls=sum(counts.values()),cap_hits=cap_hits,
        call_stubs=[],coverage=coverage,executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Fixed stock initialization; coherent temperature word/high byte; normal controller paths only.',
                'Progressing bound assumes one ramp call per counter increment and no external counter reset.',
                'Synthetic witnesses change input832C and freeze84A2; their physical reachability is unproved.',
                'Real108DA..108EA slice only, A3 supplied by harness; full108C2 and scheduler not executed.',
                'M68020 software harness, passive valve port, modeled TPU completion at185C4; no ECU access.'])
    out['evidence_sha256']=hashlib.sha256(a.output.with_name('q28g-ramp-reachability-evidence.json').read_bytes()).hexdigest()
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:v for k,v in out.items() if k not in ('executed_addresses','coverage','bounds')},indent=2))


if __name__=='__main__':
    main()
