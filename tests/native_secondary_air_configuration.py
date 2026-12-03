"""Counterfactual SAP configuration research in memory only; no BIN export or ECU I/O."""
import argparse,hashlib,json
from pathlib import Path
import native_machine as h

if not __debug__:raise RuntimeError('Assertions required')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();original=a.rom.read_bytes()
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(original)==262144 and hashlib.sha256(original).hexdigest()==SHA
assert original[0x98da:0x98e4].hex()=='00ff830a00ff891e0008'
assert original[0x9904:0x990e].hex()=='00ff830a00ff89240008'
counts={};findings={};calls=[]
def put(m,addr,v,n=1):m.put(addr,v.to_bytes(n,'big'))
def get(m,addr,n=1):return int.from_bytes(m.get(addr,n),'big')
def count(name):counts[name]=counts.get(name,0)+1
def make(kind):
    image=bytearray(original)
    if kind=='shared_feature_off':image[0x85d4]&=~16
    if kind=='zero_max_duration':image[0x98f4:0x9904]=bytes(16)
    if kind=='monitor_gate_off':image[0x85d7]=0
    m=h.Machine(bytes(image));m.u.mem_map(0xfe6000,0x1000)
    def hook(u,addr,size,user):
        if addr!=0x190b6:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append(get(m,sp+4,4)&255)
        ret=get(m,sp,4);u.reg_write(h.mc.UC_M68K_REG_D0,0)
        u.reg_write(h.mc.UC_M68K_REG_A7,sp+4);u.reg_write(h.mc.UC_M68K_REG_PC,ret)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    return m
def initialize(m,temp):
    m.reset();calls.clear();put(m,0xff830a,temp,2);m.run(0x2c118)
    assert calls==[0]
    calls.clear()

for kind in ['stock','shared_feature_off','zero_max_duration','monitor_gate_off']:
    m=make(kind);initialize(m,0x5000)
    put(m,0xff8254,1000,2);m.run(0x2b9b6)
    expected={'stock':[255],'shared_feature_off':[],'zero_max_duration':[0],'monitor_gate_off':[255]}[kind]
    assert calls==expected,(kind,calls)
    findings[kind]={'normal_pump_commands':list(calls),'reason':get(m,0xff8936)}
    count('normal_activation_counterexample')
    initialize(m,0x5000);put(m,0xff892a,1);put(m,0xff8929,1)
    m.run(0x2b9b6)
    assert calls==([] if kind=='shared_feature_off' else [255])
    findings[kind]['system_test_pump_commands']=list(calls)
    count('system_test_override')
    initialize(m,0x5000);put(m,h.SP+4,255,4);m.run(0x2c29e)
    assert calls==[255] and m.u.reg_read(h.mc.UC_M68K_REG_D0)==0
    findings[kind]['diagnostic_pump_start_accepted']=True
    count('direct_diagnostic_override')
    initialize(m,0x5000);put(m,0xff87e7,1);put(m,h.SP+4,255,4)
    m.run(0x2a1d4)
    ret=m.u.reg_read(h.mc.UC_M68K_REG_D0)
    assert ret==(1 if kind=='shared_feature_off' else 0)
    assert get(m,0xfff434,2)==(0 if kind=='shared_feature_off' else 3120)
    findings[kind]['postcat_heater_callback_return']=ret
    count('postcat_heater_collateral_effect')

# Include all byte-grid coolant words and all knots +/-1 for both runtime tables.
temps=set(range(0,65536,256))|{65535}
for axis in (0x98e4,0x990e):
    for i in range(8):
        value=int.from_bytes(original[axis+i*2:axis+i*2+2],'big')
        temps.update(v for v in (value-1,value,value+1) if 0<=v<=65535)
m=make('zero_max_duration')
for temp in sorted(temps):
    initialize(m,temp);assert get(m,0xff891e,2)==0
    start=get(m,0xff8924,2)
    for elapsed in sorted({0,1,100,1000,65535,start,min(start+1,65535),max(0,start-1)}):
        initialize(m,temp);put(m,0xff8254,elapsed,2);m.run(0x2b9b6)
        assert 255 not in calls,(temp,elapsed,calls)
        assert get(m,0xff89a6)&1 and not get(m,0xff8926)&0x40
        count('zero_duration_cold_initialized_temp_time_boundary')
fault_counterexamples=[]
for flag in (1<<17,1<<18):
    initialize(m,0x5000);put(m,0xff8254,1000,2);put(m,0xff96a8,flag,4)
    sequence=[]
    for step,expected in enumerate(([0,255],[0])):
        calls.clear();m.run(0x2b9b6)
        assert calls==expected,(flag,step,calls)
        sequence.append(list(calls));count('zero_duration_error_state_restart_counterexample')
    fault_counterexamples.append({'ff96a8_mask':hex(flag),'pump_commands_by_handler_call':sequence})
assert a.rom.read_bytes()==original
out={'status':'PASS','canonical_rom_sha256':SHA,'cases':counts,'total':sum(counts.values()),
     'temperature_inputs':len(temps),'counterexamples':findings,
     'zero_duration_error_state_counterexamples':fault_counterexamples,
     'limits':['Synthetic alternative ROM images exist only in emulator memory; never exported.',
               'TPU wrapper190B6 substituted by argument capture; no physical outputs.',
               'Temperature/time coverage is a boundary grid, not every possible ECU state.',
               'Normal cases begin from initializer2C118; no complete boot, history or long-duration vehicle simulation.',
               'Readiness, checksum acceptance, physical performance and all diagnostic side effects remain unverified.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],'cases;',len(temps),'temperature inputs')
