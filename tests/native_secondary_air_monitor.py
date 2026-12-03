"""Stock Q28G SAP monitor, system-test result and fuel-ramp boundary research.

Offline native execution only. set_DTC is captured, not executed; no transport,
hardware, modified BIN, or persistent fault-memory behavior is simulated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h

if not __debug__:
    raise RuntimeError('Assertions required')
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
rom = a.rom.read_bytes()
sha = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(rom) == 262144 and hashlib.sha256(rom).hexdigest() == sha
counts, findings, dtc, pump_commands = {}, {}, [], []

def put(m, addr, value, size=1):
    m.put(addr, value.to_bytes(size, 'big'))

def get(m, addr, size=1):
    return int.from_bytes(m.get(addr, size), 'big')

def count(name):
    counts[name] = counts.get(name, 0) + 1

m = h.Machine(rom)
m.u.mem_map(0xfe6000, 0x1000)

def intercept(u, addr, size, user):
    if addr == 0x190b6:
        sp = u.reg_read(h.mc.UC_M68K_REG_A7)
        pump_commands.append(get(m, sp + 4, 4) & 255)
        ret = get(m, sp, 4)
        u.reg_write(h.mc.UC_M68K_REG_D0, 0)
        u.reg_write(h.mc.UC_M68K_REG_A7, sp + 4)
        u.reg_write(h.mc.UC_M68K_REG_PC, ret)
    if addr == 0x254ce:
        sp = u.reg_read(h.mc.UC_M68K_REG_A7)
        dtc.append([get(m, sp + offset, 4) for offset in (4, 8, 12)])
        ret = get(m, sp, 4)
        u.reg_write(h.mc.UC_M68K_REG_D0, 0)
        u.reg_write(h.mc.UC_M68K_REG_A7, sp + 4)
        u.reg_write(h.mc.UC_M68K_REG_PC, ret)

m.u.hook_add(h.uc.UC_HOOK_CODE, intercept)

def eligible():
    m.reset()
    dtc.clear()
    for addr, value, size in [
        (0xff8926, 0x40, 1), (0xff8654, 0x6000, 2),
        (0xff8254, 2000, 2), (0xff851e, 0, 2),
        (0xff8334, 20, 1), (0xff837c, 50, 1),
        (0xff8956, 0xffff, 2), (0xff8316, 100, 1),
        (0xff8322, 100, 1), (0xff88b0, 5, 1),
    ]:
        put(m, addr, value, size)

# Independent acceptance specification: strict lower/upper byte bounds.
for addr, low, high, low_reason, high_reason in [
    (0xff8334, 10, 28, 11, 12), (0xff837c, 30, 83, 13, 14)
]:
    for value in range(256):
        eligible()
        put(m, addr, value)
        m.run(0x2d142)
        valid = low < value < high
        assert get(m, 0xff8952) == int(valid), (hex(addr), value)
        assert get(m, 0xff8959) == (21 if valid else low_reason if value <= low else high_reason)
        assert not dtc
        count('all_raw_rpm_load_gate_values')

for addr, bound, reject in [(0xff8316, 89, 16), (0xff8322, 51, 17)]:
    for value in range(256):
        eligible()
        put(m, addr, value)
        m.run(0x2d142)
        assert get(m, 0xff8952) == int(value > bound)
        assert get(m, 0xff8959) == (21 if value > bound else reject)
        count('all_raw_coolant_iat_gate_values')

for value in range(256):
    eligible()
    put(m, 0xff851e, value << 8, 2)
    m.run(0x2d142)
    valid = value < 82 or value > 102
    assert get(m, 0xff8952) == int(valid)
    assert get(m, 0xff8959) == (21 if valid else 10)
    count('all_lambda_high_byte_gate_values')

for addr, values, valid, reject in [
    (0xff8654, [0, 23297, 23298, 23299, 65535], lambda v: v > 23298, 6),
    (0xff8254, [0, 1449, 1450, 1451, 2549, 2550, 2551, 65535], lambda v: 1450 < v < 2550, None),
    (0xff8372, [0, 999, 1000, 1001, 65535], lambda v: v < 1000, 15),
]:
    for value in values:
        eligible()
        if addr == 0xff8372:
            put(m, 0xff8956, 1000, 2)
        put(m, addr, value, 2)
        m.run(0x2d142)
        reason = reject if reject is not None else (7 if value <= 1450 else 8)
        assert get(m, 0xff8952) == int(valid(value))
        assert get(m, 0xff8959) == (21 if valid(value) else reason)
        count('word_gate_boundaries')

for addr, mask, reason in [(0xff8926, 0, 3), (0xff8734, 128, 19), (0xff84e5, 16, 22)]:
    eligible()
    put(m, addr, mask)
    m.run(0x2d142)
    assert get(m, 0xff8952) == 0 and get(m, 0xff8959) == reason
    count('state_inhibit_branches')

for addr, mask in [(0xff96a4, 0x15020ff), (0xff96a8, 0x5f060001)]:
    for bit in range(32):
        if mask & (1 << bit):
            eligible()
            put(m, addr, 1 << bit, 4)
            m.run(0x2d142)
            assert get(m, 0xff8952) == 0 and get(m, 0xff8959) == 4
            count('individual_inhibiting_fault_bits')

# End-to-end monitor sessions, including 20-call settling interval.
sessions = []
for signal, expect_pass, expected_calls in [(0, True, 120), (79, True, 120), (103, False, 220)]:
    for previous_fault in (False, True):
        eligible()
        put(m, 0xff851e, signal << 8, 2)
        put(m, 0xff963f, 32 if previous_fault else 0)
        for n in range(1, expected_calls + 1):
            m.run(0x2d142)
            assert bool(get(m, 0xff85ef) & 1) == (n == expected_calls)
            if n <= 20:
                assert get(m, 0xff8953) == 0
            count('monitor_session_step')
        assert get(m, 0xff8958) & 7 == (2 if expect_pass else 4)
        assert get(m, 0xff88b0) == 6 and get(m, 0xff88b1) == int(expect_pass)
        assert dtc == ([[0x33, 0, 1]] if expect_pass and previous_fault else [] if expect_pass else [[0x33, 8, 1]])
        sessions.append({'lambda_high_byte': signal, 'previous_fault': previous_fault,
                         'calls_to_completion': expected_calls, 'passed': expect_pass,
                         'dtc_calls': list(dtc)})
        for _ in range(3):
            before = list(dtc)
            m.run(0x2d142)
            assert dtc == before
            count('completed_monitor_no_repeat_dtc')
findings['monitor_sessions'] = sessions

# A healthy lean sample reaches the minimum on the last allowed sample: pass.
eligible()
put(m, 0xff8952, 20)
put(m, 0xff8953, 199)
put(m, 0xff8954, 99)
m.run(0x2d142)
assert get(m, 0xff88b1) == 1 and not dtc
count('last_sample_pass_precedence')

# System test bypasses time/RPM/load gates, but still requires readiness and sensors.
eligible()
for addr, value, size in [(0xff8929, 1, 1), (0xff892a, 1, 1), (0xff8498, 1, 1),
                          (0xff8654, 0, 2), (0xff8254, 0, 2),
                          (0xff8334, 0, 1), (0xff837c, 0, 1)]:
    put(m, addr, value, size)
m.run(0x2d142)
assert get(m, 0xff8952) == 1
count('system_test_gate_bypass')
put(m, 0xff8498, 0)
m.run(0x2d142)
assert get(m, 0xff8959) == 5
count('system_test_readiness_gate')

# Read-status callback consumes terminal states; repeated reads differ.
for state in range(256):
    m.reset()
    put(m, 0xff899c, 0xff9000, 4)
    put(m, 0xff88b0, state)
    put(m, 0xff88b1, 1)
    m.run(0x250cc)
    assert m.get(0xff9003, 2) == bytes([state, 1])
    assert get(m, 0xff88b0) == (5 if state in (6, 7) else state)
    assert get(m, 0xff88b1) == (0 if state in (6, 7) else 1)
    count('all_system_test_result_states')

# Fuel ramp-down: byte step, saturating word accumulator, Q7 neutral factor 128.
for accumulator in [0, 1, 127, 128, 255, 256, 32767, 65280, 65535]:
    for step in [0, 1, 127, 255]:
        m.reset()
        put(m, 0xff8926, 0x48)
        put(m, 0xff891c, accumulator, 2)
        put(m, 0xff8932, step)  # BYTE, not word as an older inferred type suggests.
        put(m, 0xff8933, 0xa5)  # Adjacent byte must not affect decrement.
        m.run(0x2c336)
        expected = max(0, accumulator - step)
        assert get(m, 0xff891c, 2) == expected
        assert get(m, 0xff8928) == (((expected + 128) >> 8) + 128) & 255
        count('fuel_ramp_down_boundaries')

# Exhaust all flag bytes: only pump-active + ramp-enabled without system-test runs.
for flags in range(256):
    m.reset()
    put(m, 0xff8926, flags)
    put(m, 0xff891c, 256, 2)
    put(m, 0xff8932, 1)
    put(m, 0xff8928, 129)
    m.run(0x2c336)
    active = flags & 0x48 == 0x48 and not flags & 0x20
    assert get(m, 0xff891c, 2) == (255 if active else 256)
    count('fuel_ramp_all_flag_combinations')

# Check the surprising native cap branch, independently of decompiler expression.
m.reset()
for addr, value, size in [(0xff8926, 0x48, 1), (0xff892e, 1000, 2),
                          (0xff8928, 128, 1), (0xff8930, 154, 1),
                          (0xff891c, 153 * 256, 2), (0xff8931, 1, 1)]:
    put(m, addr, value, size)
m.run(0x2c336)
assert get(m, 0xff8928) == 154 and get(m, 0xff891c, 2) == 0
count('fuel_ramp_cap_resets_accumulator')
findings['ramp_cap'] = 'Native cap branch sets factor to target, then subtracts equal bytes and clears accumulator; reachability under stock trajectories not established.'

def automatic_init():
    m.reset()
    pump_commands.clear()
    put(m, 0xff830a, 0x5000, 2)
    put(m, 0xff8316, 0x50)
    m.run(0x2c118)
    assert pump_commands == [0]
    pump_commands.clear()

for delta in (-1, 0, 1):
    automatic_init()
    start = get(m, 0xff8924, 2)
    put(m, 0xff8254, start + delta, 2)
    m.run(0x2b9b6)
    assert pump_commands == ([255] if delta == 1 else [])
    count('automatic_start_delay_boundaries')

for addr, bound in [(0xff8334, 145), (0xff837c, 196), (0xff8374, 50)]:
    for value in range(256):
        automatic_init()
        put(m, 0xff8254, 1000, 2)
        put(m, addr, value)
        m.run(0x2b9b6)
        assert pump_commands == ([255] if value < bound else []), (addr, value)
        count('automatic_start_all_rpm_load_airflow_bytes')

automatic_init()
put(m, 0xff8254, 1000, 2)
m.run(0x2b9b6)
assert pump_commands == [255] and get(m, 0xff89a6) & 1
assert get(m, 0xff8920, 2) == 20
for phase in range(1, 22):
    pump_commands.clear()
    m.run(0x2b9b6)
    assert bool(get(m, 0xff89a6) & 1) == (phase <= 20)
    assert get(m, 0xff8922, 2) == min(phase, 20)
    if phase == 21:
        assert pump_commands == [255] and get(m, 0xff8926) & 0x44 == 0x44
    count('normal_pump_before_delayed_valve_phase')
findings['valve_phase'] = 'Stock table bound 20: pump commanded on at start; valve off shadow persists for 20 following controller calls, opens on following call 21. No elapsed-time increment in this isolated phase test.'

for elapsed_delta in (0, 1):
    automatic_init()
    put(m, 0xff8254, get(m, 0xff891e, 2) + elapsed_delta, 2)
    m.run(0x2b9b6)
    assert pump_commands == ([255] if elapsed_delta == 0 else [0])
    count('automatic_maximum_elapsed_boundary')

automatic_init()
put(m, 0xff8929, 1)
put(m, 0xff892a, 1)
put(m, 0xff8934, 1199, 2)
m.run(0x2b9b6)
assert pump_commands == [255] and get(m, 0xff8934, 2) == 1200
assert get(m, 0xff8928) == 154
pump_commands.clear()
m.run(0x2b9b6)
assert pump_commands == [0] and get(m, 0xff8928) == 128
count('system_test_1200_call_timeout_boundary')

# The monitor can complete even when the shared DTC layer suppresses storage.
# Execute REAL set_DTC here on a separate machine without the interception hook.
assert rom[0xa9e4 + 0x33] == 0
dtc_machine = h.Machine(rom)
for prior_state in (0, 32, 128, 255):
    for fault_type in range(256):
        dtc_machine.reset()
        put(dtc_machine, 0xff8a40, 1)
        put(dtc_machine, 0xff963f, prior_state)
        put(dtc_machine, h.SP + 4, 0x33, 4)
        put(dtc_machine, h.SP + 8, fault_type, 4)
        put(dtc_machine, h.SP + 12, 1, 4)
        before = dtc_machine.get(0xff0000, 0x9b00)
        dtc_machine.run(0x254ce)
        assert dtc_machine.get(0xff0000, 0x9b00) == before
        count('real_dtc33_zero_enable_no_application_ram_change')
findings['plausibility_dtc_gate'] = {
    'address': '0000AA17', 'stock_raw': 0, 'internal_dtc_index': '33',
    'effect': 'Canonical BIN suppresses this DTC in shared set_DTC despite valid monitor windows; monitor outcome and system-test result still exist.',
    'provenance_limit': 'Canonical research BIN identity is verified; OEM originality or author intent is not established.'}

assert a.rom.read_bytes() == rom
out = {'status': 'PASS', 'canonical_rom_sha256': sha, 'cases': counts,
       'total': sum(counts.values()), 'findings': findings,
       'limits': ['Synthetic RAM inputs, original ROM only; not a complete engine or scheduler simulation.',
                  'Monitor sessions capture set_DTC arguments; separate real set_DTC early-return tests cover the zero gate only. Full persistence, MIL and readiness not validated.',
                  'Pump wrapper190B6 also intercepted; valve peripheral is passive memory, not an electrical output.',
                  'Raw sensor domains; no claim about physical sensing accuracy or emissions compliance.',
                  'System-test read callback verified; transport framing and connected vehicle not executed.']}
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
print('PASS', out['total'], 'stock monitor/status/fuel-ramp cases')
