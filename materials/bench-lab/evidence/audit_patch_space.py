"""Offline Q28G inventory. Finds candidates, never certifies space or writes firmware."""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ranges(indices):
    result = []
    for address in indices:
        if result and result[-1][1] == address:
            result[-1][1] += 1
        else:
            result.append([address, address + 1])
    return result


def span(start, end):
    return {'start': f'{start:06X}', 'end_exclusive': f'{end:06X}', 'bytes': end-start}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--stock', type=Path, required=True)
    parser.add_argument('--assembly', type=Path, required=True)
    parser.add_argument('--v134f', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    meta = json.loads(args.capture.read_bytes())
    live_path = args.capture.with_suffix('.bin')
    live, stock = live_path.read_bytes(), args.stock.read_bytes()
    assert len(live) == len(stock) == 0x40000
    assert sha(live) == meta['Sha256'].lower(), 'Capture hash mismatch'
    assert sha(stock) == 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    read = [tuple(int(n, 16) for n in s.split('-')) for s in meta['ReadRangesExclusive']]
    filled = [tuple(int(n, 16) for n in s.split('-')) for s in meta['FilledRangesExclusive']]
    coverage = bytearray(len(live))
    for kind, intervals in [(1, read), (2, filled)]:
        for a, b in intervals:
            assert 0 <= a < b <= len(live) and not any(coverage[a:b])
            coverage[a:b] = bytes([kind]) * (b-a)
    assert all(coverage) and sum(b-a for a,b in read) == meta['ReadBytesPerPass']
    text = args.assembly.read_text(encoding='utf-8-sig', errors='replace')
    xrefs = [(int(addr,16), line.strip()) for line in text.splitlines() if 'XREF OUT:' in line
             for addr in re.findall(r'\bto ([0-9a-fA-F]{8})\b', line)]
    candidates = []
    for start, end in read:
        for match in re.finditer(b'\xff{128,}', live[start:end]):
            a, b = start+match.start(), start+match.end()
            region = ('boot' if a < 0x4000 else 'calibration' if a < 0x10000
                      else 'application' if a < 0x37562 else 'upper_flash_unclassified')
            candidates.append({**span(a,b), 'pattern':'FF', 'region':region,
                'stock_identical':live[a:b] == stock[a:b],
                'ghidra_reference_annotations_into_range':[line for address,line in xrefs if a <= address < b],
                'status':'CANDIDATE_ONLY_NOT_APPROVED',
                'limits':'Ghidra annotations may include scalar constants mistaken for pointers. Absence is not proof of no references. Indirect/table accesses, erase sectors, writer behavior and runtime reachability not resolved.'})
    with zipfile.ZipFile(args.v134f) as archive:
        members = [n for n in archive.namelist() if n.endswith('.bin')]
        assert len(members) == 1
        reference = archive.read(members[0])
    assert sha(reference) == '9597575332d796ca9eb6da144d5fbccb0c736fad685fc0f8e0e90101a73e072f'
    occupied = [(0x10BA2,6,'fuel hook'),(0x10BF2,6,'timing hook'),
                (0x2DF0A,50,'fuel wrapper'),(0x2E010,16,'modified diagnostic callback'),
                (0x2E020,100,'double press state code'),(0x2E09A,42,'timing code'),
                (0x15280,1,'disabled diagnostic entry'),(0x15292,1,'disabled diagnostic entry')]
    signatures=[]
    for a,n,name in occupied:
        assert all(x == 1 for x in coverage[a:a+n])
        signatures.append({**span(a,a+n),'purpose':name,'v134f_match':live[a:a+n] == reference[a:a+n]})
    comparisons=[]
    for label, image in [('canonical',stock),('archived_v134f',reference)]:
        differences=[i for a,b in read for i in range(a,b) if live[i]!=image[i]]
        comparisons.append({'reference':label,'different_read_bytes':len(differences),
                            'runs':[span(a,b) for a,b in ranges(differences)]})
    result={'scope':'Offline analysis of saved capture only; no serial access or firmware mutation.',
        'capture':str(live_path),'sha256':sha(live),'capture_timestamp_as_stored':meta.get('CapturedUtc'),
        'address_convention':'Full-image offsets; end exclusive. Not partial-file offsets.',
        'read_bytes':sum(b-a for a,b in read), 'excluded_synthetic_bytes':sum(b-a for a,b in filled),
        'excluded_synthetic_ranges':[span(a,b) for a,b in filled],
        'minimum_ff_run':128,'candidates':candidates,'existing_patch_signatures':signatures,
        'comparisons':comparisons,
        'ram':{'FF83D8-FF83DB':'Reserved by existing archived/matched patch; do not allocate again.',
               'FF84FC-FF84FF':'Excluded: historical collision and stock-code writers; not free.',
               'other':'No new RAM region certified. Requires indirect accesses, stack and peripheral mapping.'},
        'conclusion':'No region approved for new writes. Saved capture matches selected v1.34F patch regions, not entire reference image; current vehicle image not freshly verified.'}
    assert args.output.resolve() not in {live_path.resolve(),args.stock.resolve(),args.assembly.resolve(),args.v134f.resolve(),args.capture.resolve()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(args.output),'candidate_count':len(candidates),
                      'patch_signatures_match':all(x['v134f_match'] for x in signatures),
                      'excluded_synthetic_bytes':result['excluded_synthetic_bytes']}))


if __name__ == '__main__':
    main()
