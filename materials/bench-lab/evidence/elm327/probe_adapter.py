"""Bounded local ELM queries on the Bluetooth port mapped to OBDII.
No OBD data requests, reset, programming, or persistent parameter writes.
"""
import datetime,json,time
from pathlib import Path
import serial
from serial.tools import list_ports

ROOT=Path(__file__).resolve().parent
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')
target=ROOT/('adapter_probe_'+stamp+'.json')
log=ROOT/('adapter_probe_'+stamp+'.jsonl')
PORT='COM7'
MAC='1CA135698DC5'
QUERIES=('ATI','AT@1','AT@2','ATDP','ATDPN','ATRV','ATIGN','ATPPS')
def emit(event):
 event['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 with log.open('a',encoding='utf-8') as out:out.write(json.dumps(event)+'\n')
 print(json.dumps(event),flush=True)
ports=[dict(device=p.device,description=p.description,hwid=p.hwid) for p in list_ports.comports()]
matches=[p for p in ports if p['device'].upper()==PORT and MAC in p['hwid'].upper()]
if len(matches)!=1:raise RuntimeError('COM7 is not uniquely mapped to the observed OBDII Bluetooth address')
result=dict(purpose='Local read-only ELM AT queries; no ECU request',port=matches[0],host_port_baud=38400,responses=[])
wire=None
try:
 emit(dict(event='opening',device=matches[0]))
 wire=serial.Serial(port=None,baudrate=38400,bytesize=8,parity='N',stopbits=1,timeout=.1,write_timeout=2,xonxoff=False,rtscts=False,dsrdtr=False)
 wire.dtr=False;wire.rts=False;wire.port=PORT;wire.open()
 initial=wire.read(4096);emit(dict(event='opened',initial_rx_hex=initial.hex()))
 for command in QUERIES:
  if command not in QUERIES:raise RuntimeError('Query not allowlisted')
  packet=(command+'\r').encode('ascii');start=time.monotonic()
  emit(dict(event='tx',ascii=command,hex=packet.hex()))
  if wire.write(packet)!=len(packet):raise RuntimeError('Short AT write')
  response=bytearray()
  while time.monotonic()-start<5 and len(response)<8192:
   response.extend(wire.read(max(1,min(wire.in_waiting,1024))))
   if b'>' in response:break
  row=dict(command=command,response_ascii=response.decode('ascii','backslashreplace'),response_hex=response.hex(),seconds=round(time.monotonic()-start,3),prompt=b'>' in response)
  result['responses'].append(row);emit(dict(event='response',**row))
  if not row['prompt']:raise TimeoutError('No ELM prompt; no subsequent queries sent')
  if command=='ATI' and b'ELM' not in response.upper() and b'STN' not in response.upper():raise RuntimeError('Unrecognized interpreter; stopped')
  time.sleep(.15)
except Exception as exc:
 result['error']=type(exc).__name__+': '+str(exc);emit(dict(event='error',message=result['error']))
finally:
 if wire is not None and wire.is_open:wire.close()
 emit(dict(event='closed'))
 target.write_text(json.dumps(result,indent=2),encoding='utf-8')
 print('REPORT '+str(target),flush=True)
