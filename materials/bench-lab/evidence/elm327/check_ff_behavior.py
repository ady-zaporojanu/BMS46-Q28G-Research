"""Bounded read-only ELM experiment: repeatability, headers, adapter reset.

Uses saved K+DCAN reference frames. Never repairs or fills a missing byte.
"""
import datetime as dt
import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path
from investigate import Link,ROOT,MAC,clean
from compare_direct_iso import assess

COMMANDS=('0100','0111','0115','0600')
PHASES=(('before_reset_h1',True,2),('before_reset_h0',False,1),
        ('before_reset_h1_return',True,1),('after_reset_h1',True,1),
        ('after_reset_h0',False,1))


class ExperimentLink(Link):
    allowed=frozenset(('ATI','ATDPN','ATRV','ATPPS','ATPC','ATIB10','ATH1','ATH0','ATZ'))|frozenset(COMMANDS)


def compare(command,raw,headers,reference):
    text=re.sub(r'^BUS INIT:\s*OK\s*','',clean(command,raw)).strip()
    result={'raw_hex':raw.hex(),'headers':headers,'checksum_available':headers}
    if not re.fullmatch(r'[0-9a-fA-F]{2}(?:\s+[0-9a-fA-F]{2})*',text):
        return dict(result,status='non_hex_response',text=text)
    data=bytes.fromhex(text)
    expected=reference if headers else reference[3:-1]
    without_ff=bytes(b for b in expected if b!=255)
    result.update(received_hex=data.hex(),reference_hex=expected.hex(),
                  reference_contains_ff=255 in expected,
                  exact_reference_match=data==expected,
                  reference_without_ff_match=data==without_ff,
                  ff_present_in_received=255 in data)
    if data==expected:
        result['status']='matches_reference'
    elif 255 in expected and data==without_ff:
        result['status']='matches_reference_with_ff_missing'
    else:
        result['status']='other_difference'
    if headers:
        result['validation']=assess(command,data)
    else:
        result['checksum_available']=False
        result['length_valid']=len(data)==len(expected)
        result['service_pid_valid']=data[:2]==expected[:2]
    return result


def run(base,profile='full'):
    import serial
    from serial.tools import list_ports
    ref=json.loads((ROOT/'direct_comparison_audit_20261115.json').read_text())
    references={cmd:bytes.fromhex(ref['comparison'][cmd]['direct_hex']) for cmd in COMMANDS}
    for cmd,data in references.items():
        if not assess(cmd,data)['valid']: raise ValueError('Invalid saved reference')
    report={'completed':False,'profile':profile,'samples':[],'read_only':True,'reference':'direct_comparison_audit_20261115.json'}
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
            link=ExperimentLink(wire,journal)
            link.record('opening')
            wire.open()
            def identity():
                version=clean('ATI',link.query('ATI'))
                if 'ELM327' not in version: raise RuntimeError('Wrong adapter')
                protocol=clean('ATDPN',link.query('ATDPN'))
                if protocol!='3': raise RuntimeError('Protocol changed; no automatic search')
                return dict(version=version,protocol=protocol)
            report['before']=identity()
            report['adapter_voltage']=clean('ATRV',link.query('ATRV'))
            report['local_pps']=clean('ATPPS',link.query('ATPPS'))
            report['local_pps_contains_ascii_FF']='FF' in report['local_pps']
            configured=True
            link.ok('ATPC')
            link.ok('ATIB10')
            phases=PHASES[-2:] if profile=='after-reset-idle' else PHASES
            for phase,headers,repeats in phases:
                if phase=='after_reset_h1':
                    link.ok('ATPC')
                    report['reset_banner']=clean('ATZ',link.query('ATZ',8))
                    report['after']=identity()
                    if profile=='after-reset-idle':
                        link.record('idle_after_adapter_reset',seconds=6)
                        time.sleep(6)
                    link.ok('ATIB10')
                link.ok('ATH1' if headers else 'ATH0')
                link.record('phase',name=phase,repeats=repeats,headers=headers)
                for repeat in range(1,repeats+1):
                    for command in COMMANDS:
                        raw=link.query(command,15)
                        row=compare(command,raw,headers,references[command])
                        row.update(command=command,phase=phase,repeat=repeat)
                        report['samples'].append(row)
                        save()
                        # A valid H1 baseline is needed before investigating any payload.
                        if command=='0100' and headers and not row.get('validation',{}).get('valid',False):
                            raise ValueError('Baseline failed validation: '+row.get('text',row['status'])+'; stopping')
            report['completed']=True
        except Exception as exc:
            report['error']=type(exc).__name__+': '+str(exc)
            print(report['error'],flush=True)
            if link: link.record('error',message=report['error'])
        finally:
            if wire and wire.is_open:
                if configured and link.synced:
                    for command in ('ATPC','ATH0'):
                        try: link.ok(command)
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
    profile='after-reset-idle' if sys.argv[1:]==['--after-reset-idle'] else 'full'
    if len(sys.argv)!=1 and profile=='full': raise SystemExit('Use no arguments or --after-reset-idle.')
    base=ROOT/('ff_behavior_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
    try:
        code=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker',str(base),profile],timeout=150).returncode
    except subprocess.TimeoutExpired:
        base.with_suffix('.aborted.json').write_text(json.dumps({'error':'150 s worker deadline; adapter state unknown'}))
        code=2
    print('Report: '+str(base),flush=True)
    return code


if __name__=='__main__': raise SystemExit(main())
