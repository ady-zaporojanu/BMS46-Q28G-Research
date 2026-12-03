"""Bounded ELM investigation. No ECU writes, raw DS2, or firmware operations.

info: local adapter queries; reset: info / ATZ / info;
compare: three ISO9141 PID 00 reads, requesting 10400 / 9600 / 10400.
RX timestamps measure host delivery, NOT K-line bit timing.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAC = '1CA135698DC5'
ALLOWED = frozenset(('ATI', 'AT@1', 'AT@2', 'ATDP', 'ATDPN', 'ATRV',
                     'ATIGN', 'ATPPS', 'ATPC', 'ATZ', 'ATIB10', 'ATIB96',
                     'ATH1', 'ATH0', '0100'))
INFO = ('ATI', 'AT@1', 'AT@2', 'ATDP', 'ATDPN', 'ATRV', 'ATIGN', 'ATPPS')


def clean(command, raw):
    text = raw.decode('ascii', errors='strict').strip()
    if not text.endswith('>') or text.count('>') != 1:
        raise ValueError('Missing/ambiguous prompt')
    text = text[:-1].strip()
    lines = text.splitlines()
    if lines and lines[0].strip() == command:
        text = '\n'.join(lines[1:]).strip()
    return text


def parse_pid00(raw):
    text = re.sub(r'^BUS INIT:\s*OK\s*', '', clean('0100', raw)).strip()
    if not re.fullmatch(r'[0-9A-Fa-f]{2}(?:\s+[0-9A-Fa-f]{2})*', text):
        raise ValueError('Not a complete hex frame')
    frame = bytes.fromhex(text)
    if len(frame) != 10 or frame[:5] != bytes.fromhex('48 6B 12 41 00'):
        raise ValueError('Unexpected length, header, source or PID')
    if sum(frame[:-1]) & 255 != frame[-1]:
        raise ValueError('Checksum mismatch')
    return {'frame': frame.hex(' ').upper(), 'pid_bitmap': frame[5:9].hex().upper(),
            'checksum_valid': True}


class Link:
    allowed = ALLOWED
    def __init__(self, wire, journal):
        self.wire, self.journal = wire, journal
        self.synced = True

    def record(self, event, **data):
        row = dict(event=event, utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   monotonic_ns=time.monotonic_ns(), **data)
        self.journal.write(json.dumps(row) + '\n')
        self.journal.flush()

    def query(self, command, timeout=4):
        if command not in self.allowed:
            raise ValueError('Command not permitted')
        if not self.synced:
            raise RuntimeError('Session unsynchronized: no further commands')
        self.synced = False
        if self.wire.in_waiting:
            extra = self.wire.read(min(self.wire.in_waiting, 8192))
            self.record('unexpected_rx', hex=extra.hex())
            raise RuntimeError('Unsolicited data; stopping')
        packet = (command + '\r').encode('ascii')
        start = time.monotonic()
        self.record('tx_attempt', command=command, hex=packet.hex())
        if self.wire.write(packet) != len(packet):
            raise IOError('Partial write')
        self.record('tx_complete', command=command)
        rx = bytearray()
        while time.monotonic() - start < timeout and len(rx) < 8192:
            chunk = self.wire.read(max(1, min(self.wire.in_waiting, 1024)))
            if chunk:
                rx.extend(chunk)
                self.record('rx_chunk', command=command, hex=chunk.hex(),
                            elapsed_s=time.monotonic() - start)
            if b'>' in rx:
                raw = bytes(rx)
                decoded = clean(command, raw)
                self.synced = True
                self.record('response', command=command, hex=raw.hex(),
                            text=decoded, elapsed_s=time.monotonic() - start)
                print(command + ': ' + decoded.replace('\n', ' | '), flush=True)
                return raw
        self.record('timeout_or_limit', command=command, hex=bytes(rx).hex())
        raise TimeoutError('No complete prompt; no retries or cleanup commands')

    def ok(self, command):
        raw = self.query(command)
        text = clean(command, raw)
        if not re.search(r'(?:^|\s)OK\s*$', text):
            raise ValueError('Adapter did not accept ' + command)
        return text


def run(mode, base):
    import serial
    from serial.tools import list_ports
    report = {'mode': mode, 'port': 'COM7', 'bluetooth_mac': MAC,
              'physical_baud_measured': False, 'ds2_tested': False,
              'success': False, 'samples': []}
    wire = link = None
    configured = False
    with base.with_suffix('.jsonl').open('x', encoding='utf-8') as journal:
        try:
            ports = [p for p in list_ports.comports()
                     if p.device == 'COM7' and MAC in p.hwid.upper()]
            if len(ports) != 1:
                raise RuntimeError('COM7 not mapped to the expected OBDII adapter')
            wire = serial.Serial(port=None, baudrate=38400, timeout=.1, write_timeout=2)
            wire.dtr = wire.rts = False
            wire.port = 'COM7'
            link = Link(wire, journal)
            link.record('opening', hwid=ports[0].hwid)
            wire.open()
            link.record('opened')
            def info():
                values = {}
                for command in INFO:
                    values[command] = clean(command, link.query(command))
                    if command == 'ATI' and 'ELM327' not in values[command]:
                        raise RuntimeError('Unexpected adapter identity')
                return values
            report['before'] = info()
            if mode == 'reset':
                # ATZ resets the adapter only; no OBD request is sent.
                link.ok('ATPC')
                report['reset_banner'] = clean('ATZ', link.query('ATZ', 8))
                report['after'] = info()
            elif mode == 'compare':
                if report['before']['ATDPN'] != '3':
                    raise RuntimeError('Requires protocol 3; automatic search disabled')
                configured = True
                for requested, command in ((10400, 'ATIB10'), (9600, 'ATIB96'),
                                           (10400, 'ATIB10')):
                    link.ok('ATPC')
                    baud_reply = link.ok(command)
                    link.ok('ATH1')
                    sample = {'requested_baud': requested, 'adapter_reply': baud_reply}
                    report['samples'].append(sample)
                    raw = link.query('0100', 15)
                    sample['raw_hex'] = raw.hex()
                    try:
                        sample.update(parse_pid00(raw), valid=True)
                    except ValueError as exc:
                        # Complete prompt permits the next planned condition, not a retry.
                        sample.update(valid=False, error=str(exc))
            report['success'] = True
        except Exception as exc:
            report['error'] = type(exc).__name__ + ': ' + str(exc)
            if link:
                link.record('error', message=report['error'])
            print(report['error'], flush=True)
        finally:
            if wire and wire.is_open:
                if configured and link.synced:
                    for cmd in ('ATPC', 'ATIB10', 'ATH0'):
                        try:
                            link.ok(cmd)
                        except Exception as exc:
                            report.setdefault('cleanup_errors', []).append(str(exc))
                            break
                wire.close()
                link.record('closed')
            report['port_closed'] = wire is None or not wire.is_open
            report['session_synchronized'] = link.synced if link else None
            base.with_suffix('.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return 0 if report['success'] and not report.get('cleanup_errors') else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', required=True, choices=('info', 'reset', 'compare'))
    parser.add_argument('--worker', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        return run(args.mode, Path(args.worker))
    # A separate process bounds even a Bluetooth driver's blocking open/close call.
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d_%H%M%S')
    base = ROOT / ('investigation_' + stamp + '_' + uuid.uuid4().hex[:8])
    try:
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                 '--mode', args.mode, '--worker', str(base)], timeout=100)
        code = result.returncode
    except subprocess.TimeoutExpired:
        base.with_suffix('.aborted.json').write_text(json.dumps({
            'error': '100 s process deadline; worker terminated, no automatic reconnect',
            'adapter_state': 'unknown; inspect jsonl for last completed operation'
        }, indent=2), encoding='utf-8')
        print('Driver/session deadline reached; worker stopped.', flush=True)
        code = 2
    print('Log: ' + str(base), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
