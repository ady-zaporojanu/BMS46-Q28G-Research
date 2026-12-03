"""Extract Q28G startup multiplier and event-driven counter evidence."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda n:[json.loads(l) for l in (a.snapshot/n).read_text().splitlines()]
    entries={f'{x:08x}' for x in (0x1149c,0x115a2,0x11602,0x10dbc,0x10e4e,0x1c346,0x1a250,0x1be92)}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in entries],
        references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'00ff84a4','00ff8270'}],
        constants={'0000938C':rom[0x938c]},
        limits=['Consumer native scope stops at1C390; the remainder of1C346 is static-only in this stage.',
                'CH1 capture/input registers are supplied in memory; TPU hardware timing is not emulated.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
