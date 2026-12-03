"""Extract offline regression fixtures from the two verified USB captures.

No device access. Expected requests remain evidence, not generated test data.
Run from any directory; the workspace root is inferred from this file.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CAPTURES = ROOT / 'evidence/usb_capture_tools_20261202'
sys.path.insert(0, str(CAPTURES))
from decode_usbpcap import decode

HASHES = {
    5: 'b768af33378a46d0454c6edaad57de84847d7cf12814db5fcee884c4ede45e58',
    6: '9a27207e91fd2f437423a1d925932925914d4f57329791bda4646ccb526057d7',
}
SOURCE_HASH = '9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'


def build():
    source = (ROOT / 'evidence/quickflash107_live_write_20261202/UNCHANGED_0000001_partial.bin').read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_HASH:
        raise ValueError('Reference partial hash differs')
    target = ROOT / 'tests/fixtures/partial_write'
    target.mkdir(parents=True, exist_ok=True)
    for number, expected_hash in HASHES.items():
        raw = (CAPTURES / f'read_write{number}.pcap').read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected_hash:
            raise ValueError('Capture hash differs')
        report, _ = decode(raw, 2, 2, 0x81, 2, 64)
        frames = {}
        for direction in ('TX', 'RX'):
            d = report['ds2'][direction]
            if d['rejected_byte_offsets'] or d['trailing_bytes']:
                raise ValueError('Incomplete DS2 stream')
            frames[direction] = [bytes.fromhex(f['hex']) for f in d['frames']]
        tx, rx = frames['TX'], frames['RX']
        if len(rx) != 2 * len(tx) or rx[::2] != tx:
            raise ValueError('Unpaired echo/response')
        preparation = next(i for i, f in enumerate(tx) if f == bytes.fromhex('12 04 A2 B4'))
        start = preparation - 3
        if [f[2] for f in tx[start:preparation]] != [0, 13, 6]:
            raise ValueError('Unexpected identification sequence')
        greetings = [f for f in tx[start:] if f[2:6] == bytes.fromhex('90 42 4d 57')]
        if len(greetings) != 2:
            raise ValueError('Unexpected preparation count')
        data_frames = [f for f in tx[start:] if f[2:4] == b'\x07\x02']
        if data_frames[0][4:-1] != bytes.fromhex('00 80 10 60') + b'\xff'*96:
            raise ValueError('Unexpected prefill')
        address = 0x8010
        payload = bytearray()
        for f in data_frames[1:]:
            if int.from_bytes(f[4:7], 'big') != address or f[7] != len(f[8:-1]):
                raise ValueError('Gap or inconsistent transfer')
            address += f[7]
            payload.extend(f[8:-1])
        if address != 0x10000 or payload != source[16:]:
            raise ValueError('Capture differs from reference source')
        fixture = {
            'CaptureSha256': expected_hash,
            'SourceSha256': SOURCE_HASH,
            'ExpectedVin': 'WBA00000000000001',
            'Fast': number == 5,
            'Nonce': greetings[0][6],
            'FinishNonce': greetings[1][6],
            'Exchanges': [dict(Tx=tx[i].hex(' '), Echo=rx[2*i].hex(' '), Response=rx[2*i+1].hex(' '))
                          for i in range(start, len(tx))],
        }
        output = target / ('fast.json' if number == 5 else 'standard.json')
        output.write_text(json.dumps(fixture, indent=2)+'\n', encoding='utf-8')
        print(f'{output.name}: {len(fixture["Exchanges"])} independently captured exchanges')
    # Preserve the input used for capture comparison, not a modified test BIN.
    (target / 'reference_partial.bin').write_bytes(source)
    readback = (ROOT / 'evidence/quickflash107_live_write_20261202/POST_USB_STANDARD_WRITE_VERIFY/verified_readback.bin').read_bytes()
    if hashlib.sha256(readback).hexdigest() != 'cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f':
        raise ValueError('Post-reset readback hash differs')
    (target / 'post_reset_partial.bin').write_bytes(readback)


if __name__ == '__main__':
    build()
