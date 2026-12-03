"""Offline audit of a captured BMS46 partial read. Does not access hardware."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from decode_usbpcap import packets, decode


def audit(capture, reference, output):
    blob = capture.read_bytes()
    records = list(packets(blob))
    bulk = Counter((p['bus'], p['device'], p['endpoint']) for p in records if p['transfer'] == 3)
    # Actual endpoint selection is derived from this one-device recording.
    out = [x for x in bulk if x[2] and not x[2] & 0x80]
    inc = [x for x in bulk if x[2] & 0x80]
    if len(out) != 1 or len(inc) != 1 or out[0][:2] != inc[0][:2]:
        raise ValueError(f'Expected exactly one bulk IN/OUT pair: {bulk}')
    bus, device, out_ep = out[0]
    in_ep = inc[0][2]
    # Require the actual USB configuration descriptor to establish endpoint sizes.
    endpoint_sizes = {}
    for p in records:
        if (p['bus'], p['device']) != (bus, device) or p['transfer'] != 2 or not p['info'] & 1:
            continue
        data = p['payload']
        if len(data) < 9 or data[:2] != b'\x09\x02':
            continue
        pos = 0
        while pos + 2 <= len(data):
            n = data[pos]
            if n < 2 or pos + n > len(data):
                raise ValueError('Malformed configuration descriptor')
            d = data[pos:pos+n]
            if d[1] == 5 and n >= 7:
                endpoint_sizes[d[2]] = int.from_bytes(d[4:6], 'little')
            pos += n
    if endpoint_sizes.get(in_ep) != 64 or endpoint_sizes.get(out_ep) != 64:
        raise ValueError(f'Missing/unexpected FT232R endpoint descriptors: {endpoint_sizes}')
    report, streams = decode(blob, bus, device, in_ep, out_ep, 64)
    for direction, parsed in report['ds2'].items():
        if parsed['rejected_byte_offsets'] or parsed['trailing_bytes']:
            raise ValueError(f'Incomplete or corrupt {direction} DS2 stream')
    tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
    rx = [bytes.fromhex(f['hex']) for f in report['ds2']['RX']['frames']]
    if len(rx) != 2*len(tx) or rx[::2] != tx:
        raise ValueError('Echo/response pairing does not match transmitted requests')
    identity = {bytes.fromhex(x) for x in ('12 04 00 16', '12 04 0D 1B', '12 09 06 00 03 FD 60 0D 8E')}
    poll = bytes.fromhex('12 09 07 0F 00 00 00 00 13')
    image = bytearray()
    for request, reply in zip(tx, rx[1::2]):
        if request in identity:
            if reply[2] != 0xA0:
                raise ValueError('Identification failed')
        elif request == poll:
            if reply != bytes.fromhex('12 04 A2 B4'):
                raise ValueError('Unexpected poll response')
        else:
            if len(request) != 9 or request[2] != 6:
                raise ValueError('Unexpected non-read command')
            address, count = int.from_bytes(request[3:7], 'big'), request[7]
            if address != 0x8000 + len(image) or count != min(96, 32768-len(image)):
                raise ValueError('Missing/reordered read block')
            if reply[2] != 0xA0 or len(reply[3:-1]) != count:
                raise ValueError('Failed/incomplete read reply')
            image.extend(reply[3:-1])
    if len(image) != 32768 or image != reference.read_bytes():
        raise ValueError('Reconstructed read differs from reference')
    output.mkdir(exist_ok=False)
    (output/'reconstructed.bin').write_bytes(image)
    for k,v in streams.items():
        (output/(k.lower()+'.bin')).write_bytes(v)
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    summary = dict(pcap_sha256=hashlib.sha256(blob).hexdigest(),
        partial_sha256=hashlib.sha256(image).hexdigest(), bytes=len(image),
        selection=report['selection'], endpoint_sizes=endpoint_sizes,
        commands=len(tx), polls=tx.count(poll), usb_errors=report['usb_errors'],
        matches_reference=True, reference=str(reference),
        limitation='Validates this read capture only; not a successful write capture or a validated writer.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    p.add_argument('reference',type=Path)
    p.add_argument('output',type=Path)
    a = p.parse_args()
    audit(a.capture,a.reference,a.output)
