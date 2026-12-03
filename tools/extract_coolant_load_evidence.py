"""Collect Q28G coolant producer code and diagnostic temperature/load conversions."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','best2','instructions','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    def rows(path):return [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]
    meta=json.loads(a.best2.read_text(encoding='utf-8'))
    assert meta['source_sha256']=='fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990'
    jobs={j['job']:j for j in rows(a.instructions)}
    names=('STATUS_MOTORTEMPERATUR','STATUS_LAST','STATUS_LL_LUFTBEDARF')
    expected={names[0]:[(0xefec,'move',['L0','#$5.L']),(0xf02f,'move',['L0','#$6.L']),
        (0xf0df,'a2flt',['F0','"0.0029297"']),(0xf0ee,'fmul',['F1','F0']),
        (0xf0f2,'a2flt',['F0','"-48"']),(0xf1ad,'move',['S1','"Grad C"'])],
        names[1]:[(0xfc83,'move',['L0','#$9.L']),(0xfd1e,'a2flt',['F0','"3.0"']),
        (0xfd27,'fmul',['F1','F0']),(0xfd2b,'a2flt',['F0','"0"']),(0xfdab,'move',['S1','"mg/AS/Zylinder"'])],
        names[2]:[(0x37321,'move',['L0','#$15.L']),(0x37364,'move',['L0','#$16.L']),
        (0x3740c,'a2flt',['F0','"0.2"']),(0x37415,'fmul',['F1','F0']),
        (0x37419,'a2flt',['F0','"0"']),(0x374a4,'move',['S1','"kg/h"'])]}
    for name in names:
        by={r['offset']:r for r in jobs[name]['instructions']}
        for off,mn,ops in expected[name]:assert by[off]['mnemonic']==mn and by[off]['operands']==ops
        assert any(r['mnemonic']=='xsend' and r['operands']==['S2','{$12.B,$05.B,$0B.B,$03.B}'] for r in by.values())
    rom=(a.snapshot/'rom_readback.bin').read_bytes()
    ins=[r for r in rows(a.snapshot/'instructions.jsonl') if r['function'] in ('0001786e','00017a10','00017f0e','00015abc','0001cfe8') or 0x24854<=int(r['address'],16)<=0x24936]
    for r in ins:
        off=int(r['address'],16);assert rom[off:off+r['length']].hex()==r['bytes']
    u=lambda off,n:int.from_bytes(rom[off:off+n],'big')
    ad=0x150F2;n=u(ad+8,2)
    table=dict(descriptor=f'{ad:08X}',input=f'{u(ad,4):08X}',output=f'{u(ad+4,4):08X}',
        axis=[u(ad+10+2*i,2) for i in range(n)],values=[u(ad+10+2*n+2*i,2) for i in range(n)])
    refs=[r for r in rows(a.snapshot/'all_references.jsonl') if r['to'] in ('0001786e','00017a10','00ff8316','00ff8314','00ff8374','00ff837c','00ff8372')]
    out=dict(firmware_sha256=hashlib.sha256(rom).hexdigest(),source_prg_sha256=meta['source_sha256'],
        source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.best2,a.instructions)},
        instructions=ins,references=refs,table=table,best2_jobs=[jobs[n] for n in names],
        limits=['BEST/2 bytecode inspected, not executed by an EDIABAS VM.',
                '1CFE8 load-producer code included as static evidence only; native validation is separately scoped.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('Collected',len(ins),'ROM-checked instructions and3 diagnostic definitions')


if __name__=='__main__':main()
