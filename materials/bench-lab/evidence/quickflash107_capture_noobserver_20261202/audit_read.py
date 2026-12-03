"""Offline audit; never communicates with ECU."""
from pathlib import Path
from collections import Counter
import re, json, hashlib
from functools import reduce
from operator import xor

root = Path(__file__).resolve().parent
log = (root/'capture.log').read_text()
events = []
for line in log.splitlines():
    m = re.fullmatch(r'(\S+) seq=(\d+) tid=(\d+) (RX|TX_BEGIN|TX_END) status=(\d+) requested=(\d+) transferred=(\d+) data=(.*)',line)
    assert m, line
    time,seq,tid,kind,status,requested,done,raw = m.groups()
    events.append(dict(time=time,seq=int(seq),kind=kind,status=int(status),requested=int(requested),done=int(done),data=bytes.fromhex(raw)))
assert [e['seq'] for e in events] == list(range(1,len(events)+1))
assert all(e['status'] == 0 for e in events)
tx = [e['data'] for e in events if e['kind']=='TX_BEGIN']
for e in events:
    if e['kind']=='TX_BEGIN':
        end = events[e['seq']]
        assert end['kind']=='TX_END' and end['done']==end['requested']==len(e['data'])
rx = b''.join(e['data'] for e in events if e['kind']=='RX')
frames=[]
while rx:
    assert len(rx)>=2 and rx[1]>=4
    n=rx[1];frame,rx=rx[:n],rx[n:]
    assert len(frame)==n and frame[0]==0x12 and reduce(xor,frame)==0
    frames.append(frame)
assert len(frames)==len(tx)*2 and frames[::2]==tx
poll=bytes.fromhex('12 09 07 0F 00 00 00 00 13')
allowed={bytes.fromhex(x) for x in ('12 04 00 16','12 04 0D 1B','12 09 06 00 03 FD 60 0D 8E')}
assembled=bytearray()
for request,response in zip(frames[::2],frames[1::2]):
    if request==poll:
        assert response==bytes.fromhex('12 04 A2 B4')
    elif request in allowed:
        assert response[2]==0xA0
    else:
        assert request[2]==6 and len(request)==9
        address=int.from_bytes(request[3:7],'big'); count=request[7]
        assert address==0x8000+len(assembled) and count==min(96,32768-len(assembled))
        assert response[2]==0xA0 and len(response[3:-1])==count
        assembled.extend(response[3:-1])
assert len(assembled)==32768
reference=root.parent/'quickflash107_live_write_20261202/POST_STANDARD_FLASH_VERIFY/WBA00000000000001_BMS46_1430940_partial.bin'
assert assembled==reference.read_bytes()
(root/'CAPTURE_RECONSTRUCTED_READBACK.bin').write_bytes(assembled)
out=dict(status='READ_RECONSTRUCTED_WITH_E1_AND_RETRY_DELAY',observed_ui_elapsed='02:08',
         tx_commands=len(tx),poll_07_0f_count=tx.count(poll),
         reply_counts=dict(Counter(f'{r[2]:02X}' for r in frames[1::2])),
         partial_bytes=len(assembled),partial_sha256=hashlib.sha256(assembled).hexdigest(),
         matches_post_standard_flash_readback=True,
         capture_sha256=hashlib.sha256((root/'capture.log').read_bytes()).hexdigest(),
         scope='No Flash Tune executed. Do not treat command 07/0F polling with A2 replies as a successful write sequence. Removing the .NET observer alone did not remove E1.')
(root/'audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
