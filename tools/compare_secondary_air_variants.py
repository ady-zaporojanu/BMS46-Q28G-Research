"""Compare exact SAP code/definition fingerprints in collected full/partial files.

This is a local evidence matrix, not compatibility approval or a calibration patch.
Only decode Q28G addresses when all named core bodies + shared set_DTC match exactly.
Partial base is accepted only on exact equality with an identified full-image slice.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from inventory_secondary_air import CORE, TABLES, SCALARS, SHA


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--firmware-dir', type=Path, required=True)
    p.add_argument('--inventory', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    all_files = [p for p in sorted(a.firmware_dir.iterdir()) if p.is_file()]
    canonical = next(p.read_bytes() for p in all_files
                     if p.stat().st_size == 262144 and hashlib.sha256(p.read_bytes()).hexdigest() == SHA)
    inv = json.loads(a.inventory.read_text(encoding='utf-8'))
    functions = {int(f['address'], 16): f for f in inv['functions']}
    addresses = sorted(set(CORE) | {0x254ce})
    assert len(addresses) == 12
    full, compatible_slices = [], {}
    for path in all_files:
        if path.stat().st_size != 262144:
            continue
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        ids = sorted({s.decode('ascii') for s in re.findall(rb'01119700(?:F000|EF00)[A-Z][A-Z0-9]{3}', data)})
        matches = []
        for addr in addresses:
            end = int(functions[addr]['end'], 16) + 1
            if data[addr:end] == canonical[addr:end]:
                matches.append(f'{addr:08X}')
        compatible = len(matches) == len(addresses)
        row = {'file': path.name, 'sha256': digest, 'software_id_candidates': ids,
               'exact_function_matches': matches, 'required_functions': len(addresses),
               'q28g_core_code_match': compatible,
               'warning': 'Filename/software text are provenance hints, not evidence of OEM originality, completeness, hardware compatibility or safe flashing.'}
        if compatible:
            row['calibration_scalars'] = {f'{addr:08X}': int.from_bytes(data[addr:addr+width], 'big')
                                          for addr, (width, _) in SCALARS.items()}
            row['changed_scalars_vs_q28g'] = {address: raw for address, raw in row['calibration_scalars'].items()
                if raw != next(s['stock_raw'] for s in inv['calibration_scalars'] if s['address'] == address)}
            row['curves'] = []
            for table in inv['calibration_tables']:
                addr = int(table['descriptor'], 16)
                width = table['width_bytes']
                shape = data[addr:addr+10] == canonical[addr:addr+10]
                entry = {'descriptor': table['descriptor'], 'header_matches': shape}
                if shape:
                    axis, values = int(table['axis_address'], 16), int(table['values_address'], 16)
                    length = table['length']
                    entry['axis_raw'] = [int.from_bytes(data[axis+i*width:axis+(i+1)*width], 'big') for i in range(length)]
                    entry['values_raw'] = [int.from_bytes(data[values+i*width:values+(i+1)*width], 'big') for i in range(length)]
                    entry['matches_q28g'] = entry['axis_raw'] == table['axis_raw'] and entry['values_raw'] == table['values_raw']
                row['curves'].append(entry)
            slice_hash = hashlib.sha256(data[0x8000:0x10000]).hexdigest()
            compatible_slices.setdefault(slice_hash, []).append(path.name)
        full.append(row)
    partial, excluded = [], []
    for path in all_files:
        size = path.stat().st_size
        if size == 262144:
            continue
        if size != 32768:
            excluded.append({'file': path.name, 'bytes': size, 'reason': 'Not a 256KiB full-image candidate or 32KiB slice; no Q28G address decoding.'})
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        matches = compatible_slices.get(digest, [])
        partial.append({'file': path.name, 'sha256': digest, 'exact_full_calibration_matches': matches,
                        'proven_base': '00008000' if matches else None,
                        'limitation': 'An exact slice match proves this byte placement, not hardware/software compatibility; unmatched files are not decoded.'})
    summary = {'full_size_candidates': len(full), 'exact_core_matches': sum(r['q28g_core_code_match'] for r in full),
               'partial_size_candidates': len(partial), 'partial_exact_slice_matches': sum(bool(r['exact_full_calibration_matches']) for r in partial),
               'other_sizes_excluded': len(excluded)}
    out = {'canonical_sha256': SHA, 'summary': summary, 'full_images': full,
           'partial_images': partial, 'excluded_by_size': excluded,
           'limits': ['Only exact named core bodies verified; full boot, callers, hardware and surrounding firmware can differ.',
                      'No patch or BIN produced. Scalar differences are not a recipe to transfer settings.',
                      'Includes user test/modified/error-labelled files. Counts are files, not independent production variants.']}
    a.output.mkdir(parents=True, exist_ok=True)
    (a.output/'variant-comparison.json').write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')
    with (a.output/'variant-comparison.csv').open('w', newline='', encoding='utf-8') as f:
        fields = ['file', 'software_id_candidates', 'exact_core_matches', 'required_functions', 'q28g_core_code_match',
                  '85D4_raw', '85D4_bit4', '85D7_raw', 'AA17_raw', 'changed_scalars_vs_q28g']
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in full:
            values = row.get('calibration_scalars', {})
            writer.writerow({'file': row['file'], 'software_id_candidates': '|'.join(row['software_id_candidates']),
                'exact_core_matches': len(row['exact_function_matches']), 'required_functions': len(addresses),
                'q28g_core_code_match': row['q28g_core_code_match'],
                '85D4_raw': values.get('000085D4', ''), '85D4_bit4': int(bool(values['000085D4'] & 16)) if values else '',
                '85D7_raw': values.get('000085D7', ''), 'AA17_raw': values.get('0000AA17', ''),
                'changed_scalars_vs_q28g': json.dumps(row.get('changed_scalars_vs_q28g', {}), sort_keys=True)})
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
