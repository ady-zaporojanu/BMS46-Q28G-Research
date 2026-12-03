"""Extract channel-rebuild routines, dependencies and recovery-loop context."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES={f'{x:08x}' for x in (0x1552a,0x18530,0x185a8,0x185d2,0x1863a,0x18674,0x186a2,0x186fe,0x18766,0x187ae,0x18b4e,0x18bf0,0x1990c,0x1bc48)}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    ins=[r for r in rows('instructions.jsonl') if r['function'] in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in ENTRIES],references=[r for r in rows('all_references.jsonl') if r['to'] in ENTRIES],template14=rom[0x14b4a:0x14b5a].hex(),limits=['Complete187AE,1990C,186FE; recovery only1BC7A..1BCDC exclusive, not entire1BC48.','Request completion explicit; original busy-loop delay runs without a timing claim.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
