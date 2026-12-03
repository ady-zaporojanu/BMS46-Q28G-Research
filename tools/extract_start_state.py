"""Extract Q28G startup-state and retained-writer dispatch evidence."""
import argparse, hashlib, json
from pathlib import Path
from extract_airload_parameters import table, SHA

TABLES = (0x8bcc,0x8be2,0x8bf0,0x8bfe,0x8c0c,0x8c22,0x8d3a,0x8d54,0x8d26,0x8c4a)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes()
    assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    entries={f'{x:08x}' for x in (0x1be92,0x1be88,0x1b8d4,0x11602,0x11842,0x1c6a8,0x13126,0x1a44a,0x10c26,0x18172,0x15a42)}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in entries]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    out=dict(firmware_sha256=SHA,instructions=ins,
        functions=[r for r in rows('functions.jsonl') if r['address'] in entries],
        references=[r for r in rows('all_references.jsonl') if r['to'] in entries|{'00ff84a2','0002eee8'}],
        tables=[table(rom,x,1,1) for x in TABLES],
        constants={f'{x:08X}':rom[x] for x in (0x8bca,0x8bcb,0x80cc)},
        limits=['Direct references are not exhaustive alias analysis.',
                'Counter time units and physical interpretation of shutdown ADC require separate evidence.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('Extracted',len(ins),'instructions and',len(TABLES),'curves')

if __name__=='__main__':main()
