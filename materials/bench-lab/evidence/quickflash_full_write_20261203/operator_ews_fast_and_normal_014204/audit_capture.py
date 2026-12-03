"""Offline evidence audit only. Does not connect to, patch, or write any ECU."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'usb_capture_tools_20261202'))
from decode_usbpcap import decode, ds2_frames


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    report, streams = decode((HERE/'quickflash-full-capture.pcap').read_bytes(),2,2,0x81,2,64)
    output = HERE/'decoded'
    output.mkdir(exist_ok=True)
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    for direction, data in streams.items():
        (output/(direction.lower()+'.bin')).write_bytes(data)
        parsed=report['ds2'][direction]
        assert not parsed['rejected_byte_offsets'] and not parsed['trailing_bytes']
    assert not report['usb_errors']
    groups=[]
    for t in report['transfers']:
        if t['direction']=='TX':
            groups.append(dict(index=len(groups),tx=t,rx=[]))
        elif groups and t['hex']:
            groups[-1]['rx'].append(t)
    for g in groups:
        g['sent']=bytes.fromhex(g['tx']['hex'])
        parsed=ds2_frames(b''.join(bytes.fromhex(t['hex']) for t in g['rx']))
        assert not parsed['rejected_byte_offsets'] and not parsed['trailing_bytes']
        g['frames']=[bytes.fromhex(f['hex']) for f in parsed['frames']]
        assert g['frames'] and g['frames'][0]==g['sent'], (g['index'],'echo')
        assert len(g['frames']) in (1,2), (g['index'],'response count')
    starts=[g['index'] for g in groups if g['sent']==bytes.fromhex('12 09 07 06 00 00 00 00 1a')]
    ends=[g['index'] for g in groups if g['sent']==bytes.fromhex('12 09 07 0f 03 fd 60 00 8d')]
    assert len(starts)==2 and len(ends)==2 and starts[0]<ends[0]<starts[1]<ends[1], (starts,ends)
    source=(HERE/'operator-selected-full.bin').read_bytes()
    baseline_dir=HERE.parent/'operator_fast_and_normal_0122'
    baseline_source=(baseline_dir/'operator-selected-full.bin').read_bytes()
    assert source==baseline_source, 'Baseline is a different selected input'
    modes={}
    sequences={}
    for mode,start,end in zip(('fast','normal'),starts,ends):
        blocks=[]
        exceptions=[]
        commands=[]
        timeline=[]
        for g in groups[start:end+1]:
            sent,frames=g['sent'],g['frames']
            response=frames[1] if len(frames)==2 else b''
            timeline.append(dict(index=g['index'],tx_time_us=g['tx']['time_us'],
                                 tx=sent.hex(), rx=[f.hex() for f in frames],
                                 last_rx_time_us=g['rx'][-1]['time_us']))
            if not response or response[2]!=0xa0:
                exceptions.append(dict(index=g['index'],tx=sent.hex(),response=response.hex()))
            if sent[2:4]!=b'\x07\x02':
                commands.append(dict(index=g['index'],tx=sent.hex(),response=response.hex()))
                continue
            address,count,payload=int.from_bytes(sent[4:7],'big'),sent[7],sent[8:-1]
            assert count==len(payload)
            assert len(response)==10 and response[2]==0xa0 and response[3:8]==sent[3:8] and response[8]==1, (g['index'],'ACK')
            blocks.append(dict(index=g['index'],address=address,count=count,
                               payload_hex=payload.hex(),response_hex=response.hex()))
        baseline=json.loads((baseline_dir/(mode+'-blocks.json')).read_text())
        assert len(blocks)==len(baseline)==892
        differences=[]
        for ordinal,(current,old) in enumerate(zip(blocks,baseline)):
            assert (current['address'],current['count'])==(old['address'],old['count']), (ordinal,'layout differs')
            changed=sum(a!=b for a,b in zip(bytes.fromhex(current['payload_hex']),bytes.fromhex(old['payload_hex'])))
            if changed:
                differences.append(dict(block_ordinal=ordinal,changed_bytes=changed,
                                        category=('high-address' if current['address']>=0xff0000 else 'BIN-addressed')))
        sequences[mode]=[(b['address'],b['count'],b['payload_hex']) for b in blocks]
        modes[mode]=dict(first_erase_index=start,last_finalize_index=end,
                        interval_seconds=(groups[end]['rx'][-1]['time_us']-groups[start]['tx']['time_us'])/1e6,
                        interval_note='First captured full-erase request through final control response; excludes identification/preparation.',
                        data_blocks=len(blocks),matching_positive_data_acks=len(blocks),
                        payload_size_histogram=dict(Counter(b['count'] for b in blocks)),
                        has_baud_change_command=any(g['sent'][2]==0x91 for g in groups[start:end+1]),
                        changed_payload_bytes_vs_nonpatch=sum(d['changed_bytes'] for d in differences),
                        changed_blocks_vs_nonpatch=differences,
                        non_A0_or_missing_control_responses=exceptions,non_data_commands=commands)
        (HERE/(mode+'-sequence.json')).write_text(json.dumps(timeline,indent=2)+'\n')
        (HERE/(mode+'-blocks.json')).write_text(json.dumps(blocks,indent=2)+'\n')
    result=dict(pcap_sha256=report['pcap_sha256'],source_sha256=sha(source),usb_errors=0,
                tx_frames=len(report['ds2']['TX']['frames']),rx_frames_with_echo=len(report['ds2']['RX']['frames']),
                echo_only_indices=[g['index'] for g in groups if len(g['frames'])==1],
                fast_normal_data_identical=sequences['fast']==sequences['normal'],modes=modes,
                independent_post_write_readback=False,
                limitation='Traffic observation only. No verification of immobilizer behavior, engine operation, recovery or a native full writer.')
    (HERE/'capture-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='modes'},indent=2))
    for mode,m in modes.items():
        print(mode,json.dumps({k:v for k,v in m.items() if k not in ('non_data_commands','non_A0_or_missing_control_responses','changed_blocks_vs_nonpatch')},indent=2))


if __name__=='__main__':
    main()
