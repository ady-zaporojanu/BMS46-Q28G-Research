"""Canonical SAP readiness/reporting and real TPU-wrapper software tests.

No ECU I/O. Transport is captured. TPU service completion is injected explicitly;
the microengine, electrical pins and persistence across power loss are not modeled.
"""
import argparse
import hashlib
import itertools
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
counts, findings = {}, {}

def put(m, addr, value, width=1):
    m.put(addr, value.to_bytes(width, 'big'))

def get(m, addr, width=1):
    return int.from_bytes(m.get(addr, width), 'big')

def count(name):
    counts[name] = counts.get(name, 0) + 1

# Real monitor-history routine. Other monitor inputs zero isolate the SAP bit.
m = h.Machine(rom)
for incomplete, done, previous_done, failed, events in itertools.product(
        range(256), range(2), range(2), range(2), [0, 1, 2]):
    m.reset()
    for addr, value in [(0xff980e, incomplete), (0xff85ef, done),
                        (0xff85f0, previous_done), (0xff8958, failed << 2),
                        (0xff9820, events)]:
        put(m, addr, value)
    m.run(0x2aa36)
    expected_events = events
    expected_mask = incomplete
    if incomplete and done:
        if not previous_done and events < 2:
            expected_events += 1
        if not failed or expected_events == 2:
            expected_mask &= ~8
    assert get(m, 0xff9820) == expected_events
    assert get(m, 0xff980e) == expected_mask
    assert get(m, 0xff85f0) == (done if incomplete else previous_done)
    count('readiness_all_masks_and_valid_event_states')

# Two completion edges, not merely two calls and not necessarily two drive cycles.
m.reset()
put(m, 0xff980e, 0x69)
put(m, 0xff8958, 4)
timeline = []
for done, expected_events, expected_mask in [(1, 1, 0x69), (1, 1, 0x69),
                                            (0, 1, 0x69), (1, 2, 0x61)]:
    put(m, 0xff85ef, done)
    m.run(0x2aa36)
    assert get(m, 0xff9820) == expected_events and get(m, 0xff980e) == expected_mask
    timeline.append({'completion': done, 'events': expected_events, 'incomplete_mask': expected_mask})
    count('failed_completion_edge_sequence')
findings['readiness_failed_sequence'] = timeline

# The result latch is updated only on completion, preserving its prior value otherwise.
for done, score in itertools.product(range(2), range(256)):
    m.reset()
    put(m, 0xff85ef, done)
    put(m, 0xff8954, score)
    put(m, 0xff978e, 0xa5)
    m.run(0x251ce)  # Diagnostic timeout is zero; no timeout cleanup call.
    assert get(m, 0xff978e) == (score if done else 0xa5)
    count('all_saved_monitor_scores')

# Full response builders, substituting only final serial TX (not decoding routines).
tx = []
def capture_tx(u, addr, size, user):
    if addr != 0x373b8:
        return
    sp = u.reg_read(h.mc.UC_M68K_REG_A7)
    tx.append([get(m, sp+offset, 4) for offset in (4, 8)])
    u.reg_write(h.mc.UC_M68K_REG_D0, 0xff9200)
    ret = get(m, sp, 4)
    u.reg_write(h.mc.UC_M68K_REG_A7, sp+4)
    u.reg_write(h.mc.UC_M68K_REG_PC, ret)
m.u.hook_add(h.uc.UC_HOOK_CODE, capture_tx)

def request(pid):
    put(m, h.SP+4, 0xff9100, 4)
    put(m, h.SP+8, 0xff9200, 4)
    put(m, 0xff9104, pid)
    tx.clear()

for mask in range(256):
    m.reset()
    put(m, 0xff980e, mask)
    request(1)
    m.run(0x3605e)
    assert m.get(0xff9203, 6) == bytes([0x41, 1, 0, 7, 0x69, mask])
    assert tx == [[0, 6]]
    count('obd_pid01_all_readiness_bytes')

