"""Reproducible, context-qualified indirect call and scheduler audit of canonical Q28G."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
# (owner, register): (constant load instruction, target)
BINDINGS={(0x1096e,'A2'):(0x10972,0x32e0e),
          (0x17ae2,'A3'):(0x17aec,0x254ce),
          (0x2525c,'A2'):(0x25260,0x19bc0),(0x2525c,'A3'):(0x25266,0x19a3c),
          (0x28484,'A3'):(0x2848e,0x254ce),
          (0x2c118,'A3'):(0x2c122,0x15abc),(0x2c118,'A5'):(0x2c12e,0x15a42),
          (0x2e786,'A5'):(0x2e7a2,0x1478a),(0x36950,'A4'):(0x3695c,0x373b8)}

def rows(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True)
    p.add_argument('--closure',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest()==SHA
    instructions=rows(a.evidence/'all_instructions.jsonl')
    imap={int(i['address'],16):i for i in instructions}
    for addr,i in imap.items():assert rom[addr:addr+i['length']]==bytes.fromhex(i['bytes'])
    closure=json.loads(a.closure.read_text(encoding='utf-8'))
    links=[]
    for site in closure['indirect_sites_requiring_context']:
        owner=int(site['function'],16);pc=int(site['address'],16)
        reg=site['text'].split('(')[1].split(')')[0]
        row={'site':f'{pc:08X}','owner':f'{owner:08X}','register':reg,
             'instruction':site['text'],'instruction_bytes':site['bytes']}
        if (owner,reg) in BINDINGS:
            load,target=BINDINGS[owner,reg];load_ins=imap[load]
            assert f'#0x{target:x},{reg}' in load_ins['text'],load_ins
            row.update(kind='constant_register',target=f'{target:08X}',
                       evidence_address=f'{load:08X}',evidence_instruction=load_ins['text'],
                       qualification='Binding on normal entry with callee-saved address registers preserved; static contextual resolution, not all-path symbolic proof.')
        elif owner==0x21614:
            assert pc==0x2167a and '(0x8,A2),A0' in imap[0x21676]['text']
            row.update(kind='transaction_callback',target='000287A2',evidence_address='00021676',
                       evidence_instruction=imap[0x21676]['text'],
                       qualification='SAP driver descriptor FF88DC only, initialized by 287DC. Generic dispatcher can call different descriptors; native driver tests validate this context.')
        elif owner==0x2eee8:
            assert '#0xff8000,(A3)' in imap[0x2f962]['text']
            row.update(kind='relocated_flash_callback',target='00FF8000',evidence_address='0002F962',
                       evidence_instruction=imap[0x2f962]['text'],
                       qualification='FF8A9A initialized by 2F94C; FF8000 contains 2EC bytes copied from ROM147BC. Writer/discovery tested; electrical routine substituted.')
        else:raise AssertionError(site)
        links.append(row)
    counts={kind:sum(r['kind']==kind for r in links) for kind in sorted({r['kind'] for r in links})}
    assert counts=={'constant_register':38,'relocated_flash_callback':18,'transaction_callback':1}
    scheduler=[]
    for address in (0x105e2,0x105ec,0x105f6,0x10600):
        b=rom[address:address+10]
        scheduler.append({'descriptor':f'{address:08X}','bytes':b.hex(),
                          'callback':f'{int.from_bytes(b[:4],"big"):08X}',
                          'priority':b[4],'flags':b[5],'period_ticks':int.from_bytes(b[6:8],'big')})
    vectors=[]
    for vector in (0x40,0x43):
        offset=0x10000+vector*4
        vectors.append({'vector':f'{vector:02X}','table_address':f'{offset:08X}',
                        'handler':f'{int.from_bytes(rom[offset:offset+4],"big"):08X}'})
    # Search even offsets regardless of disassembly classification. Hits in data
    # are retained as candidates, never silently promoted to executable edges.
    candidate=0x2abcc;hits=[]
    def hit(addr,kind,target):
        if target==candidate:
            hits.append({'offset':f'{addr:08X}','encoding':kind,
                         'recognized_instruction':imap.get(addr,{}).get('text'),
                         'status':'Encoding candidate; validate code reachability separately.'})
    for pc in range(0,len(rom)-6,2):
        op=int.from_bytes(rom[pc:pc+2],'big')
        if op&0xf000==0x6000:
            displacement=int.from_bytes(rom[pc+1:pc+2],'big',signed=True)
            if displacement==0:displacement=int.from_bytes(rom[pc+2:pc+4],'big',signed=True)
            elif displacement==-1:displacement=int.from_bytes(rom[pc+2:pc+6],'big',signed=True)
            hit(pc,'Bcc/BRA/BSR',pc+2+displacement)
        if op&0xf0f8==0x50c8:hit(pc,'DBcc',pc+2+int.from_bytes(rom[pc+2:pc+4],'big',signed=True))
        if op in (0x4eb9,0x4ef9):hit(pc,'absolute-long JSR/JMP',int.from_bytes(rom[pc+2:pc+6],'big'))
        if op in (0x4eba,0x4efa,0x487a) or op&0xf1ff==0x41fa:
            hit(pc,'PC-relative JSR/JMP/PEA/LEA',pc+2+int.from_bytes(rom[pc+2:pc+4],'big',signed=True))
    literals=[];start=0
    while True:
        pos=rom.find(candidate.to_bytes(4,'big'),start)
        if pos<0:break
        literals.append(f'{pos:08X}');start=pos+1
    references=[]
    for r in rows(a.evidence/'all_references.jsonl'):
        try:target=int(r['to'],16)
        except ValueError:continue
        if candidate<=target<=0x2abe7:references.append(r)
    result={'canonical_sha256':SHA,'scope':'Exact Q28G; context-resolved links in prior SAP closure, plus scheduler descriptor dispatch.',
            'indirect_site_counts':counts,'indirect_links':links,'scheduler_descriptors':scheduler,
            'interrupt_vectors':vectors,
            'scheduler_chain':['vector40 -> 10D1C -> 117CC','117CC countdown -> 11300 enqueue','10D1C outermost return -> 1138C -> 11418 JSR(A1) -> descriptor callback'],
            'spi_chain':['vector43 -> 215EE -> 21614 -> 2167A JSR(A0) -> descriptor+8','For FF88DC driver transaction: callback287A2 -> status/change snapshot -> 27CDC electrical decoder'],
            'snapshot_candidate':{'address':'0002ABCC','raw_branch_encoding_hits':hits,'full_pointer_literal_hits':literals,'ghidra_references_into_body':references,
                                  'limit':'No proof of dead code: arbitrary address arithmetic, externally seeded pointers and unsupported encodings remain outside this audit.'}}
    expanded=[]
    for site,record in ((0x251ba,0x150ba),(0x251ba,0x150c0),(0x25368,0x150d2),(0x2540a,0x150d8),(0x254c0,0x150de)):
        expanded.append({'site':f'{site:08X}','instruction':imap[site]['text'],
                         'descriptor':f'{record:08X}','selector':f'{rom[record]:02X}',
                         'target':f'{int.from_bytes(rom[record+2:record+6],"big"):08X}',
                         'qualification':'Selected SAP table route only; eligibility and argument forwarding validated in 5120 native dispatch cases.'})
    for d in scheduler:
        expanded.append({'site':'00011418','instruction':imap[0x11418]['text'],
                         'descriptor':d['descriptor'],'target':d['callback'],
                         'qualification':'Selected periodic descriptor only; 1000 native service calls with callback bodies intercepted.'})
    result['additional_context_edges']=expanded
    result['coverage_note']='The original 57-site closure did not include the four diagnostic dispatchers or scheduler dispatch. This follow-up adds five call sites and nine context-qualified edges; it is not a whole-program exhaustive call graph.'
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'q28g-resolved-links.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    with (a.output/'q28g-resolved-indirect-calls.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(links[0]));writer.writeheader();writer.writerows(links)
    print(json.dumps({'bindings':counts,'candidate':result['snapshot_candidate'],'scheduler':scheduler},indent=2))
if __name__=='__main__':main()
