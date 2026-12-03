"""Offline audit of public bench derivatives; never opens a hardware interface."""
import hashlib
import json
from functools import reduce
from operator import xor
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]


def validate(root=ROOT):
    manifest = json.loads((root / 'research/bench-publication-manifest.json').read_text('utf-8'))
    if not (root / 'materials/bench-lab').exists():
        return {'files': 0, 'frames': 0, 'note': 'Companion material collection not installed'}
    seen = set()
    frames = 0
    for row in manifest['files']:
        name = row['file']
        path = PurePosixPath(name)
        if (path.parts[:2] != ('materials', 'bench-lab') or '..' in path.parts
                or path.is_absolute() or '\\' in name or ':' in name or name in seen):
            raise ValueError('Invalid/duplicate publication path: ' + name)
        seen.add(name)
        data = (root / name).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != row['sha256'] or len(data) != row['bytes']:
            raise ValueError('Distributed hash/size mismatch: ' + name)
        if row['transformed'] != (digest != row['source_sha256']):
            raise ValueError('Incorrect transformation flag: ' + name)
        if path.suffix != '.json':
            continue
        try:
            report = json.loads(data)
        except ValueError:
            continue  # Historical malformed/partial reports remain evidence.
        if not isinstance(report, dict) or not isinstance(report.get('ds2'), dict):
            continue
        if 'transfers' in report or 'usb_control_records' in report:
            raise ValueError('Raw USB arrays in public decoded report: ' + name)
        for direction in ('TX', 'RX'):
            for frame in report['ds2'].get(direction, {}).get('frames', []):
                raw = bytes.fromhex(frame['hex'])
                if len(raw) < 4 or raw[0] != 0x12 or raw[1] != len(raw) or reduce(xor, raw) != 0:
                    raise ValueError('Invalid complete DS2 derivative: ' + name + ' offset ' + str(frame.get('offset')))
                frames += 1
    actual = {p.relative_to(root).as_posix() for p in (root / 'materials/bench-lab').rglob('*') if p.is_file()}
    if actual != seen | {'materials/bench-lab/README.md'}:
        raise ValueError('Unexpected/missing bench derivative files')
    return {'files': len(seen), 'frames': frames, 'status': 'PASS'}


if __name__ == '__main__':
    print(json.dumps(validate(), indent=2))
