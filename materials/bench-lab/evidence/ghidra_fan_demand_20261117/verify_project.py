import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(map(json.loads,p.open(encoding='utf-8')))
before=ROOT/'baseline/_Q28G_MC68020.bin'
after=ROOT/'final/_Q28G_MC68020.bin'
unchanged=['rom_readback.bin','all_instructions.jsonl','functions.jsonl','all_references.jsonl','symbols.jsonl','memory.jsonl','datatypes.jsonl','defined_data.jsonl','bookmarks.jsonl','calls.jsonl']
for name in unchanged:assert sha(before/name)==sha(after/name),name
old={(x['address'],x['type']):x['text'] for x in rows(before/'comments.jsonl')}
new={(x['address'],x['type']):x['text'] for x in rows(after/'comments.jsonl')}
for key,value in old.items():assert new[key].startswith(value),key
annotations=json.loads((ROOT/'annotations.json').read_text())['annotations']
for item in annotations:assert item['text'] in new[(item['address'],'PRE')]
previous=json.loads((ROOT/'previous_project_manifest.json').read_text())
for item in previous:assert sha(Path(item['path']))==item['sha256']
original_root=Path(r'D:\BMS46\work\re_acceleration\analysis_projects\cpu32_research')
original=json.loads((ROOT.parent/'ghidra_followup_20261117/original_project_manifest.json').read_text())
for item in original:assert sha(original_root/item['relative_path'])==item['sha256']
tests=json.loads((ROOT/'test_results.json').read_text())
assert tests['status']=='PASS' and tests['total']==74049
summary={'status':'PASS','new_comments':len(annotations),'previous_comments_preserved':len(old),'unchanged_exports':unchanged,'previous_project_files_preserved':len(previous),'original_project_files_preserved':len(original),'rom_sha256':sha(after/'rom_readback.bin'),'native_cases':tests['total']}
(ROOT/'final_verification.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
