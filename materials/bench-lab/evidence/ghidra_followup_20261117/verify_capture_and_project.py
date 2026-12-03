"""Reconcile saved traces and verify Ghidra changes, without vehicle access."""
import hashlib
import json
import re
from functools import reduce
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CAP=Path(r'D:\BMW Lab\evidence\vehicle_capture_20261117')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p): return list(map(json.loads,p.open(encoding='utf-8')))
def save(name,x): (ROOT/name).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
frames=[]
pid=None; request=None; current=None
def flush():
    global current
    if current is not None:
        data=bytes.fromhex(current.pop('hex'))
        if current['request']=='12 05 0B 03':
            assert len(data)==74 and data[:3]==bytes.fromhex('124aa0')
            assert reduce(lambda a,b:a^b,data,0)==0
            current['response']=data.hex()
            frames.append(current)
    current=None
for number,line in enumerate((CAP/'traces/ifh.trc').read_text(errors='replace').splitlines(),1):
    meta=re.search(r'#@\d+;P([0-9A-Fa-f]+)h;',line)
    if meta: pid=meta[1]; continue
    if line.lstrip().startswith('#'): continue
    continuation=re.fullmatch(r'_STD\s+((?:[0-9A-F]{2}\s*)+)',line)
    if continuation and current is not None:
        current['hex']+=' '+continuation[1]; continue
    flush()
    inp=re.search(r'\[\s*(\d+)\]\s+INPUT:\s*(.*)',line)
    if inp: request={'request':inp[2].strip(),'input_ms':int(inp[1]),'pid':pid,'input_line':number}
    output=re.search(r'\[\s*(\d+)\]\s+OUTPUT:\s*((?:[0-9A-F]{2}\s*)+)$',line)
    if output and request: current={**request,'output_ms':int(output[1]),'output_line':number,'hex':output[2]}
flush()
assert frames
api=(CAP/'traces/api.trc').read_text(errors='replace')
pattern=r'\{([0-9A-F]{8})\}\s*\[\s*(\d+)\]\s*\[([\d:]+)\]\s*apiJob\(\s*"([^"]+)",\s*"([^"]+)"'
calls=[dict(pid=m[1],ms=int(m[2]),time=m[3],ecu=m[4],job=m[5]) for m in re.finditer(pattern,api)]
live=[(p,json.loads(p.read_text(encoding='utf-8'))) for p in (CAP/'live').glob('*BMS46DS1_STATUS_*.json')]
# Restrict to simple unsigned raw values; no assumptions about signed trims.
selected={'STATUS_UBATT','STATUS_KL15_SPANNUNG','STATUS_MOTORDREHZAHL','STATUS_MOTORTEMPERATUR','STATUS_AN_LUFTTEMPERATUR','STATUS_EINSPRITZZEIT','STATUS_LMM_MASSE','STATUS_LS_VKAT_SIGNAL_1','STATUS_LS_NKAT_SIGNAL_1'}
fields=json.loads((ROOT/'diagnostic_response_fields.json').read_text())
checks=[]
for frame in frames:
    eligible=[c for c in calls if c['pid']==frame['pid'] and c['ms']<=frame['input_ms']]
    if not eligible: continue
    call=max(eligible,key=lambda c:c['ms'])
    if call['ecu']!='BMS46DS1' or call['job'] not in selected: continue
    live_matches=[(p,j) for p,j in live if j['job']==call['job'] and j['time'][11:19]==call['time']]
    if len(live_matches)!=1: continue
    path,captured=live_matches[0]
    assert captured['sets'][1]['JOB_STATUS']['value']=='OKAY'
    for field in fields:
        for result in field['existing_prg_results']:
            key=result['result_name']
            if result['job_name']!=call['job'] or key not in captured['sets'][1]: continue
            affine=re.fullmatch(r'X \* \(([^)]+)\) \+ \(([^)]+)\)',result['forward_formula'])
            if not affine: continue
            raw=int.from_bytes(bytes.fromhex(frame['response'])[field['offsets'][0]:field['offsets'][-1]+1],'big')
            decoded=raw*float(affine[1])+float(affine[2])
            observed=float(captured['sets'][1][key]['value'])
            # EDIABAS exposes rounded display/API values; preserve both values and residual.
            assert abs(decoded-observed)<=max(1e-5,abs(observed)*1e-5),(key,decoded,observed)
            checks.append(dict(job=call['job'],result=key,raw=raw,formula=result['forward_formula'],decoded=decoded,captured=observed,residual=decoded-observed,capture_file=str(path),ifh_input_line=frame['input_line'],ifh_output_line=frame['output_line'],pid=frame['pid'],api_ms=call['ms'],ifh_input_ms=frame['input_ms']))
assert len({c['job'] for c in checks})>=7
save('captured_frame_validation.json',{'frames_0B03_length_and_xor_verified':len(frames),'matched_result_checks':checks,'limitations':'Saved vehicle session only; not proof that captured ECU and canonical Q28G firmware are identical. Fan conversion has no named live result in this capture.','trace_hashes':{str(p):sha(p) for p in [CAP/'traces/ifh.trc',CAP/'traces/api.trc']}})
save('captured_0B03_frames.json',frames)

before=ROOT/'baseline/_Q28G_MC68020.bin'
after=ROOT/'final/_Q28G_MC68020.bin'
unchanged=[]
for name in ['rom_readback.bin','all_instructions.jsonl','functions.jsonl','all_references.jsonl','symbols.jsonl','memory.jsonl']:
    assert sha(before/name)==sha(after/name), name
    unchanged.append(name)
old={(r['address'],r['type']):r['text'] for r in rows(before/'comments.jsonl')}
new={(r['address'],r['type']):r['text'] for r in rows(after/'comments.jsonl')}
for key,value in old.items(): assert new[key].startswith(value),key
annotations=json.loads((ROOT/'annotations.json').read_text())
for a in annotations['annotations']: assert a['text'] in new[(a['address'],'PRE')]
oldtypes={r['path']:r for r in rows(before/'datatypes.jsonl')}
newtypes={r['path']:r for r in rows(after/'datatypes.jsonl')}
for path,value in oldtypes.items(): assert newtypes[path]==value,path
typepath='/BMWLab/Diagnostics/Q28G_DS2_0B03_Response'
assert newtypes[typepath]['length']==74
fields={f['offsets'][0]:f for f in annotations['fields']}
for component in newtypes[typepath]['components']:
    if component.get('name','').startswith('raw_'):
        f=fields.pop(component['offset'])
        assert component['length']==len(f['offsets'])
assert not fields
original=Path(r'D:\BMS46\work\re_acceleration\analysis_projects\cpu32_research')
manifest=json.loads((ROOT/'original_project_manifest.json').read_text())
for file in manifest:
    p=original/file['relative_path']; assert p.stat().st_size==file['size'] and sha(p)==file['sha256'],str(p)
summary=dict(status='PASS',annotations_verified=len(annotations['annotations']),old_comments_preserved=len(old),original_project_files_unchanged=len(manifest),unchanged_exports=unchanged,new_type=typepath,reference_type_fields=35,new_datatypes=sorted(set(newtypes)-set(oldtypes)),capture_frames_checked=len(frames),capture_results_checked=len(checks),capture_jobs_checked=len({c['job'] for c in checks}),rom_sha256=sha(after/'rom_readback.bin'))
save('final_verification.json',summary)
print(json.dumps(summary,indent=2))
