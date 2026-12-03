"""Check cumulative Q28G analysis preservation and GZF reimport after SAP system-test chain notes."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
MARK='[BMWLAB_SAP_SYSTEM_TEST_20261119_V1]'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','reimport','gzf','native','output'):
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
        for key in ('body_ranges','instruction_bytes','instruction_count','is_thunk','no_return','variables','signature_source','namespace','callers','callees','RAM_refs','ROM_refs','MMIO_refs'):
            assert f.get(key)==new[addr].get(key)==fresh[addr].get(key),(addr,key)
        assert new[addr]['current_name']==fresh[addr]['current_name']
        if f['current_name']!=new[addr]['current_name']:renames.append(addr)
    expected={'000252da': ('lookup_and_call_CallbackEntry5a', 'SAP_DispatchSystemTestStart'), '0002537c': ('lookup_and_call_CallbackEntry5b', 'SAP_DispatchSystemTestStop'), '0002541e': ('lookup_and_call_CallbackEntry5c', 'SAP_DispatchSystemTestResult')}
    assert set(renames)==set(expected)
    for ad,(oldname,newname) in expected.items():
        assert old[ad]['current_name']==oldname and new[ad]['current_name']==newname
    for file in ('all_instructions.jsonl','memory.jsonl','datatypes.jsonl','defined_data.jsonl','all_references.jsonl','references.jsonl','calls.jsonl','bookmarks.jsonl'):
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
    assert len(notes)==9
    for d in dirs[1:]:
        symbols=rows(d,'symbols.jsonl')
        for ad,(oldname,_) in expected.items():
            assert any(r.get('name')==oldname and r.get('address')==ad for r in symbols)
    native=json.loads(args.native.read_text(encoding='utf-8'))
    assert native['status']=='PASS' and native['firmware_sha256']==SHA
    assert native['total_cases']==sum(native['counts'].values())==75584
    assert native['evidence_sha256']==hashlib.sha256(args.native.with_name('q28g-system-test-evidence.json').read_bytes()).hexdigest()
    assert native['call_stubs']==[] and native['negative_control']['start_request_not_committed']
    seen={int(x,16) for x in native['executed_addresses']}
    instructions=rows(args.after,'instructions.jsonl')
    coverage=[]
    for entry,total,wanted in ((0x252da,47,47),(0x2537c,47,47),(0x2541e,52,52),(0x25068,20,17),(0x250ae,6,6),(0x250cc,16,16),(0x2c118,59,59),(0x2d936,10,10)):
        subset=[r for r in instructions if int(r['function'],16)==entry]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert len(subset)==total and reached==wanted
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        excluded=['000250a8','000250aa','000250ac'] if entry==0x25068 else []
        assert missing==excluded
        coverage.append(dict(function=f'{entry:08X}',instructions=len(subset),executed=reached,
            missing=[r['address'] for r in subset if int(r['address'],16) not in seen]))
    args.output.with_name('q28g-system-test-coverage.json').write_text(json.dumps(dict(
        native_result=args.native.name,native_result_sha256=hashlib.sha256(args.native.read_bytes()).hexdigest(),
        coverage=coverage,scope='Three system-test dispatchers, actual callbacks, reset/init/table/pump helpers. Three canonical-gate exclusions; no controller progression or physical output validation.'),indent=2)+'\n',encoding='utf-8')
    report=dict(status='PASS',firmware_sha256=SHA,functions_preserved=758,
        instructions_preserved=len(rows(args.before,'all_instructions.jsonl')),
        previous_comments_preserved=len(comments[0]),new_notes=9,
        renamed_functions=[dict(address=ad,old=names[0],new=names[1],old_alias_preserved=True) for ad,names in expected.items()],
        gzf_sha256=hashlib.sha256(args.gzf.read_bytes()).hexdigest(),fresh_import_verified=True,
        native_cases=native['total_cases'],firmware_modified=False,ecu_access=False)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
