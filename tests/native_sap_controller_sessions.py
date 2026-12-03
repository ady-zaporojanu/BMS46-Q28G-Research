"""Bounded Q28G request/controller/monitor sessions; real callees, modeled TPU completion."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ROUTES = {'start': 0x252da, 'stop': 0x2537c, 'read': 0x2541e, 'controller': 0x2b9b6, 'monitor': 0x2d142}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('rom', 'snapshot', 'output'):
        ap.add_argument('--' + key, type=Path, required=True)
    a = ap.parse_args()
    rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA and rom[0xaa17] == 0
    instructions = [json.loads(l) for l in (a.snapshot / 'instructions.jsonl').read_text().splitlines()]
    for r in instructions:
        ad = int(r['address'], 16)
        assert rom[ad:ad+r['length']].hex() == r['bytes']
    m = h.Machine(rom)
    m.u.mem_map(0xfe6000, 4096)
    seen, counts, sessions = set(), {}, []
    pump, dtc = [], []
    ack = True

    def p(ad, value, width=1):
        m.put(ad, value.to_bytes(width, 'big'))

    def g(ad, width=1):
        return int.from_bytes(m.get(ad, width), 'big')

    def hook(u, pc, size, data):
        seen.add(pc)
        if pc == 0x190b6:
            sp = u.reg_read(h.mc.UC_M68K_REG_A7)
            pump.append(g(sp+4, 4))
        if pc == 0x254ce:
            sp = u.reg_read(h.mc.UC_M68K_REG_A7)
            dtc.append([g(sp+i, 4) for i in (4, 8, 12)])
        if ack and pc == 0x185c4:
            mask = u.reg_read(h.mc.UC_M68K_REG_D2)
            p(0xfffe18, g(0xfffe18, 4) & ~mask, 4)

    m.u.hook_add(h.uc.UC_HOOK_CODE, hook)

    def run(name):
        pump.clear()
        m.run(ROUTES[name])
        counts[name] = counts.get(name, 0) + 1
        assert g(0xfe60ef) == g(0xff89a6)
        return list(pump)

    def state():
        return dict(state=g(0xff88b0), result=g(0xff88b1), request=[g(0xff8929), g(0xff892a)],
                    flags=g(0xff8926), factor=g(0xff8928), count=g(0xff8934, 2),
                    samples=g(0xff8953), qualifying=g(0xff8954), settled=g(0xff8952),
                    valve_shadow=g(0xff89a6), pump_parameter=g(0xffffe4, 2),
                    done=bool(g(0xff85ef)&1))

    def init(elapsed=0, lam=0, prior=0):
        m.reset()
        m.put(0xfe6000, bytes(4096))
        dtc.clear()
        for ad, val, width in ((0xff8998, 0xff9000, 4), (0xff899c, 0xff9100, 4),
                              (0xff9003, 2, 1), (0xff8a40, 1, 1), (0xff88b0, 5, 1),
                              (0xff88b1, 0xa5, 1), (0xff830a, 0x6000, 2),
                              (0xff8654, 0x6000, 2), (0xff8316, 100, 1), (0xff8322, 100, 1),
                              (0xff8334, 20, 1), (0xff837c, 50, 1), (0xff8498, 1, 1),
                              (0xff8254, elapsed, 2), (0xff851e, lam << 8, 2),
                              (0xff963f, prior, 1), (0xffffe6, 1000, 2)):
            p(ad, val, width)
        assert run('start') == [0] and g(0xff9103) == 0
        assert state()['request'] == [1, 1] and g(0xff88b0) == 0
        assert g(0xff88b1) == 0xa5 and g(0xffffe4, 2) == 1000

    def active():
        assert g(0xffffe4, 2) == 0 and g(0xff89a6)&1 == 0
        assert g(0xff8926)&0x66 == 0x66 and g(0xff8928) == 154

    def cleanup(elapsed):
        commands = run('controller')
        # Cleanup falls through to normal automatic control in the SAME invocation.
        expected = [0, 255] if elapsed == 2000 else [0, 0] if elapsed == 7000 else [0]
        assert commands == expected, (elapsed, commands)
        assert g(0xff89a6)&1 and g(0xffffe4, 2) == (0 if elapsed == 2000 else 1000)
        assert g(0xff8928) == 128 and not g(0xff8926)&0x20
        return commands

    for lam, prior, elapsed, monitor_ratio in product((0, 79, 80, 81, 103, 255), (0, 32), (0, 2000, 7000), (1, 2)):
        init(elapsed, lam, prior)
        expected_pass = lam < 80
        limit = 120 if expected_pass else 220
        for tick in range(1, limit+1):
            if (tick-1) % monitor_ratio == 0:
                assert run('controller') == [255]
                active()
            assert run('monitor') == []
            sampled = max(0, tick-20)
            assert g(0xff8953) == sampled and g(0xff8954) == (sampled if expected_pass else 0)
            assert bool(g(0xff85ef)&1) == (tick == limit)
        terminal = state()
        assert terminal['state'] == 6 and terminal['result'] == int(expected_pass)
        assert terminal['request'] == [0, 0]
        active()  # Monitor changes requests; it does not itself drive outputs off.
        assert dtc == ([[0x33, 0 if expected_pass else 8, 1]] if prior or not expected_pass else [])
        assert g(0xff963f) == prior  # Real set_DTC returns at the canonical zero enable gate.
        before = state()
        assert run('read') == [] and [g(0xff9103), g(0xff9104)] == [6, int(expected_pass)]
        assert state()['request'] == [0, 0]
        assert state()['pump_parameter'] == before['pump_parameter'] and state()['valve_shadow'] == before['valve_shadow']
        commands = cleanup(elapsed)
        assert run('read') == [] and [g(0xff9103), g(0xff9104)] == [5, 0]
        sessions.append(dict(kind='result', lambda_high=lam, prior_dtc=prior, elapsed=elapsed,
                             monitor_per_controller=monitor_ratio, monitor_calls=limit,
                             terminal=terminal, cleanup_commands=commands, dtc_calls=list(dtc)))

    for phase, elapsed in product((0, 1, 21, 1199), (0, 2000, 7000)):
        init(elapsed)
        for _ in range(phase):
            assert run('controller') == [255]
        before = state()
        assert run('stop') == [] and g(0xff9103) == 0
        assert state()['request'] == [0, 0] and [g(0xff88b0), g(0xff88b1)] == [5, 0]
        assert state()['pump_parameter'] == before['pump_parameter'] and state()['valve_shadow'] == before['valve_shadow']
        if phase:
            commands = cleanup(elapsed)
        else:
            commands = run('controller')
            assert commands == ([255] if elapsed == 2000 else [0] if elapsed == 7000 else [])
        sessions.append(dict(kind='stop', controller_calls_before_stop=phase, elapsed=elapsed, cleanup_commands=commands))

    # Timeout cannot be inferred to switch outputs off at the instant state7 appears.
    for elapsed in (0, 2000, 7000):
        init(elapsed, 90)
        for tick in range(1, 1201):
            assert run('controller') == [255]
            active()
            assert run('monitor') == []
            assert g(0xff8953) == 0 and not g(0xff85ef)&1
            assert g(0xff88b0) == (7 if tick == 1200 else 0)
        timed_out = state()
        assert run('read') == [] and [g(0xff9103), g(0xff9104)] == [7, 0]
        assert state()['request'] == [1, 1]
        active()
        assert run('controller') == [0]
        assert g(0xffffe4, 2) == 1000 and g(0xff89a6)&1 and g(0xff8928) == 128
        assert state()['request'] == [1, 1] and g(0xff8934, 2) == 1200
        assert run('controller') == [0]  # Still in the timeout branch, not normal control.
        assert run('stop') == [] and state()['request'] == [0, 0]
        sessions.append(dict(kind='timeout', elapsed=elapsed, terminal=timed_out))

    # Existing diagnostic override gates precede both system-test and cleanup branches.
    for override in (0x400, 0x800, 0xc00):
        init()
        assert run('controller') == [255]
        before = state()
        p(0xff885a, override, 2)
        assert run('stop') == []
        assert run('controller') == []
        # Diagnostic reason1 (existing test bit) precedes override reason5.
        assert g(0xff8936) == 1 and g(0xff8926) == before['flags']
        assert state()['pump_parameter'] == before['pump_parameter'] and state()['valve_shadow'] == before['valve_shadow']
        p(0xff885a, 0, 2)
        cleanup(0)
        sessions.append(dict(kind='stop_under_override', override=override))

    init()
    ack = False
    m.u.reg_write(h.mc.UC_M68K_REG_A7, h.SP)
    p(h.SP, h.STOP, 4)
    m.u.emu_start(ROUTES['controller'], h.STOP, count=2000)
    pc = m.u.reg_read(h.mc.UC_M68K_REG_PC)
    assert pc in (0x185c4, 0x185ca, 0x185cc)
    assert g(0xff8934, 2) == 1 and g(0xff89a6)&1 and g(0xff8926) == 0x20
    negative = dict(stopped_pc=f'{pc:08x}', instructions_budget=2000,
                    count_committed=1, test_flag_set=True, valve_still_off_shadow=True)
    coverage = []
    for entry in (0x2b9b6, 0x2d142, 0x254ce):
        subset = [r for r in instructions if int(r['function'], 16) == entry]
        missing = [r['address'] for r in subset if int(r['address'], 16) not in seen]
        coverage.append(dict(function=f'{entry:08x}', instructions=len(subset),
                             executed=len(subset)-len(missing), missing=missing))
    assert m.get(0, len(rom)) == rom and a.rom.read_bytes() == rom
    output = dict(status='PASS', firmware_sha256=SHA, session_count=len(sessions),
                  completed_calls=sum(counts.values()), calls=counts, sessions=sessions,
                  negative_control=negative, call_stubs=[], coverage=coverage,
                  executed_addresses=[f'{x:08x}' for x in sorted(seen)],
                  limits=['Synthetic RAM and explicit call order; no real scheduler or producer execution.',
                          'TPU acknowledgement at185C4 is modeled; FE60EF is passive memory, not a physical valve.',
                          'Selected session trajectories, not full controller/monitor branch coverage.',
                          'Canonical AA17=0: real DTC early return only; no persistence/MIL proof.',
                          'No ECU access, firmware patch or physical timing inference.'])
    a.output.write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:output[k] for k in ('status', 'session_count', 'completed_calls', 'calls', 'negative_control')}, indent=2))


if __name__ == '__main__':
    main()
