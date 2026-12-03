"""Independently audit an existing capture, without opening any hardware."""
import json
import sys
import csv
from pathlib import Path
from functools import reduce
from operator import xor

path = Path(sys.argv[1])
expected = [
    bytes.fromhex('12 04 00 16'),
    bytes.fromhex('12 04 0D 1B'),
    bytes.fromhex('12 09 06 00 03 FD 60 0D 8E'),
    bytes.fromhex('12 09 06 00 00 80 10 10 9D'),
]
exchanges = []
for line in path.read_text(encoding='utf-8-sig').splitlines():
    if ' TX ' in line:
        name, data = line.split(' TX ')[1].split(' ', 1)
        exchanges.append({'name': name, 'tx': bytes.fromhex(data), 'rx': bytearray()})
    elif ' RX ' in line:
        assert exchanges, 'RX before TX'
        exchanges[-1]['rx'].extend(bytes.fromhex(line.split(' RX ')[1]))
assert [x['tx'] for x in exchanges[:4]] == expected, 'Unexpected identification sequence'
assert all(x['tx'] == bytes.fromhex('12 05 0B 03 1F') for x in exchanges[4:]), 'Unexpected monitoring command'
payloads = []
for item, size in zip(exchanges, [42, 72, 13, 16] + [70] * (len(exchanges)-4)):
    rx = bytes(item['rx'])
    if rx.startswith(item['tx']):
        rx = rx[len(item['tx']):]
    assert len(rx) == size + 4 and rx[0] == 0x12 and rx[1] == len(rx)
    assert rx[2] == 0xA0 and reduce(xor, rx, 0) == 0
    payloads.append(rx[3:-1])
value = int.from_bytes(payloads[2], 'big')
alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
vin = ''.join(alphabet[(value >> (6 * digit)) & 63] for digit in range(16, -1, -1))
saved = json.loads(path.with_suffix('.json').read_text(encoding='utf-8-sig'))
assert vin == saved['VIN']
assert payloads[3].decode('ascii') == saved['Firmware']
assert payloads[0][:7].decode('ascii') == saved['Numar BMW']
assert 'COMPLETE; cablu inchis.' in path.read_text(encoding='utf-8-sig')
voltage_values = [p[7] * 0.0948 for p in payloads[4:]]
if voltage_values:
    rows = list(csv.DictReader(path.with_suffix('.voltage.csv').open(encoding='utf-8-sig')))
    assert len(rows) == len(voltage_values)
    for row, payload in zip(rows, payloads[4:]):
        assert int(row['raw']) == payload[7] and abs(float(row['volts'])-payload[7]*0.0948) < 1e-8
print(json.dumps({'audit': 'PASS', 'requests': len(exchanges), 'responses': len(payloads), 'xor': 'all valid', 'vin': vin, 'firmware': saved['Firmware'], 'voltage_samples': len(voltage_values), 'voltage_min': min(voltage_values) if voltage_values else None, 'voltage_max': max(voltage_values) if voltage_values else None, 'source': str(path)}, indent=2))
