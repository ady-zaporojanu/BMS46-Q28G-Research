"""Extract Q28G throttle reference learning, threshold and diagnostic evidence."""
import argparse,hashlib,json
from pathlib import Path
from extract_airload_parameters import table,SHA

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','best2-instructions','best2-metadata','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda p:[json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()]
    ih=hashlib.sha256(a.best2_instructions.read_bytes()).hexdigest();mh=hashlib.sha256(a.best2_metadata.read_bytes()).hexdigest()
    assert ih=='565d2069655dd654d5c78fefd5d8c0c4cb2449f79590c31c3bacc24af0a9e658'
    assert mh=='4e2cee5311567c69f23ced0b3e86127eeed1c87ba978e4752493f5a369c8f166'
    meta=json.loads(a.best2_metadata.read_text());jobs={j['job']:j for j in rows(a.best2_instructions)}
    names=('STATUS_DK_ADAPTION','STATUS_DIGITAL');bits=next(t for t in meta['tables'] if t['name']=='BITS')
    by={r['offset']:r for r in jobs[names[0]]['instructions']}
    for off,mn,ops in ((87363,'move',['L0','#$23.L']),(87521,'a2flt',['F0','"0.3922"']),(87533,'fmul',['F1','F0']),(87672,'move',['S1','"[1]"'])):
        assert by[off]['mnemonic']==mn and by[off]['operands']==ops
    for name,mask in (('STAT_LL','0x04'),('STAT_TL','0x08'),('STAT_VL','0x10')):assert [name,'0',mask,mask] in bits['values']
    funcs={'00018172','00018156','0001813a','00018006','00015a42','000182c8','00017f0e','00024830','0002dd0c'}
    ins=[r for r in rows(a.snapshot/'instructions.jsonl') if r['function'] in funcs]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    refs=[r for r in rows(a.snapshot/'all_references.jsonl') if r['to'] in funcs|{'00ff9802','00ff8498','00ff8499','00ff849a','0000858a','0000859a'}]
    out=dict(firmware_sha256=SHA,best2_instructions_sha256=ih,best2_metadata_sha256=mh,
        instructions=ins,references=refs,tables=[table(rom,ad,1,1) for ad in (0x858A,0x859A)],
        constants={f'{ad:08X}':rom[ad] for ad in (0x85B0,0x85B1,0x85B2,0x85B3,0x85B4,0x85B5,0x85B6,0x85CB)},
        best2_jobs=[jobs[n] for n in names],best2_bits=bits,
        best2_job_metadata=[j for j in meta['jobs'] if j['name'] in names],
        limits=['Static references are not exhaustive alias analysis or nonvolatile storage tracing.',
                'BEST/2 inspected, not VM-executed. Metadata for STAT_VL_EIN has conflicting wording; retain exact label.',
                'Reset coverage concerns bit5 only, not other reset groups. No ECU access.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Extracted',len(ins),'instructions and two threshold curves')

if __name__=='__main__':main()
