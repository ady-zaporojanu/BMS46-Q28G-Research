"""Extract original Q28G channel phase routine and its producer evidence."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    entries={'00019f96','0001c052','00015a42','0001557e'}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in entries],references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'000095e3','00014b7a','00014b8a','00ffff1a'}],channel_map=list(rom[0x14b7a:0x14b7e]),bases=[int.from_bytes(rom[p:p+2],'big') for p in range(0x14b8a,0x14b92,2)],distance_threshold=rom[0x95e3],limits=['Channel range6..9 only; peripheral words are memory-backed.','No physical phase units or cylinder assignment established.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
