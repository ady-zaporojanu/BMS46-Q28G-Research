"""Build a raw Q28G lambda calibration catalog, with explicit validation levels."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('rom','native','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--secondary',type=Path,help='Optional verified complete2B2AE execution results')
    a=p.parse_args();rom=a.rom.read_bytes();native=json.loads(a.native.read_text(encoding='utf-8'))
    assert native['status']=='PASS'
    assert hashlib.sha256(rom).hexdigest()==native['firmware_sha256']=='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    roles={'000091A4':'Front proportional source; controller refresh shifts left3, disabled path left4',
           '000092DA':'Front switch-decision delay',
           '000091FE':'Front integral step source',
           '00009258':'Front phase source biased by subtracting128 at controller refresh',
           '0000918E':'FF8503 operating-inhibition threshold',
           '000092C8':'FF8520 adaptation-learning threshold',
           '00009828':'Secondary phase multiplier; canonical table all zero',
           '00009802':'Secondary signal threshold compared to filtered word shifted right6',
           '000097EE':'Secondary internal accumulator increment/decrement step'}
    tables=[]
    for t in native['front_tables']+native['secondary_tables']:
        t=dict(t,role=roles[t['descriptor']],validation='Original caller and real lookup executed against independent model',
               source=native['firmware_sha256'],axis_scale_status='Raw bytes; physical conversions not established in this stage')
        tables.append(t)
    ad=0x9882;n=int.from_bytes(rom[ad+8:ad+10],'big')
    values=list(rom[ad+10+n:ad+10+2*n]);assert n==5 and values==[70]*5
    assert int.from_bytes(rom[ad+4:ad+8],'big')==0xFF8615
    tables.append(dict(descriptor='00009882',input_addresses=['00FF8374'],output_address='00FF8615',
        dimensions=1,x_axis=list(rom[ad+10:ad+10+n]),y_axis=[],values=values,
        values_full_offset=f'{ad+10+n:08X}',physical_axis_units=None,
        role='Separate conditional secondary phase bias; front controller uses byte only when FF8619.bit0 is set',
        validation='Static descriptor and call-site inspection only; complete caller2B2AE not executed',
        source=native['firmware_sha256'],axis_scale_status='Raw bytes; physical conversion not established'))
    out=dict(firmware_sha256=native['firmware_sha256'],format='Research catalog, not a flash-ready XDF',
        offset_space='Canonical full ROM; no automatic partial-file translation',
        native_evidence_sha256=hashlib.sha256(a.native.read_bytes()).hexdigest(),tables=tables)
    if a.secondary:
        secondary=json.loads(a.secondary.read_text(encoding='utf-8'))
        assert secondary['status']=='PASS' and secondary['firmware_sha256']==out['firmware_sha256']
        assert secondary['total_cases']==23628
        tables[-1]['validation']='Complete original2B2AE and real15A42 executed; all256 curve inputs checked; see secondary bias gate report'
        tables[-1]['evidence']='native-secondary-bias-gate.json'
        out['secondary_evidence_sha256']=hashlib.sha256(a.secondary.read_bytes()).hexdigest()
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('Catalog: 10 tables with native caller checks.' if a.secondary else 'Catalog: 9 tables with native caller checks, 1 explicitly static follow-up.')


if __name__=='__main__':main()
