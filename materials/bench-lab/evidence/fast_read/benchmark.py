"""Offline comparison of successful v0.6 reads with the captured QuickFlash transfer."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
def timestamp(line):
    return datetime.fromisoformat(re.sub(r'(\.\d{6})\d+', r'\1', line.split()[0]).replace('Z', '+00:00'))
quick_lines = (ROOT / 'evidence/quickflash106/live/proxy.log').read_text(encoding='utf-8-sig').splitlines()
quick_packets = []
for line in quick_lines:
    if ' TX ' not in line: continue
    packet = bytes.fromhex(line.split(' TX ',1)[1])
    if len(packet)==9 and packet[:4]==bytes.fromhex('12 09 06 00'):
        address = int.from_bytes(packet[4:7],'big')
        if 0x8000 <= address < 0x10000 and (address-0x8000)%96==0:
            quick_packets.append((line,packet))
assert len(quick_packets)==342
quick_end = next(line for line in reversed(quick_lines) if ' RX ' in line)
quick_seconds = (timestamp(quick_end)-timestamp(quick_packets[0][0])).total_seconds()
results = []
for path in sorted((ROOT / 'evidence/fast_read').glob('run[0-9].json')):
    audit=json.loads(path.read_text(encoding='utf-8-sig'))
    assert audit['audit']=='PASS' and audit['read_passes']==1 and audit['crc_valid']
    assert audit['quickflash_different_bytes']==0 and audit['voltage_samples']==0
    lines=(ROOT / audit['log']).read_text(encoding='utf-8-sig').splitlines()
    requests=[line for line in lines if ' TX PARTIAL_' in line]
    packets=[bytes.fromhex(line.split(' TX ',1)[1].split(' ',1)[1]) for line in requests]
    assert audit['read_retries']==0
    assert packets==[packet for _,packet in quick_packets]
    last_rx=next(line for line in reversed(lines) if ' RX ' in line)
    transfer_seconds=(timestamp(last_rx)-timestamp(requests[0])).total_seconds()
    results.append(dict(audit=str(path.relative_to(ROOT)),log=audit['log'],binary=audit['binary'],
                        total_read_seconds=round(audit['read_seconds'],3),transfer_seconds=round(transfer_seconds,3),
                        exact_quickflash_memory_request_sequence=True,read_retries=audit['read_retries'],
                        crc=audit['crc_stored'],sha256=audit['sha256']))
report=dict(application_sha256=hashlib.sha256((ROOT/'BMW Lab Identifier.exe').read_bytes()).hexdigest(),
            quickflash_transfer_seconds=round(quick_seconds,3),runs=results,
            measurement='Transfer: first memory TX through last memory RX. Total: identify through port close; excludes disk save.',
            limit='These successful bench runs do not prove the absence of all future communication failures.')
(ROOT/'evidence/fast_read/benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
