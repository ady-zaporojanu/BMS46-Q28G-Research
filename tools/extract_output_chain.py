"""Extract complete Q28G 1C346 output-chain evidence without modifying firmware."""
import argparse,hashlib,json
from pathlib import Path
from extract_airload_parameters import table,SHA
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    entries={'0001c346','00015abc','0001a250','0001a05e'}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,
        functions=[r for r in rows('functions.jsonl') if r['address'] in entries],
        references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'00ff84cc','00ff84ca','00ff84da'}],
        conversion=table(rom,0x9422,1,2),linear_scale=int.from_bytes(rom[0x9392:0x9394],'big'),
        channels=list(rom[0x14b7e:0x14b82]),
        constants={f'{x:08X}':rom[x] for x in (0x938c,0x85c4,0x85c5,0x85cc,0x85cf,0x85c9,0x85ca)},
        limits=['Original consumer and lookup executed; event/output callbacks modeled separately as returning stubs.',
                'Downstream register timing and physical pulse-width scale remain unverified.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
