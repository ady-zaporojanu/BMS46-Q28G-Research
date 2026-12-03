"""Independent offline audit of a completed one- or two-pass Read Partial capture."""
import csv
import hashlib
import json
import sys
import re
from datetime import datetime
from functools import reduce
from operator import xor
from pathlib import Path

log_path, bin_path, reference_path = map(Path, sys.argv[1:4])
def timestamp(value):
    return datetime.fromisoformat(re.sub(r'(\.\d{6})\d+', r'\1', value).replace('Z', '+00:00'))
text = log_path.read_text(encoding='utf-8-sig')
report = json.loads(bin_path.with_suffix('.json').read_text(encoding='utf-8-sig'))
passes = report.get('ReadPasses', 2)
assert passes in (1, 2)
assert 'COMPLETE; cablu inchis.' in text and f'PARTIAL PASS {passes} COMPLETE' in text
assert text.count(' START; range [0x008000,0x010000)') == passes
assert report['TwoReadsIdentical'] == (passes == 2)
events = []
for line in text.splitlines():
    if ' TX ' in line:
        name, data = line.split(' TX ', 1)[1].split(' ', 1)
        events.append({'name': name, 'tx': bytes.fromhex(data), 'rx': bytearray(), 'native': [], 'retry_reason': '', 'quiet_ms': 0, 'last_data_time': line.split()[0]})
    elif ' RX WAIT:' in line:
        continue
    elif ' RX QUIET ' in line:
        import re
        match = re.search(r'confirmed_ms=(\d+) confirmed=True', line)
        if match:
            elapsed = (timestamp(line.split()[0]) - timestamp(events[-1]['last_data_time'])).total_seconds()
            assert elapsed >= 2.98, 'Quiet interval must follow the last received byte or TX'
            events[-1]['quiet_ms'] = int(match.group(1))
    elif ' RX ' in line:
        assert events
        events[-1]['rx'].extend(bytes.fromhex(line.split(' RX ', 1)[1]))
        events[-1]['last_data_time'] = line.split()[0]
    elif ' FT_Read exact ' in line and events:
        import re
        match = re.search(r'requested=(\d+) returned=(\d+) elapsed_ms=(\d+) status=(\d+)', line)
        assert match
        events[-1]['native'].append(tuple(map(int, match.groups())))
    elif ' READ RETRY ' in line and events:
        events[-1]['retry_reason'] = line
fixed = {
    'IDENT': ('12 04 00 16', 42),
    'METADATA': ('12 04 0D 1B', 72),
    'VIN': ('12 09 06 00 03 FD 60 0D 8E', 13),
    'FIRMWARE': ('12 09 06 00 00 80 10 10 9D', 16),
    'VOLTAGE': ('12 05 0B 03 1F', 70),
}
assert [e['name'] for e in events[:4]] == ['IDENT', 'METADATA', 'VIN', 'FIRMWARE']
block_size = next(e['tx'][7] for e in events if e['name'].startswith('PARTIAL_'))
assert block_size in (64, 96)
blocks_per_pass = (32768 + block_size - 1) // block_size
memory, volts = [], []
retries = 0
consecutive_failures = 0
for index, e in enumerate(events):
    tx = e['tx']
    assert reduce(xor, tx, 0) == 0 and tx[0] == 0x12 and tx[1] == len(tx)
    if e['name'].startswith('PARTIAL_'):
        block = len(memory) % blocks_per_pass
        address = 0x8000 + block * block_size
        size = min(block_size, 0x10000-address)
        assert tx[:4] == bytes.fromhex('12 09 06 00')
        assert int.from_bytes(tx[4:7], 'big') == address and tx[7] == size
        assert e['name'] == f'PARTIAL_{address:08X}'
    else:
        expected, size = fixed[e['name']]
        assert tx == bytes.fromhex(expected)
        if index >= 4:
            assert e['name'] == 'VOLTAGE'
    rx = bytes(e['rx'])
    # Bad-XOR responses may be retried. Incomplete responses additionally need
    # evidence that the last native read returned no bytes for at least 3 s.
    frame = rx[len(tx):]
    valid = (rx.startswith(tx) and len(frame) == size+4
             and frame[:3] == bytes([0x12, size+4, 0xA0])
             and reduce(xor, frame, 0) == 0)
    if not valid:
        assert index >= 4 and index+1 < len(events)
        assert events[index+1]['tx'] == tx, 'Retry must repeat the exact request'
        retries += 1
        consecutive_failures += 1
        assert retries <= 8
        assert consecutive_failures <= 2
        assert e['retry_reason']
        if rx.startswith(tx) and len(frame) == size+4:
            assert frame[:2] == bytes([0x12, size+4]) and reduce(xor, frame, 0) != 0
        else:
            assert len(rx) < len(tx)+size+4 and (rx.startswith(tx) or tx.startswith(rx))
            if e['native']:
                requested, returned, elapsed, status = e['native'][-1]
                assert returned == 0 and elapsed >= 3000 and status == 0
            else:
                assert e['quiet_ms'] >= 3000
            assert 'confirmat=True' in e['retry_reason']
        continue
    consecutive_failures = 0
    if e['name'].startswith('PARTIAL_'):
        memory.append(frame[3:-1])
    elif e['name'] == 'VOLTAGE':
        volts.append(frame[10] * 0.0948)
