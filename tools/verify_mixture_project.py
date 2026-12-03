"""Check cumulative Q28G analysis preservation and GZF reimport after mixture notes."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
MARK='[BMWLAB_MIXTURE_CONTEXT_20261119_V1]'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','reimport','gzf','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    def rows(d,f):return [json.loads(l) for l in (d/f).read_text(encoding='utf-8').splitlines()]
    dirs=[args.before,args.after,args.reimport]
    for d in dirs:
        assert hashlib.sha256((d/'rom_readback.bin').read_bytes()).hexdigest()==SHA
        assert rows(d,'program.jsonl')[0]['language']=='68000:BE:32:CPU32_STATUS_V2'
    functions=[{r['address']:r for r in rows(d,'functions.jsonl')} for d in dirs]
    old,new,fresh=functions
    assert len(old)==len(new)==len(fresh)==758 and old.keys()==new.keys()==fresh.keys()
    renames=[]
    for addr,f in old.items():
        for key in ('body_ranges','instruction_bytes','instruction_count','is_thunk','no_return'):
            assert f[key]==new[addr][key]==fresh[addr][key],(addr,key)
        assert new[addr]['current_name']==fresh[addr]['current_name']
        if f['current_name']!=new[addr]['current_name']:renames.append(addr)
    assert renames==['0001e05a']
    assert new['0001e05a']['current_name']=='Mixture_DTC8D_TrackContextAndRequestClear'
    for file in ('all_instructions.jsonl','memory.jsonl','datatypes.jsonl','defined_data.jsonl'):
        # Program/function names can occur in instruction owners; compare machine
        # addresses/bytes for instruction identity, full rows for other metadata.
        a,b,c=[rows(d,file) for d in dirs]
        if file=='all_instructions.jsonl':
            convert=lambda rs:[(r['address'],r['bytes'],r['length']) for r in rs]
            assert convert(a)==convert(b)==convert(c)
        else:assert a==b==c,file
    comments=[rows(d,'comments.jsonl') for d in dirs]
    assert comments[1]==comments[2]
    indexed={(r['address'],r['type']):r['text'] for r in comments[1]}
    for r in comments[0]:assert r['text'] in indexed[(r['address'],r['type'])]
    notes=[r for r in comments[1] if MARK in r['text']]
    assert len(notes)==10
    for d in dirs[1:]:
        symbols=rows(d,'symbols.jsonl')
        assert any(r.get('name')=='handler_Lambda_Regulation' and r.get('address')=='0001e05a' for r in symbols)
    report=dict(status='PASS',firmware_sha256=SHA,functions_preserved=758,
        instructions_preserved=len(rows(args.before,'all_instructions.jsonl')),
        previous_comments_preserved=len(comments[0]),new_notes=10,
        renamed_function=dict(address='0001E05A',old='handler_Lambda_Regulation',
                              new=new['0001e05a']['current_name'],old_alias_preserved=True),
        gzf_sha256=hashlib.sha256(args.gzf.read_bytes()).hexdigest(),fresh_import_verified=True,
        firmware_modified=False,ecu_access=False)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
