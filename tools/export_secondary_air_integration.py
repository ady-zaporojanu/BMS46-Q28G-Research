"""Export byte-verified SAP peripheral/readiness/reporting follow-up evidence."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from inventory_secondary_air import SHA, rows, numeric

FUNCTIONS = {0x17d42, 0x17d98, 0x18530, 0x185a8, 0x1863a, 0x18c22, 0x190b6,
             0x1b8d4, 0x1cfe8, 0x24830, 0x251ce, 0x26d3e, 0x27b72,
             0x2a856, 0x2a868, 0x2aa36, 0x2cd32, 0x2cd68,
             0x2d936, 0x2dd0c, 0x3605e, 0x36950, 0x373b8}
TARGETS = {0xff980e, 0xff9820, 0xff85ef, 0xff85f0, 0xff8958, 0xff978e,
           0xff832c, 0xff8310, 0xff8654, 0xff981a}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('evidence', 'rom', 'best2', 'formulas', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA and len(rom) == 262144
    functions = [f for f in rows(a.evidence/'functions.jsonl') if numeric(f['address']) in FUNCTIONS]
    assert len(functions) == len(FUNCTIONS)
    instructions = [i for i in rows(a.evidence/'all_instructions.jsonl') if numeric(i.get('function')) in FUNCTIONS]
    for i in instructions:
        addr = numeric(i['address'])
        data = bytes.fromhex(i['bytes'])
        assert rom[addr:addr+len(data)] == data
    refs = [r for r in rows(a.evidence/'references.jsonl') if numeric(r['to']) in TARGETS]
    names = {'STATUS_UBATT', 'STATUS_DIGITAL', 'STATUS_MONITOR'}
    best = json.loads(a.best2.read_text(encoding='utf-8'))
    metadata = [j for j in best['jobs'] if j['name'] in names or 'MONITOR' in j['name']]
    names |= {j['name'] for j in metadata}
    jobs = [j for j in rows(a.best2.with_name('BMS46DS1.instructions.jsonl')) if j['job'] in names]
    with a.formulas.open(encoding='utf-8-sig') as f:
        formulas = [r for r in csv.DictReader(f) if r['program'] == 'bms46ds1' and r['job_name'] in names]
    out = {'canonical_rom_sha256': SHA, 'scope': 'SAP reporting/readiness/native peripheral software paths; direct references only.',
           'functions': functions, 'instructions_byte_verified': instructions,
           'references': refs, 'best2_metadata': metadata, 'best2_instructions': jobs,
           'diagnostic_formulas': formulas, 'source_prg_sha256': best['source_sha256'],
           'source_hashes': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [
               a.evidence/'all_instructions.jsonl', a.evidence/'references.jsonl', a.best2, a.formulas]},
           'limits': ['PRG names alone do not prove hardware measurement; native response producers are required.',
                      'No persistence across power loss, electrical pin behavior or full ECU lifecycle proof.']}
    a.output.write_text(json.dumps(out, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'functions': len(functions), 'instructions': len(instructions), 'references': len(refs), 'jobs': len(jobs)}))


if __name__ == '__main__':
    main()
