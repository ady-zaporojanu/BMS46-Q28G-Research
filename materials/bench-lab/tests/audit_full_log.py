"""Independent audit: bounded read plan, RX reconstruction, CRCs and saved BIN.
Usage: python tests/audit_full_log.py FULL.bin [reference-full.bin]
The reference may only be compared as bytes; its provenance must be stated separately.
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from functools import reduce
from operator import xor

binary_path = Path(sys.argv[1])
report = json.loads(binary_path.with_suffix('.json').read_text(encoding='utf-8-sig'))
log_path = Path(report['Transcript'])
text = log_path.read_text(encoding='utf-8-sig')
assert 'COMPLETE; cablu inchis.' in text
plan = [(int(a, 16), int(n)) for a, n in (line.split() for line in
        Path(__file__).with_name('fixtures').joinpath('q28g_full_plan.txt').read_text().splitlines())]
assert len(plan) == 2202 and sum(n for _, n in plan) == 211136
fixed = [('12040016', 42), ('12040d1b', 72), ('1209060003fd600d8e', 13), ('12090600008010109d', 16)]
events = []
for line in text.splitlines():
    m = re.search(r' TX (\w+) ([0-9A-F ]+)$', line)
    if m:
        events.append(dict(name=m[1], tx=bytes.fromhex(m[2]), rx=bytearray(), retry=False))
    m = re.search(r' RX ([0-9A-F ]+)$', line)
    if m:
        assert events
        events[-1]['rx'].extend(bytes.fromhex(m[1]))
    if ' READ RETRY ' in line:
        events[-1]['retry'] = True
passes = report['ReadPasses']
assert passes in (1, 2) and report['TwoReadsIdentical'] == (passes == 2)
images = [bytearray(b'\xff' * 262144) for _ in range(passes)]
successful = retries = consecutive = 0
for i, e in enumerate(events):
    tx = e['tx']
    assert reduce(xor, tx, 0) == 0
    assert tx[0] == 0x12 and tx[1] == len(tx)
    if i < 4:
        expected, n = fixed[i]
        assert tx.hex() == expected and not e['retry']
    else:
        address, n = plan[successful % len(plan)]
        assert tx[:4] == bytes.fromhex('12090600') and int.from_bytes(tx[4:7], 'big') == address and tx[7] == n
        assert e['name'] == f'FULL_{address:08X}'
    rx = bytes(e['rx'])
    assert rx.startswith(tx)
    frame = rx[len(tx):]
    assert len(frame) == n + 4 and frame[:2] == bytes([0x12, n + 4]), 'Incomplete response cannot be retried'
    if reduce(xor, frame, 0):
        assert i >= 4 and e['retry'] and i + 1 < len(events) and events[i + 1]['tx'] == tx
        retries += 1
        consecutive += 1
        assert retries <= 8 and consecutive <= 2
        continue
    assert frame[2] == 0xA0 and not e['retry']
    consecutive = 0
    if i >= 4:
        images[successful // len(plan)][address:address+n] = frame[3:-1]
        successful += 1
assert successful == len(plan) * passes and report['ReadRetries'] == retries
binary = binary_path.read_bytes()
assert len(binary) == 262144 and all(binary == image for image in images)
assert report['Sha256'] == hashlib.sha256(binary).hexdigest()
assert report['ReadBytesPerPass'] == 211136 and report['FilledBytes'] == 51008
assert report['CalibrationSha256'] == hashlib.sha256(binary[0x8000:0x10000]).hexdigest()
table = []
for value in range(256):
    for _ in range(8):
        value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    table.append(value)
def crc(data):
    value = 0
    for b in data:
        value = (value >> 8) ^ table[(value ^ b) & 255]
    return value
checks = {}
for name, data, offset in [('Boot', binary[:0x3F46], 0x3F46),
                          ('Program', binary[0x10000:0x14454] + binary[0x144D0:0x37560], 0x37560),
                          ('Calibrare', binary[0x8040:0xFFFA], 0xFFFA)]:
    stored = int.from_bytes(binary[offset:offset+2], 'big')
    assert crc(data) == stored
    recorded = next(c for c in report['Checksums'] if c['Region'] == name)
    assert recorded['Valid'] and recorded['Stored'] == recorded['Calculated'] == f'{stored:04X}'
    checks[name] = f'{stored:04X}'
closes = re.findall(r'FT_Close status=(\d+)', text)
assert closes == ['0']
errors = re.findall(r'line_errors=(\S+)', text)
reference = Path(sys.argv[2]).read_bytes() if len(sys.argv) > 2 else None
if reference is not None:
    assert len(reference) == len(binary)
out = dict(audit='PASS', binary=str(binary_path), log=str(log_path), read_only=True,
           full_requests=successful, retries=retries, passes=passes, read_seconds=report['ReadSeconds'],
           sha256=report['Sha256'], calibration_sha256=report['CalibrationSha256'],
           coverage_bytes=211136, filled_bytes=51008, crcs=checks,
           partial_native_segments=text.count('RX WAIT:'), sampled_uart_errors=sum(e != 'NONE' for e in errors),
           reference_different_bytes=None if reference is None else sum(a != b for a, b in zip(binary, reference)))
print(json.dumps(out, indent=2))
