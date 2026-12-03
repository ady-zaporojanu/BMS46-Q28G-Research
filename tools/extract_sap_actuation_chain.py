"""Canonical SAP request-to-output instruction evidence, no firmware modification."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES={f'{x:08x}' for x in (0x25106,0x2c29e,0x2c21a,0x190b6,0x18c22,0x1863a,0x18530,0x185a8)}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    ins=[r for r in rows('instructions.jsonl') if r['function'] in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    data=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in ENTRIES],actuator_records={f'{ad:08x}':rom[ad:ad+6].hex() for ad in (0x150ba,0x150c0)},callback_gates={f'{ad:08x}':rom[ad] for ad in (0xaa15,0xaa16)},limits=['Internal request dispatcher, not serial protocol transport.','TPU completion modeled only at polling read; output port is passive memory.'])
    a.output.write_bytes((json.dumps(data,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions')
if __name__=='__main__':main()
