"""Validate the independently captured native bench write, without device access."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'evidence/usb_capture_tools_20261202'))
from audit_program_payload import audit
from decode_usbpcap import decode


def verify(capture, session, output):
    result = json.loads((session / 'write-result.json').read_text(encoding='utf-8-sig'))
    preflight = json.loads((session / 'preflight.json').read_text(encoding='utf-8-sig'))
    if not result['SequenceCompleted'] or result['OfflineOnly'] or result['NeedsRecoveryAssessment']:
        raise ValueError('Native write did not complete successfully')
    if not all(preflight[k] for k in ('TwoReadsIdentical', 'UnchangedCalibration', 'WriteRequested')):
        raise ValueError('Preflight incomplete')
    image = session / 'intended_partial.bin'
    before = (session / 'before_partial.bin').read_bytes()
    if before[16:] != image.read_bytes()[16:]:
        raise ValueError('First bench trial changed calibration')
    audit(capture, image, output)
    report, _ = decode(capture.read_bytes(), 2, 2, 0x81, 2, 64)
    tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
    erases = [f for f in tx if f[2:4] == b'\x07\x06']
    if erases != [bytes.fromhex('12 09 07 06 00 80 10 00 8a')]:
        raise ValueError('Expected exactly one calibration erase request')
    allowed = {0, 6, 7, 10, 13, 0x90, 0x9f, 0xa2}
    if any(f[2] not in allowed for f in tx):
        raise ValueError('Unexpected command in native capture')
    for f in tx:
        if f[2] == 7:
            if f[3] not in (2, 6, 15):
                raise ValueError('Unexpected command 07 subcommand')
            if f[3] == 15 and (len(f) != 9 or f[7] != 0 or int.from_bytes(f[4:7], 'big') not in (0x8010, 0, 0x3fd60)):
                raise ValueError('Unexpected nonzero programming/check count')
    summary = json.loads((output / 'summary.json').read_text())
    if summary['usb_errors_during_payload']:
        raise ValueError('USB errors during programming payload')
    verification = dict(
        NativeSequenceCompleted=True, IndependentUsbCaptureMatched=True,
        SingleCalibrationErase=True, Standard9600Mode=True,
        SourceSha256=hashlib.sha256(image.read_bytes()).hexdigest(),
        BeforeSha256=hashlib.sha256(before).hexdigest(),
        UnchangedCalibration=True, ProgrammingRequests=result['Requests'],
        TransferBlocks=summary['data_blocks'], CalibrationBytes=summary['payload_bytes'],
        PostResetReadbackVerified=False,
        Limitation='Transfer/ACK verification only. Requires separate power-cycle and fresh readback evidence.')
    (output / 'native-verification.json').write_text(json.dumps(verification, indent=2)+'\n')
    print(json.dumps(verification, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('session', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    verify(args.capture, args.session, args.output)
