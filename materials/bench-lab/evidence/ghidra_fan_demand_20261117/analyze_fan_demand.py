"""Offline Q28G received demand -> calibration -> staged fan command evidence.
No EDIABAS API or vehicle interface. Native code tested with bounded M68020 model.
"""
import hashlib, importlib.util, json, random, shutil
from pathlib import Path
from itertools import product

ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/'ghidra_tpu_fan_20261117'
ROM_PATH=Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER\firmware\01119700F000Q28G_CANONICAL.bin')
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
rom=ROM_PATH.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj): (ROOT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
helper=Path(r'D:\BMW Lab\evidence\patch_audit_20261115\audit_patch.py')
spec=importlib.util.spec_from_file_location('offline_machine',helper)
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
m=h.Machine(rom)
def put(a,v,n=1):m.put(a,v.to_bytes(n,'big'))
def get(a,n=1):return int.from_bytes(m.get(a,n),'big')

native=list(map(json.loads,(PREV/'final/_Q28G_MC68020.bin/all_instructions.jsonl').open()))
targets={'00033cfa','00032ed2','00032dba','00032c7e','00023bd2','00015a42','00017e66','0002406e','00023ef2'}
evidence=[i for i in native if i['function'] in targets]
for i in evidence:
    a=int(i['address'],16);assert rom[a:a+i['length']]==bytes.fromhex(i['bytes'])
save('native_evidence.json',evidence)
(ROOT/'native_evidence.asm').write_text('\n'.join(f"{i['address']} {i['bytes']:24} {i['text']}" for i in evidence)+'\n')

# Prove index7 dispatches through the ten-byte ROM record containing ID0615.
record=0x35186+7*10
assert record==0x351cc and rom[record:record+6]==bytes.fromhex('061500033cfa')
m.reset();put(h.SP,h.STOP,4);put(h.SP+4,7,4)
m.u.emu_start(0x32dba,0x33cfa,count=500)
assert m.u.reg_read(h.mc.UC_M68K_REG_PC)==0x33cfa
sp=m.u.reg_read(h.mc.UC_M68K_REG_A7);context=get(sp+4,4)
assert get(context)==7 and get(context+1)==8 and get(context+2,4)==record and get(context+6,4)==0xff89ce
save('receive_dispatch.json',{'index':7,'record':hex(record),'record_hex':rom[record:record+10].hex(),'descriptor_id':'0x615','handler':'0x33CFA','context_hex':m.get(context,10).hex(),'scope':'Native dispatcher reaches handler; not a live CAN/controller test. Descriptor ID encoding is used at32D4E..32D66.'})

# Execute the decode slice after receive/DTC processing, stopping before temperature.
# Caller frame, MMIO acquisition and DTC calls are deliberately outside this fixture.
decode_cases=0
for b1,pattern in product(range(256),(0,0x55,0xaa,0xff)):
    m.reset();message=0xff9000;b0=(b1*167+pattern)&255
    m.put(message,bytes([b0,b1,0,0,0,0,0,0]))
    m.u.reg_write(h.mc.UC_M68K_REG_A3,message);m.u.reg_write(h.mc.UC_M68K_REG_A5,message)
    for a in (0xff8554,0xff85d0,0xff85d1,0xff846a):put(a,pattern)
    put(0xff8804,0xe7)
    m.run(0x33d5a,0x33de4)
    assert get(0xff8804)==b1>>4
    assert get(0xff85de)==b0&31
    assert get(0xff8554)==(pattern&~16)|(16 if b0&32 else 0)
    assert get(0xff85d0)==(pattern&~128)|(128 if b0&64 else 0)
    assert get(0xff85d1)==(pattern&~1)|(1 if b0&128 else 0)
    assert get(0xff846a)==(pattern&~16)|(16 if b1&1 else 0)
    decode_cases+=1
for old in range(256):
    m.reset();put(0xff96a4,1<<30,4);put(0xff8804,old)
    m.run(0x33d5a,0x33ea0)
    assert get(0xff8804)==old

def curve(address):
    count=int.from_bytes(rom[address+8:address+10],'big')
    return {'descriptor':address,'input':int.from_bytes(rom[address:address+4],'big'),'output':int.from_bytes(rom[address+4:address+8],'big'),'axis':list(rom[address+10:address+10+count]),'values':list(rom[address+10+count:address+10+2*count])}
curves=[curve(a) for a in (0x8198,0x81b6,0x81d4)]
assert [(c['input'],c['output']) for c in curves]==[(0xff8804,0xff8812),(0xff8328,0xff8813),(0xff832d,0xff8814)]
def interpolate(c,x):
    a,v=c['axis'],c['values']
    if x<=a[0]:return v[0]
    if x>=a[-1]:return v[-1]
    i=max(i for i in range(len(a)-1) if a[i]<=x)
    span=max(1,a[i+1]-a[i]);delta=v[i+1]-v[i]
    step=((span//2)+(x-a[i])*abs(delta))//span
    return v[i]+(step if delta>=0 else -step)
for c,x in product(curves,range(256)):
    m.reset();put(c['input'],x);put(h.SP+4,c['descriptor'],4)
    m.run(0x15a42)
    assert get(c['output'])==interpolate(c,x)
save('calibration_curves.json',curves)

def normalize(filtered,voltage):
    scaled=min(255,filtered*rom[0x81f1]//(voltage+1))
    transformed=scaled*153//128
    demand=max(0,transformed-76)
    command=0 if demand<3 else min(rom[0x81e7],max(rom[0x81e8],demand))
    return demand,command
# Exhaust all filtered byte / raw voltage pairs in the original normalization slice.
normalization_outputs=set()
for filtered,voltage in product(range(256),repeat=2):
    m.reset();m.u.reg_write(h.mc.UC_M68K_REG_A2,0xff880b)
    put(0xff880d,filtered);put(0xff832c,voltage)
    m.run(0x23d1c,0x23ed0)
    want,command=normalize(filtered,voltage)
    assert (get(0xff880b),get(0xff880e))==(want,command),(filtered,voltage)
    normalization_outputs.add(command)
expected_outputs={normalize(n,145)[1] for n in range(256)}
assert normalization_outputs==expected_outputs and len(normalization_outputs)==169
assert normalization_outputs<={0}|set(range(29,229))
save('normalization_output_domain.json',{'reachable':sorted(normalization_outputs),'skipped_within_bounds':sorted(set(range(29,229))-normalization_outputs),'interpretation':'Raw normal-command outputs of canonical normalization; diagnostic override may select other bytes.'})

def step_model(level,temp,speed,voltage,extra,high,low,old):
    a=interpolate(curves[0],level);b=interpolate(curves[1],temp);s=interpolate(curves[2],speed)
    extra_value=rom[0x81ea] if extra else 0
    demand=max(a,b,extra_value);raw=demand*s//256
    band=rom[0x81ed]
    if raw>=high:high=raw;low=max(0,raw-band)
    if raw<=low:low=raw;high=0 if raw==0 else min(255,raw+band)
    delta=(high-old)*rom[0x81e6]+128
    signed=((delta+32768)&65535)-32768
    change=signed>>8
    if high!=old and change==0:change=1 if high>old else -1
    filtered=(old+change)&255
    transformed,command=normalize(filtered,voltage)
    return {0xff8805:a,0xff8806:b,0xff8807:extra_value,0xff8808:demand,0xff8809:raw,0xff880a:high,0xff880b:transformed,0xff880d:filtered,0xff880e:command,0xff8812:a,0xff8813:b,0xff8814:s,0xff8815:high,0xff8816:low}

# Execute entire canonical demand routine plus its real interpolation/filter callees,
# then run the native output routine. All16 received levels x all256 temperature bytes.
rng=random.Random(20261118)
for level,temp in product(range(16),range(256)):
    speed,voltage=rng.randrange(256),rng.randrange(256)
    extra=bool(rng.randrange(2));low=rng.randrange(256);high=rng.randrange(low,256);old=rng.randrange(256)
    expected=step_model(level,temp,speed,voltage,extra,high,low,old)
    m.reset()
    for a,v in [(0xff8a40,1),(0xff8804,level),(0xff8328,temp),(0xff832d,speed),(0xff832c,voltage),(0xff8815,high),(0xff8816,low),(0xff880d,old)]:put(a,v)
    put(0xff96a4,(1<<23) if extra else 0,4)
    m.run(0x23bd2)
    for a,v in expected.items():assert get(a)==v,(level,temp,hex(a),get(a),v)
    m.run(0x23ef2)
    c=expected[0xff880e]
    assert get(0xff8818)==c and get(0xffffc4,2)==(1136 if not c else 1136*(255-c)//256)

# Explicit disabled/suppressed branch: normal state cleared while history stays retained.
gate_cases=0
for gate,suppress,old in product(range(2),range(2),range(256)):
    if gate and not suppress:continue
    m.reset();put(0xff8a40,gate);put(0xff84a2,suppress)
    for a in (0xff880c,0xff880d,0xff880e,0xff8815,0xff8816):put(a,old)
    m.run(0x23bd2)
    assert all(get(a)==0 for a in (0xff880c,0xff880d,0xff880e))
    assert get(0xff8815)==old and get(0xff8816)==old
    gate_cases+=1

# Multi-call scenarios show state/history behavior; time axis is calls, never milliseconds.
scenarios=[]
for level,temp,speed,voltage,extra in [(0,0,0,145,False),(15,0,0,145,False),(0,224,0,145,False),(15,224,170,145,False),(0,0,0,145,True)]:
    m.reset();put(0xff8a40,1)
    for a,v in [(0xff8804,level),(0xff8328,temp),(0xff832d,speed),(0xff832c,voltage)]:put(a,v)
    put(0xff96a4,(1<<23) if extra else 0,4)
    timeline=[]
    high=low=old=0
    for tick in range(1,321):
        expected=step_model(level,temp,speed,voltage,extra,high,low,old)
        m.run(0x23bd2);m.run(0x23ef2)
        for a,v in expected.items():assert get(a)==v
        high,low,old=expected[0xff8815],expected[0xff8816],expected[0xff880d]
        if tick in (1,2,10,50,100,200,320):timeline.append({'call':tick,'filtered':old,'command':get(0xff8818),'tpu_parameter':get(0xffffc4,2)})
    scenarios.append({'inputs':{'received_level':level,'temperature_raw':temp,'speed_raw':speed,'voltage_raw':voltage,'extra_request':extra},'timeline':timeline})
save('scenarios.json',scenarios)
counts={'dispatcher':1,'decode_slice':decode_cases,'decode_inhibit':256,'curve_lookup':768,'voltage_normalization':65536,'complete_demand_and_output':4096,'disabled_or_suppressed':gate_cases,'sequential_steps':1600}
save('test_results.json',{'status':'PASS','cases':counts,'total':sum(counts.values()),'rom_sha256':SHA,'emulator':'Unicorn '+h.uc.__version__+' M68020 common instruction subset','limits':['No real CAN reception or external controller simulation.','Decode tests begin after receive/DTC calls; error path not fully executed.','No TPU microcode, waveform, interrupt timing or physical units tested.','All calibration bytes are canonical, unmodified.','Voltage tests use raw FF832C, not volts.','Sequential steps are task invocations, not milliseconds.']})

marker='[BMWLAB_FAN_DEMAND_20261117]';annotations=[]
common=' Evidence: native_evidence.asm, calibration_curves.json, test_results.json; canonical ROM '+SHA+'. Offline CPU-side tests, no live CAN/TPU or waveform proof.'
def note(a,text):annotations.append({'address':f'{a:08x}','text':marker+'\n'+text+common})
note(0x351cc,'Ten-byte record index7 from35186: ID0615, callback00033CFA. Native32DBA dispatch reaches33CFA with context index7, controller slot8, record351CC and stateFF89CE. Setup32C7E encodes descriptor ID at32D4E..32D66. Wire reception is not emulated.')
note(0x33cfa,'Receiver associated with descriptor ID0615. Decode slice33D5A..33DE4: FF8804=payload[1]>>4, range0..15. Payload[1].bit0 separately controls FF846A.bit4; payload[0] low5 bits ->FF85DE, bits5/6/7 ->FF8554.bit4/FF85D0.bit7/FF85D1.bit0. FF96A4.bit30 skips decoding and preserves prior request. Error handling can return before clearing FF8804 when set_DTC returns0; not every error path forces zero.')
note(0x33dde,'Upper nibble of received local payload byte1 is stored toFF8804; clear.l/zero extension before asr4 prevents sign extension. Tested all256 byte values across four unrelated-bit patterns. This is a level0..15, not the A/C switch Boolean or a directly measured percent.')
note(0xff8804,'Received request level0..15 from handler33CFA, payload byte1 upper nibble. Producer33DDE, conditional clear33E6E; decode inhibited by FF96A4.bit30. Consumer descriptor8198 yields FF8812 thenFF8805. Physical transmitter identity and unit beyond this nibble level are not newly established.')
note(0x8198,'Curve: inputFF8804, outputFF8812; axis [0,1,2,3,5,7,9,11,13,15], data [0,97,113,128,156,187,215,251,255,255]. Caller23C16 copies result toFF8805. All256 input byte values checked against native lookup, including endpoint clamp and integer rounding.')
note(0x81b6,'Curve inputFF8328 ->FF8813 ->FF8806; contributes a second demand to max selection. Raw-byte input is not assigned degrees here. All256 input values checked against native interpolation.')
note(0x81d4,'Speed-related curve inputFF832D ->FF8814: axis[0,20,160,170], values[205,255,255,0]. Demand is multiplied by this result then shifted8: denominator256, so coefficient255 is not exactly unity. Physical speed units are not asserted by these tests.')
note(0x23bd2,'Canonical ROM85D4.bit3=1 selects interpolated branch: max(curve8198,curve81B6,optional81EA whenFF96A4.bit23), speed coefficient/256, two-state hysteresis, filtered command, voltage normalization, final bounds. 4096 complete native demand+output cases with real callees match independent model. Inactive FF8A40.bit0 or nonzeroFF84A2 clears FF880C/D/E but preserves hysteresis historyFF8815/16; 768 gate cases. Alternate bit3-clear branch not validated in this stage.')
note(0x23c96,'Ordered hysteresis on raw x=FF8809, high=FF8815, low=FF8816, band37. If x>=high: high=x, low=max(0,x-37). Then independently if x<=low: low=x, high=min(255,x+37); x=0 forces high0. Both comparisons can execute. History survives disabled/suppressed normal-demand calls.')
note(0x23d0c,'Native17E66 filter called with targetFF880A, previousFF880D, stock coefficient2. Signed step=floor((2*(target-previous)+128)/256). If step0 with unequal values, force +1/-1 toward target; otherwise add step. Sequential native cases use task-call counts only, not a physical time constant.')
note(0xff832c,'Raw voltage-normalization input read at23D30, distinct from diagnostic battery byteFF832A. Divisor is (unsigned byte+1), guaranteeing nonzero divisor. No conversion to volts is established here.')
note(0x23d1c,'For filtered byte f and raw voltage v: n=min(255,f*146//(v+1)); t=(153*n)//128; b=max(0,t-76). FF880B=b. FF880E=0 if b<3, otherwise clamp(b,29,228). All65536(f,v) pairs executed on native normalization slice; 169 distinct outputs including0, with nonzero outputs bounded29..228. Integer scaling skips32 values within those bounds; see normalization_output_domain.json. Values are raw command units, not percentage.')
note(0xff880e,'Bounded normal command from23BD2: 0 or29..228 under canonical interpolated configuration. Consumed by23EF2, subject to gate/suppression/diagnostic override. FF8818 is final staged byte exposed by DS1 as c*0.39062[%]. Raw requested levelFF8804 is several transformations upstream.')
note(0x33e6e,'Conditional reset of received requestFF8804. This address is reached after error/status handling; set_DTC returning0 at33E6A..33E6C exits before reset. Do not generalize this write to every receive error.')
save('annotations.json',{'schema':'bmwlab-fan-demand-v1','rom_sha256':SHA,'language':'68000:BE:32:CPU32_STATUS_V2','marker':marker,'annotations':annotations,'fields':[]})
save('sources.json',[{'path':str(p),'sha256':sha(p)} for p in [ROM_PATH,helper,PREV/'final/_Q28G_MC68020.bin/all_instructions.jsonl']])
if not (ROOT/'project').exists():
    save('previous_project_manifest.json',[{'path':str(p),'sha256':sha(p)} for p in (PREV/'project').rglob('*') if p.is_file()])
    shutil.copytree(PREV/'project',ROOT/'project');shutil.copytree(PREV/'final',ROOT/'baseline')
    for name in ('ApplyDiagnosticEvidence.java','ExportMasterEvidence.java','run_ghidra.ps1'):shutil.copy2(PREV/name,ROOT/name)
print('PASS',counts,'total',sum(counts.values()),'annotations',len(annotations))
