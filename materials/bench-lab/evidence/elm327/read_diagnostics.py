"""One-shot read-only ISO9141 bench diagnostics for the known COM7 adapter."""
import datetime as dt
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path
from investigate import Link, MAC, ROOT, clean

# Explicit request allowlist: no mode 04, actuator requests, reset or raw DS2.
SIZES = {0x00:4, 0x01:4, 0x03:2, 0x04:1, 0x05:1, 0x06:1, 0x07:1,
         0x0C:2, 0x0D:1, 0x0E:1, 0x0F:1, 0x10:2, 0x11:1, 0x12:1,
         0x13:1, 0x14:2, 0x15:2, 0x1C:1}


class DiagnosticLink(Link):
    allowed = frozenset(('ATI','ATDPN','ATRV','ATPC','ATIB10','ATH1','ATH0',
                         '03','07','0900','0902','0904','0906')) | frozenset(
                             f'01{pid:02X}' for pid in SIZES)


def frames(command, raw, size):
    text = re.sub(r'^BUS INIT:\s*OK\s*', '', clean(command, raw)).strip()
    if text == 'NO DATA':
        return []
    if not re.fullmatch(r'[0-9a-fA-F]{2}(?:\s+[0-9a-fA-F]{2})*', text):
        raise ValueError('Unrecognized/non-hex response: ' + text)
    data = bytes.fromhex(text)
    if not data or len(data) % size:
        raise ValueError('Incomplete frame or unexpected length')
    result = []
    for offset in range(0, len(data), size):
        frame = data[offset:offset+size]
        if frame[:3] != bytes.fromhex('48 6B 12'):
            raise ValueError('Unexpected source/header')
        if sum(frame[:-1]) & 255 != frame[-1]:
            raise ValueError('Invalid checksum')
        expected = bytes([int(command[:2],16)+0x40])
        if len(command) == 4:
            expected += bytes([int(command[2:],16)])
        if frame[3:3+len(expected)] != expected:
            raise ValueError('Unexpected service/PID')
        result.append(frame[3+len(expected):-1])
    return result


def bitmap(payload):
    value = int.from_bytes(payload, 'big')
    return [p for p in range(1,33) if value & (1 << (32-p))]


def dtcs(payloads):
    result = []
    for data in payloads:
        if len(data) != 6:
            raise ValueError('Unexpected DTC payload length')
        for a,b in zip(data[::2],data[1::2]):
            if a or b:
                code = f'{"PCBU"[a >> 6]}{(a >> 4)&3}{a&15:X}{b:02X}'
                if code not in result:
                    result.append(code)
    return result


def decode(pid, data):
    a = data[0]
    if pid == 1:
        return {'mil_commanded_on':bool(a&128),'stored_dtc_count':a&127,
                'monitor_bytes_hex':data[1:].hex()}
    if pid == 3:
        names={0:'not reported',1:'open loop: insufficient temperature',
               2:'closed loop',4:'open loop: load/deceleration',
               8:'open loop: system fault',16:'closed loop: feedback fault'}
        return {'fuel_system_1':names.get(a,f'unknown {a:02X}'),
                'fuel_system_2':names.get(data[1],f'unknown {data[1]:02X}')}
    if pid in (4,0x11):
        return {'name':{4:'calculated_engine_load',0x11:'throttle_position'}[pid],
                'value':a*100/255,'unit':'%'}
    if pid in (5,0x0F):
        return {'name':{5:'coolant_temperature',0x0F:'intake_air_temperature'}[pid],
                'value':a-40,'unit':'C'}
    if pid in (6,7):
        return {'name':'short_term_fuel_trim_bank1' if pid==6 else 'long_term_fuel_trim_bank1',
                'value':(a-128)*100/128,'unit':'%'}
    if pid in (0x0C,0x10):
        return {'name':'rpm' if pid==12 else 'mass_air_flow',
                'value':int.from_bytes(data,'big')/(4 if pid==12 else 100),
                'unit':'rpm' if pid==12 else 'g/s'}
    if pid == 0x0D:
        return {'name':'vehicle_speed','value':a,'unit':'km/h'}
    if pid == 0x0E:
        return {'name':'timing_advance','value':a/2-64,'unit':'degrees'}
    if pid in (0x14,0x15):
        return {'name':f'oxygen_sensor_{pid-0x13}', 'voltage_V':a/200,
                'short_term_trim_pct':None if data[1]==255 else (data[1]-128)*100/128}
    return {'raw_hex':data.hex(),'interpretation':'raw enumeration/bitmask retained'}


