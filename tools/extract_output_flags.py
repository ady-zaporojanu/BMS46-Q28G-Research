"""Q28G flag helpers, complete output chain, and selected reference-writer slices."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
SLICES=((0x1ab00,0x1ab16),(0x1baaa,0x1bad2),(0x1b558,0x1b586))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    entries={'00019992','00019a1c','000199b0','0001c346','00015abc','0001a250','0001a05e','0001c052','00019f96','00015a42','0001557e'}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries or any(lo<=int(r['address'],16)<hi for lo,hi in SLICES)]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in entries],references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'00ffff1a','00ff9808','00ff980a'}],channel_map=list(rom[0x14b7e:0x14b82]),limits=['Only selected reference-writer slices; parent lifecycle and scheduler not fully executed.','No peripheral clock or physical phase inference.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Instructions',len(ins))
if __name__=='__main__':main()
