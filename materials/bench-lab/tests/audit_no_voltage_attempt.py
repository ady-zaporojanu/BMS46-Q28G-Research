"""Audit the stopped v0.4 bench attempt without accessing hardware."""
from functools import reduce
from operator import xor
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
log = root / 'logs/identify_20261114_235012_730_14592e.log'
text = log.read_text(encoding='utf-8-sig')
reference = (root / 'evidence/quickflash106/live/QuickFlash106_20261115_partial.bin').read_bytes()
events = []
for line in text.splitlines():
    if ' TX ' in line:
        name, packet = line.split(' TX ', 1)[1].split(' ', 1)
        events.append(dict(name=name, tx=bytes.fromhex(packet), rx=bytearray()))
    elif ' RX WAIT:' in line:
        continue
    elif ' RX ' in line:
        events[-1]['rx'].extend(bytes.fromhex(line.split(' RX ', 1)[1]))
assert [e['name'] for e in events[:4]] == ['IDENT', 'METADATA', 'VIN', 'FIRMWARE']
assert all(e['tx'][2] != 0x0B for e in events)
assert not log.with_suffix('.voltage.csv').exists()
assert 'STOP: Limita reluarilor' in text and 'BIN:' not in text
for e, expected, size in zip(events[:4], ['12 04 00 16', '12 04 0D 1B', '12 09 06 00 03 FD 60 0D 8E', '12 09 06 00 00 80 10 10 9D'], [42, 72, 13, 16]):
    assert e['tx'] == bytes.fromhex(expected)
    assert e['rx'].startswith(e['tx'])
    frame = e['rx'][len(e['tx']):]
    assert len(frame) == size+4 and frame[:3] == bytes([0x12, size+4, 0xA0]) and reduce(xor, frame, 0) == 0
valid = bytearray()
failed = []
for e in events[4:]:
    tx, rx = e['tx'], bytes(e['rx'])
    address = 0x8000 + len(valid)
    assert tx[:4] == bytes.fromhex('12 09 06 00') and reduce(xor, tx, 0) == 0
    assert int.from_bytes(tx[4:7], 'big') == address and tx[7] == min(96, 0x10000-address)
    assert e['name'] == f'PARTIAL_{address:08X}'
    frame = rx[len(tx):]
    if rx.startswith(tx) and len(frame) == tx[7]+4 and frame[:3] == bytes([0x12, tx[7]+4, 0xA0]) and reduce(xor, frame, 0) == 0:
        valid.extend(frame[3:-1])
    else:
        failed.append(dict(address=f'0x{address:06X}', received_bytes=len(rx), echo_present=rx.startswith(tx)))
assert len(valid) == 15360 and valid == reference[:len(valid)]
assert len(failed) == 4 and len(events) == 168
assert not any(json.loads(p.read_text(encoding='utf-8-sig')).get('Transcript') == str(log) for p in (root / 'reads').glob('*.json'))
result = dict(audit='PASS', operation_result='STOPPED_INCOMPLETE', identification_requests=4,
              memory_requests=len(events)-4, validated_bytes=len(valid), validated_blocks=len(valid)//96,
              validated_prefix_matches_quickflash=True, voltage_requests=0, voltage_csv_created=False,
              read_retries=text.count('READ RETRY '), failures=failed, final_bin_saved=False,
              user_confirmed_bench_unchanged=True, communication_cause='UNRESOLVED',
              application_sha256=hashlib.sha256((root / 'BMW Lab Identifier.exe').read_bytes()).hexdigest(),
              log=str(log))
destination = root / 'evidence/partial/no_voltage_attempt_audit.json'
destination.write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