for flags in range(256):
    m.reset()
    put(m, 0xff8926, flags)
    request(0x12)
    m.run(0x3605e)
    assert m.get(0xff9203, 3) == bytes([0x41, 0x12, 1 if flags & 1 else 4])
    assert tx == [[0, 3]]
    count('obd_pid12_all_sap_flags')

for score in range(256):
    m.reset()
    put(m, 0xff978e, score)
    request(3)
    m.run(0x36950)
    assert m.get(0xff9203, 7) == bytes([0x46, 3, 0x81, 0, score, 0, 100])
    assert tx == [[0, 7]]
    count('obd_mode06_test03_all_scores')

# BMW digital status is software output shadow/TPU parameters, not pump feedback.
for flags, valve_off, equal in itertools.product(range(256), range(2), range(2)):
    m.reset()
    put(m, 0xff8998, 0xff9100, 4)
    put(m, 0xff899c, 0xff9200, 4)
    put(m, 0xff9103, 4)
    put(m, 0xff8926, flags)
    put(m, 0xff89a6, valve_off)
    put(m, 0xffffe6, 1000, 2)
    put(m, 0xffffe4, 1000 if equal else 0, 2)
    m.run(0x24830)
    assert get(m, 0xff9206) & 0x30 == ((0 if valve_off else 0x10) | (0 if equal else 0x20))
    assert bool(get(m, 0xff9207) & 2) == bool(flags & 1)
    count('bmw_digital_output_vs_session_flags')

# Real low-level wrapper, priority/service helpers and parameter arithmetic.
# Hardware service completion is injected only at the observed polling instruction.
tpu = h.Machine(rom)
requests = []
polls = 0
mask14 = 3 << 28

def finish_service(u, addr, size, user):
    global polls
    if addr == 0x185c4:
        polls += 1
        pending = get(tpu, 0xfffe18, 4)
        if pending & mask14:
            requests.append((pending & mask14) >> 28)
            put(tpu, 0xfffe18, pending & ~mask14, 4)

tpu.u.hook_add(h.uc.UC_HOOK_CODE, finish_service)
for blocked, period, argument in itertools.product(range(2), [0, 1, 1000, 65535], range(256)):
    tpu.reset()
    requests.clear()
    polls = 0
    put(tpu, 0xff8290, 0x8000 if blocked else 0, 2)
    put(tpu, 0xffffe6, period, 2)
    put(tpu, 0xffffe4, 0x5a5a, 2)
    put(tpu, 0xfffe18, 0x05555555, 4)
    put(tpu, 0xfffe1c, 0xaaaaaaaa, 4)
    put(tpu, h.SP+4, argument, 4)
    tpu.run(0x190b6)
    if blocked:
        assert get(tpu, 0xffffe4, 2) == 0x5a5a
        assert get(tpu, 0xfffe1c, 4) == 0xaaaaaaaa and not requests and polls == 0
    else:
        assert get(tpu, 0xffffe4, 2) == (period if argument == 0 else 0)
        assert get(tpu, 0xfffe1c, 4) == 0xaaaaaaaa & ~mask14
        assert requests == [2]
    assert get(tpu, 0xfffe18, 4) == 0x05555555
    assert get(tpu, 0xffffe6, 2) == period
    count('real_tpu14_wrapper_all_byte_commands')

# Explicit liveness boundary: passive registers without completion leave polling busy.
stall = h.Machine(rom)
put(stall, 0xffffe6, 1000, 2)
put(stall, h.SP, h.STOP, 4)
put(stall, h.SP+4, 255, 4)
stall.u.emu_start(0x190b6, h.STOP, count=2000)
pc = stall.u.reg_read(h.mc.UC_M68K_REG_PC)
assert pc in (0x185c4, 0x185ca, 0x185cc)
assert get(stall, 0xfffe18, 4) & mask14 == 2 << 28
findings['no_service_completion'] = {'instructions_budget': 2000, 'stopped_pc': f'{pc:08X}',
    'meaning': 'Still waiting at the TPU service loop; no timeout/physical completion proven.'}
