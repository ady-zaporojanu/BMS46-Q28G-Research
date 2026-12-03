"""Offline evidence only. Never imports EDIABAS, opens COM ports or contacts an ECU."""
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = Path(r'D:\BMS46\work')
MASTER = Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER')
CAPTURE = Path(r'D:\BMW Lab\evidence\vehicle_capture_20261117')
ROM_SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
PRG_SHA = 'fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990'
MARKER = '[BMWLAB_DIAGNOSTIC_20261117]'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

rom_path = MASTER / 'firmware/01119700F000Q28G_CANONICAL.bin'
prg_path = CAPTURE / 'references/ecu/BMS46DS1.PRG'
instruction_path = WORK / 'research/ediabas_extracted/best2/BMS46DS1.instructions.jsonl'
metadata_path = instruction_path.with_name('BMS46DS1.best2.json')
rom = rom_path.read_bytes()
assert sha(rom_path) == ROM_SHA and sha(prg_path) == PRG_SHA
assert json.loads(metadata_path.read_text())['source_sha256'] == PRG_SHA
native_path = ROOT / 'baseline/_Q28G_MC68020.bin/all_instructions.jsonl'
native = {int(j['address'], 16): j for j in map(json.loads, native_path.open())}
jobs = {j['job']: j for j in map(json.loads, instruction_path.open())}
for address, j in native.items():
    assert rom[address:address+j['length']] == bytes.fromhex(j['bytes'])

# Match exact machine-code templates, not inherited names, to recover response layout.
# Each offset is from the beginning of the complete DS2 response (status is byte 2).
fields = []
for address, ins in native.items():
    if not 0x24864 <= address <= 0x24b52:
        continue
    data = bytes.fromhex(ins['bytes'])
    if data[:2] == bytes.fromhex('3d79') and data[-2:] == b'\xff\xfe':
        ram = int.from_bytes(data[2:6], 'big')
        tail = rom[address+8:address+22]
        if tail[:4] != bytes.fromhex('20531154') or tail[6:12] != bytes.fromhex('2053116d0001'):
            continue  # e.g. byte 35 only carries the high byte; do not infer a word.
        hi, lo = int.from_bytes(tail[4:6], 'big'), int.from_bytes(tail[12:14], 'big')
        assert lo == hi + 1
        fields.append(dict(site=address, ram=ram, offsets=[hi,lo], storage='u16', transport='big-endian word', evidence_end=address+22))
    elif data[:2] == bytes.fromhex('1179') and len(data) == 8:
        fields.append(dict(site=address, ram=int.from_bytes(data[2:6], 'big'), offsets=[int.from_bytes(data[6:8], 'big')], storage='u8', transport='byte', evidence_end=address+8))
# Special case: byte RAM -> zero-extended response word.
assert rom[0x24aba:0x24ad4].hex() == '7000103900ff832b3d40fffe20531154003b2053116d0001003c'
fields.append(dict(site=0x24aba, ram=0xff832b, offsets=[59,60], storage='u8', transport='zero-extended big-endian word', evidence_end=0x24ad4))
fields.sort(key=lambda r:r['offsets'][0])

formulas = list(csv.DictReader((WORK/'catalogs/ediabas_formulas.csv').open()))
for field in fields:
    positions = '|'.join(map(str, field['offsets']))
    matches = [r for r in formulas if r['program']=='bms46ds1' and r['response_byte_positions']==positions and r['job_name'].startswith('STATUS_')]
    for row in matches:
        assert any(i['mnemonic']=='xsend' and i['operands']==['S2','{$12.B,$05.B,$0B.B,$03.B}'] for i in jobs[row['job_name']]['instructions']), row['job_name']
    field['existing_prg_results'] = [{k:r[k] for k in ['job_name','result_name','forward_formula','unit','formula_status','signedness','result_write_offsets']} for r in matches]
    field['machine_code'] = rom[field['site']:field['evidence_end']].hex()
    field['confidence'] = 'STATIC_FIRMWARE_TRANSPORT_VERIFIED'

