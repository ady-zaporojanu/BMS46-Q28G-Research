"""Check thermostat/VMAX evidence bytes against the exact, unchanged Q28G ROM."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def verify(rom_path, evidence_dir=ROOT/'research/thermostat-vmax'):
    rom=Path(rom_path).read_bytes()
    evidence=json.loads((evidence_dir/'native-evidence.json').read_text('utf-8'))
    if len(rom)!=262144 or hashlib.sha256(rom).hexdigest()!=evidence['rom_sha256']:
        raise ValueError('Wrong canonical Q28G firmware')
    seen=set()
    for row in evidence['instructions']+evidence['calibrations']+[evidence['actuator_record']]:
        address=int(row['address'],16);data=bytes.fromhex(row['bytes'])
        if rom[address:address+len(data)]!=data:
            raise ValueError('Evidence byte mismatch at '+row['address'])
    for row in evidence['instructions']:
        if row['address'] in seen or len(bytes.fromhex(row['bytes']))!=row['length']:
            raise ValueError('Duplicate or malformed instruction evidence')
        seen.add(row['address'])
    results=json.loads((evidence_dir/'native-test-results.json').read_text('utf-8'))
    if results['status']!='PASS' or results['rom_sha256']!=evidence['rom_sha256'] or sum(results['cases'].values())!=results['total']:
        raise ValueError('Inconsistent native-test metadata')
    if not any(f['address']=='0001f0ca' and f['end']=='0001f0f9' for f in evidence['functions']):
        raise ValueError('Missing callback boundary evidence')
    extra=json.loads((evidence_dir/'equipment-scheduler-evidence.json').read_text('utf-8'))
    if extra['rom_sha256']!=evidence['rom_sha256']:
        raise ValueError('Equipment/scheduler ROM mismatch')
    for row in extra['instructions']+extra['data_records']:
        address=int(row['address'],16);data=bytes.fromhex(row['bytes'])
        if rom[address:address+len(data)]!=data:
            raise ValueError('Equipment/scheduler evidence mismatch at '+row['address'])
    xml=ROOT/extra['diagnostic']['xml_source']
    if hashlib.sha256(xml.read_bytes()).hexdigest()!=extra['diagnostic']['xml_sha256']:
        raise ValueError('Diagnostic XML source changed')
    results=json.loads((evidence_dir/'equipment-native-results.json').read_text('utf-8'))
    if results['status']!='PASS' or results['rom_sha256']!=evidence['rom_sha256'] or sum(results['cases'].values())!=results['total']:
        raise ValueError('Inconsistent equipment native-test metadata')
    results=json.loads((evidence_dir/'controller-native-results.json').read_text('utf-8'))
    if results['status']!='PASS' or results['rom_sha256']!=evidence['rom_sha256'] or sum(results['cases'].values())!=results['total']:
        raise ValueError('Inconsistent controller native-test metadata')
    return len(evidence['instructions'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom',type=Path,required=True)
    args=parser.parse_args()
    print('PASS:',verify(args.rom),'native instruction records and calibration/table bytes')
