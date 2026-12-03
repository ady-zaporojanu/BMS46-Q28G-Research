"""Compare operator-selected BIN with the earlier bench backup; offline only."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
chosen = (here / 'operator-selected-full.bin').read_bytes()
before = (here.parent / 'UNCHANGED_0000001_full_logical.bin').read_bytes()
assert len(chosen) == len(before) == 0x40000

def crc(data):
    value = 0
    for b in data:
        value ^= b
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    return value

checks = []
for label, data, offset in [
    ('Boot', chosen[:0x3f46], 0x3f46),
    ('Program', chosen[0x10000:0x14454] + chosen[0x144d0:0x37560], 0x37560),
    ('Calibration', chosen[0x8040:0xfffa], 0xfffa)]:
    stored = int.from_bytes(chosen[offset:offset+2], 'big')
    calculated = crc(data)
    checks.append(dict(region=label, stored=f'{stored:04X}', calculated=f'{calculated:04X}', valid=stored==calculated))

regions = []
for name, a, b in [('Boot',0,0x4000),('Gap',0x4000,0x8000),('Calibration',0x8000,0x10000),('ProgramAndData',0x10000,0x40000)]:
    offsets = [i for i in range(a,b) if chosen[i] != before[i]]
    regions.append(dict(region=name, different_bytes=len(offsets), first_addresses=[f'{i:06X}' for i in offsets[:32]]))
report=dict(selected_sha256=hashlib.sha256(chosen).hexdigest(), before_sha256=hashlib.sha256(before).hexdigest(),
            selected_differs_from_before=chosen!=before, regions=regions, checksums=checks,
            note='Operator selected a different BIN. Do not describe this trial as unchanged firmware. CRCs use previously reviewed Q28G ranges; this does not prove general compatibility or post-write state.')
(here/'source-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
