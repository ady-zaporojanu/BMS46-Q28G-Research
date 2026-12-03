"""Q28G fan/TPU CPU-side evidence. Offline only, using existing Unicorn installation.
M68020 common-instruction execution is not a TPU/CPU32 peripheral simulation.
"""
import hashlib, importlib.util, json, random, shutil
from pathlib import Path
from itertools import product

ROOT=Path(__file__).resolve().parent
PREV=ROOT.parent/'ghidra_followup_20261117'
ROM_PATH=Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER\firmware\01119700F000Q28G_CANONICAL.bin')
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
MARKER='[BMWLAB_TPU_FAN_20261117]'
rom=ROM_PATH.read_bytes()
assert hashlib.sha256(rom).hexdigest()==SHA
def save(name,obj): (ROOT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
native={int(i['address'],16):i for i in map(json.loads,(PREV/'final/_Q28G_MC68020.bin/all_instructions.jsonl').open())}
selected={'00018f06','00018530','000185a8','000185d2','0001863a','000186a2','00018766','00023ef2','000193b2','000108c2','0002fc20'}
evidence=[i for i in native.values() if i['function'] in selected]
for i in evidence:
    a=int(i['address'],16);assert rom[a:a+i['length']]==bytes.fromhex(i['bytes'])
save('native_evidence.json',evidence)
(ROOT/'native_evidence.asm').write_text('\n'.join(f"{i['address']}  {i['bytes']:24}  {i['text']}" for i in evidence)+'\n')

helper=Path(r'D:\BMW Lab\evidence\patch_audit_20261115\audit_patch.py')
spec=importlib.util.spec_from_file_location('offline_machine',helper)
machine_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(machine_module)
Machine=machine_module.Machine; mc=machine_module.mc
machine=Machine(rom)
def write_int(a,v,n): machine.put(a,v.to_bytes(n,'big'))
def read_int(a,n): return int.from_bytes(machine.get(a,n),'big')
def preserved():
    for name in ('D2','A2','A3'):
        reg=getattr(mc,'UC_M68K_REG_'+name)
        pos=machine_module.REGS.index(reg)
        assert machine.u.reg_read(reg)==machine_module.REG_VALUES[pos]

# Run the complete channel-12 initializer, including all original helper calls.
# Its HSR request is made while priority is zero: no synthetic TPU completion needed.
init_cases=[];rng=random.Random(20261117)
for index in range(64):
    machine.reset()
    cfsr=rng.getrandbits(32);hsqr=rng.getrandbits(32)
    hsrr=rng.getrandbits(32)&~(3<<24);cpr=rng.getrandbits(32);cier=rng.getrandbits(16)
    for a,v in [(0xfffe0c,cfsr),(0xfffe14,hsqr),(0xfffe18,hsrr),(0xfffe1c,cpr)]:write_int(a,v,4)
    write_int(0xfffe0a,cier,2)
    machine.put(0xffffc0,b'\xa5'*16)
    machine.run(0x18f06)
    assert read_int(0xfffe0c,4)==(cfsr&~(15<<16))|(11<<16)
    assert read_int(0xfffe14,4)==hsqr&~(3<<24)
    assert read_int(0xfffe18,4)==hsrr|(2<<24)
    assert read_int(0xfffe1c,4)==(cpr&~(3<<24))|(3<<24)
    assert read_int(0xfffe0a,2)==cier&~(1<<12)
    assert machine.get(0xffffc0,8)==bytes.fromhex('0000000004700470')
    assert machine.get(0xffffc8,8)==b'\xa5'*8
    init_cases.append({'index':index,'cfsr0_after':f'{read_int(0xfffe0c,2):04x}','hsqr0_after':f'{read_int(0xfffe14,2):04x}','hsrr0_after':f'{read_int(0xfffe18,2):04x}','cpr0_after':f'{read_int(0xfffe1c,2):04x}','cier_after':f'{read_int(0xfffe0a,2):04x}'})

# Every possible input byte, gate, suppression and diagnostic-override combination.
# Stock ROM 81E9=0. Override input is independently varied as 255-c.
assert rom[0x81e9]==0
output_cases=[]
for gate,suppress,override,c in product(range(2),range(2),range(2),range(256)):
    machine.reset();machine.put(0xff8a40,gate);machine.put(0xff84a2,suppress)
    machine.put(0xff880e,c);machine.put(0xff8817,255-c)
    write_int(0xff885a,override*2,2)
    machine.put(0xffffc0,b'\xa5'*16)
    expected_c=(255-c if override else (0 if suppress else c)) if gate else 0
    expected_parameter=1136 if expected_c==0 else 1136*(255-expected_c)//256
    machine.run(0x23ef2);preserved()
    assert read_int(0xff8818,1)==expected_c
    assert read_int(0xffffc4,2)==expected_parameter
    assert machine.get(0xffffc0,4)==b'\xa5'*4 and machine.get(0xffffc6,10)==b'\xa5'*10
    assert bool(read_int(0xff880f,1)&1)==bool(gate and expected_c>20)
    assert read_int(0xff8817,1)==(255-c if override or not gate else 0)
    if gate and not suppress and not override:
        output_cases.append({'command':c,'parameter_ffffc4':expected_parameter,'ds1_display_percent':c*0.39062})

# Exercise the transition countdown paths with canonical calibration and real native code.
# The loop's units are calls to this task; no millisecond claim is made.
countdown_cases=0
stock_countdown_disabled=bool(rom[0x85d4]&8)
assert stock_countdown_disabled
for flag,timer in product((2,4,6),range(256)):
    machine.reset();machine.put(0xff880f,flag);machine.put(0xff8810,timer);machine.put(0xff8811,timer)
    machine.put(0xff880b,83);machine.put(0xff880e,154);machine.put(0xff880d,162);machine.put(0xff8a40,1)
    machine.run(0x23ef2)
    for bit,address in [(2,0xff8810),(4,0xff8811)]:
        assert read_int(address,1)==timer
    expires=False
    assert read_int(0xff880e,1)==(83 if expires else 154)
    assert read_int(0xff880d,1)==(83 if expires else 162)
    assert read_int(0xff880f,1)&6==(0 if expires else flag)
    countdown_cases+=1

config=int.from_bytes(rom[0x14ab0:0x14ab2],'big')
clock={'initializer':f'0x{config:04X}','stop':(config>>15)&1,'tcr1p':(config>>13)&3,'tcr2p':(config>>11)&3,'emu':(config>>10)&1,'t2cg':(config>>9)&1,'psck':(config>>6)&1}
clock['tcr1_divisor']=(4 if clock['psck'] else 32)*(1<<clock['tcr1p'])
assert config==0x4a05 and clock['tcr1_divisor']==128 and clock['emu']==0
clock['scope']='Decoded initializer under MC68336 register layout, not a live register read. Channel function timebase selection, actual oscillator/PLL rate, ROM mask and physical period are not established.'
save('clock_decode.json',clock)
save('initialization_cases.json',init_cases)
save('fan_command_transfer.json',output_cases)
save('test_results.json',{'status':'PASS','native_initializer_cases':len(init_cases),'native_output_cases':2048,'native_countdown_cases':countdown_cases,'native_instructions_in_evidence':len(evidence),'total_cases':64+2048+countdown_cases,'rom_sha256':SHA,'emulator':'Unicorn '+machine_module.uc.__version__+' M68020 common instruction subset','synthetic_service_completion':False,'limits':['MMIO represented as memory; TPU engine not executed.','HSR2 remains pending in the emulator when priority becomes 3; real hardware can consume it asynchronously.','Tests establish CPU writes, branch choices and scoped memory preservation, not PWM or physical frequency.','M68020 execution is not comprehensive CPU32 conformance.','No serial, ECU or network access by this script.']})

annotations=[]
def note(a,s):annotations.append({'address':f'{a:08x}','text':MARKER+'\n'+s})
common='Sources: native_evidence.asm, test_results.json, MC68336 manual Table 11-3 and D.8. Firmware '+SHA+'. Offline CPU-side evidence only; custom MCU mask identity and TPU microcode unconfirmed.'
note(0x18f06,'Channel 12 initialization, verified by complete native execution with original callees: priority=0; parameters +0/+2=0; +4/+6=1136; CFSR function=0xB; HSQR=0; HSR request=2; priority=3; channel interrupt disabled. CFSR0 low nibble B, HSQR0 bits9:8=0, HSRR0 bits9:8=2, CPR0 bits9:8=3, CIER bit12=0. HSR requested while priority=0; helper does not wait. Hardware can consume pending HSR after enabling priority. 64 initial-register patterns preserve unrelated channel fields. '+common)
note(0x18f36,'Calls set function(12,0xB). Standard MC68336 mask A assigns B=PMA/PMM and PWM=9; mask G assigns B=UART. Do NOT apply the standard PWM parameter layout to channel12 solely from the fan-related caller name. A custom function assignment is a hypothesis, not an identified ROM mask. '+common)
note(0xffffc0,'Channel12 parameter slot: initializer writes word0=0, word1=0, word2=1136, word3=1136. Hardware meanings remain unresolved because selected function B is not standard mask-A PWM9. '+common)
note(0xffffc4,'CPU-side fan-related parameter +4. For staged byte c=0 or inactive FF8A40.bit0, value=1136. Otherwise value=floor(1136*(255-c)/256). 2048 native gate/suppression/override cases tested. This is not the DS1 diagnostic percentage: DS1 reports c*0.39062. No confirmed high-time, period, polarity or physical duty label. '+common)
note(0xffffc6,'Channel12 parameter +6 initialized to1136 at18F26. run_EFAN23EF2 does not modify it in the scoped native tests. Separate routine2FC20 clears both +4 and +6; therefore1136 is not a global invariant. Physical period interpretation unproven. '+common)
note(0x23ef2,'Complete native CPU-side test: 2048 combinations of all input bytes, FF8A40.bit0 gate, FF84A2 suppression and FF885A.bit1 override. Another768 cases confirm that canonical ROM85D4.bit3=1 bypasses both countdown decrements; they do NOT validate execution of the alternate countdown branch. If gate clear, staged command=0 and parameter+4=1136. If gate set, diagnostic override FF8817 takes precedence over suppressed/normal demand; without override FF8817 is cleared. FF880F.bit0 is set only when gate active and staged command>20. D2,A2,A3 and untouched channel parameter bytes preserved in scoped tests. No millisecond countdown claim. '+common)
note(0x23fba,'Native shift/add/sub sequence computes exact unsigned floor(1136*(255-c)/256), c in1..255. Zero follows a separate1136 path. DS1 display scale c*0.39062 is a different layer. Boundary examples: c1->1127, c29->1002, c228->119, c255->0. '+common)
note(0x10924,'Direct call from task108C2 to23EF2, which updates the channel12 parameter and transition counters. This call site alone does not establish task period, timer tick units or PWM frequency. '+common)
note(0x14ab0,'TPUMCR initializer4A05 under documented MC68336 layout: STOP0, TCR1P2, TCR2P1, EMU0, T2CG1, PSCK0, IARB5. TCR1 divisor=32*4=128 relative to system clock. EMU0 selects normal ROM operation for this write, not TPU emulation RAM. No absolute time/frequency without actual clock configuration and channel microcode/timebase. '+common)
note(0x193c4,'Copies ROM14AB0 onward to TPU register block. TPUMCR4A05 gives conditional TCR1=fsys/128 under MC68336 layout; this is initialization evidence, not a readback or proof of fan timebase. '+common)
note(0x2fc9e,'Alternate routine2FC20 clears channel12 parameter+4 here and +6 at2FCA4. Both values are not invariant across operating paths. The surrounding routine changes priorities/host sequences and requests service; no physical interpretation assigned. '+common)
save('annotations.json',{'schema':'bmwlab-tpu-fan-v1','rom_sha256':SHA,'language':'68000:BE:32:CPU32_STATUS_V2','marker':MARKER,'annotations':annotations,'fields':[]})
save('sources.json',[{'path':str(p),'sha256':digest(p)} for p in [ROM_PATH,helper,PREV/'final/_Q28G_MC68020.bin/all_instructions.jsonl',Path(r'D:\BMW Lab\evidence\parts_photos_20261117\datasheets\MC68336_376_manual.pdf')]])
print('PASS: 2880 native cases; 11 annotations ready; no ECU access.')

if not (ROOT/'project').exists():
    project=PREV/'project'
    save('previous_project_manifest.json',[{'path':str(p),'sha256':digest(p)} for p in project.rglob('*') if p.is_file()])
    shutil.copytree(project,ROOT/'project')
    shutil.copytree(PREV/'final',ROOT/'baseline')
    for name in ['ApplyDiagnosticEvidence.java','ExportMasterEvidence.java','run_ghidra.ps1']:
        shutil.copy2(PREV/name,ROOT/name)
