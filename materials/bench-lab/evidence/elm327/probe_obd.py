"""One generic read-only OBD request through the already selected ISO protocol.
Never send DS2 frames through the ELM formatter. No protocol search, resets,
clear-DTC, security access, erase, memory programming or persistent settings.
"""
import datetime,json,time
from pathlib import Path
import serial
from serial.tools import list_ports
ROOT=Path(__file__).resolve().parent
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')
path=ROOT/('obd_probe_'+stamp+'.json');log=path.with_suffix('.jsonl')
allowed={'ATI','ATDPN','0100','ATKW','ATPC'}
result={'purpose':'One OBD Mode 01 PID 00 read on previously selected ISO 9141-2','port':'COM7','events':[]}
wire=None
def emit(event):
 event['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();result['events'].append(event)
 with log.open('a',encoding='utf-8') as out:out.write(json.dumps(event)+'\n')
 print(json.dumps(event),flush=True)
def exchange(command,seconds=4):
 if command not in allowed:raise ValueError('Command not allowlisted')
 start=time.monotonic();wire.write((command+'\r').encode('ascii'));emit(dict(event='tx',ascii=command))
 data=bytearray()
 while time.monotonic()-start<seconds and len(data)<8192:
  data.extend(wire.read(max(1,min(wire.in_waiting,1024))))
  if b'>' in data:break
 emit(dict(event='rx',command=command,ascii=data.decode('ascii','backslashreplace'),hex=data.hex(),prompt=b'>' in data,seconds=round(time.monotonic()-start,3)))
 if b'>' not in data:raise TimeoutError('No prompt; test stopped')
 return bytes(data)
try:
 matches=[p for p in list_ports.comports() if p.device=='COM7' and '1CA135698DC5' in p.hwid.upper()]
 if len(matches)!=1:raise RuntimeError('Unexpected Bluetooth port mapping')
 wire=serial.Serial(port=None,baudrate=38400,timeout=.1,write_timeout=2);wire.dtr=False;wire.rts=False;wire.port='COM7';wire.open();emit(dict(event='opened'))
 if wire.read(4096):raise RuntimeError('Unsolicited initial data; stopped')
 if b'ELM327' not in exchange('ATI'):raise RuntimeError('Unexpected adapter')
 number=exchange('ATDPN').replace(b'ATDPN',b'').replace(b'>',b'').strip()
 if number!=b'3':raise RuntimeError('Selected protocol is not fixed ISO 9141-2; no ECU request sent')
 exchange('0100',15)
 exchange('ATKW')
except Exception as exc:
 result['error']=type(exc).__name__+': '+str(exc);emit(dict(event='error',message=result['error']))
finally:
 if wire is not None and wire.is_open:
  try:exchange('ATPC',3)
  except Exception as exc:emit(dict(event='close_protocol_error',message=str(exc)))
  wire.close()
 emit(dict(event='closed'))
 path.write_text(json.dumps(result,indent=2),encoding='utf-8');print('REPORT '+str(path),flush=True)
