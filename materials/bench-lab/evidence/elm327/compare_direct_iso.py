"""Compare four fixed, read-only ISO9141 requests using a known FTDI cable.

Single 5-baud initialization; 10400/8N1; no automatic retries, reset or writes.
Host timestamps are not oscilloscope measurements of the physical K-line.
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SERIALS=('DEMO0002','DEMO0001')
REQUESTS={'0100':10,'0111':7,'0115':8,'0600':11}


def request_frame(command):
    if command not in REQUESTS: raise ValueError('Request not permitted')
    data=bytes.fromhex('68 6A F1 '+command)
    return data+bytes([sum(data)&255])


def assess(command, data):
    expected=bytes([int(command[:2],16)+0x40,int(command[2:],16)])
    result={'frame_hex':data.hex(),'length':len(data),'expected_length':REQUESTS[command],
            'length_valid':len(data)==REQUESTS[command],
            'header_valid':data[:3]==bytes.fromhex('48 6B 12'),
            'service_pid_valid':data[3:5]==expected,
            'checksum_valid':bool(data) and sum(data[:-1])&255==data[-1]}
    result['valid']=all(result[k] for k in ('length_valid','header_valid','service_pid_valid','checksum_valid'))
    if command=='0600':
        result['support_marker_valid']=len(data)>5 and data[5]==0xFF
        result['valid']=result['valid'] and result['support_marker_valid']
    if data:
        result['checksum_calculated']=f'{sum(data[:-1])&255:02X}'
        result['checksum_received']=f'{data[-1]:02X}'
    if result['valid']:
        result['payload_hex']=data[5:-1].hex()
        if command=='0600': result['support_bitmap_hex']=data[6:-1].hex()
    return result


def split_echo(command, data):
    tx=request_frame(command)
    if not data.startswith(tx): raise ValueError('Missing or mismatched local echo')
    return data[len(tx):]


class Probe:
    def __init__(self,wire,journal): self.wire,self.journal=wire,journal
    def log(self,event,**kwargs):
        self.journal.write(json.dumps(dict(event=event,utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                                          monotonic_ns=time.monotonic_ns(),**kwargs))+'\n')
        self.journal.flush()
    def read(self):
        data=self.wire.read(256)
        if data: self.log('rx_chunk',hex=data.hex())
        return data
    def collect(self,duration):
        end=time.monotonic()+duration
        rx=bytearray()
        while time.monotonic()<end:
            rx.extend(self.read())
            if len(rx)>4096: raise RuntimeError('Unexpected excess data')
        return bytes(rx)
    def send(self,data,phase):
        # Application traffic is only four allowlisted frames. F7 is permitted
        # only by initialize(), after checking the expected 55/08/08 handshake.
        if phase=='request' and data not in [request_frame(c) for c in REQUESTS]:
            raise ValueError('TX filter rejected request')
        if phase not in ('request','keyword_ack') or (phase=='keyword_ack' and data!=b'\xF7'):
            raise ValueError('TX filter rejected phase')
        self.log('tx_attempt',phase=phase,hex=data.hex())
        for index,byte in enumerate(data):
            if self.wire.write(bytes([byte]))!=1: raise IOError('Partial TX')
            if index<len(data)-1: time.sleep(.006)
        self.log('tx_queued',phase=phase,hex=data.hex())
    def initialize(self):
        if self.collect(.6): raise RuntimeError('Bus not quiet before initialization')
        # Start, eight LSB-first address bits, stop. Break drives TX low.
        bits=[0]+[(0x33>>i)&1 for i in range(8)]+[1]
        self.log('slow_init_start',address='33',bits=bits)
        times=[]
        try:
            for bit in bits:
                self.wire.break_condition=not bool(bit)
                start=time.monotonic()
                times.append(start)
                while time.monotonic()-start<.2:
                    time.sleep(min(.002,max(0,.2-(time.monotonic()-start))))
            end=time.monotonic()
        finally:
            self.wire.break_condition=False
        durations=[b-a for a,b in zip(times,times[1:]+[end])]
        self.log('slow_init_end',host_bit_durations_s=durations)
        if any(not .185<=v<=.215 for v in durations):
            raise RuntimeError('Host slow-init timing outside bound; no retry')
        # Slow-init break echoes may precede the synchronization sequence.
        rx=bytearray()
        deadline=time.monotonic()+.7
        while time.monotonic()<deadline:
            rx.extend(self.read())
            pos=rx.find(b'\x55\x08\x08')
            if pos>=0:
                if len(rx)!=pos+3: raise RuntimeError('Unexpected bytes after keywords')
                break
        else: raise TimeoutError('Expected 55 08 08 handshake not received')
        self.log('keywords',prefix_hex=bytes(rx[:pos]).hex(),keywords='0808')
        time.sleep(.025)
        self.send(b'\xF7','keyword_ack')
        ack=self.collect(.3)
        # Require own echo F7 followed by inverted address CC.
        if ack!=b'\xF7\xCC': raise ValueError('Invalid keyword/address acknowledgement: '+ack.hex())
        self.log('initialization_verified',ack_hex=ack.hex())
    def query(self,command):
        if self.wire.in_waiting: raise RuntimeError('Unexpected pending data before request')
        tx=request_frame(command)
        self.send(tx,'request')
        rx=bytearray()
        start=last=time.monotonic()
        while time.monotonic()-start<2:
            chunk=self.read()
            if chunk:
                rx.extend(chunk)
                last=time.monotonic()
                if len(rx)>512: raise RuntimeError('Unexpected excess response')
            if len(rx)>len(tx) and time.monotonic()-last>.060:
                break
        data=split_echo(command,bytes(rx))
        if not data: raise TimeoutError('No ECU response; no retry')
        result=assess(command,data)
        result.update(raw_rx_hex=bytes(rx).hex(),request_hex=tx.hex(),seconds=time.monotonic()-start)
        self.log('response',command=command,**result)
        print(command+': '+data.hex(' ').upper()+'; valid='+str(result['valid']),flush=True)
        return result


def run(base,serial_number):
    import serial
    from serial.tools import list_ports
    report={'completed':False,'serial':serial_number,'baud_requested':10400,
            'format':'8N1','read_only':True,'responses':{}}
    wire=None
    timer_period=False
    with base.with_suffix('.jsonl').open('x',encoding='utf-8') as journal:
        try:
            ports=[p for p in list_ports.comports() if p.vid==0x0403 and p.pid==0x6001
                   and (p.serial_number==serial_number or serial_number in p.hwid)]
            if serial_number not in SERIALS or len(ports)!=1: raise RuntimeError('Known FTDI cable not uniquely present')
            report['port']=ports[0].device
            report['hwid']=ports[0].hwid
            # Temporarily request 1 ms scheduler resolution for the 5-baud init.
            import ctypes
            timer_period=ctypes.windll.winmm.timeBeginPeriod(1)==0
            wire=serial.Serial(port=None,baudrate=10400,bytesize=8,parity='N',stopbits=1,
                               timeout=.005,write_timeout=1,xonxoff=False,rtscts=False,dsrdtr=False)
            wire.dtr=True
            wire.rts=False
            wire.port=ports[0].device
            probe=Probe(wire,journal)
            probe.log('opening',port=wire.port,serial=serial_number)
            wire.open()
            probe.initialize()
            report['initialization_verified']=True
            for command in REQUESTS:
                row=probe.query(command)
                report['responses'][command]=row
                base.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
                if command=='0100' and (not row['valid'] or row['payload_hex']!='be1ff810'):
                    raise RuntimeError('Baseline ECU response not validated')
                # Keep subsequent requests separated by at least P3 min.
                time.sleep(.080)
            report['completed']=True
        except Exception as exc:
            report['error']=type(exc).__name__+': '+str(exc)
            print(report['error'],flush=True)
        finally:
            if wire and wire.is_open:
                try: wire.break_condition=False
                finally: wire.close()
            if timer_period:
                import ctypes
                ctypes.windll.winmm.timeEndPeriod(1)
            report['port_closed']=wire is None or not wire.is_open
            base.with_suffix('.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return 0 if report['completed'] else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial',choices=SERIALS,required=True)
    parser.add_argument('--worker',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker: return run(Path(args.worker),args.serial)
    base=ROOT/('direct_iso_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8])
    try:
        code=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--serial',args.serial,
                             '--worker',str(base)],timeout=30).returncode
    except subprocess.TimeoutExpired:
        base.with_suffix('.aborted.json').write_text(json.dumps({'error':'30 s deadline; worker stopped; cable state uncertain'}))
        code=2
    print('Report: '+str(base),flush=True)
    return code


if __name__=='__main__': raise SystemExit(main())