assert len(memory) == blocks_per_pass * passes
binary, reference = bin_path.read_bytes(), reference_path.read_bytes()
assert len(binary) == 32768
for pass_index in range(passes):
    assert binary == b''.join(memory[pass_index*blocks_per_pass:(pass_index+1)*blocks_per_pass])
# Independent table-driven reflected CRC, compared with the C# bitwise implementation.
table = []
for value in range(256):
    for _ in range(8):
        value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    table.append(value)
crc = 0
for byte in binary[0x40:0x7FFA]:
    crc = (crc >> 8) ^ table[(crc ^ byte) & 255]
stored = int.from_bytes(binary[0x7FFA:0x7FFC], 'big')
report = json.loads(bin_path.with_suffix('.json').read_text(encoding='utf-8-sig'))
assert report['CalculatedCrc'] == f'{crc:04X}' and report['StoredCrc'] == f'{stored:04X}'
assert report['Sha256'] == hashlib.sha256(binary).hexdigest()
assert report.get('ReadRetries', 0) == retries
assert text.count('READ RETRY ') == retries
csv_path = log_path.with_suffix('.voltage.csv')
rows = list(csv.DictReader(csv_path.open(encoding='utf-8-sig'))) if volts else []
if not volts:
    assert not csv_path.exists()
    assert all(e['tx'][2] != 0x0B for e in events)
assert len(rows) == len(volts)
assert all(abs(float(row['volts']) - value) < 1e-8 for row, value in zip(rows, volts))
assert len(reference) == 32768
print(json.dumps({
    'audit': 'PASS', 'verified_memory_blocks': blocks_per_pass * passes, 'block_size': block_size,
    'memory_requests': sum(e['name'].startswith('PARTIAL_') for e in events),
    'read_retries': retries, 'identification_requests': 4,
    'partial_native_reads_retained': text.count('RX WAIT:'),
    'voltage_samples': len(volts), 'read_only_request_allowlist': True,
    'read_passes': passes, 'two_reads_identical': passes == 2, 'read_seconds': report.get('ReadSeconds'), 'bytes': len(binary), 'base': '0x8000',
    'crc_calculated': f'{crc:04X}', 'crc_stored': f'{stored:04X}', 'crc_valid': crc == stored,
    'sha256': hashlib.sha256(binary).hexdigest(),
    'quickflash_reference_sha256': hashlib.sha256(reference).hexdigest(),
    'quickflash_different_bytes': sum(a != b for a, b in zip(binary, reference)),
    'voltage_min': round(min(volts), 4) if volts else None, 'voltage_max': round(max(volts), 4) if volts else None,
    'binary': str(bin_path), 'log': str(log_path), 'reference': str(reference_path),
}, indent=2))
