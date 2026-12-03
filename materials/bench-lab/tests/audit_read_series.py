"""Offline audit and timing of an explicitly requested bounded bench series."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import re
import statistics
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
folder = Path(sys.argv[1]).resolve()
application_root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else root
def stamp(line):
    return datetime.fromisoformat(re.sub(r'(\.\d{6})\d+', r'\1', line.split()[0]).replace('Z', '+00:00'))

journal = (folder / 'series.log').read_text(encoding='utf-8-sig')
assert 'COMPLETE;' in journal and 'STOP:' not in journal, 'Series did not finish successfully'
app_hash = hashlib.sha256((application_root / 'BMW Lab Identifier.exe').read_bytes()).hexdigest()
assert 'application_sha256=' + app_hash in journal, 'Executable changed since bench test'
quick = (root / 'evidence/quickflash106/live/proxy.log').read_text(encoding='utf-8-sig').splitlines()
quick_memory = []
for line in quick:
    if ' TX ' not in line:
        continue
    packet = bytes.fromhex(line.split(' TX ', 1)[1])
    if len(packet) == 9 and packet[:4] == bytes.fromhex('12 09 06 00'):
        address = int.from_bytes(packet[4:7], 'big')
        if 0x8000 <= address < 0x10000 and (address - 0x8000) % 96 == 0:
            quick_memory.append((line, packet))
assert len(quick_memory) == 342
quick_seconds = (stamp(next(x for x in reversed(quick) if ' RX ' in x)) - stamp(quick_memory[0][0])).total_seconds()
results = []
count = int(re.search(r'; count=(\d+);', journal).group(1))
assert 1 <= count <= 3
for number in range(1, count + 1):
    wrapper = json.loads((folder / f'result{number}.json').read_text(encoding='utf-8-sig'))
    assert wrapper['run'] == number and wrapper['identical_to_reference']
    result = wrapper['result']
    assert result['Identity']['Interfata'] == 'DEMO0002'
    output = subprocess.check_output([sys.executable, str(root / 'tests/audit_partial_log.py'),
                                     result['Transcript'], result['BinPath'],
                                     str(root / 'evidence/quickflash106/live/QuickFlash106_20261115_partial.bin')], text=True)
    audit = json.loads(output)
    assert audit['audit'] == 'PASS' and audit['crc_valid'] and audit['quickflash_different_bytes'] == 0
    assert audit['read_passes'] == 1 and audit['voltage_samples'] == 0
    (folder / f'audit{number}.json').write_text(output, encoding='utf-8')
    lines = Path(result['Transcript']).read_text(encoding='utf-8-sig').splitlines()
    requests = [x for x in lines if ' TX PARTIAL_' in x]
    packets = [bytes.fromhex(x.split(' TX ', 1)[1].split(' ', 1)[1]) for x in requests]
    unique = [p for i, p in enumerate(packets) if i == 0 or p != packets[i-1]]
    assert unique == [p for _, p in quick_memory], 'Memory plan differs from QuickFlash'
    assert len(packets) - len(unique) == result['ReadRetries']
    last_rx = next(x for x in reversed(lines) if ' RX ' in x)
    diagnostics = [x for x in lines if ' FTDI_DIAG ' in x]
    diagnostic_api_errors = [x for x in diagnostics if re.search(r'modem_api=[1-9]', x) or 'unavailable:' in x]
    uart_error_samples = [x for x in diagnostics if re.search(r'line_errors=(OVERRUN|PARITY|FRAMING|BREAK)', x)]
    closing = [x for x in lines if ' FT_Close status=' in x]
    if closing:
        assert len(closing) == 1 and 'FT_Close status=0;' in closing[0], 'Port close failed'
    results.append(dict(run=number, total_seconds=result['ReadSeconds'],
                        transfer_seconds=(stamp(last_rx)-stamp(requests[0])).total_seconds(),
                        retries=result['ReadRetries'], partial_native_segments=sum('RX WAIT:' in x for x in lines),
                        bytes=audit['bytes'], crc=audit['crc_stored'], sha256=audit['sha256'],
                        diagnostic_samples=len(diagnostics), diagnostic_api_errors=len(diagnostic_api_errors),
                        uart_error_samples=len(uart_error_samples),
                        max_diagnostic_call_ms=max([int(re.search(r'elapsed_ms=(\d+)', x).group(1)) for x in diagnostics if 'elapsed_ms=' in x] or [0]),
                        port_close_api_verified=bool(closing),
                        log=result['Transcript'], binary=result['BinPath']))
report = dict(status='PASS', serial='DEMO0002', application_sha256=app_hash,
              application_path=str(application_root / 'BMW Lab Identifier.exe'),
              same_process=True, inter_read_delay_seconds=1, runs=results,
              mean_total_seconds=statistics.mean(r['total_seconds'] for r in results),
              mean_transfer_seconds=statistics.mean(r['transfer_seconds'] for r in results),
              quickflash_historical_transfer_seconds=quick_seconds,
              quickflash_62_seconds_source='User-reported UI time, not independently measured in this series',
              limits='Successful reads do not establish the cause of earlier failures or guarantee future reliability. Power state was not independently measured.')
(folder / 'audit_summary.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report, indent=2))
