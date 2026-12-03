"""Validate two new live reads after the operator-confirmed bench power cycle."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parents[2]
evidence = Path(__file__).resolve().parent
session = root / 'evidence/bench_writer_native/20261202_221433_836_421540e8'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def crc16(data):
    crc = 0
    for value in data:
        crc ^= value
        for _ in range(8):
            crc = (crc >> 1) ^ (0xa001 if crc & 1 else 0)
    return crc


def when(value):
    # .NET round-trip timestamps contain 100-ns precision; Python's datetime
    # stores microseconds. Discard only the seventh fractional digit.
    value = re.sub(r'(\.\d{6})\d+(?=Z|[+-]|$)', r'\1', value.strip())
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


assert crc16(b'123456789') == 0xbb3d
programmed = json.loads((session / 'write-result.json').read_text(encoding='utf-8-sig'))
capture = json.loads((evidence / 'capture-audit/native-verification.json').read_text())
if not programmed['SequenceCompleted'] or programmed['OfflineOnly'] or not capture['IndependentUsbCaptureMatched']:
    raise ValueError('Native programming/capture validation is missing')
start = when((evidence / 'post-reset-read-start.txt').read_text(encoding='utf-8-sig'))
paths = [Path(p.strip()) for p in (evidence / 'post-reset-read-reports.txt').read_text(encoding='utf-8-sig').splitlines() if p.strip()]
if len(paths) != 2 or len(set(paths)) != 2:
    raise ValueError('Exactly two distinct post-reset live reports are required')
intended = (session / 'intended_partial.bin').read_bytes()
before = (session / 'before_partial.bin').read_bytes()
payloads, reports = [], []
for path in paths:
    report = json.loads(path.read_text(encoding='utf-8-sig'))
    data = Path(report['BinPath']).read_bytes()
    if report['Source'] != 'LIVE ECU' or when(report['CapturedUtc']) <= start:
        raise ValueError('Read report is stale or not live')
    identity = report['Identity']
    if identity['VIN'] != 'WBA00000000000001' or identity['Firmware'] != '01119700F000Q28G' or identity['Interfata'] != 'DEMO0001':
        raise ValueError('Wrong ECU/interface identity')
    if len(data) != 32768 or sha(data) != report['Sha256'] or report['ReadRetries'] != 0:
        raise ValueError('Invalid read length/hash or retries occurred')
    if data[0x7ff6:0x7ffa] != bytes.fromhex('00 00 ff fa') or crc16(data[0x40:0x7ffa]) != int.from_bytes(data[0x7ffa:0x7ffc], 'big'):
        raise ValueError('Independent calibration CRC check failed')
    if data[16:] != intended[16:] or data != before:
        raise ValueError('Readback differs from intended calibration / before-write backup')
    payloads.append(data)
    reports.append(report)
if payloads[0] != payloads[1]:
    raise ValueError('The two post-reset reads differ')
output = evidence / 'post-reset-verified'
output.mkdir(exist_ok=False)
for i, (path, report, data) in enumerate(zip(paths, reports, payloads), 1):
    (output / f'readback-{i}.bin').write_bytes(data)
    (output / f'readback-{i}.json').write_bytes(path.read_bytes())
    (output / f'readback-{i}.log').write_bytes(Path(report['Transcript']).read_bytes())
verification = dict(
    BenchTrialValidated=True,
    Scope='Single unchanged-calibration standard write on BMS46 Q28G 0000001; not general modified-image or fast-mode qualification',
    PowerCycle='Operator confirmed power off for at least 10 seconds, then power on; not electronically measured',
    NativeSequenceCompleted=True, IndependentUsbCaptureMatched=True,
    TwoNewLiveReadsIdentical=True, BothReadbacksEqualBeforeWriteBackup=True,
    CalibrationEqualsIntended=True, CalibrationBytes=32752, FullPartialBytes=32768,
    Crc='E868', ReadRetries=[r['ReadRetries'] for r in reports],
    ReadbackSha256=sha(payloads[0]), IntendedSha256=sha(intended), BeforeSha256=sha(before),
    ReadSeconds=[r['ReadSeconds'] for r in reports],
    InputHeaderDifferenceOffsets=[i for i in range(16) if intended[i] != payloads[0][i]],
    Reports=[str(p) for p in paths],
    VehicleEngineOperationTested=False, FullPhysicalFlashVerified=False,
    ModifiedCalibrationWritesQualified=False, FastWritesQualified=False)
(output / 'verification.json').write_text(json.dumps(verification, indent=2)+'\n')
print(json.dumps(verification, indent=2))