count('no_tpu_completion_wait_boundary')

# Identify the controller voltage byte's native producers, without assuming a
# resistor-divider ratio for both ADC channels.
voltage = h.Machine(rom)
for left, right in itertools.product([0, 1, 127, 168, 169, 170, 171, 254, 255], repeat=2):
    for low_bits in (0, 255):
        voltage.reset()
        put(voltage, 0xfff3d2, (left << 8) | low_bits, 2)
        put(voltage, 0xfff3c6, (right << 8) | (255-low_bits), 2)
        voltage.run(0x17d98)
        assert get(voltage, 0xff832a) == left and get(voltage, 0xff832b) == right
        assert get(voltage, 0xff832c) == max(left, right)
        assert get(voltage, 0xff8310, 2) == max(left, right) << 8
        count('voltage_adc_max_producer_boundaries')

# FF8654 is a clamped learned word, not an elapsed timer. Execute isolated native
# producer slice with explicit incoming A4; surrounding adaptation unmodeled.
clamp = h.Machine(rom)
lower, upper = rom[0x85eb] << 8, rom[0x85ea] << 8
assert (lower, upper) == (23040, 36096)
values = set(range(0, 65536, 256)) | {65535}
for knot in [lower, upper, 23298]:
    values.update([knot-1, knot, knot+1])
for value in sorted(values):
    clamp.reset()
    clamp.u.reg_write(h.mc.UC_M68K_REG_A4, 0xff981a)
    put(clamp, 0xff981a, value, 2)
    clamp.run(0x2cf1e, 0x2cf64)
    assert get(clamp, 0xff8654, 2) == min(upper, max(lower, value))
    assert get(clamp, 0xff981a, 2) == value
    count('monitor_input_word_clamp_grid')
findings['monitor_input_word'] = {'address': '00FF8654', 'lower_raw': lower, 'upper_raw': upper,
    'monitor_requires_above': 23298, 'physical_unit': 'Not established by this audit'}

# Readiness reset via the actual broad adaptation routine is not SAP-monitor reset.
# With argument bit6 only, no unrelated helper is called; other adaptation RAM IS reset.
adapt = h.Machine(rom)
for done, failed, previous in itertools.product(range(2), range(2), range(2)):
    adapt.reset()
    for addr, value in [(0xff85ef, done), (0xff8958, failed << 2),
                        (0xff85f0, previous), (0xff9820, 2), (0xff978e, 99)]:
        put(adapt, addr, value)
    put(adapt, h.SP+4, 0x40, 4)
    put(adapt, h.SP+8, 0, 4)
    adapt.run(0x2dd0c)
    assert get(adapt, 0xff980e) == 0x69 and get(adapt, 0xff9820) == 0
    assert get(adapt, 0xff85ef) == done and get(adapt, 0xff8958) == failed << 2
    assert get(adapt, 0xff85f0) == previous and get(adapt, 0xff978e) == 99
    assert get(adapt, 0xff981a, 2) == 0x8000
    adapt.run(0x2aa36)
    assert get(adapt, 0xff980e) == (0x61 if done and not failed else 0x69)
    count('broad_adaptation_reset_vs_live_monitor_latch')

assert a.rom.read_bytes() == rom
out = {'status': 'PASS', 'canonical_rom_sha256': sha, 'cases': counts,
       'total': sum(counts.values()), 'findings': findings,
       'limits': ['Synthetic RAM/MMIO and intercepted final transport. No ECU I/O.',
                  'Real pump wrapper executed, but TPU microengine acknowledgement explicitly injected.',
                  'Readiness edge count is not a physical drive-cycle or persistence proof.',
                  'Canonical research image identity is verified; OEM originality is not established.']}
a.output.write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
print('PASS', out['total'], 'SAP integration cases')
