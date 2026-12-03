"""Extract original instruction evidence for Q28G retained throttle reference."""
import argparse
import hashlib
import json
from pathlib import Path

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('snapshot', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    a = ap.parse_args()
    rom = (a.snapshot / 'rom_readback.bin').read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    def rows(name):
        return [json.loads(line) for line in (a.snapshot / name).read_text(encoding='utf-8').splitlines()]
    entries = {'0002e116', '0002eee8', '0002f820', '0002e8c0', '0002de96', '0002dd0c', '0001478a'}
    instructions = [r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in instructions:
        ad = int(r['address'], 16)
        assert rom[ad:ad+r['length']].hex() == r['bytes']
    out = dict(firmware_sha256=SHA,
               functions=[r for r in rows('functions.jsonl') if r['address'] in entries],
               instructions=instructions,
               references=[r for r in rows('all_references.jsonl')
                           if r['to'] in entries | {'00ff9802', '00ff8a60', '00ff8a64', '00ff8a76', '00ff8a7a'}],
               adaptation_block=dict(ram_start='00FF97A4', length=0xa8,
                                     reference='00FF9802', reference_offset=0x5e,
                                     canonical_payload='00004F3C', canonical_reference_address='00004F9A',
                                     canonical_reference=int.from_bytes(rom[0x4f9a:0x4f9c], 'big')),
               limits=['Static evidence plus bounded native tests; no full scheduler or physical flash validation.'])
    a.output.write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print('Extracted', len(instructions), 'original instructions')


if __name__ == '__main__':
    main()
