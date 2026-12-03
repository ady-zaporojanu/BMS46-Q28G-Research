"""Inventory existing fuel/lambda evidence without promoting inherited labels to proof."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw',type=Path,required=True)
    p.add_argument('--output',type=Path,default=ROOT/'research/mixture')
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    read=lambda f:[json.loads(l) for l in (args.raw/f).read_text(encoding='utf-8').splitlines()]
    assert hashlib.sha256((args.raw/'rom_readback.bin').read_bytes()).hexdigest()==SHA
    catalog=list(csv.DictReader((ROOT/'research/function_catalog.csv').open(encoding='utf-8-sig')))
    extra={0x1C346,0x1C626,0x1DD7C,0x1DD9E,0x1DF34,0x1E05A,0x2AD0A,0x2B212,0x2B2AE,0x2DD0C}
    selected=[r for r in catalog if re.search(r'lambda|fuel|inject|ltft|mixture',r['Name']+' '+r['ProposedRole'],re.I)
              or r['Category']=='FUEL' or int(r['Address'],16) in extra]
    functions={r['address']:r for r in read('functions.jsonl')}
    rows=[]
    for r in selected:
        evidence=r['Evidence'];addr=r['Address']
        if addr=='0001e05a': level='NATIVE_EXECUTION_THIS_STEP'
        elif re.search(r'\bcases\b',evidence,re.I) or (re.search(r'\b(native|p-code)\b',evidence,re.I) and re.search(r'\b(tests|calls|execute|executed|pass|passes)\b',evidence,re.I)):
            level='PRIOR_EXECUTION_RECORDED_NOT_RERUN'
        elif 'Byte-identical transferred' in evidence: level='TRANSFER_AND_STATIC_REVIEW'
        else: level='CATALOG_OR_STATIC_ONLY'
        rows.append(dict(address=addr,name=functions[addr]['current_name'],catalog_confidence=r['Confidence'],
            catalog_semantic_status=r['SemanticStatus'],evidence_level=level,
            role=r['ProposedRole'],prior_evidence=evidence))
    with (args.output/'inventory.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    native=json.loads((args.output/'native-fault-context.json').read_text())
    instructions=[r for r in read('instructions.jsonl') if r['function']=='0001e05a']
    rom=(args.raw/'rom_readback.bin').read_bytes()
    for r in instructions:
        a=int(r['address'],16);assert rom[a:a+r['length']].hex()==r['bytes']
    assert {r['address'].upper() for r in instructions}==set(native['executed_addresses'])
    addresses={'00ff9849','00ff984a','00ff984b','00ff875a','00ff875c','000085e2'}
    refs=[r for r in read('all_references.jsonl') if r['to'] in addresses]
    callers=[r for r in read('calls.jsonl') if r['callee']=='0001e05a']
    report=dict(status='PASS',firmware_sha256=SHA,scope='Keyword/category selected inventory, not all fuel-related code.',
        functions=len(rows),levels=dict(Counter(r['evidence_level'] for r in rows)),
        new_native_cases=native['total_cases'],routine_instruction_coverage=f"{len(instructions)}/{len(instructions)}",
        callers=callers,direct_references=refs,
        gaps=['Actual lambda correction chain and front/rear interaction need consolidated validation.',
              'All adaptation group/reset semantics are not established.',
              'Mapping diagnostic trims to every RAM producer requires a separate cross-check.',
              '01E05A list ordering upstream and DTC helper storage/debounce not executed in this step.'])
    (args.output/'inventory.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('direct_references','callers')},indent=2))


if __name__=='__main__':main()