# Bounded BEST2 interpreter for the accepted-response fan conversion only.
# Not a general VM, not a model of ECU execution, hardware PWM, or transport errors.
fan = jobs['STATUS_E_LUEFTER_TV']
fan_window = [i for i in fan['instructions'] if 0x160cb <= i['offset'] <= 0x161e1]
assert any(i['mnemonic']=='xsend' and i['operands']==['S2','{$12.B,$05.B,$0B.B,$03.B}'] for i in fan['instructions'])
assert any(i['offset']==0x1616a and i['operands']==['F0','"0,39062"'] for i in fan_window)
ator = ROOT / 'best_runtime_docs/ator.htm'
assert '[{sign}][digits][{.|, }digits]' in ator.read_text(encoding='cp1252')

def fan_vm(response):
    registers = bytearray(64)
    strings = {f'S{i}':bytearray(256) for i in range(5)}
    strings['S2'][:len(response)] = response
    floating = {'F0':0.0, 'F1':0.0}
    stack = [0x5a5a5a5a]*8
    outputs, zero = {}, False
    pc = 0
    offset_index = {i['offset']:n for n,i in enumerate(fan_window)}
    def get(op, width=1):
        if op.startswith('#$'): return int(op[2:].split('.')[0],16)
        if op.startswith('"'): return op[1:-1]
        if op in floating: return floating[op]
        if op in strings: return strings[op][:]
        if re.fullmatch(r'[LB]\d+',op):
            size, pos = (4, int(op[1:])*4) if op[0]=='L' else (1,int(op[1:]))
            return int.from_bytes(registers[pos:pos+size],'little')
        m = re.fullmatch(r'(S\d)\[(.+)\]',op)
        if m:
            pos=get(m[2]); return int.from_bytes(strings[m[1]][pos:pos+width],'little')
        raise AssertionError(op)
    def put(op, val):
        if op in floating: floating[op]=float(val); return
        if op in strings:
            strings[op]=bytearray(256)
            if isinstance(val,str): val=val.encode('ascii')
            if isinstance(val,(bytes,bytearray)): strings[op][:len(val)]=val
            return
        if re.fullmatch(r'[LB]\d+',op):
            size,pos=(4,int(op[1:])*4) if op[0]=='L' else (1,int(op[1:]))
            registers[pos:pos+size]=(int(val)&((1<<(8*size))-1)).to_bytes(size,'little'); return
        m=re.fullmatch(r'(S\d)\[(.+)\]',op)
        if m: strings[m[1]][get(m[2])]=int(val)&255; return
        raise AssertionError(op)
    while pc < len(fan_window):
        i=fan_window[pc]; op=i['mnemonic']; a=i['operands']; pc+=1
        if op=='move': put(a[0],get(a[1],4 if a[0].startswith('L') else 1))
        elif op=='clear': put(a[0],0)
        elif op=='push': stack.append(get(a[0]))
        elif op=='pop': put(a[0],stack.pop())
        elif op=='atsp': put(a[0],stack[-get(a[1])//4])
        elif op=='fix2flt':
            value=get(a[1]); put(a[0],value if value<0x80000000 else value-0x100000000)
        elif op=='a2flt': put(a[0],float(get(a[1]).replace(',','.')))
        elif op=='fmul': put(a[0],get(a[0])*get(a[1]))
        elif op=='fadd': put(a[0],get(a[0])+get(a[1]))
        elif op=='comp': zero=get(a[0])==get(a[1])
        elif op=='jz':
            if zero: pc=offset_index[int(a[0][2:],16)]
        elif op=='ergr': outputs[get(a[0])]=get(a[1])
        else: raise AssertionError(op)
    return outputs['STAT_E_LUEFTER_TV_WERT']

vectors=[]
for poison in [0,0x55,0xaa,0xff]:
    for value in range(256):
        response=bytearray([poison]*74); response[46]=value
        result=fan_vm(response)
        assert abs(result-value*0.39062)<1e-12
        vectors.append(result)
fan_field=next(f for f in fields if f['offsets']==[46])
assert fan_field['ram']==0xff8818 and fan_field['site']==0x24a44
fan_field['recovered_prg_result'] = dict(job='STATUS_E_LUEFTER_TV', result='STAT_E_LUEFTER_TV_WERT', formula='unsigned(response[46]) * 0.39062', unit='[%]', confidence='STATIC_BYTECODE_DATAFLOW_VERIFIED', live_fan_test=False)
save('fan_bytecode_evidence.json', {'source_prg_sha256':PRG_SHA, 'instructions':fan_window, 'documentation':str(ator), 'documentation_sha256':sha(ator), 'scope':'Accepted response conversion only. Python binary64 arithmetic; not native EDIABAS floating-point conformance.', 'tested_vectors':len(vectors), 'range':[min(vectors),max(vectors)]})
save('diagnostic_response_fields.json',fields)

annotations=[]
def note(address,text):
    annotations.append({'address':f'{address:08x}','text':MARKER+'\n'+text})

for f in fields:
    names=sorted({r['result_name'] for r in f['existing_prg_results']})
    text=(f"Q28G DS2 command 0B/subcommand 03: response byte positions {f['offsets']} (zero-based, whole packet). "
          f"Source 0x{f['ram']:08X}, stored as {f['storage']}; transport: {f['transport']}. "
          f"Machine-code verified at 0x{f['site']:08X}. These are transported bits; signed physical interpretation must follow the particular PRG job.\n")
    if names: text+='BMS46DS1 1.9 existing result cross-references: '+', '.join(names)+'.\n'
    else: text+='No exact unique result mapping asserted from the existing formula catalog.\n'
    if f['offsets']==[46]:
        text+='New recovery: STATUS_E_LUEFTER_TV -> STAT_E_LUEFTER_TV_WERT = unsigned byte 46 * 0.39062 [%]. Literal uses decimal comma (0,39062). BEST2 0x16166..0x16182 performs conversion/multiply/add; result at 0x161E1. Byte 2 is status, not part of the fan value. FF8818 is a staged command; this is NOT measured fan RPM or proof of physical PWM duty. No live fan measurement.\n'
    if f['offsets']==[19,20]:
        text+='Variant-specific: BMS46DS1 1.9 catalog/bytecode reports X * 0.004 + 0 ms. Do not import another variant\'s additive offset into this result. This does not establish actual injector electrical on-time or dead-time.\n'
    text+='Evidence: diagnostic_response_fields.json; canonical ROM SHA256 '+ROM_SHA+'; PRG SHA256 '+PRG_SHA+'. Offline static evidence, not a new vehicle measurement.'
    note(f['site'],text)
    note(f['ram'],text)

note(0x24830,'Verified 0B03 response serialization: known direct RAM/register fields documented in /BMWLab/Diagnostics/Q28G_DS2_0B03_Response. Type is a wire-format reference only, not applied over live RAM. Zero-based packet offsets; status byte 2; payload bytes 3..72; total response length 74 in captured IFH frames. Unresolved bytes remain undefined. Existing labels/confidence are retained; these additions assert static transport links only.')
note(0x23ef2,'Cross-reference update: staged fan command FF8818 is copied by 0x24A44 to DS2 0B03 response[46]. BMS46DS1 STATUS_E_LUEFTER_TV converts it with the decimal-comma literal 0,39062. This presentation scale is distinct from the downstream timer calculation and does not prove physical fan polarity, speed or duty.')
save('annotations.json',{'schema':'bmwlab-static-diagnostic-evidence-v1','rom_sha256':ROM_SHA,'language':'68000:BE:32:CPU32_STATUS_V2','marker':MARKER,'annotations':annotations,'fields':fields})
sources=[rom_path,prg_path,instruction_path,metadata_path,native_path,ator,Path(r'C:\EDIABAS\HELP\B2RUNTIM.chm'),WORK/'catalogs/ediabas_formulas.csv']
save('diagnostic_source_manifest.json',[{'path':str(p),'sha256':sha(p),'size':p.stat().st_size} for p in sources])
save('offline_validation.json',{'firmware_instructions_checked':len(native),'direct_response_fields':len(fields),'annotations_prepared':len(annotations),'fan_synthetic_vectors':len(vectors),'fan_actual_vehicle_capture':False,'hardware_or_vehicle_access':False,'rom_sha256':ROM_SHA,'prg_sha256':PRG_SHA})
print(f'OK: {len(fields)} fields, {len(annotations)} comments, {len(vectors)} fan conversion vectors, {len(native)} instruction bytes verified.')
