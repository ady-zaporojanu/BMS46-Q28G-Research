"""Validate ISO9141 read replies, then read only supported temperature/RPM PIDs."""
import datetime,json,time,re,hashlib
from pathlib import Path
import serial
from serial.tools import list_ports
root=Path(__file__).resolve().parent
path=root/('verified_obd_'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')+'.json')
report={'purpose':'Validate ISO9141 OBD read-only responses, no DS2/flash requests','events':[],'decoded':{}}
wire=None
allowed={'ATI','ATDPN','ATPC','ATH1','ATH0','0100','0105','010C'}
def save():path.write_text(json.dumps(report,indent=2),encoding='utf-8')
def query(command,timeout=4):
 assert command in allowed
 wire.write((command+'\r').encode('ascii'));start=time.monotonic();rx=bytearray()
 while time.monotonic()-start<timeout and len(rx)<8192:
  rx.extend(wire.read(max(1,min(wire.in_waiting,1024))))
  if b'>' in rx:break
 row=dict(tx=command,rx=rx.decode('ascii','backslashreplace'),hex=rx.hex(),seconds=round(time.monotonic()-start,3),utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 report['events'].append(row);save();print(json.dumps(row),flush=True)
 if b'>' not in rx:raise TimeoutError('Prompt missing')
 return row['rx']
def payload(command,size):
 text=query(command,15).replace(command,'',1).replace('>','').strip()
 text=re.sub(r'BUS INIT:\s*OK','',text).strip()
 if not re.fullmatch(r'[0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*',text):raise ValueError('Response is not a hex frame')
 frame=bytes.fromhex(text)
 if len(frame)!=size+6 or frame[:3]!=bytes.fromhex('48 6B 12') or frame[3:5]!=bytes([0x41,int(command[2:],16)]) or sum(frame[:-1])&255!=frame[-1]:
  raise ValueError('Invalid header, length, PID or checksum')
 return frame[5:-1]
try:
 assert any(p.device=='COM7' and '1CA135698DC5' in p.hwid.upper() for p in list_ports.comports())
 wire=serial.Serial(port=None,baudrate=38400,timeout=.1,write_timeout=2);wire.dtr=False;wire.rts=False;wire.port='COM7';wire.open()
 if wire.read(4096):raise RuntimeError('Unsolicited initial data')
 if 'ELM327' not in query('ATI'):raise RuntimeError('Unexpected adapter')
 if query('ATDPN').replace('ATDPN','').replace('>','').strip()!='3':raise RuntimeError('Unexpected protocol')
 if 'OK' not in query('ATH1'):raise RuntimeError('Headers not enabled')
 bitmap=int.from_bytes(payload('0100',4),'big')
 supported=[pid for pid in range(1,33) if bitmap&(1<<(32-pid))]
 report['decoded'].update(pid_bitmap=f'{bitmap:08X}',supported_pids=[f'{p:02X}' for p in supported],ecu_source_address='12')
 if 5 in supported:report['decoded']['coolant_temperature_C']=payload('0105',1)[0]-40
 if 12 in supported:
  data=payload('010C',2);report['decoded']['engine_rpm']=int.from_bytes(data,'big')/4
 report['verified']=True
except Exception as exc:
 report['verified']=False;report['error']=type(exc).__name__+': '+str(exc)
 print(report['error'],flush=True)
finally:
 if wire is not None and wire.is_open:
  for command in ('ATPC','ATH0'):
   try:query(command)
   except Exception as exc:report.setdefault('cleanup_errors',[]).append(str(exc))
  wire.close()
 report['port_closed']=True;save();print(json.dumps({'verified':report.get('verified'),'decoded':report['decoded'],'report':str(path)}),flush=True)
