import json
from collections import Counter
from pathlib import Path
here=Path(__file__).resolve().parent
r=json.loads((here/'decoded/report.json').read_text())
tx=[bytes.fromhex(f['hex']) for f in r['ds2']['TX']['frames']]
rx=[bytes.fromhex(f['hex']) for f in r['ds2']['RX']['frames']]
print('FRAME COUNTS',len(tx),len(rx),'PAIRED',len(rx)==2*len(tx) and rx[::2]==tx)
print('PARSING',[(d,len(r['ds2'][d]['rejected_byte_offsets']),r['ds2'][d]['trailing_bytes']) for d in ('TX','RX')])
print('07 SUBCOMMANDS',Counter(f[3] for f in tx if f[2]==7))
for i,f in enumerate(tx):
    if f[2]==7 and f[3]==2:continue
    print(i,f.hex(' '),'RX',rx[2*i+1].hex(' ') if len(rx)==2*len(tx) else '?')
data=[(i,f) for i,f in enumerate(tx) if f[2:4]==b'\x07\x02']
segments=[]
for i,f in data:
    addr=int.from_bytes(f[4:7],'big');n=f[7]
    if not segments or segments[-1]['end']!=addr:
        segments.append(dict(first=i,last=i,start=addr,end=addr+n,blocks=1,bytes=n))
    else:
        s=segments[-1];s.update(last=i,end=addr+n,blocks=s['blocks']+1,bytes=s['bytes']+n)
print('DATA SEGMENTS',json.dumps(segments,indent=2))
import sys
sys.path.insert(0,str(here.parents[1]/'usb_capture_tools_20261202'))
from decode_usbpcap import ds2_frames
groups=[]
for t in r['transfers']:
    if t['direction']=='TX':groups.append(dict(tx=t,rx=[]))
    elif groups and t['hex']:groups[-1]['rx'].append(t)
print('USB TX GROUPS',len(groups))
for i,g in enumerate(groups):
    sent=bytes.fromhex(g['tx']['hex'])
    received=b''.join(bytes.fromhex(t['hex']) for t in g['rx'])
    p=ds2_frames(received)
    frames=[bytes.fromhex(f['hex']) for f in p['frames']]
    if len(frames)!=2 or frames[0]!=sent or frames[1][2]!=0xa0:
        print('EXCEPTION',i,sent.hex(' '),'RX',received.hex(' '))
