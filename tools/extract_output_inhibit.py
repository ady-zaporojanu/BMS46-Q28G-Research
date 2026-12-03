"""Extract channel inhibit transitions and original peripheral helpers."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES={'00018b4e','00018bf0','00019bc0','0001989c','00018530','000185a8','000185d2','0001863a','000186a2','00018766'}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    ins=[r for r in rows('instructions.jsonl') if r['function'] in ENTRIES or 0x1bc82<=int(r['address'],16)<0x1bcaa]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in ENTRIES],references=[r for r in rows('all_references.jsonl') if r['to'] in ENTRIES],template=rom[0x14b5a:0x14b6a].hex(),channel_map=list(rom[0x14b7e:0x14b82]),limits=['Peripheral completion modeled by clearing requested bits at original wait read; no timing claim.','4000 clearing checked as single original instruction only; parent recovery remains incomplete.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
