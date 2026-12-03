"""Exercise Q28G throttle-reference retention using original record/CRC routines.

Only the relocated flash programming entry is substituted by the shared fixture.
This tests in-memory records, not electrical flash/power-loss behavior.
"""
import argparse
import hashlib
import json
from pathlib import Path
import native_secondary_air_q28g_retention as r

BASE, LENGTH, REFERENCE = 0xff97a4, 0xa8, 0xff9802
OFFSET = REFERENCE - BASE


def write(m, cut=None):
    # Preserve the unrelated fields expected by the shared flash fixture.
    return r.write(m, [r.read(m, a, 1) for a in r.FIELDS], cut)


def word(m, value):
    m.put(REFERENCE, value.to_bytes(2, 'big'))


def payload(m, record):
    header = r.read(m, record + 0x10)
    return r.read(m, header + 4)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('rom', 'evidence', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    a = ap.parse_args()
    rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == r.SHA
    evidence = json.loads(a.evidence.read_text())
    assert evidence['firmware_sha256'] == r.SHA
    seen = set()
    counts = {}

    def machine(nvm=None, stock=False):
        m = r.h.Machine(rom) if stock else r.machine(rom, nvm)
        m.u.hook_add(r.h.uc.UC_HOOK_CODE,
                    lambda u, pc, size, data: seen.add(pc), begin=0x2d990, end=0x2f9ff)
        m.u.hook_add(r.h.uc.UC_HOOK_CODE,
                    lambda u, pc, size, data: seen.add(pc), begin=0x1478a, end=0x147c0)
        return m

    stock = machine(stock=True)
    canonical = r.restored(stock)
    assert canonical['primary'] == '00004D5C'
    assert payload(stock, 0x4d5c) == 0x4f3c
    assert stock.get(BASE, LENGTH) == rom[0x4f3c:0x4fe4]
    canonical_word = r.read(stock, REFERENCE, 2)
    assert canonical_word == int.from_bytes(rom[0x4f9a:0x4f9c], 'big')
    counts['canonical_restore'] = 1

    blank = machine()
    blank_result = r.restored(blank)
    assert r.read(blank, REFERENCE, 2) == 12800
    counts['erased_store_defaults'] = 1

    # Both bytes and the complete adaptation block must survive, including
    # values outside the learning clamp. Persistence itself must not clamp.
    values = sorted(set([0, 1, 0xff, 0x100, 0x8ff, 0x900, 0x31ff,
                         0x3200, 0x3201, 0x7fff, 0x8000, 0xfd00, 0xffff]
                        + [1 << bit for bit in range(16)]))
    cycles = []
    for index, value in enumerate(values):
        m = machine()
        m.put(BASE, bytes((i * 37 + index * 19) & 255 for i in range(LENGTH)))
        word(m, value)
        expected = m.get(BASE, LENGTH)
        calls = write(m)
        restored = r.restored(m)
        assert m.get(BASE, LENGTH) == expected, value
        record = int(restored['primary'], 16)
        address = payload(m, record) + OFFSET
        assert address == record + 0x23e
        assert m.get(address, 2) == value.to_bytes(2, 'big')
        assert m.get(0, 0x4000) == rom[:0x4000]
        assert m.get(0x8000, 0x38000) == rom[0x8000:]
        cycles.append(dict(value=value, record=restored['primary'],
                           stored_address=f'{address:08X}', program_calls=len(calls)))
    counts['full_block_roundtrip'] = len(cycles)

    seed = machine()
    seed.put(BASE, bytes((i * 29 + 7) & 255 for i in range(LENGTH)))
    word(seed, 0x1234)
    old_block = seed.get(BASE, LENGTH)
    write(seed)
    saved = seed.get(0x4000, 0x4000)
    probe = machine(saved)
    r.restored(probe)
    probe.put(BASE, bytes((i * 13 + 101) & 255 for i in range(LENGTH)))
    word(probe, 0x2abc)
    new_block = probe.get(BASE, LENGTH)
    calls = write(probe)
    complete = probe.get(0x4000, 0x4000)
    newest = r.restored(probe)
    primary = int(newest['primary'], 16)
    secondary = int(newest['secondary'], 16)
    assert (primary, secondary) == (0x42ac, 0x4000)
    assert probe.get(BASE, LENGTH) == new_block
    counts['successive_record_restore'] = 1

    interruptions = []
    for cut in range(1, len(calls) + 1):
        m = machine(saved)
        r.restored(m)
        m.put(BASE, new_block)
        write(m, cut)
        result = r.restored(m)
        restored_block = m.get(BASE, LENGTH)
        assert restored_block in (old_block, new_block)
        interruptions.append(dict(after_program_call=cut,
                                  selected='old' if restored_block == old_block else 'new',
                                  reference=r.read(m, REFERENCE, 2), **result))
    counts['complete_program_call_boundaries'] = len(interruptions)

    corruption = []
    new_address = payload(probe, primary) + OFFSET
    old_address = payload(probe, secondary) + OFFSET
    for bit in range(16):
        m = machine(complete)
        address = new_address + bit // 8
        m.put(address, m.get(address)[0] ^ (1 << (bit % 8)))
        result = r.restored(m)
        assert m.get(BASE, LENGTH) == old_block
        corruption.append(dict(bit=bit, address=f'{address:08X}',
                               reference=r.read(m, REFERENCE, 2), **result))
    counts['new_reference_single_bit_corruption'] = 16
    both = machine(complete)
    for address in (old_address, new_address):
        both.put(address, both.get(address)[0] ^ 0x80)
    both_result = r.restored(both)
    assert r.read(both, REFERENCE, 2) == 12800
    counts['both_adaptation_blocks_invalid'] = 1

    # Existing retained data -> actual group-5 reset -> new record -> reload.
    reset = machine(complete)
    r.restored(reset)
    reset.put(r.h.SP + 4, (0x20).to_bytes(4, 'big'))
    reset.put(r.h.SP + 8, bytes(4))
    r.run(reset, 0x2dd0c)
    assert r.read(reset, REFERENCE, 2) == 12800
    write(reset)
    r.restored(reset)
    assert r.read(reset, REFERENCE, 2) == 12800
    counts['selected_reset_then_persist'] = 1

    assert hashlib.sha256(a.rom.read_bytes()).hexdigest() == r.SHA
    out = dict(status='PASS', firmware_sha256=r.SHA,
               evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
               counts=counts, total_cases=sum(counts.values()),
               canonical_restore=dict(**canonical, reference=canonical_word,
                                      payload='00004F3C', reference_address='00004F9A'),
               erased_store_restore=blank_result, roundtrips=cycles,
               second_record_program_calls=calls, interruption_boundaries=interruptions,
               corruption_probes=corruption, both_blocks_invalid=both_result,
               executed_addresses=[f'{x:08X}' for x in sorted(seen)],
               limits=[
                   'Only relocated FF8000 flash entry is substituted; record discovery, CRC, block copy and defaults execute original instructions.',
                   'Flash model supports program operation 2 with bitwise AND and success status only. No erase, timing or electrical failure validation.',
                   'Interruptions occur after complete program calls, not at arbitrary instructions or partially programmed bits.',
                   'Scratch NVM 4000..7FFF changes; input firmware file and code/calibration remain unchanged.',
                   'This demonstrates data retention paths, not when the real scheduler requests a write.',
                   'No physical ECU access. No edited firmware image is generated.'])
    a.output.write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status=out['status'], counts=counts, total_cases=out['total_cases'],
                         canonical_reference=canonical_word), indent=2))


if __name__ == '__main__':
    main()
