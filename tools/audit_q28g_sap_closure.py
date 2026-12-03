"""Q28G-only static SAP reference/pointer audit, including shared lifecycle paths.

This is an explicit evidence boundary, not proof of all computed indirect accesses.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from inventory_secondary_air import CORE,SCALARS,TABLES,SHA,numeric,rows

LIFECYCLE={0x10400,0x10690,0x1146e,0x1b8d4,0x251ce,0x2525c,0x28646,0x287a2,0x2abcc,
           0x287dc,0x27cdc,0x2dd0c,0x26d3e,0x2e116,0x2e786,0x2e8c0,0x2eee8,
           0x2f820,0x2f8da,0x2f94c,0x2f988,0x1478a,0x15a42,0x15abc,
           0x212ee,0x21308,0x21322,0x21340,0x2135e,0x2137a,0x213f4,0x214ea,0x215b8,0x21614}
STATE=set(range(0xff891c,0xff8937))|set(range(0xff8952,0xff895a))
STATE|={0xff88b0,0xff88b1,0xff978e,0xff9820,0xff980e,0xff85ef,0xff85f0,
        0xff88c2,0xff88c6,0xff88b9,0xff963d,0xff963e,0xff963f}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--best2',type=Path,required=True,help='BMS46DS1 BEST2 metadata for fault labels')
    a=p.parse_args()
    rom=a.rom.read_bytes()
    assert len(rom)==262144 and hashlib.sha256(rom).hexdigest()==SHA
    functions=rows(a.evidence/'functions.jsonl')
    ins=rows(a.evidence/'all_instructions.jsonl')
    refs=rows(a.evidence/'all_references.jsonl')
    targets=STATE|set(CORE)|set(SCALARS)|set(TABLES)
    # Normalize sign-extended CPU32 RAM addresses for finding literal references.
    selected_refs=[r for r in refs if numeric(r['to'])&0xffffff in targets]
    byte_owner={}
    for i in ins:
        start=numeric(i['address'])
        assert rom[start:start+i['length']]==bytes.fromhex(i['bytes']),i['address']
        for off in range(i['length']):byte_owner[start+off]=i
    selected={numeric(byte_owner[numeric(r['from'])].get('function'))
              for r in selected_refs if numeric(r['from']) in byte_owner}
    selected=(selected|set(CORE)|LIFECYCLE)-{-1}
    literals=[]
    for target in sorted(targets):
        forms=[target]
        if target>=0xff0000:forms.append(target|0xff000000)
        for form in forms:
            pattern=form.to_bytes(4,'big')
            start=0
            while True:
                offset=rom.find(pattern,start)
                if offset<0:break
                start=offset+1
                owner=byte_owner.get(offset)
                supported=[r for r in selected_refs if numeric(r['to'])&0xffffff==target
                           and numeric(r['from']) in (offset,numeric(owner['address']) if owner else -1)]
                literals.append({'offset':f'{offset:08X}','target':f'{target:08X}',
                                 'encoded_value':f'{form:08X}',
                                 'instruction':owner['address'] if owner else None,
                                 'function':owner.get('function') if owner else None,
                                 'ghidra_reference_present':bool(supported),
                                 'scope':'Literal bytes can be incidental or descriptor data; not automatically a runtime dereference.'})
                if owner and numeric(owner.get('function'))>=0:selected.add(numeric(owner['function']))
    chosen=[f for f in functions if numeric(f['address']) in selected]
    selected_ins=[i for i in ins if numeric(i.get('function')) in selected]
    # The reset-entry region may not be represented as a function in an export.
    selected_ins.extend(i for i in ins if 0x10400<=numeric(i['address'])<=0x105a0 and i not in selected_ins)
    edges=[]
    for f in chosen:
        for caller in f['callers']:
            edges.append({'caller':caller,'callee':f['address'],'kind':'resolved_call'})
        for r in refs:
            if numeric(r['to'])==numeric(f['address']) and r['type']=='DATA':
                edges.append({'caller':None,'callee':f['address'],'kind':'data_pointer','record':r['from']})
    indirect=[i for i in selected_ins if i['mnemonic'].lower() in ('jsr','jmp')
              and any(s in i['text'] for s in ['(A','(D'])]
    summary={'selected_functions':len(chosen),'byte_verified_selected_instructions':len(selected_ins),
             'selected_direct_references':len(selected_refs),'literal_pointer_occurrences':len(literals),
             'literals_without_matching_ghidra_reference':sum(not r['ghidra_reference_present'] for r in literals),
             'selected_indirect_call_or_jump_sites':len(indirect)}
    best=json.loads(a.best2.read_text(encoding='utf-8'))
    fault_table=next(t for t in best['tables'] if t['name']=='FORTTEXTE')
    labels={}
    for row in fault_table['values'][1:]:
        try:labels[int(row[0],16)]=row
        except ValueError:pass
    faults=[]
    for base,mask in ((0,0x015020ff),(32,0x5f060001)):
        for bit in range(32):
            if mask&(1<<bit):
                index=base+bit
                faults.append({'internal_index':f'{index:02X}','external_bmw_byte':f'{index+0x64:02X}',
                               'state_word':'00FF96A4' if base==0 else '00FF96A8','bit':bit,
                               'prg_row':labels.get(index+0x64),
                               'label_status':'PRG label' if index+0x64 in labels else 'Unresolved; no corresponding PRG row'})
    out={'canonical_sha256':SHA,'scope':'Exact Q28G only; direct-reference roots plus named lifecycle and persistence helpers.',
         'summary':summary,'functions':chosen,'instructions':selected_ins,'references':selected_refs,
         'literal_pointer_occurrences':literals,'call_and_data_pointer_edges':edges,
         'indirect_sites_requiring_context':indirect,
         'monitor_blocking_faults':faults,'fault_label_source_sha256':hashlib.sha256(a.best2.read_bytes()).hexdigest(),
         'limits':['Four-byte literal sweep does not resolve computed addresses, register arithmetic or aliases without literal constants.',
                   'Shared infrastructure is included because it touches SAP; this does not make every function SAP-specific.',
                   'Selected closure is auditable but not proof of exhaustive runtime behavior.']}
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'q28g-reference-closure.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    with (a.output/'q28g-pointer-audit.csv').open('w',newline='',encoding='utf-8') as stream:
        w=csv.DictWriter(stream,fieldnames=list(literals[0]));w.writeheader();w.writerows(literals)
    print(json.dumps(summary))
    for r in literals:
        if not r['ghidra_reference_present']:print('REVIEW',r['offset'],r['target'],r['instruction'],r['function'])

if __name__=='__main__':main()
