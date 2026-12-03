"""Offline audit only: reconstruct observed programming payload, never replay it."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from decode_usbpcap import decode


def audit(capture, source, output):
    raw = capture.read_bytes()
    report, streams = decode(raw,2,2,0x81,2,64)
    for direction, parsed in report['ds2'].items():
        if parsed['rejected_byte_offsets'] or parsed['trailing_bytes']:
            raise ValueError(f'Incomplete {direction} stream')
    tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
    rx = [bytes.fromhex(f['hex']) for f in report['ds2']['RX']['frames']]
    if len(rx) != 2*len(tx) or rx[::2] != tx:
        raise ValueError('Missing echo or response')
    writes = [(i,f) for i,f in enumerate(tx) if f[2:4] == b'\x07\x02']
    if len(writes) < 2:
        raise ValueError('No complete programming payload observed')
    # First observed transfer fills 96 bytes at 0x8010 with FF. Preserve it separately.
    preindex, pre = writes[0]
    if pre[4:8] != bytes.fromhex('00 80 10 60') or pre[8:-1] != b'\xff'*96:
        raise ValueError('Unexpected initial transfer; do not silently discard it')
    image = bytearray()
    address = 0x8010
    blocks = []
    for index,f in writes[1:]:
        a = int.from_bytes(f[4:7],'big')
        n = f[7]
        if a != address or len(f[8:-1]) != n:
            raise ValueError('Non-contiguous programming payload')
        image.extend(f[8:-1])
        blocks.append(dict(command_index=index,address=a,length=n))
        address += n
    for index,f in writes:
        reply = rx[2*index+1]
        if reply[2:9] != b'\xa0'+f[3:8]+b'\x01':
            raise ValueError('Unexpected programming acknowledgement')
    original = source.read_bytes()
    if len(original) != 32768 or address != 0x10000 or image != original[16:]:
        raise ValueError('Programming payload does not match supplied 32-KiB source')
    # Frame offsets allow timestamps to be recovered even when USB transfers split a frame.
    def frame_time(frame):
        start = frame['offset']
        for t in report['transfers']:
            if t['direction'] == 'TX' and t['offset'] <= start < t['offset']+len(bytes.fromhex(t['hex'])):
                return t['time_us']
        raise ValueError('Missing timestamp')
    first_write = frame_time(report['ds2']['TX']['frames'][preindex])
    last_write = frame_time(report['ds2']['TX']['frames'][writes[-1][0]])
    errors_during = [e for e in report['usb_errors'] if first_write <= e['time_us'] <= last_write]
    output.mkdir(exist_ok=False)
    (output/'observed_calibration_8010_ffff.bin').write_bytes(image)
    summary = dict(pcap_sha256=hashlib.sha256(raw).hexdigest(),
        input_sha256=hashlib.sha256(original).hexdigest(),
        commands=len(tx),echoes_and_replies_complete=True,
        initial_ff_transfer=dict(address=0x8010,bytes=96,command_index=preindex),
        data_blocks=len(blocks),block_sizes=dict(Counter(b['length'] for b in blocks)),
        range_start=0x8010,range_end_exclusive=address,payload_bytes=len(image),
        payload_matches_source_offset_0x10=True,
        first_16_input_bytes_not_transmitted_by_observed_07_02_commands=True,
        programming_payload_duration_seconds=(last_write-first_write)/1e6,
        usb_error_records_total=len(report['usb_errors']),
        usb_errors_during_payload=errors_during,blocks=blocks,
        limitation='Observed command 07/02 payload and replies only. Does not prove erase semantics, persistence after reset, checksum algorithm, safe retry/recovery, or writer readiness. Not a replay script.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='blocks'},indent=2))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path);p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();audit(a.capture,a.source,a.output)
