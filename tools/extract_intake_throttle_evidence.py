"""Collect exact Q28G intake/throttle code and BEST/2 diagnostic conversion anchors."""
import argparse,hashlib,json
from pathlib import Path
from extract_airload_parameters import table,SHA

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','best2-instructions','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    assert hashlib.sha256(a.best2_instructions.read_bytes()).hexdigest()=='565d2069655dd654d5c78fefd5d8c0c4cb2449f79590c31c3bacc24af0a9e658'
    rows=lambda p:[json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
    jobs={j['job']:j for j in rows(a.best2_instructions)}
    anchors={'STATUS_AN_LUFTTEMPERATUR':[(63554,'move',['L0','#$7.L']),(63598,'move',['L0','#$8.L']),(63797,'a2flt',['F0','"0.0029297"']),(63816,'a2flt',['F0','"-48"']),(64007,'move',['S1','"Grad C"'])],
             'STATUS_DKP_WINKEL':[(70569,'move',['L0','#$30.L']),(70729,'a2flt',['F0','"0,393701"']),(70747,'a2flt',['F0','"0"']),(70881,'move',['S1','"%"'])]}
    for name,checks in anchors.items():
        by={r['offset']:r for r in jobs[name]['instructions']}
        for off,mn,ops in checks:assert by[off]['mnemonic']==mn and by[off]['operands']==ops
        assert any(r['mnemonic']=='xsend' and r['operands']==['S2','{$12.B,$05.B,$0B.B,$03.B}'] for r in by.values())
    ins=[r for r in rows(a.snapshot/'instructions.jsonl') if r['function'] in ('00017bb0','000182c8','00017f0e','00015abc','00024830')]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    refs=[r for r in rows(a.snapshot/'all_references.jsonl') if r['to'] in ('00017bb0','000182c8','00ff8322','00ff848e','00ff848f')]
    result=dict(firmware_sha256=SHA,best2_instructions_sha256=hashlib.sha256(a.best2_instructions.read_bytes()).hexdigest(),
        instructions=ins,references=refs,table=table(rom,0x15166,1,2),best2_jobs=[jobs[n] for n in anchors],
        constants={f'{ad:08X}':int.from_bytes(rom[ad:ad+n],'big') for ad,n in ((0x8576,2),(0x8578,2),(0x857A,1),(0x8584,1),(0x85B7,1),(0x85B8,2),(0x85BA,2),(0x85BC,2),(0x85BE,1),(0x85BF,1),(0x85C0,1))},
        limits=['BEST/2 bytecode is inspected, not executed in an EDIABAS VM.','No sensor voltage or physical throttle angle calibration established.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('Evidence collected:',len(ins),'instructions; two diagnostic jobs')

if __name__=='__main__':main()
