"""Preserve the first native successful bench transaction as a regression fixture."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'evidence/usb_capture_tools_20261202'))
from decode_usbpcap import decode

capture = root / 'evidence/own_partial_writer_20261203/native-bench-capture.pcap'
expected = '7a95e0991bb8bc6d5b88633faffcad67bc1ec1f6d6fafba7a5364786c2eba825'
raw = capture.read_bytes()
if hashlib.sha256(raw).hexdigest() != expected:
    raise ValueError('Native capture hash differs')
report, _ = decode(raw, 2, 2, 0x81, 2, 64)
for direction in ('TX', 'RX'):
    if report['ds2'][direction]['rejected_byte_offsets'] or report['ds2'][direction]['trailing_bytes']:
        raise ValueError('Incomplete native capture')
tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
rx = [bytes.fromhex(f['hex']) for f in report['ds2']['RX']['frames']]
if len(rx) != 2*len(tx) or rx[::2] != tx:
    raise ValueError('Unpaired native capture')
first_probe = next(i for i, f in enumerate(tx) if f == bytes.fromhex('12 04 a2 b4'))
start = first_probe - 3
if len(tx)-start != 159:
    raise ValueError('Native sequence length differs')
greetings = [f for f in tx[start:] if f[2:6] == bytes.fromhex('90 42 4d 57')]
if len(greetings) != 2:
    raise ValueError('Unexpected authentication sequence')
fixture = dict(
    CaptureSha256=expected,
    SourceSha256='9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a',
    ExpectedVin='WBA00000000000001', Fast=False,
    Nonce=greetings[0][6], FinishNonce=greetings[1][6],
    Exchanges=[dict(Tx=tx[i].hex(' '), Echo=rx[2*i].hex(' '), Response=rx[2*i+1].hex(' ')) for i in range(start,len(tx))])
target = root / 'tests/fixtures/partial_write/native-standard.json'
target.write_text(json.dumps(fixture,indent=2)+'\n')
print(f'{target.name}: {len(fixture["Exchanges"])} independently captured native exchanges')
