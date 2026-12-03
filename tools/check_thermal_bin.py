"""Read-only Q28G layout/definition checker. Never edits a BIN or its checksum."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def crc16(data):
    value = 0
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    return value


def normalized(data, layout):
    result = bytearray(data)
    for start, count in layout['editable_ranges'] + layout['checksum_ranges']:
        result[start:start + count] = b'\0' * count
    return sha(result)


def checksums(data, base):
    regions = [('calibration', [(0x8040, 0xFFFA)], 0xFFFA)]
    if base == 0:
        regions += [('boot', [(0, 0x3F46)], 0x3F46),
                    ('program', [(0x10000, 0x14454), (0x144D0, 0x37560)], 0x37560)]
    result = []
    for name, spans, address in regions:
        payload = b''.join(data[a-base:b-base] for a, b in spans)
        stored = int.from_bytes(data[address-base:address-base+2], 'big')
        computed = crc16(payload)
        result.append(dict(region=name, stored=f'{stored:04X}', computed=f'{computed:04X}',
                           matches=stored == computed))
    return result


def inspect(data, manifest):
    result = dict(bytes=len(data), sha256=sha(data), status='UNRECOGNIZED',
                  flash_validated=False, xdf=None)
    # Both 32KB layouts exist: size alone must never select a definition.
    for layout in manifest['layouts']:
        offset = 0x8010 - layout['base']
        if len(data) != layout['size'] or data[offset:offset+16] != b'01119700F000Q28G':
            continue
        result['layout_candidate'] = layout['name']
        result['checksums'] = checksums(data, layout['base'])
        known = next((b for b in layout['baselines']
                      if normalized(data, layout) == b['outside_editable_sha256']), None)
        if known is None:
            result['status'] = 'UNVERIFIED_CONTENT'
            result['reason'] = 'Header/layout matches, but bytes outside defined edits differ from all verified baselines.'
            return result
        result['baseline'] = known['name']
        result['layout'] = layout['name']
        result['xdf'] = layout['xdf']
        result['status'] = 'MATCHED_REFERENCE' if sha(data) == known['sha256'] else 'MATCHED_LAYOUT_EDITED'
        if not all(c['matches'] for c in result['checksums']):
            result['status'] = 'CHECKSUM_MISMATCH'
        result['note'] = 'Definition/layout match only. No transport completeness, hardware compatibility or flash approval.'
        return result
    result['reason'] = 'Unsupported size or exact Q28G identifier not at the expected location.'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bin', type=Path)
    parser.add_argument('--manifest', type=Path, default=Path(__file__).with_name('layouts.json'))
    args = parser.parse_args()
    # Do not load accidentally selected huge files.
    if args.bin.stat().st_size not in (32768, 262144):
        parser.exit(2, 'Unsupported size: expected 32768 or 262144 bytes.\n')
    result = inspect(args.bin.read_bytes(), json.loads(args.manifest.read_text(encoding='utf-8')))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] in ('MATCHED_REFERENCE', 'MATCHED_LAYOUT_EDITED') else 2)


if __name__ == '__main__':
    main()
