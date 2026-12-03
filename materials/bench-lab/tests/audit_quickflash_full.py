"""Audit a real Full capture independently of QuickFlash's success message.
Usage: python tests/audit_quickflash_full.py PROXY.log SAVED.bin
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from functools import reduce
from operator import xor
from datetime import datetime

log_path, bin_path = map(Path, sys.argv[1:3])
text = log_path.read_text(encoding='utf-8-sig')
assert 'BLOCKED' not in text
if 'EMU_RESPONSE' in text:
    source = 'OFFLINE SIMULATION via QuickFlash 1.06'
else:
    assert re.search(r'BACKEND C:\\Windows\\System32\\ftd2xx\.dll handle=', text, re.I)
    source = 'LIVE ECU via QuickFlash 1.06 and System32 D2XX proxy'
events = []
for line in text.splitlines():
    m = re.search(r' TX ([0-9A-F ]+)$', line)
    if m:
        events.append(dict(tx=bytes.fromhex(m[1]), rx=bytearray(), time=line.split()[0]))
    m = re.search(r' RX ([0-9A-F ]+)$', line)
    if m:
        assert events
        events[-1]['rx'].extend(bytes.fromhex(m[1]))
        events[-1]['end'] = line.split()[0]
plan = [(int(a, 16), int(n)) for a, n in (line.split() for line in
        Path(__file__).with_name('fixtures').joinpath('q28g_full_plan.txt').read_text().splitlines())]
assert len(events) == len(plan) + 3
fixed = [('12040016', 42), ('12040d1b', 72), ('1209060003fd600d8e', 13)]
image = bytearray(b'\xff' * 262144)
for i, event in enumerate(events):
    tx, rx = event['tx'], bytes(event['rx'])
    assert reduce(xor, tx, 0) == 0 and tx[0] == 0x12 and tx[1] == len(tx)
    if i < 3:
        expected, count = fixed[i]
        assert tx.hex() == expected
    else:
        address, count = plan[i-3]
        assert tx[:4] == bytes.fromhex('12090600') and int.from_bytes(tx[4:7], 'big') == address and tx[7] == count
    assert rx.startswith(tx)
    frame = rx[len(tx):]
    assert len(frame) == count + 4 and frame[:3] == bytes([0x12, count+4, 0xA0])
    assert reduce(xor, frame, 0) == 0
    if i >= 3:
        image[address:address+count] = frame[3:-1]
binary = bin_path.read_bytes()
assert binary == image
def crc(data):
    table = []
    for value in range(256):
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
        table.append(value)
    value = 0
    for byte in data:
        value = (value >> 8) ^ table[(value ^ byte) & 255]
    return value
crcs = {}
for name, data, stored_at in [('boot', binary[:0x3F46], 0x3F46),
    ('program', binary[0x10000:0x14454]+binary[0x144D0:0x37560], 0x37560),
    ('calibration', binary[0x8040:0xFFFA], 0xFFFA)]:
    value = crc(data)
    assert value == int.from_bytes(binary[stored_at:stored_at+2], 'big')
    crcs[name] = f'{value:04X}'
transfer_seconds = (datetime.fromisoformat(events[-1]['end'].replace('Z','+00:00')) -
                    datetime.fromisoformat(events[3]['time'].replace('Z','+00:00'))).total_seconds()
print(json.dumps(dict(audit='PASS', source=source,
    bin=str(bin_path), log=str(log_path), requests=len(events), memory_requests=len(plan),
    saved_matches_all_rx=True, crcs=crcs, sha256=hashlib.sha256(binary).hexdigest(),
    calibration_sha256=hashlib.sha256(binary[0x8000:0x10000]).hexdigest(),
    filled_bytes=51008, read_bytes=211136, transfer_seconds=transfer_seconds), indent=2))
