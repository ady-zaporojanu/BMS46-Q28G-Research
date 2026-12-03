"""Read remaining standard OBD information on the known ISO9141 bench.

No clearing, resets, actuator control, security access or memory operations.
Malformed complete replies are recorded; a missing prompt stops all requests.
"""
import datetime as dt
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path
from investigate import Link, ROOT, MAC, clean
from read_diagnostics import SIZES, bitmap, decode, dtcs

DISCOVERY=('020000','020200','0500','050100','0600','0A','0902','0904','0906')
FREEZE_SIZES=dict(SIZES)
FREEZE_SIZES[2]=2


class ExtendedLink(Link):
    allowed=frozenset(('ATI','ATDPN','ATRV','ATPC','ATIB10','ATH1','ATH0','0100',
                       '0901','0903','0905')) | frozenset(DISCOVERY) | frozenset(
                           f'02{pid:02X}00' for pid in FREEZE_SIZES) | frozenset(
                           f'06{tid:02X}' for tid in range(1,32))


def parse(command, raw):
    text=re.sub(r'^BUS INIT:\s*OK\s*','',clean(command,raw)).strip()
    if text=='NO DATA': return {'status':'NO DATA'}
    if text=='?': return {'status':'adapter_rejected'}
    if not re.fullmatch(r'[0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*',text):
        return {'status':'unvalidated','reason':'Non-hex/error response','text':text}
    data=bytes.fromhex(text)
    header=bytes.fromhex('48 6B 12')
    mode=int(command[:2],16)
    if len(data)==7 and data[:3]==header and data[3:5]==bytes([0x7F,mode]):
        if sum(data[:-1])&255==data[-1]:
            return {'status':'negative_response','nrc_hex':f'{data[5]:02X}'}
    prefix=bytes([mode+0x40])+bytes.fromhex(command[2:])
    if command=='0100': size=10
    elif mode==2: size=7+FREEZE_SIZES[int(command[2:4],16)]
    elif command=='0500': size=10
    elif command=='050100': size=11
    elif mode==6: size=11 # non-CAN: TID, CID, test value, limit (raw only)
    elif mode==0x0A: size=11
    elif command in ('0901','0903','0905'): size=7
    elif mode==9: size=11 # index + 4 data bytes per non-CAN message
    else: raise ValueError('No response schema')
    if not data or len(data)%size:
        return {'status':'unvalidated','reason':f'Length {len(data)} not a multiple of {size}',
                'frame_hex':data.hex()}
    payloads=[]
    for i in range(0,len(data),size):
        frame=data[i:i+size]
        if frame[:3]!=header or frame[3:3+len(prefix)]!=prefix or sum(frame[:-1])&255!=frame[-1]:
            return {'status':'unvalidated','reason':'Header, service, identifier or checksum mismatch',
                    'frame_hex':data.hex()}
        payloads.append(frame[3+len(prefix):-1].hex())
    if command=='0600' and any(not p.startswith('ff') for p in payloads):
        return {'status':'unvalidated','reason':'Non-CAN supported-TID marker is not FF',
                'frame_hex':data.hex()}
    return {'status':'valid','frame_hex':data.hex(),'payloads_hex':payloads}


def one_payload(row):
    if row['status']=='valid' and len(row['payloads_hex'])==1:
        return bytes.fromhex(row['payloads_hex'][0])
    return None


