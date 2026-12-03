"""Offline audit of the actual Flash Tune attempt; no hardware access."""
from pathlib import Path
import json, re, hashlib, functools, operator

root = Path(__file__).resolve().parent
capture = root / 'capture_before_bench_restart_check.log'
if not capture.exists():
    capture = root / 'capture.log'
raw = capture.read_bytes()
records = []
for line in raw.decode().splitlines():
    m = re.fullmatch(r'(\S+) seq=(\d+) tid=(\d+) (RX|TX_BEGIN|TX_END) status=(\d+) requested=(\d+) transferred=(\d+) data=(.*)', line)
    assert m, line
    t, seq, tid, kind, status, requested, transferred, data = m.groups()
    records.append(dict(time=t, seq=int(seq), kind=kind, status=int(status), requested=int(requested), transferred=int(transferred), data=bytes.fromhex(data)))
assert [r['seq'] for r in records] == list(range(1, len(records)+1))
assert all(r['status'] == 0 for r in records)
expected = [bytes.fromhex(s) for s in ['12 04 00 16', '12 04 0D 1B', '12 09 06 00 03 FD 60 0D 8E']]
tx = [r for r in records if r['kind'] == 'TX_BEGIN']
assert [r['data'] for r in tx] == expected * 2
for r in tx:
    end = records[r['seq']]
    assert end['kind'] == 'TX_END' and end['requested'] == end['transferred'] == len(r['data'])
rx = b''.join(r['data'] for r in records if r['kind'] == 'RX')
parsed = []
while rx:
    assert len(rx) >= 2
    n = rx[1]
    assert n >= 4
    f, rx = rx[:n], rx[n:]
    assert len(f) == n and f[0] == 0x12 and functools.reduce(operator.xor, f) == 0
    parsed.append(f)
assert len(parsed) == 12 and parsed[::2] == expected * 2
assert all(f[2] == 0xA0 for f in parsed[1::2])
assert parsed[:6] == parsed[6:]
partial = (root / 'UNCHANGED_0000001_partial.bin').read_bytes()
source = root.parent.parent / 'reads/WBA00000000000001_BMS46_20261202_191756_844_ee61c5a8_partial.bin'
assert partial == source.read_bytes() and len(partial) == 32768
digest = hashlib.sha256(partial).hexdigest()
assert digest == '9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'
assert hashlib.sha256((root/'BMS46 Quickflash.exe').read_bytes()).hexdigest() == 'c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb'
driver_hash = hashlib.sha256((root/'physical_d2xx.dll').read_bytes()).hexdigest()
assert driver_hash == '52260f7751fbc545573ca29e4c27bfe005a97a98e9a7e5c28b77735568d6c5d5'
exc = (root/'managed-exceptions.log').read_text(encoding='utf-8-sig')
assert '2026-12-02T22:31:22.6205491+02:00' in exc
assert 'System.String.Substring(Int32 startIndex, Int32 length)' in exc
out = dict(status='REAL_FLASH_TUNE_ATTEMPT_STOPPED_AT_E1',
           ui_observed='Preparing ECU... E1 Error preparing ECU; progress 0%; Time 00:00',
           settings=dict(fast_write=True, patch_ews=False),
           capture_records=len(records), sequence_contiguous=True,
           identification_commands=3, flash_preparation_commands=3,
           flash_attempt_commands=[r['data'].hex(' ').upper() for r in tx[3:]],
           flash_attempt_start_utc=tx[3]['time'],
           positive_reply_frames=6, replies_identical_to_initial_identification=True,
           erase_or_program_commands_observed=False,
           substring_argument_exception_during_preparation=True,
           partial_sha256=digest, partial_matches_same_day_backup=True,
           physical_driver_sha256=driver_hash,
           capture_sha256=hashlib.sha256(raw).hexdigest(),
           limitation='No successful write captured. No post-write readback was required or performed: no erase/program command was transmitted. Capture proxy adds logging overhead.')
(root/'audit.json').write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')
print(json.dumps(out, indent=2))
