"""Q28G thermal state reference inventory, including producer and output boundaries."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
STATE=set(range(0xff8554,0xff8578))|set(range(0xff8804,0xff8819))|{0xff88cc,0xff88cd,0xff88ce,0xff96be}
INPUTS={0xff8314,0xff8316,0xff8320,0xff8322,0xff8326,0xff8328,0xff832d,0xff8a40,0xff84a2,0xff9805}
BOUNDARIES={0x1786e,0x17a10,0x17ae2,0x17b88,0x17bb0,0x17c6a,0x18060,0x18098,
            0x1c686,0x1c6a8,0x1a44a,0x1b8d4,0x1be88,0x1be92,0x17f0e,0x15abc,0x15a42,
            0x107b0,0x1096e,0x108c2,0x107fa,0x10aea,0x2e116,0x2eee8,0x2dd0c}
def rows(p):return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l]
def number(s):
    try:return int(s,16)
    except (ValueError,TypeError):return -1
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--best2',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    refs=rows(a.evidence/'references.jsonl');ins=rows(a.evidence/'all_instructions.jsonl');funcs=rows(a.evidence/'functions.jsonl')
    selected_refs=[r for r in refs if number(r['to'])&0xffffff in STATE or (number(r['to'])&0xffffff in INPUTS and (r['write'] or number(r['function'])==0x24830))]
    owners={number(r['function']) for r in selected_refs}|BOUNDARIES
    chosen=[f for f in funcs if number(f['address']) in owners]
    instructions=[i for i in ins if number(i.get('function')) in owners]
    for i in instructions:
        pos=number(i['address']);assert rom[pos:pos+i['length']]==bytes.fromhex(i['bytes'])
    best=json.loads(a.best2.read_text(encoding='utf-8'))
    wanted={'STATUS_MOTORTEMPERATUR','STATUS_KUEHLW_AUSL_TEMPERATUR','STATUS_AN_LUFTTEMPERATUR','STATUS_GESCHWINDIGKEIT','STATUS_KFK_TV','STATUS_E_LUEFTER_TV','STATUS_DIGITAL'}
    jobs=[{'name':j['name'],'results':[r['name'] for r in j['results']]} for j in best['jobs'] if j['name'] in wanted]
    assert len(jobs)==len(wanted)
    fault_table=next(t for t in best['tables'] if t['name']=='FORTTEXTE')
    fault_rows=[r for r in fault_table['values'] if r[0] in ('0x6C','0x73','0x79','0x7A','0x7B')]
    result={'canonical_sha256':SHA,'selection':'Direct thermal-state references plus input-writer and explicitly named shared boundaries. Shared routines are not exclusively thermal.',
            'summary':{'selected_functions':len(chosen),'selected_instructions':len(instructions),'selected_direct_references':len(selected_refs)},
            'functions':[{k:f[k] for k in ('address','end','current_name','callers','callees')} for f in chosen],
            'references':selected_refs,'instructions':instructions,
            'indirect_sites':[i for i in instructions if i['mnemonic'].lower() in ('jsr','jmp') and '(A' in i['text']],
            'diagnostic_job_names':jobs,'fault_rows':fault_rows,'best2_sha256':hashlib.sha256(a.best2.read_bytes()).hexdigest(),
            'limits':['Not proof of all computed RAM accesses or all interrupt interleavings.',
                      'Bootstrap and application references are distinguished by addresses; a direct writer alone does not establish normal runtime reachability.',
                      'Existing tests cover selected native paths; listing a function does not mean its complete behavior was exhaustively tested.']}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result['summary']))
if __name__=='__main__':main()
