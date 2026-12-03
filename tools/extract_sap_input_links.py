"""Collect exact-Q28G SAP input producers, consumers and prior unit evidence."""
import argparse
import hashlib
import json
from pathlib import Path

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES = (0x17c92, 0x17cb4, 0x17d42, 0x17d98, 0x1786e, 0x17bb0, 0x17f0e,
           0x15abc, 0x1d9ce, 0x1a5fe, 0x2b9b6, 0x2d142, 0x1096e, 0x10b60)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot', 'output'):
        ap.add_argument('--'+k, required=True, type=Path)
    a = ap.parse_args()
    rom = (a.snapshot/'rom_readback.bin').read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    rows = lambda name: [json.loads(l) for l in (a.snapshot/name).read_text(encoding='utf-8').splitlines()]
    instructions = [r for r in rows('instructions.jsonl') if int(r['function'], 16) in ENTRIES]
    for r in instructions:
        ad = int(r['address'], 16)
        assert rom[ad:ad+r['length']].hex() == r['bytes']
    tables = {}
    for ad in (0x150f2, 0x15166):
        word = lambda p: int.from_bytes(rom[p:p+2], 'big')
        n = word(ad+8)
        tables[f'{ad:08x}'] = dict(axis=[word(ad+10+2*i) for i in range(n)],
                                   values=[word(ad+10+2*n+2*i) for i in range(n)])
    root = Path(__file__).resolve().parents[1]
    prior = ('research/mixture/coolant-load-evidence.json', 'research/mixture/intake-throttle-evidence.json',
             'research/mixture/rpm-signal-evidence.json', 'research/secondary-air/integration-evidence.json')
    sources = []
    for name in prior:
        p = root/name
        sources.append(dict(file=name, sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    constants = {f'{ad:08x}':rom[ad] for ad in (0x8583, 0x8584, 0x8586, 0x918c,
        0x994a, 0x994b, 0x994c, 0x994d, 0x994e, 0x994f, 0x99e0, 0x99df, 0x8bc4, 0x8bc5, 0x99d0)}
    a.output.write_bytes((json.dumps(dict(firmware_sha256=SHA, instructions=instructions,
        functions=[dict(address=r['address'], name=r['current_name'], callers=r['callers'], callees=r['callees'])
                   for r in rows('functions.jsonl') if int(r['address'],16) in ENTRIES],
        tables=tables, constants=constants, prior_unit_evidence=sources), indent=2)+'\n').encode('utf-8'))
    print('Verified', len(instructions), 'instructions and', len(sources), 'prior evidence hashes')


if __name__ == '__main__':
    main()
