"""One follow-up to inspect the malformed OBD reply with headers visible.
Also tests acceptance of 9600 ISO baud configuration without ECU traffic,
then restores the documented 10400 default before the sole OBD read.
"""
import datetime,json,time
from pathlib import Path
import serial
from serial.tools import list_ports
root=Path(__file__).resolve().parent
path=root/('headers_probe_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')+'.json')
events=[];wire=None
allowed={'ATI','ATDPN','ATPC','ATIB96','ATIB10','ATH1','ATH0','0100','ATKW'}
def send(command,timeout=4):
 assert command in allowed
 wire.write((command+'\r').encode('ascii'));start=time.monotonic();rx=bytearray()
 while time.monotonic()-start<timeout and len(rx)<8192:
  rx.extend(wire.read(max(1,min(wire.in_waiting,1024))))
  if b'>' in rx:break
 row=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tx=command,rx=rx.decode('ascii','backslashreplace'),hex=rx.hex(),seconds=round(time.monotonic()-start,3));events.append(row)
 print(json.dumps(row),flush=True);path.write_text(json.dumps(events,indent=2))
 if b'>' not in rx:raise TimeoutError('Missing prompt')
 return bytes(rx)
try:
 assert any(p.device=='COM7' and '1CA135698DC5' in p.hwid.upper() for p in list_ports.comports())
 wire=serial.Serial(port=None,baudrate=38400,timeout=.1,write_timeout=2);wire.dtr=False;wire.rts=False;wire.port='COM7';wire.open()
 if wire.read(4096):raise RuntimeError('Unexpected initial data')
 assert b'ELM327' in send('ATI')
 assert send('ATDPN').replace(b'ATDPN',b'').replace(b'>',b'').strip()==b'3'
 assert b'OK' in send('ATPC')
 send('ATIB96')
 assert b'OK' in send('ATIB10')
 assert b'OK' in send('ATH1')
 send('0100',15)
 send('ATKW')
finally:
 if wire is not None and wire.is_open:
  for command in ('ATPC','ATIB10','ATH0'):
   try:send(command)
   except Exception as ex:print(type(ex).__name__+': '+str(ex),flush=True)
  wire.close()
 print('CLOSED; REPORT '+str(path),flush=True)
