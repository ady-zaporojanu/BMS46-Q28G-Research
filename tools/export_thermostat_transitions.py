"""Export byte-verified Q28G thermostat transition and ICL615 code evidence."""
import argparse
import hashlib
import json
from pathlib import Path

FUNCTIONS={0x1e934,0x1eaea,0x1ebb8,0x1ec14,0x1ecb8,0x1ee0e,0x1f0fa,0x33cfa}
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def rows(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--partial',type=Path,help='Optional local Galletto-layout Q28G partial for matching the reported offsets')
    a=p.parse_args();rom=a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest()==SHA
    selected=[f for f in rows(a.evidence/'functions.jsonl') if int(f['address'],16) in FUNCTIONS]
    assert {int(f['address'],16) for f in selected}==FUNCTIONS
    ins=[i for i in rows(a.evidence/'all_instructions.jsonl') if int(i.get('function') or '0',16) in FUNCTIONS]
    for i in ins:
        address=int(i['address'],16)
        assert rom[address:address+i['length']]==bytes.fromhex(i['bytes'])
    result={'canonical_sha256':SHA,'byte_verified_instruction_count':len(ins),
            'functions':[{k:f[k] for k in ('address','end','current_name','callers','callees')} for f in selected],
            'instructions':ins,
            'calibration_bytes':{f'{x:08X}':rom[x] for x in (0x8256,0x8257,0x8276,0x825d,0x825e,0x8225,0x8226,0x8227)},
            'scope':'Static export from annotated canonical Q28G, checked against source BIN. Function names are research labels, not recovered OEM symbols.'}
    if a.partial:
        partial=a.partial.read_bytes();assert len(partial)==32768
        assert partial[0x1e2:0x1e8]==rom[0x81f2:0x81f8]
        result['local_partial_layout_match']={'file':a.partial.name,'sha256':hashlib.sha256(partial).hexdigest(),
                'full_image_base':'00008010','matching_six_bytes':partial[0x1e2:0x1e8].hex(),
                'offsets':[{ 'partial':f'{x:04X}','full':f'{x+0x8010:08X}','value':partial[x]} for x in (0x1e2,0x1e4,0x1e6)],
                'limit':'Matches a known local Q28G partial layout; the Discord sender\'s file/revision has not been compared.'}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: {len(selected)} functions, {len(ins)} original instructions')
if __name__=='__main__':main()
