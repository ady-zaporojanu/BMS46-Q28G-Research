"""Analysis in memory only: no combined/repaired BIN is written."""
from pathlib import Path
from functools import reduce
from operator import xor
import re,json
root=Path(__file__).resolve().parents[2]
sources=[('quickflash','evidence/full_read/quickflash106_live/proxy.log'),('bmw_lab','logs/identify_20261115_131931_770_56b0d6.log')]
image=bytearray(b'\xff'*262144);covered=set();differences=[];used=[]
for kind,path in sources:
 events=[]
 for line in (root/path).read_text(encoding='utf-8-sig').splitlines():
  pattern=r' TX ([0-9A-F ]+)$' if kind=='quickflash' else r' TX \w+ ([0-9A-F ]+)$'
  m=re.search(pattern,line)
  if m:events.append([bytes.fromhex(m[1]),bytearray()])
  m=re.search(r' RX ([0-9A-F ]+)$',line)
  if m and events:events[-1][1].extend(bytes.fromhex(m[1]))
 added=0
 for tx,rx in events:
  if len(tx)!=9 or tx[:4]!=bytes.fromhex('12090600'):continue
  a=int.from_bytes(tx[4:7],'big');n=tx[7];frame=rx[len(tx):]
  if not rx.startswith(tx) or len(frame)!=n+4 or frame[2]!=160 or reduce(xor,frame,0):continue
  for i,b in enumerate(frame[3:-1]):
   if a+i in covered and image[a+i]!=b:differences.append(hex(a+i))
   if a+i not in covered:added+=1
   image[a+i]=b;covered.add(a+i)
 used.append(dict(source=path,added_bytes=added))
assert len(covered)==211136
def crc(data):
 value=0
 for b in data:
  value^=b
  for _ in range(8):value=(value>>1)^(0xA001 if value&1 else 0)
 return value
checks=[]
for name,data,offset in [('boot',image[:0x3F46],0x3F46),('program',image[0x10000:0x14454]+image[0x144D0:0x37560],0x37560),('calibration',image[0x8040:0xFFFA],0xFFFA)]:
 stored=int.from_bytes(image[offset:offset+2],'big');computed=crc(data);checks.append(dict(region=name,stored=f'{stored:04X}',computed=f'{computed:04X}',valid=stored==computed))
r=dict(purpose='Analysis only: union of valid RX from two sessions; no BIN saved; does not replace a completed Full read',covered_bytes=len(covered),sources=used,overlap_differences=differences,checksums=checks)
Path(__file__).with_name('cross_capture_crc_analysis.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
