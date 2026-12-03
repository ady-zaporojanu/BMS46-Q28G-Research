"""Read-only PCAP audit: payload, echo/ACK, UART baud transitions and timing."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'evidence/usb_capture_tools_20261202'))
from decode_usbpcap import decode


def audit(path):
    raw = Path(path).read_bytes()
    report, _ = decode(raw, 2, 2, 0x81, 2)
    frames = {}
    for direction in ('TX', 'RX'):
        parsed = report['ds2'][direction]
        assert not parsed['rejected_byte_offsets'] and not parsed['trailing_bytes']
        frames[direction] = [bytes.fromhex(f['hex']) for f in parsed['frames']]
    tx, rx = frames['TX'], frames['RX']
    assert len(rx) == 2 * len(tx) and rx[::2] == tx, 'Echo/response pairing incomplete'
    first = next(i for i, f in enumerate(tx) if f == bytes.fromhex('12 04 A2 B4')) - 3
    operations = tx[first:]
    data = [(i, f) for i, f in enumerate(tx) if i >= first and f[2:4] == b'\x07\x02']
    assert len(data) == 135
    assert data[0][1][4:-1] == bytes.fromhex('00 80 10 60') + b'\xff' * 96
    address, payload = 0x8010, bytearray()
    for i, f in data:
        assert rx[2*i+1][2:-1] == b'\xa0' + f[3:8] + b'\x01'
    for _, f in data[1:]:
        assert int.from_bytes(f[4:7], 'big') == address and f[7] == len(f[8:-1])
        address += f[7]
        payload.extend(f[8:-1])
    intended = (ROOT / 'tests/fixtures/partial_write/reference_partial.bin').read_bytes()
    assert address == 0x10000 and payload == intended[16:]
    switches = [(i, f) for i, f in enumerate(tx) if f[2] == 0x91]
    assert [f.hex() for _, f in switches] == ['12089101e8480329', '120891002580032d']
    # Each submitted DS2 frame occupies one OUT transfer in these captures.
    groups = []
    for t in report['transfers']:
        if t['direction'] == 'TX':
            groups.append({'tx': t, 'rx': []})
        elif groups and t['hex']:
            groups[-1]['rx'].append(t)
    assert len(groups) == len(tx)
    changes = []
    for (i, request), setup, rate in zip(switches,
            ['40 03 18 00 00 00 00 00', '40 03 38 41 00 00 00 00'], [125000, 9600]):
        assert rx[2*i+1] == bytes.fromhex('12 04 A0 B6')
        ack = groups[i]['rx'][-1]['time_us']
        next_tx = groups[i+1]['tx']['time_us'] if i+1 < len(groups) else float('inf')
        changes_found = [c for c in report['usb_control_records'] if c['hex'] == setup and ack < c['time_us'] < next_tx]
        assert len(changes_found) == 1, 'Host baud must change after complete ACK and before next TX'
        c = changes_found[0]
        completions = [x for x in report['usb_control_records'] if x['irp'] == c['irp'] and x['info'] & 1]
        assert len(completions) == 1 and completions[0]['status'] == 0
        changes.append({'rate': rate, 'ack_us': ack, 'host_change_us': c['time_us'], 'setup': setup})
    start, end = groups[first]['tx']['time_us'], groups[-1]['rx'][-1]['time_us']
    assert not [e for e in report['usb_errors'] if start <= e['time_us'] <= end]
    return {'pcap_sha256': hashlib.sha256(raw).hexdigest(), 'programming_requests': len(operations),
            'calibration_blocks': len(data)-1, 'calibration_bytes': len(payload),
            'calibration_sha256': hashlib.sha256(payload).hexdigest(), 'exact_payload_match': True,
            'programming_seconds': (end-start)/1e6, 'baud_changes': changes,
            'all_echoes_and_replies_paired': True, 'usb_errors_during_programming': 0,
            'post_reset_readback_not_proven_by_this_audit': True}


if __name__ == '__main__':
    result = audit(sys.argv[1])
    out = Path(sys.argv[2])
    with out.open('x') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))
