"""Describe missing/bad frames in a Full capture without accepting them as data."""
import hashlib,json,re,sys
from pathlib import Path
from functools import reduce
from operator import xor
log,bin_path=map(Path,sys.argv[1:3]);text=log.read_text(encoding='utf-8-sig');binary=bin_path.read_bytes()
assert len(binary)==262144
events=[]
for line in text.splitlines():
    m=re.search(r' TX ([0-9A-F ]+)$',line)
    if m:events.append(dict(tx=bytes.fromhex(m[1]),rx=bytearray()))
    m=re.search(r' RX ([0-9A-F ]+)$',line)
    if m and events:events[-1]['rx'].extend(bytes.fromhex(m[1]))
plan=[(int(a,16),int(n)) for a,n in (l.split() for l in Path(__file__).with_name('fixtures').joinpath('q28g_full_plan.txt').read_text().splitlines())]
memory=[e for e in events if e['tx'][:4]==bytes.fromhex('12090600')][1:]
assert len(memory)==len(plan)
issues=[];good_bytes=0;good_saved_differences=0
for e,(address,n) in zip(memory,plan):
    tx=e['tx'];rx=bytes(e['rx']);assert int.from_bytes(tx[4:7],'big')==address and tx[7]==n
    frame=rx[len(tx):]
    valid=(rx.startswith(tx) and len(frame)==n+4 and frame[:3]==bytes([18,n+4,160]) and reduce(xor,frame,0)==0)
    if valid:
        good_bytes+=n;good_saved_differences+=sum(a!=b for a,b in zip(binary[address:address+n],frame[3:-1]))
    else:
        issues.append(dict(address=f'{address:06X}',bytes_requested=n,rx_bytes=len(rx),raw_rx=rx.hex(),
                           saved_repeats_previous_block=binary[address:address+n]==binary[address-n:address],
                           saved_all_ff=all(b==255 for b in binary[address:address+n])))
def crc(data):
    value=0
    for b in data:
        value^=b
        for _ in range(8):value=(value>>1)^(0xA001 if value&1 else 0)
    return value
checks=[]
for name,data,offset in [('boot',binary[:0x3F46],0x3F46),('program',binary[0x10000:0x14454]+binary[0x144D0:0x37560],0x37560),('calibration',binary[0x8040:0xFFFA],0xFFFA)]:
    stored=int.from_bytes(binary[offset:offset+2],'big');calculated=crc(data)
    checks.append(dict(region=name,stored=f'{stored:04X}',calculated=f'{calculated:04X}',valid=stored==calculated))
print(json.dumps(dict(outcome='REJECTED' if issues or good_saved_differences or not all(c['valid'] for c in checks) else 'VALID',
    source='LIVE ECU QuickFlash capture',log=str(log),bin=str(bin_path),missing_or_bad_blocks=issues,
    valid_rx_bytes=good_bytes,valid_rx_saved_differences=good_saved_differences,crcs=checks,
    sha256=hashlib.sha256(binary).hexdigest()),indent=2))
