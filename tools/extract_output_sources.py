"""Extract Q28G output-source descriptors, complete target producer and period slices."""
import argparse,hashlib,json
from pathlib import Path
from extract_airload_parameters import table,SHA
SPECS=((0x95c6,1),(0x953e,2),(0x93b8,1),(0x9454,2),(0x93e2,1),(0x93f8,1),(0x9568,2),(0x940e,1))
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    entries={'0001c052','00015a42','0001557e','0001b3e6','0001b6c8'}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,functions=[r for r in rows('functions.jsonl') if r['address'] in entries],tables=[table(rom,ad,dim,1) for ad,dim in SPECS],constants={f'{ad:08X}':rom[ad] for ad in (0x917f,0x9390,0x9391)},references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'00ff84b1','00ff84b4','00fffffc'}],limits=['1C052 complete; period producers are selected arithmetic slices only.','Source selection and electrical timing of the period producer are not fully emulated.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions and',len(SPECS),'tables')
if __name__=='__main__':main()
