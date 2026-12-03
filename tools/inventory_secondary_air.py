"""Rebuild a byte-verified, static SAP research inventory from a Ghidra export.

Reads original files only; writes reports and a separately named XDF correction.
No firmware patching, ECU connection, or claims of exhaustive indirect references.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
CORE = {
    0x190b6: 'SAP_Pump_TPU14_Command',
    0x25068: 'SAP_SystemTest_Start', 0x250ae: 'SAP_SystemTest_Stop',
    0x250cc: 'SAP_SystemTest_ReadAndConsumeResult',
    0x2b9b6: 'SAP_AutomaticController', 0x2c118: 'SAP_InitializeOffState',
    0x2c21a: 'SAP_DiagnosticValveCommand', 0x2c29e: 'SAP_DiagnosticPumpCommand',
    0x2c336: 'SAP_UpdateFuelRamp', 0x2d142: 'SAP_MonitorLambdaResponse',
    0x2d936: 'SAP_ResetMonitor',
}
TABLES = {
    0x98da: (2, 'Maximum elapsed-engine counter bound', 'engine counter: 20 PIT ticks'),
    0x9904: (2, 'Start delay, NOT minimum on-duration', 'engine counter: 20 PIT ticks'),
    0x992e: (2, 'Valve phase counter bound', 'SAP callback: 98 PIT ticks'),
    0x9950: (2, 'Fuel ramp-up earliest elapsed time', 'engine counter: 20 PIT ticks'),
    0x996a: (2, 'Fuel ramp-down earliest elapsed time', 'engine counter: 20 PIT ticks'),
    0x9984: (1, 'Fuel multiplier target', 'raw Q7 multiplier'),
    0x9996: (1, 'Fuel accumulator increase per update', 'raw byte per 20 PIT ticks'),
    0x99a8: (1, 'Fuel accumulator decrease per update', 'raw byte per 20 PIT ticks'),
    0x99e2: (2, 'Monitor upper airflow bound', 'raw sensor word'),
}
CORRECTIONS = {
    0x99da: ('SAI Diagnostic Minimum RPM - exclusive', 'RPM raw byte must be > 10 and < 28. 99DA is the LOWER gate. Native BHI at 2D29A; 256-value native test.'),
    0x99db: ('SAI Diagnostic Maximum RPM - exclusive', 'RPM raw byte must be > 10 and < 28. 99DB is the UPPER gate. Native BCS at 2D2B4; 256-value native test.'),
    0x99dc: ('SAI Diagnostic Minimum Load - exclusive', 'Load raw byte must be > 30 and < 83. 99DC is the LOWER gate. Native BHI at 2D2CE; 256-value native test. Physical load scaling inherited, not revalidated here.'),
    0x99dd: ('SAI Diagnostic Maximum Load - exclusive', 'Load raw byte must be > 30 and < 83. 99DD is the UPPER gate. Native BCS at 2D2E8; 256-value native test. Physical load scaling inherited, not revalidated here.'),
    0x99df: ('SAI Diagnostic Minimum IAT - exclusive', 'IAT raw byte must be > 51. Native BHI at 2D32A; 256-value native test. Existing temperature scaling retained.'),
    0x99e0: ('SAI Diagnostic Minimum Coolant - exclusive', 'Coolant raw byte must be > 89. Native BHI at 2D314; 256-value native test. Existing temperature scaling retained.'),
    0x991e: ('SAI Start Delay vs Coolant - elapsed engine ticks', 'Output FF8924 is compared with elapsed FF8254 before starting. Not a minimum pump-on duration. One engine counter increment per eligible 20-PIT-tick callback; seconds depend on hardware clock.'),
    0x99f4: ('SAI Monitor Maximum Airflow vs Input State', 'Descriptor 99E2 loads FF8956. Monitor 2D142 requires MAF diagnostic word FF8372 < FF8956. This gates monitoring, not a standalone pump enable switch. Input-state physical interpretation remains provisional.'),
}
SCALARS = {
    0x85d4: (1, 'Shared equipment bitfield: bit4 is not SAP-exclusive'),
    0x85d7: (1, 'SAP plausibility monitor gate, not pump enable'),
    0x89f7: (1, 'Extra shared-controller term selected by SAP phase bit6'),
    0x8bc4: (1, 'Excluded lambda high-byte interval upper bound'),
    0x8bc5: (1, 'Excluded lambda high-byte interval lower bound'),
    0x9948: (2, 'Post-timeout state extension; output already commanded off'),
    0x994a: (1, 'Automatic controller RPM ceiling'),
    0x994b: (1, 'RPM re-entry hysteresis'),
    0x994c: (1, 'Automatic controller load ceiling'),
    0x994d: (1, 'Load re-entry hysteresis'),
    0x994e: (1, 'Automatic controller FF8374 ceiling'),
    0x994f: (1, 'FF8374 re-entry hysteresis'),
    0x99d0: (1, 'Monitor qualifying lean-sample lambda threshold, exclusive'),
    0x99d2: (2, 'Monitor FF8654 lower bound, exclusive'),
    0x99d4: (2, 'Monitor elapsed-counter lower bound, exclusive'),
    0x99d6: (2, 'Monitor elapsed-counter upper bound, exclusive'),
    0x99d8: (1, 'Minimum qualifying sample count for pass'),
    0x99d9: (1, 'Total sample limit for failure decision'),
    0x99da: (1, 'Monitor RPM lower bound, exclusive'),
    0x99db: (1, 'Monitor RPM upper bound, exclusive'),
    0x99dc: (1, 'Monitor load lower bound, exclusive'),
    0x99dd: (1, 'Monitor load upper bound, exclusive'),
    0x99de: (1, 'Monitor settling count: must exceed this value'),
    0x99df: (1, 'Monitor IAT lower bound, exclusive'),
    0x99e0: (1, 'Monitor coolant lower bound, exclusive'),
    0xaa15: (1, 'Shared DTC-enable entry31hex and actuator availability gate'),
    0xaa16: (1, 'Shared DTC-enable entry32hex and actuator availability gate'),
    0xaa17: (1, 'Shared DTC-enable entry33hex used by set_DTC, not a pump master switch'),
}

def rows(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]

def numeric(value):
    try:
        return int(value, 16)
    except (ValueError, TypeError):
        return -1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--best2', type=Path, required=True)
    p.add_argument('--xdf', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--corrected-xdf', type=Path, help='Optional separate destination for the derived material file')
    a = p.parse_args()
    rom = a.rom.read_bytes()
    if len(rom) != 262144 or hashlib.sha256(rom).hexdigest() != SHA:
        raise ValueError('Exact canonical Q28G required')
    a.output.mkdir(parents=True, exist_ok=True)
    refs = rows(a.evidence / 'references.jsonl')
    funcs = rows(a.evidence / 'functions.jsonl')
    instructions = rows(a.evidence / 'all_instructions.jsonl')
    sap_refs = [r for r in refs if 0xff891c <= numeric(r['to']) <= 0xff8936
                or 0xff8952 <= numeric(r['to']) <= 0xff8959]
    faddrs = set(CORE) | {numeric(r['function']) for r in sap_refs}
    faddrs |= {0x108c2, 0x1096e, 0x10b60, 0x117cc, 0x27cdc, 0x28484, 0x254ce, 0x24db0}
    selected = [f for f in funcs if numeric(f['address']) in faddrs]
    selected_ins = [i for i in instructions if numeric(i.get('function')) in faddrs]
    for i in selected_ins:
        address = numeric(i['address'])
        raw = bytes.fromhex(i['bytes'])
        if rom[address:address + len(raw)] != raw:
            raise ValueError('Instruction byte mismatch at ' + i['address'])
    tables = []
    for address, (size, name, unit) in TABLES.items():
        header = rom[address:address + 10]
        length = int.from_bytes(header[8:10], 'big')
        assert 0 < length < 100
        axis = address + 10
        values = axis + length * size
        tables.append({'descriptor': f'{address:08X}', 'name': name,
                       'input_ram': f'{int.from_bytes(header[:4], "big"):08X}',
                       'output_ram': f'{int.from_bytes(header[4:8], "big"):08X}',
                       'width_bytes': size, 'length': length,
                       'axis_address': f'{axis:08X}', 'values_address': f'{values:08X}',
                       'axis_raw': [int.from_bytes(rom[axis + i*size:axis + (i+1)*size], 'big') for i in range(length)],
                       'values_raw': [int.from_bytes(rom[values + i*size:values + (i+1)*size], 'big') for i in range(length)],
                       'unit_scope': unit, 'bytes': rom[address:values + length*size].hex()})
    best = json.loads(a.best2.read_text(encoding='utf-8'))
    job_names = {'STEUERN_SLP', 'START_SEK_LUFT', 'STOP_SEK_LUFT', 'STEUERN_SLV', 'START_SLV', 'STOP_SLV',
                 'START_SYSTEMCHECK_SEK_LUFT', 'STOP_SYSTEMCHECK_SEK_LUFT', 'LESEN_SYSTEMCHECK_SEK_LUFT',
                 'STATUS_DIGITAL'}
    jobs = [j for j in best['jobs'] if j['name'] in job_names]
    prg_ins = [j for j in rows(a.best2.with_name('BMS46DS1.instructions.jsonl')) if j['job'] in job_names]
    prg_tables = []
    for t in best['tables']:
        matches = [r for r in t['values'][1:] if any(s in str(r).lower() for s in ['sekundaer', 'stat_slp', 'stat_slv', 'status_sls'])]
        if matches:
            prg_tables.append({'name': t['name'], 'header': t['values'][0], 'rows': matches})
    sched = [{'descriptor': f'{addr:08X}', 'callback': rom[addr:addr+4].hex(),
              'period_pit_ticks': int.from_bytes(rom[addr+6:addr+8], 'big'),
              'phase_pit_ticks': int.from_bytes(rom[addr+8:addr+10], 'big')}
             for addr in (0x105e2, 0x105ec, 0x105f6)]
    scalars = [{'address': f'{addr:08X}', 'width_bytes': width,
                'stock_raw': int.from_bytes(rom[addr:addr+width], 'big'),
                'role': role, 'bytes': rom[addr:addr+width].hex()}
               for addr, (width, role) in SCALARS.items()]
    obj = {'canonical_sha256': SHA, 'scope': 'Static direct-reference closure around SAP state blocks, plus named shared helpers. Not all possible indirect accesses.',
           'proposed_names': {f'{k:08X}': v for k, v in CORE.items()},
           'functions': selected, 'instructions_byte_verified': selected_ins,
           'sap_ram_references': sap_refs, 'calibration_tables': tables, 'calibration_scalars': scalars, 'scheduler': sched,
           'prg_sha256': best['source_sha256'], 'prg_jobs': jobs, 'prg_instructions': prg_ins,
           'prg_table_rows': prg_tables,
           'source_hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                             [a.evidence/'all_instructions.jsonl', a.evidence/'references.jsonl', a.best2, a.xdf]}}
    (a.output/'complete-inventory.json').write_text(json.dumps(obj, indent=2) + '\n', encoding='utf-8')
    with (a.output/'calibration-scalars.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['address', 'width_bytes', 'stock_raw', 'role', 'bytes'])
        writer.writeheader()
        writer.writerows(scalars)
    with (a.output/'sap-ram-references.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['function', 'from', 'to', 'type', 'read', 'write'], extrasaction='ignore')
        writer.writeheader()
        writer.writerows(sap_refs)
    tree = ET.parse(a.xdf)
    changes = []
    for e in tree.getroot():
        addresses = {numeric(n.get('mmedaddress')) for n in e.iter('EMBEDDEDDATA')}
        for address in addresses & CORRECTIONS.keys():
            title, note = CORRECTIONS[address]
            changes.append({'address': f'{address:08X}', 'old_title': e.findtext('title'), 'new_title': title})
            e.find('title').text = title
            description = e.find('description')
            if description is None:
                description = ET.SubElement(e, 'description')
            description.text = '[2026-11-19 SAP AUDIT CORRECTION] ' + note + '\nPrior caption/direction is superseded. Evidence: research/secondary-air/complete-analysis.md and monitor-native-results.json. Definition correction only; no BIN changes. All other formulas retain their previous confidence status.'
    assert len(changes) == len(CORRECTIONS), changes
    output_xdf = a.corrected_xdf or a.output/'BMS46_Q28G_v1.09_SAP_RESEARCH_CORRECTED.xdf'
    output_xdf.parent.mkdir(parents=True, exist_ok=True)
    tree.write(output_xdf, encoding='utf-8', xml_declaration=True)
    # Editing metadata must not alter any address, scale, table shape or value definition.
    original_tree = ET.parse(a.xdf)
    old_nodes, new_nodes = list(original_tree.getroot().iter()), list(tree.getroot().iter())
    assert len(old_nodes) == len(new_nodes)
    for old, new in zip(old_nodes, new_nodes):
        assert old.tag == new.tag and old.attrib == new.attrib
        if old.tag not in ('title', 'description'):
            assert old.text == new.text
    (a.output/'xdf-corrections.json').write_text(json.dumps({'source_sha256': hashlib.sha256(a.xdf.read_bytes()).hexdigest(),
        'output_sha256': hashlib.sha256(output_xdf.read_bytes()).hexdigest(), 'changes': changes,
        'metadata_only': True, 'firmware_modified': False}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'functions': len(selected), 'verified_instructions': len(selected_ins),
                      'sap_ram_references': len(sap_refs), 'calibration_tables': len(tables),
                      'prg_jobs': len(jobs), 'xdf_corrections': len(changes)}))

if __name__ == '__main__':
    main()
