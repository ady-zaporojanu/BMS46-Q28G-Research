"""Check cumulative Q28G analysis preservation and GZF reimport after load parameter notes."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
MARK='[BMWLAB_AIRLOAD_PARAMETERS_20261119_V1]'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','reimport','gzf','native','estimate','output'):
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
    expected={'0001d388': ('PROVISIONAL_CAL_CONSUMER_01D388', 'AirLoad_RefreshCalibrationParameters'), '0001d3e8': ('handler_HFM2', 'Airflow_CheckStoppedSensorPlausibility'), '0001cf5c': ('handle_Lambda2', 'AirLoad_UpdateMappedEstimate')}
    assert set(renames)==set(expected)
    for ad,(oldname,newname) in expected.items():
        assert old[ad]['current_name']==oldname and new[ad]['current_name']==newname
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
    assert len(notes)==16
    for d in dirs[1:]:
        symbols=rows(d,'symbols.jsonl')
        for ad,(oldname,_) in expected.items():
            assert any(r.get('name')==oldname and r.get('address')==ad for r in symbols)
    native=json.loads(args.native.read_text(encoding='utf-8'))
    assert native['status']=='PASS' and native['firmware_sha256']==SHA
    assert native['total_cases']==sum(native['counts'].values())==204088
    assert native['evidence_sha256']==hashlib.sha256(args.native.with_name('airload-parameters-evidence.json').read_bytes()).hexdigest()
    estimate=json.loads(args.estimate.read_text(encoding='utf-8'))
    assert estimate['status']=='PASS' and estimate['firmware_sha256']==SHA
    assert estimate['total_cases']==sum(estimate['counts'].values())==131145
    assert native['load_evidence_sha256']==hashlib.sha256(args.native.with_name('airload-evidence.json').read_bytes()).hexdigest()
    seen={int(x,16) for x in native['executed_addresses']+estimate['executed_addresses']}
    instructions=rows(args.after,'instructions.jsonl')
    coverage=[]
    for entry,total,wanted,excluded in ((0x1D388,21,21,[]),(0x1D3E8,34,34,[]),(0x1CF5C,38,38,[]),(0x17E66,36,36,[]),(0x15A42,45,44,['00015a86']),(0x15ABC,45,44,['00015b06']),(0x1557E,150,148,['0001567a','000156c4'])):
        subset=[r for r in instructions if int(r['function'],16)==entry]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert reached==wanted and len(subset)==total
        assert [r['address'] for r in subset if int(r['address'],16) not in seen]==excluded
        coverage.append(dict(function=f'{entry:08X}',instructions=len(subset),executed=reached,
            missing=[r['address'] for r in subset if int(r['address'],16) not in seen]))
    args.output.with_name('airload-parameters-instruction-coverage.json').write_text(json.dumps(dict(
        native_result=args.native.name,native_result_sha256=hashlib.sha256(args.native.read_bytes()).hexdigest(),
        estimate_result_sha256=hashlib.sha256(args.estimate.read_bytes()).hexdigest(),
        coverage=coverage,scope='Instruction reachability across bounded cases; not exhaustive states or branch edges'),indent=2)+'\n',encoding='utf-8')
    report=dict(status='PASS',firmware_sha256=SHA,functions_preserved=758,
        instructions_preserved=len(rows(args.before,'all_instructions.jsonl')),
        previous_comments_preserved=len(comments[0]),new_notes=16,
        renamed_functions=[dict(address=ad,old=names[0],new=names[1],old_alias_preserved=True) for ad,names in expected.items()],
        gzf_sha256=hashlib.sha256(args.gzf.read_bytes()).hexdigest(),fresh_import_verified=True,
        native_cases=native['total_cases']+estimate['total_cases'],firmware_modified=False,ecu_access=False)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
