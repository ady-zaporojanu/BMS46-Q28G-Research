"""Reproducible, offline audit of the operator's two full writes. No device I/O."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'usb_capture_tools_20261202'))
from decode_usbpcap import decode, ds2_frames


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    source = (HERE / 'operator-selected-full.bin').read_bytes()
    report, streams = decode((HERE / 'quickflash-full-capture.pcap').read_bytes(), 2, 2, 0x81, 2, 64)
    assert len(source) == 0x40000
    assert not report['usb_errors']
    for direction in ('TX', 'RX'):
        assert not report['ds2'][direction]['rejected_byte_offsets']
        assert not report['ds2'][direction]['trailing_bytes']
        assert streams[direction] == (HERE / 'decoded' / (direction.lower() + '.bin')).read_bytes()
    groups = []
    for transfer in report['transfers']:
        if transfer['direction'] == 'TX':
            groups.append({'tx': transfer, 'rx': []})
        elif groups and transfer['hex']:
            groups[-1]['rx'].append(transfer)
    assert len(groups) == 1857
    for i, group in enumerate(groups):
        group['index'] = i
        group['sent'] = bytes.fromhex(group['tx']['hex'])
        parsed = ds2_frames(b''.join(bytes.fromhex(t['hex']) for t in group['rx']))
        assert not parsed['rejected_byte_offsets'] and not parsed['trailing_bytes']
        group['frames'] = [bytes.fromhex(f['hex']) for f in parsed['frames']]
        assert group['frames'] and group['frames'][0] == group['sent'], (i, 'missing/mismatched echo')
        assert len(group['frames']) in (1, 2), (i, 'unexpected response count')
    modes = {}
    sequences = {}
    for mode, first, last in [('fast', 3, 928), ('normal', 932, 1856)]:
        selected = groups[first:last+1]
        blocks, segments, exceptions, controls = [], [], [], []
        sequence = []
        for g in selected:
            sent, frames = g['sent'], g['frames']
            response = frames[1] if len(frames) == 2 else b''
            sequence.append(dict(index=g['index'], time_us=g['tx']['time_us'],
                                 tx=sent.hex(), rx=[f.hex() for f in frames],
                                 last_rx_time_us=g['rx'][-1]['time_us']))
            if not response or response[2] != 0xA0:
                exceptions.append(dict(index=g['index'], tx=sent.hex(), response=response.hex()))
            if sent[2:4] != b'\x07\x02':
                controls.append(dict(index=g['index'], tx=sent.hex(), response=response.hex()))
                continue
            assert response and response[2] == 0xA0, (g['index'], 'data not acknowledged')
            address, count, payload = int.from_bytes(sent[4:7], 'big'), sent[7], sent[8:-1]
            assert count == len(payload)
            assert len(response) == 10 and response[3:8] == sent[3:8] and response[8] == 1, (g['index'], 'data ACK fields/status differ')
            block = dict(index=g['index'], address=address, count=count, payload_hex=payload.hex(),
                         response_hex=response.hex())
            blocks.append(block)
            if not segments or segments[-1]['end_exclusive'] != address:
                segments.append(dict(start=address, end_exclusive=address+count,
                                     first_index=g['index'], last_index=g['index'], block_count=1,
                                     payload_hex=payload.hex()))
            else:
                s = segments[-1]
                s['end_exclusive'] += count
                s['last_index'] = g['index']
                s['block_count'] += 1
                s['payload_hex'] += payload.hex()
        assert len(blocks) == 892
        mismatches = []
        for s in segments:
            payload = bytes.fromhex(s.pop('payload_hex'))
            s['byte_count'] = len(payload)
            s['sha256'] = sha(payload)
            s['range_hex'] = f"0x{s['start']:06X}..0x{s['end_exclusive']:06X} (end exclusive)"
            if s['start'] >= 0xFF0000:
                s['classification'] = 'High-address transfer; purpose not yet independently established'
                (HERE / f'{mode}-high-address-payload.bin').write_bytes(payload)
            elif s['start'] == 0x8010 and len(payload) == 96:
                assert payload == b'\xff' * 96
                s['classification'] = '96-byte FF prefill, overwritten by subsequent calibration blocks'
            else:
                s['classification'] = 'BIN-addressed payload'
                expected = source[s['start']:s['end_exclusive']]
                assert len(expected) == len(payload)
                diffs = [s['start']+i for i, (a,b) in enumerate(zip(payload, expected)) if a != b]
                s['different_bytes_from_selected_bin'] = len(diffs)
                s['different_addresses_hex'] = [f'{a:06X}' for a in diffs]
                mismatches.extend(diffs)
        start = selected[0]['tx']['time_us']
        finish = selected[-1]['rx'][-1]['time_us']
        covered = set()
        for s in segments:
            if s['classification'] == 'BIN-addressed payload':
                covered.update(range(s['start'], s['end_exclusive']))
        omitted = []
        for address in range(len(source)):
            if address in covered:
                continue
            if not omitted or omitted[-1]['end_exclusive'] != address:
                omitted.append(dict(start=address, end_exclusive=address+1))
            else:
                omitted[-1]['end_exclusive'] += 1
        for s in omitted:
            s['range_hex'] = f"0x{s['start']:06X}..0x{s['end_exclusive']:06X} (end exclusive)"
            s['byte_count'] = s['end_exclusive']-s['start']
            s['non_FF_bytes_in_source'] = sum(b != 255 for b in source[s['start']:s['end_exclusive']])
        modes[mode] = dict(first_tx_index=first, last_tx_index=last,
                           capture_duration_seconds=(finish-start)/1e6,
                           ui_duration=('01:39' if mode == 'fast' else '06:28'),
                           data_blocks=len(blocks), acknowledged_data_blocks=len(blocks),
                           bin_addressed_bytes=len(covered), omitted_bin_ranges=omitted,
                           payload_size_histogram=dict(Counter(b['count'] for b in blocks)),
                           segments=segments, non_A0_or_missing_responses=exceptions,
                           non_data_commands=controls,
                           different_bin_payload_bytes=len(mismatches))
        sequences[mode] = blocks
        (HERE / f'{mode}-sequence.json').write_text(json.dumps(sequence, indent=2)+'\n')
        (HERE / f'{mode}-blocks.json').write_text(json.dumps(blocks, indent=2)+'\n')
    same = all((a['address'], a['count'], a['payload_hex']) ==
               (b['address'], b['count'], b['payload_hex'])
               for a,b in zip(sequences['fast'],sequences['normal']))
    usb_controls = []
    for c in report['usb_control_records']:
        raw = bytes.fromhex(c['hex'])
        if c['info'] & 1 or len(raw) != 8 or raw[:2] != b'\x40\x03':
            continue
        usb_controls.append(dict(time_us=c['time_us'], packet=c['index'], setup_hex=c['hex'],
                                 value=int.from_bytes(raw[2:4], 'little'),
                                 index=int.from_bytes(raw[4:6], 'little'),
                                 preceding_tx_index=max((g['index'] for g in groups if g['tx']['time_us'] <= c['time_us']), default=None)))
    result = dict(pcap_sha256=report['pcap_sha256'], selected_bin_sha256=sha(source),
                  usb_errors=0, tx_frames=len(report['ds2']['TX']['frames']),
                  rx_frames_including_echo=len(report['ds2']['RX']['frames']),
                  echo_only_tx_indices=[g['index'] for g in groups if len(g['frames'])==1],
                  fast_normal_data_identical=same, modes=modes, ftdi_set_baud_controls=usb_controls,
                  independent_post_full_readback=False,
                  limitations=['Acknowledged transmission and QuickFlash completion do not substitute for independent readback.',
                               'High-address block purpose and full-flash recovery behavior are not established.',
                               'Non-A0 control responses are preserved, not reclassified as success.',
                               'Power cycling between operations was not independently observed.'])
    (HERE / 'full-write-audit.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'modes'}, indent=2))
    for mode, data in modes.items():
        print(mode, json.dumps({k:v for k,v in data.items() if k not in ('non_data_commands','segments')}, indent=2))
        print('segments',json.dumps(data['segments'],indent=2))


if __name__ == '__main__':
    main()
