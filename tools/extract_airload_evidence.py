"""Collect canonical Q28G air-load producer/accumulator evidence, without ECU access."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','diagnostics','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    def rows(f):return [json.loads(l) for l in f.read_text(encoding='utf-8').splitlines()]
    rom=(a.snapshot/'rom_readback.bin').read_bytes()
    wanted=('0001cecc','0001cfe8','00017fb2','0001557e')
    ins=[r for r in rows(a.snapshot/'instructions.jsonl') if r['function'] in wanted]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    prior=json.loads(a.diagnostics.read_text(encoding='utf-8'))
    assert prior['firmware_sha256']==hashlib.sha256(rom).hexdigest()
    refs=[r for r in rows(a.snapshot/'all_references.jsonl') if r['to'] in (*wanted,'00ff8398','00ff839c','00ff83a2','00ff8374','00ff837c')]
    u=lambda ad,n:int.from_bytes(rom[ad:ad+n],'big')
    ad=0x9058;nx,ny=rom[ad+12:ad+14];start=ad+14
    table=dict(descriptor=f'{ad:08X}',input_addresses=[f'{u(ad+i,4):08X}' for i in (0,4)],output_address=f'{u(ad+8,4):08X}',
        x_axis=list(rom[start:start+nx]),y_axis=list(rom[start+nx:start+nx+ny]),
        values=[list(rom[start+nx+ny+i*ny:start+nx+ny+(i+1)*ny]) for i in range(nx)])
    out=dict(firmware_sha256=prior['firmware_sha256'],diagnostic_evidence_sha256=hashlib.sha256(a.diagnostics.read_bytes()).hexdigest(),
        instructions=ins,references=refs,table=table,
        sensor_table=dict(address='00014BC2',index_formula='(unsigned_sensor_word+64)>>7',
            signed_values=[int.from_bytes(rom[0x14BC2+2*i:0x14BC4+2*i],'big',signed=True) for i in range(513)]),
        constants={f'{ad:08X}':u(ad,n) for ad,n in ((0x8F60,2),(0x911E,2),(0x9120,2),(0x9122,2),(0x9124,2),(0x9126,1),(0x9178,1),(0x917A,2))},
        limits=['Static references do not prove exhaustive aliases or asynchronous scheduling.',
                'Diagnostic unit anchors are inherited from the hashed coolant/load evidence.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('Collected',len(ins),'ROM-checked instructions,513 signed sensor entries and12x12 correction table')


if __name__=='__main__':main()
