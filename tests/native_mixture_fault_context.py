"""Bounded Q28G 01E05A execution: fault context, NOT the fuel correction loop."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'


def model(c, boundary):
    s, a, b = c['state'], c['a'], c['b']
    s = (s | 4) if c['faults'] and c['faults'][-1] == 0x8D else (s & ~4)
    if not s & 4:
        return (0, 0, 0), []
    if c['lambda_flags'] & 0xC0:
        s |= 2
    if not s & 1:
        a = max(c['input_a'] - 9, 0)
        b = max(c['input_b'] - ((51*c['input_b']+128)//256), 0)
        s = (s | 0x80) if c['coolant'] > boundary else (s & ~0x80)
        return (s | 1, a, b), []
    allow = (c['enable'] & 1 and not s & 2 and c['maximum_a'] >= a and c['maximum_b'] >= b
             and bool(s & 0x80) == (c['coolant'] > boundary) and c['dtc_flags'] & 0x20)
    return (s, a, b), [[0x29, 0, 1]] if allow else []


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    rom = args.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    m = h.Machine(rom); seen = set(); calls = []; counts = {}
    def hook(u, pc, size, data):
        if 0x1E05A <= pc < 0x1E1BC: seen.add(pc)
        if pc == 0x254CE:
            sp = u.reg_read(h.mc.UC_M68K_REG_A7)
            rd = lambda a: int.from_bytes(m.get(a, 4), 'big')
            calls.append([rd(sp+4), rd(sp+8), rd(sp+12)])
            u.reg_write(h.mc.UC_M68K_REG_D0, 0)
            u.reg_write(h.mc.UC_M68K_REG_PC, rd(sp))
            u.reg_write(h.mc.UC_M68K_REG_A7, sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE, hook)
    boundary = rom[0x85E2]
    defaults = dict(state=0, a=77, b=88, faults=[0x8D], lambda_flags=0,
                    input_a=50, input_b=100, coolant=boundary, enable=1,
                    maximum_a=255, maximum_b=255, dtc_flags=32)
    mapping = {'state':0xFF984B, 'a':0xFF9849, 'b':0xFF984A,
               'lambda_flags':0xFF8504, 'input_a':0xFF8334, 'input_b':0xFF837C,
               'coolant':0xFF8316, 'enable':0xFF84F6, 'maximum_a':0xFF875A,
               'maximum_b':0xFF875C, 'dtc_flags':0xFF9635}
    def case(group, **kwargs):
        c = dict(defaults, **kwargs); m.reset(); calls.clear()
        for key, addr in mapping.items(): m.put(addr, c[key])
        m.put(0xFF96BF, len(c['faults']))
        if c['faults']: m.put(0xFF96C0, bytes(c['faults']))
        before = bytearray(m.get(0xFF0000, 65536))
        expected, wanted_calls = model(c, boundary)
        m.run(0x1E05A)
        actual = tuple(m.get(a)[0] for a in (0xFF984B,0xFF9849,0xFF984A))
        assert actual == expected, (c, actual, expected)
        assert calls == wanted_calls, (c, calls, wanted_calls)
        for addr, value in zip((0xFF984B,0xFF9849,0xFF984A), expected): before[addr & 65535] = value
        after = bytearray(m.get(0xFF0000,65536))
        # Stack scratch is permitted; all other RAM/MMIO must match exactly.
        before[0x9B00:0x9C04] = after[0x9B00:0x9C04]
        assert before == after
        for reg in h.REGS[2:8]+h.REGS[10:14]:
            assert m.u.reg_read(reg) == h.REG_VALUES[h.REGS.index(reg)]
        counts[group] = counts.get(group,0)+1
    for last, state in product(range(256), (0,1,4,5,0x80,0xFF)):
        case('all_last_list_bytes', faults=[0x8D,last], state=state)
    for faults in ([], [0x8D], [0x8D,0], [0,0x8D], [0x8D]*255, [0x8D]*254+[0]):
        case('list_order_and_count_boundaries', faults=faults, state=5)
    for raw, other, coolant in product(range(256), (0,9,10,127,255), (boundary,boundary+1)):
        case('initialization_input_a_sweep', input_a=raw,input_b=other,coolant=coolant)
        case('initialization_input_b_sweep', input_a=other,input_b=raw,coolant=coolant)
    for state, flags, enable, maximum_a, maximum_b, coolant, dtc in product(
        (1,3,0x81,0x83), (0,0x40,0x80), (0,1), (76,77,78), (87,88,89),
        (boundary-1,boundary,boundary+1), (0,0x20)):
        case('conditional_dtc_clear_gates',state=state,lambda_flags=flags,enable=enable,
             maximum_a=maximum_a,maximum_b=maximum_b,coolant=coolant,dtc_flags=dtc)
    for state, flags in product(range(256), (0,0x40,0x80,0xC0)):
        case('preserved_and_latched_state_bits',state=state,lambda_flags=flags)
    result = dict(status='PASS', firmware_sha256=SHA, function='0001E05A',
        total_cases=sum(counts.values()), counts=counts, executed_addresses=[f'{a:08X}' for a in sorted(seen)],
        distinct_instructions=len(seen), coolant_boundary_raw=boundary,
        boundary_celsius=boundary*.75-48,
        full_nonstack_ram_compared=True, original_rom_unchanged=True,
        helper_stub='254CE records arguments and returns 0; DTC storage/debounce NOT executed.',
        conclusions=['List result depends on LAST entry: byte 8D, not an any-entry search.',
            'FF9849=max(FF8334-9,0); FF984A=FF837C-round(51*FF837C/256).',
            'The routine tracks fault-context state and conditionally calls DTC helper(29,0,1).',
            'It does not write the lambda integrator or injection demand in these full routine executions.'],
        limits=['Bounded M68020 subset harness, not full CPU32/engine/peripheral emulation.',
                'No physical ECU connection. No new complete lambda/adaptation proof.',
                'Upstream list ordering and full diagnostic helper behavior remain separate.'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f"PASS: {result['total_cases']} native cases; {len(seen)} distinct instructions")


if __name__ == '__main__': main()
