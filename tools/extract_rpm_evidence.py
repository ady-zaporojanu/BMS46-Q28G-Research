"""Collect local Q28G RPM instructions, direct references and BEST/2 conversion evidence."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','best2','instructions','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    def rows(path):return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]
    ins=rows(a.snapshot/'instructions.jsonl')
    refs=rows(a.snapshot/'all_references.jsonl')
    meta=json.loads(a.best2.read_text(encoding='utf-8'))
    assert meta['source_sha256']=='fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990'
    job=next(j for j in rows(a.instructions) if j['job']=='STATUS_MOTORDREHZAHL')
    by={r['offset']:r for r in job['instructions']}
    for off,mn,ops in (
        (0xe9a0,'xsend',['S2','{$12.B,$05.B,$0B.B,$03.B}']),
        (0xebc0,'move',['L0','#$3.L']),(0xec03,'move',['L0','#$4.L']),
        (0xecaf,'a2flt',['F0','"0.15625"']),(0xecbc,'fmul',['F1','F0']),
        (0xecc0,'a2flt',['F0','"0"']),(0xed75,'move',['S1','"1/min"']),
        (0xed26,'ergr',['"STAT_MOTORDREHZAHL_WERT"','F0'])):
        assert by[off]['mnemonic']==mn and by[off]['operands']==ops
    rom=(a.snapshot/'rom_readback.bin').read_bytes()
    selected=[r for r in ins if r['function'] in ('0001a44a','0001a5fe','00011842') or 0x24854<=int(r['address'],16)<=0x24874 or 0x1b8f8<=int(r['address'],16)<=0x1b916]
    for r in selected:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    targets={'00ff8334','00ff8336','00ff8338','00ff8358','00ff8359','0001a44a','0001a5fe'}
    result=dict(firmware_sha256=hashlib.sha256(rom).hexdigest(),source_prg_sha256=meta['source_sha256'],
        source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.best2,a.instructions)},
        instructions=selected,references=[r for r in refs if r['to'] in targets],best2_job=job,
        limits=['BEST/2 bytecode is inspected from local parser output, not run by an EDIABAS VM.',
                'Direct references are not a proof that all indirect or overlapping RAM writes have been found.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('Collected',len(selected),'ROM-checked instructions and RPM diagnostic conversion evidence')


if __name__=='__main__':main()
