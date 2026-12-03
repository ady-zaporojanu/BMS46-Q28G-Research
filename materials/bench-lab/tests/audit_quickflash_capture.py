"""Audit real QuickFlash 1.06 traffic and its saved BIN, without accessing hardware."""
from pathlib import Path
from functools import reduce
from operator import xor
from collections import Counter
import hashlib
import json
import re

root = Path(__file__).resolve().parents[1]
capture = root / 'evidence/quickflash106/live'
lines = (capture / 'proxy.log').read_text().splitlines()
assert not any('BLOCKED' in line for line in lines)
tx = [bytes.fromhex(line.split(' TX ', 1)[1]) for line in lines if ' TX ' in line]
rx = b''.join(bytes.fromhex(line.split(' RX ', 1)[1]) for line in lines if ' RX ' in line)
frames = []
while rx:
    assert len(rx) >= 4 and rx[0] == 0x12 and 4 <= rx[1] <= 128
    size = rx[1]
    frame, rx = rx[:size], rx[size:]
    assert len(frame) == size and reduce(xor, frame, 0) == 0
    frames.append(frame)
assert len(frames) == 2 * len(tx)
chunks = []
for index, request in enumerate(tx):
    assert frames[2*index] == request
    response = frames[2*index+1]
    assert response[2] == (0xFF if request == bytes.fromhex('12 04 A2 B4') else 0xA0)
    cmd = request[2]
    if cmd == 7:
        assert request == bytes.fromhex('12 09 07 0F 00 00 00 00 13')
    elif cmd == 6:
        address, count = int.from_bytes(request[4:7], 'big'), request[7]
        assert request[3] == 0 and len(response) == count + 4
        if 0x8000 <= address < 0x10000:
            expected = 0x8000 + len(chunks)*96
            assert address == expected and count == min(96, 0x10000-address)
            chunks.append(response[3:-1])
        else:
            assert (address, count) in [(0x3FD60, 13), (0x2001, 12)]
    else:
        assert cmd in [0, 0x0D, 0x90, 0xA2]
assert len(chunks) == 342
raw = b''.join(chunks)
saved = (capture / 'QuickFlash106_20261115_partial.bin').read_bytes()
reference = (root / 'evidence/partial/quickflash_reference.bin').read_bytes()
assert raw == saved == reference and len(saved) == 32768
crc = 0
for byte in saved[0x40:0x7FFA]:
    crc ^= byte
    for _ in range(8):
        crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
assert crc == int.from_bytes(saved[0x7FFA:0x7FFC], 'big') == 0xE868
post_save = json.loads((capture / 'after_save_observation.json').read_text())
assert post_save['no_tx_after_save']
reads = [line for line in lines if 'FT_Read begin' in line]
first_partial = next(i for i, line in enumerate(lines) if ' TX 12 09 06 00 00 80 00 60 FD' in line)
memory_reads = [line for line in lines[first_partial:] if 'FT_Read begin' in line]
sizes = [int(re.search(r'requested=(\d+)', line)[1]) for line in memory_reads]
assert sizes == [9,2,98]*341 + [9,2,34]
report = {
    'audit': 'PASS', 'source': 'real QuickFlash 1.06, FTDI DEMO0001, BMS46 bench',
    'requests': len(tx), 'rx_frames': len(frames), 'all_frames_xor_valid': True,
    'command_counts': {f'{k:02X}': v for k, v in Counter(p[2] for p in tx).items()},
    'partial_blocks': 342, 'partial_bytes': len(saved), 'partial_block_retries': 0,
    'saved_equals_received': True, 'saved_equals_previous_quickflash_partial': True,
    'crc16_arc': f'{crc:04X}', 'sha256': hashlib.sha256(saved).hexdigest(),
    'memory_receive_pattern': 'FT_Read(9) echo, FT_Read(2) header, FT_Read(98/34) remainder',
    'read_timeout_ms': 3000, 'write_timeout_ms': 3000,
    'initial_receive_threads': sorted(set(re.search(r'tid=(\d+)', l)[1] for l in reads)),
    'memory_receive_threads': sorted(set(re.search(r'tid=(\d+)', l)[1] for l in memory_reads)),
    'post_save': post_save,
    'limits': ['No flash/erase commands sent.', 'Normal diagnostic authentication changes volatile session state.',
               'Observed timing includes logging overhead.', 'A successful single QuickFlash read does not identify the cause of earlier reader failures.'],
}
(capture / 'audit.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
