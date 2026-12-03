"""Compare a validated BMW Lab Full with each valid frame of a QuickFlash capture.
Missing/corrupt QuickFlash blocks are reported, never filled from another file.
"""
import json,re,sys,hashlib
from pathlib import Path
from functools import reduce
from operator import xor
own_path,log_path,qf_bin_path=map(Path,sys.argv[1:4])
own=own_path.read_bytes();saved=qf_bin_path.read_bytes();assert len(own)==len(saved)==262144
text=log_path.read_text(encoding='utf-8-sig');events=[]
for line in text.splitlines():
    m=re.search(r' TX ([0-9A-F ]+)$',line)
    if m:events.append(dict(tx=bytes.fromhex(m[1]),rx=bytearray()))
    m=re.search(r' RX ([0-9A-F ]+)$',line)
    if m and events:events[-1]['rx'].extend(bytes.fromhex(m[1]))
plan=[(int(a,16),int(n)) for a,n in (l.split() for l in Path(__file__).with_name('fixtures').joinpath('q28g_full_plan.txt').read_text().splitlines())]
memory=[e for e in events if e['tx'][:4]==bytes.fromhex('12090600')][1:]
assert len(memory)==len(plan)
compared=0;differences=[];unverified=[]
for e,(address,n) in zip(memory,plan):
    tx=e['tx'];rx=bytes(e['rx']);assert int.from_bytes(tx[4:7],'big')==address and tx[7]==n
    frame=rx[len(tx):]
    valid=(rx.startswith(tx) and len(frame)==n+4 and frame[:3]==bytes([18,n+4,160]) and reduce(xor,frame,0)==0)
    if not valid:unverified.append(dict(address=f'{address:06X}',bytes=n));continue
    compared+=n
    for i,(a,b) in enumerate(zip(own[address:address+n],frame[3:-1])):
        if a!=b:differences.append(dict(address=f'{address+i:06X}',bmw_lab=f'{a:02X}',quickflash_rx=f'{b:02X}'))
disk_differences=[dict(address=f'{i:06X}',bmw_lab=f'{a:02X}',quickflash_saved=f'{b:02X}') for i,(a,b) in enumerate(zip(own,saved)) if a!=b]
print(json.dumps(dict(source='comparison of live captures; excluded bad frames remain unverified by QuickFlash',
    bmw_lab_bin=str(own_path),quickflash_log=str(log_path),quickflash_bin=str(qf_bin_path),
    valid_rx_compared_bytes=compared,valid_rx_differences=differences,unverified_quickflash_blocks=unverified,
    saved_bin_different_bytes=len(disk_differences),saved_bin_differences=disk_differences,
    bmw_lab_sha256=hashlib.sha256(own).hexdigest()),indent=2))