def run(base, profile='all'):
    import serial
    from serial.tools import list_ports
    report={'completed':False,'read_only':True,'profile':profile,'responses':{},'freeze_frame':{},'vehicle_info':{}}
    wire=link=None
    configured=False
    def save(): base.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with base.with_suffix('.jsonl').open('x',encoding='utf-8') as journal:
        try:
            if not any(p.device=='COM7' and MAC in p.hwid.upper() for p in list_ports.comports()):
                raise RuntimeError('COM7 identity mismatch')
            wire=serial.Serial(port=None,baudrate=38400,timeout=.1,write_timeout=2)
            wire.dtr=wire.rts=False
            wire.port='COM7'
            link=ExtendedLink(wire,journal)
            link.record('opening')
            wire.open()
            if 'ELM327' not in clean('ATI',link.query('ATI')): raise RuntimeError('Wrong adapter')
            if clean('ATDPN',link.query('ATDPN'))!='3': raise RuntimeError('Wrong protocol')
            report['adapter_voltage']=clean('ATRV',link.query('ATRV'))
            configured=True
            for cmd in ('ATPC','ATIB10','ATH1'): link.ok(cmd)
            def request(cmd):
                if cmd in report['responses']: raise RuntimeError('No duplicate requests allowed')
                raw=link.query(cmd,15)
                row=parse(cmd,raw)
                row['raw_hex']=raw.hex()
                report['responses'][cmd]=row
                save()
                return row
            anchor=request('0100')
            if one_payload(anchor) is None: raise RuntimeError('Cannot validate baseline OBD communication')
            for cmd in (('0600',) if profile=='mode06' else DISCOVERY): request(cmd)
            # Freeze frame 00 only, and only PIDs actually advertised for it.
            support=one_payload(report['responses'].get('020000',{'status':'not_requested'}))
            cause=one_payload(report['responses'].get('020200',{'status':'not_requested'}))
            if cause is not None:
                report['freeze_frame']['trigger_dtc']=dtcs([cause+bytes(4)])
                report['freeze_frame']['stored_frame_indicated']=bool(any(cause))
            if support is not None:
                report['freeze_frame']['supported_pids']=[f'{p:02X}' for p in bitmap(support)]
                if cause is not None and any(cause):
                    for pid in bitmap(support):
                        if pid not in FREEZE_SIZES or pid in (0,2): continue
                        row=request(f'02{pid:02X}00')
                        payload=one_payload(row)
                        if payload is not None:
                            report['freeze_frame'][f'{pid:02X}']=decode(pid,payload)
            # Supported non-CAN Mode06 TIDs; retain raw values without CAN scaling.
            support=one_payload(report['responses']['0600'])
            if support is not None:
                tids=bitmap(support[1:]) # non-CAN TID00 includes FF before the bitmap
                report['mode06_supported_tids']=[f'{t:02X}' for t in tids]
                for tid in tids:
                    if tid<32: request(f'06{tid:02X}')
            permanent=report['responses'].get('0A',{'status':'not_requested'})
            if permanent['status']=='valid':
                report['permanent_codes']=dtcs([bytes.fromhex(p) for p in permanent['payloads_hex']])
            # Ask the corresponding message count only when positive data exists.
            for pid,label in ((2,'VIN'),(4,'Calibration_ID'),(6,'CVN')):
                row=report['responses'].get(f'09{pid:02X}',{'status':'not_requested'})
                if row['status']!='valid': continue
                parts=[bytes.fromhex(p) for p in row['payloads_hex']]
                entry={'status':'valid fragments','parts_hex':row['payloads_hex']}
                report['vehicle_info'][label]=entry
                count=one_payload(request(f'09{pid-1:02X}'))
                ordered=[p[0] for p in parts]==list(range(1,len(parts)+1))
                complete=ordered and count is not None and count[0]==len(parts)
                entry['complete']=complete
                if not complete: continue
                joined=b''.join(p[1:] for p in parts)
                if pid==2:
                    vin=joined.lstrip(b'\0').decode('ascii',errors='replace')
                    if len(parts)==5 and re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}',vin): entry['value']=vin
                    else: entry['complete']=False
                elif pid==4:
                    entry['value']=joined.decode('ascii',errors='backslashreplace').rstrip('\0')
                else: entry['value_hex']=joined.hex()
            report['completed']=True
        except Exception as exc:
            report['error']=type(exc).__name__+': '+str(exc)
            print(report['error'],flush=True)
            if link: link.record('error',message=report['error'])
        finally:
            if wire and wire.is_open:
                if configured and link.synced:
                    for cmd in ('ATPC','ATH0'):
                        try: link.ok(cmd)
                        except Exception as exc:
                            report.setdefault('cleanup_errors',[]).append(str(exc))
                            break
                wire.close()
                link.record('closed')
            report['port_closed']=wire is None or not wire.is_open
            save()
    return 0 if report['completed'] and not report.get('cleanup_errors') else 1


def main():
    if len(sys.argv)==4 and sys.argv[1]=='--worker': return run(Path(sys.argv[2]),sys.argv[3])
    profile='mode06' if sys.argv[1:]==['--mode06'] else 'all'
    if len(sys.argv)!=1 and profile!='mode06': raise SystemExit('Use no arguments or --mode06.')
    base=ROOT/('extended_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
    try:
        code=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(base),profile],timeout=180).returncode
    except subprocess.TimeoutExpired:
        base.with_suffix('.aborted.json').write_text(json.dumps({'error':'180 s worker deadline; adapter state unknown'}))
        code=2
    print('Report: '+str(base),flush=True)
    return code


if __name__=='__main__': raise SystemExit(main())
