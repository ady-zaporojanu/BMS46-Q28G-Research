"""Offline USBPcap/FT232R extractor. Never opens a device or sends commands.

Format: upstream USBPcapDriver/include/USBPcap.h, tag 1.5.4.0.
FTDI IN packets: two status bytes per USB packet (AN232B-04).
Only classic little-endian PCAP with link type 249 is accepted.
"""
import argparse
import hashlib
import json
import struct
from collections import Counter
from functools import reduce
from operator import xor
from pathlib import Path

USB_HEADER = struct.Struct('<HQIHBHHBBI')


def packets(blob):
    if len(blob) < 24:
        raise ValueError('Truncated PCAP global header')
    if blob[:4] != bytes.fromhex('d4c3b2a1'):
        raise ValueError('Expected little-endian microsecond PCAP, not PCAPNG')
    _, major, minor, _, _, snap, link = struct.unpack_from('<IHHIIII', blob)
    if (major, minor, link) != (2, 4, 249):
        raise ValueError('Unsupported PCAP version or link type; USBPcap DLT 249 required')
    pos = 24
    index = 0
    while pos < len(blob):
        if len(blob)-pos < 16:
            raise ValueError('Truncated PCAP record header')
        sec, usec, caplen, original = struct.unpack_from('<IIII', blob, pos)
        pos += 16
        if usec >= 1000000 or caplen != original or caplen > snap or pos+caplen > len(blob):
            raise ValueError('Truncated/invalid PCAP packet; do not use to reconstruct a writer')
        if caplen < USB_HEADER.size:
            raise ValueError('Truncated USBPcap header')
        header_len, irp, status, function, info, bus, device, endpoint, transfer, n = USB_HEADER.unpack_from(blob, pos)
        if not USB_HEADER.size <= header_len <= caplen or header_len+n != caplen:
            raise ValueError('Inconsistent USBPcap header/data length')
        index += 1
        yield dict(index=index, time_us=sec*1000000+usec, irp=irp, status=status,
                   function=function, info=info, bus=bus, device=device,
                   endpoint=endpoint, transfer=transfer,
                   payload=blob[pos+header_len:pos+caplen])
        pos += caplen


def strip_ftdi_status(payload, packet_size):
    if packet_size < 3:
        raise ValueError('Invalid USB maximum packet size')
    data = bytearray()
    statuses = []
    for pos in range(0, len(payload), packet_size):
        block = payload[pos:pos+packet_size]
        if len(block) < 2:
            raise ValueError('FTDI IN packet shorter than its two status bytes')
        statuses.append(block[:2].hex(' ').upper())
        data.extend(block[2:])
    return bytes(data), statuses


def ds2_frames(stream):
    """Keep every rejected byte visible; never silently normalize a trace."""
    frames, rejected = [], []
    pos = 0
    while pos < len(stream):
        if len(stream)-pos < 2:
            break
        n = stream[pos+1]
        if stream[pos] != 0x12 or n < 4:
            rejected.append(pos)
            pos += 1
            continue
        if pos+n > len(stream):
            break
        frame = stream[pos:pos+n]
        if reduce(xor, frame) != 0:
            rejected.append(pos)
            pos += 1
            continue
        frames.append(dict(offset=pos, length=n, command_or_reply=f'{frame[2]:02X}', hex=frame.hex(' ').upper()))
        pos += n
    return dict(frames=frames, rejected_byte_offsets=rejected,
                trailing_bytes=stream[pos:].hex(' ').upper())


def decode(blob, bus, device, in_ep, out_ep, packet_size=64):
    if not in_ep & 0x80 or out_ep & 0x80 or in_ep == 0x80 or out_ep == 0:
        raise ValueError('Specify actual non-control bulk IN and OUT endpoints')
    streams = {'TX':bytearray(), 'RX':bytearray()}
    transfers, controls, errors = [], [], []
    selected = 0
    for p in packets(blob):
        if (p['bus'], p['device']) != (bus, device):
            continue
        selected += 1
        completed = bool(p['info'] & 1)
        if completed and p['status'] != 0:
            errors.append({k:v for k,v in p.items() if k != 'payload'})
        if p['transfer'] == 2:
            controls.append({**{k:v for k,v in p.items() if k != 'payload'},
                             'hex':p['payload'].hex(' ').upper()})
            continue
        if p['transfer'] != 3:
            continue
        if p['endpoint'] == in_ep and completed:
            direction = 'RX'
            if p['status']:
                continue
            data, statuses = strip_ftdi_status(p['payload'], packet_size)
        elif p['endpoint'] == out_ep and not completed:
            direction, data, statuses = 'TX', p['payload'], []
        else:
            continue
        offset = len(streams[direction])
        streams[direction].extend(data)
        transfers.append(dict(packet=p['index'], time_us=p['time_us'], irp=p['irp'],
                              direction=direction, offset=offset, status=p['status'],
                              hex=data.hex(' ').upper(), ftdi_status=statuses))
    if not selected:
        raise ValueError('No records match the selected USB bus/device')
    parsed = {k:ds2_frames(v) for k,v in streams.items()}
    report = dict(pcap_sha256=hashlib.sha256(blob).hexdigest(),
                  selection=dict(bus=bus, device=device, in_endpoint=in_ep, out_endpoint=out_ep, usb_packet_size=packet_size),
                  selected_packets=selected, transfers=transfers, usb_control_records=controls,
                  usb_errors=errors, ds2=parsed,
                  tx_command_counts=dict(Counter(f['command_or_reply'] for f in parsed['TX']['frames'])),
                  limitation='Offline extraction only. TX means USB submission, not proof of flash success. RX includes cable echo. Capture loss cannot be ruled out from PCAP framing alone. No protocol replay or hardware writer is implemented.')
    return report, {k:bytes(v) for k,v in streams.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pcap', type=Path)
    for name in ('bus','device','in-endpoint','out-endpoint'):
        ap.add_argument('--'+name, type=lambda s:int(s,0), required=True)
    ap.add_argument('--packet-size', type=int, default=64)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    report, streams = decode(args.pcap.read_bytes(), args.bus, args.device,
                             args.in_endpoint, args.out_endpoint, args.packet_size)
    args.out.mkdir(parents=True, exist_ok=False)
    for direction, data in streams.items():
        (args.out/(direction.lower()+'.bin')).write_bytes(data)
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(output=str(args.out), stream_bytes={k:len(v) for k,v in streams.items()},
                          usb_errors=len(report['usb_errors']), commands=report['tx_command_counts']),indent=2))


if __name__ == '__main__':
    main()