def run(base, section='all'):
    import serial
    from serial.tools import list_ports
    report={'success':False,'read_only':True,'section':section,'port':'COM7','pids':{},'dtc':{},'vehicle_info':{}}
    wire = link = None
    configured = False
    def save():
        base.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with base.with_suffix('.jsonl').open('x',encoding='utf-8') as journal:
        try:
            if not any(p.device=='COM7' and MAC in p.hwid.upper() for p in list_ports.comports()):
                raise RuntimeError('Expected OBDII adapter not mapped to COM7')
            wire=serial.Serial(port=None,baudrate=38400,timeout=.1,write_timeout=2)
            wire.dtr=wire.rts=False
            wire.port='COM7'
            link=DiagnosticLink(wire,journal)
            link.record('opening')
            wire.open()
            if 'ELM327' not in clean('ATI',link.query('ATI')):
                raise RuntimeError('Wrong identity')
            if clean('ATDPN',link.query('ATDPN'))!='3':
                raise RuntimeError('Expected protocol 3; no protocol search')
            report['adapter_voltage']=clean('ATRV',link.query('ATRV'))
            configured=True
            for cmd in ('ATPC','ATIB10','ATH1'):
                link.ok(cmd)
            supported=frames('0100',link.query('0100',15),10)
            if len(supported)!=1:
                raise ValueError('No unique valid PID support frame')
            support=bitmap(supported[0])
            report['supported_pids']=[f'{p:02X}' for p in support]
            for pid in support:
                if pid not in SIZES:
                    continue
                if section=='remaining' and pid<0x12:
                    continue
                if section=='codes' and pid!=0x1C:
                    continue
                cmd=f'01{pid:02X}'
                replies=frames(cmd,link.query(cmd,15),SIZES[pid]+6)
                if len(replies)>1:
                    raise ValueError('Ambiguous multiple PID replies')
                report['pids'][f'{pid:02X}']=(dict(raw_hex=replies[0].hex(),decoded=decode(pid,replies[0]))
                                           if replies else {'status':'NO DATA'})
                save()
            for cmd,kind in (('03','stored'),('07','pending')):
                replies=frames(cmd,link.query(cmd,15),11)
                report['dtc'][kind]={'status':'valid' if replies else 'NO DATA',
                                     'codes':dtcs(replies) if replies else None,
                                     'payloads_hex':[p.hex() for p in replies]}
                save()
            replies=frames('0900',link.query('0900',15),10)
            if len(replies)>1:
                raise ValueError('Ambiguous mode09 support')
            info_support=bitmap(replies[0]) if replies else []
            report['vehicle_info']['support_status']='valid' if replies else 'NO DATA'
            report['vehicle_info']['supported_pids']=[f'{p:02X}' for p in info_support]
            for pid in (2,4,6):
                if pid not in info_support:
                    continue
                cmd=f'09{pid:02X}'
                parts=frames(cmd,link.query(cmd,15),11)
                entry={'status':'valid frames' if parts else 'NO DATA','parts_hex':[p.hex() for p in parts]}
                if parts:
                    if [p[0] for p in parts]!=list(range(1,len(parts)+1)):
                        raise ValueError('Mode09 sequence incomplete/out of order')
                    joined=b''.join(p[1:] for p in parts)
                    if pid==2:
                        vin=joined.lstrip(b'\0').decode('ascii')
                        if len(parts)!=5 or not re.fullmatch(r'[A-HJ-NPR-Z0-9]{17}',vin):
                            raise ValueError('Incomplete or invalid VIN')
                        entry['vin']=vin
                    elif pid==4:
                        # Preserve parts; no completeness claim without message-count PID.
                        entry['ascii_fragment']=joined.decode('ascii',errors='backslashreplace').rstrip('\0')
                    else:
                        entry['cvn_fragments_hex']=joined.hex()
                report['vehicle_info'][f'{pid:02X}']=entry
                save()
            report['success']=True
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
    return 0 if report['success'] and not report.get('cleanup_errors') else 1


def main():
    if len(sys.argv)==4 and sys.argv[1]=='--worker':
        return run(Path(sys.argv[2]),sys.argv[3])
    section={'--remaining':'remaining','--codes':'codes'}.get(sys.argv[1] if len(sys.argv)==2 else '', 'all')
    if len(sys.argv)!=1 and section=='all':
        raise SystemExit('Use no arguments, --remaining (PID12+), or --codes (PID1C/DTC/mode09).')
    base=ROOT/('diagnostics_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
    try:
        code=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(base),section],timeout=180).returncode
    except subprocess.TimeoutExpired:
        base.with_suffix('.aborted.json').write_text(json.dumps({'error':'180 s deadline; worker terminated; adapter state unknown'}))
        code=2
    print('Report: '+str(base),flush=True)
    return code


if __name__=='__main__':
    raise SystemExit(main())
