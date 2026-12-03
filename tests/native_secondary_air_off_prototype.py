"""Validate an in-memory SAP-off code prototype. Does NOT create a flashable BIN."""
import argparse,hashlib,json,random
from itertools import product
from pathlib import Path
import native_machine as h

if not __debug__:raise RuntimeError('Assertions required')
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();original=a.rom.read_bytes()
manifest=json.loads((ROOT/'research/secondary-air/off-prototype-manifest.json').read_text())
assert len(original)==manifest['canonical_size']
assert hashlib.sha256(original).hexdigest()==manifest['canonical_rom_sha256']
candidate=bytearray(original);declared=set()
for e in manifest['entries']:
    addr=int(e['address'],16);old=bytes.fromhex(e['expected']);new=bytes.fromhex(e['replacement'])
    assert len(old)==len(new) and original[addr:addr+len(old)]==old
    assert not declared.intersection(range(addr,addr+len(old)))
    declared.update(range(addr,addr+len(old)));candidate[addr:addr+len(old)]=new
assert all(i in declared for i,(x,y) in enumerate(zip(original,candidate)) if x!=y)
assert candidate[0x8000:0x10000]==original[0x8000:0x10000] # entire calibration region preserved
restored=bytearray(candidate)
for e in manifest['entries']:
    addr=int(e['address'],16);old=bytes.fromhex(e['expected']);restored[addr:addr+len(old)]=old
assert restored==original
counts={};calls={}
def put(m,addr,v,n=1):m.put(addr,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
def get(m,addr,n=1):return int.from_bytes(m.get(addr,n),'big')
def count(name):counts[name]=counts.get(name,0)+1
def make(image):
    m=h.Machine(bytes(image));m.u.mem_map(0xfe6000,0x1000);calls[m]=[]
    def hook(u,addr,size,user):
        if addr!=0x190b6:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        calls[m].append(get(m,sp+4,4)&255)
        ret=get(m,sp,4);u.reg_write(h.mc.UC_M68K_REG_D0,0)
        u.reg_write(h.mc.UC_M68K_REG_A7,sp+4);u.reg_write(h.mc.UC_M68K_REG_PC,ret)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    return m
m=make(candidate);gold=make(original)
for flags,mode,inhibit,fault,temp,override in product((0,1,32,64,128,255),(0,16),(0,64),(0,0x20000,0x40000,0xffffffff),(0,0x5000,0xffff),(0,0x400,0x800,0xc00)):
    state=[(0xff8926,flags,1),(0xff84a2,mode,1),(0xff8276,inhibit,2),(0xff96a8,fault,4),
           (0xff830a,temp,2),(0xff885a,override,2),(0xff892a,1,1),(0xff8929,1,1),
           (0xff89a6,0xa4,1),(0xff8928,200,1),(0xff891c,0x7700,2),(0xff8934,100,2)]
    for machine,entry in [(m,0x2b9b6),(gold,0x2c118)]:
        machine.reset();calls[machine].clear()
        for addr,value,n in state:put(machine,addr,value,n)
        machine.run(entry)
    assert calls[m]==calls[gold]==[0]
    assert m.get(0xff0000,65536)==gold.get(0xff0000,65536)
    assert m.get(0xfe6000,4096)==gold.get(0xfe6000,4096)
    assert not get(m,0xff8926)&0x7f and get(m,0xff8928)==128
    assert get(m,0xff8929)==get(m,0xff892a)==get(m,0xff891c,2)==0
    assert get(m,0xff89a6)&1 and get(m,0xfe60ef)&1
    count('automatic_entry_matches_native_off_initializer')

# All byte requests, including Start, cannot invoke either actuator callback.
for entry,command in product((0x2c29e,0x2c21a,0x25068),range(256)):
    m.reset();calls[m].clear();put(m,h.SP+4,command,4)
    put(m,0xff89a6,0xa5);put(m,0xfe60ef,0xa5)
    before=m.get(0xff8000,0x1900)
    m.run(entry)
    assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==1 and calls[m]==[]
    assert m.get(0xff8000,0x1900)==before and get(m,0xfe60ef)==0xa5
    count('actuator_and_system_test_requests_unavailable')

# Exercise the real actuator table and dispatcher, not just direct function calls.
for selector,command in product((0x58,0x74),range(256)):
    m.reset();calls[m].clear();put(m,0xff8a40,1)
    put(m,0xff8998,0xff9000,4);put(m,0xff899c,0xff9100,4)
    m.put(0xff9000,bytes([0x12,7,0x0c,selector,command,1,0]))
    m.run(0x25106)
    assert m.get(0xff9102,3)==bytes([0xa0,selector,1])
    assert calls[m]==[] and get(m,0xff885a,2)==0
    count('native_dispatcher_reports_sap_unavailable')

# Neighbor thermostat actuator must retain its native dispatch behavior.
for command in range(256):
    for machine in (m,gold):
        machine.reset();put(machine,0xff8a40,1)
        put(machine,0xff8998,0xff9000,4);put(machine,0xff899c,0xff9100,4)
        machine.put(0xff9000,bytes([0x12,7,0x0c,0x4c,command,1,0]))
        machine.run(0x25106)
    assert m.get(0xff9102,3)==gold.get(0xff9102,3)==bytes([0xa0,0x4c,0])
    assert get(m,0xff855f)==get(gold,0xff855f)==command*100//255
    count('thermostat_dispatch_retains_stock_behavior')

# Shared calibration and rear oxygen-sensor heater code are unchanged; execute it.
for command,permission in product(range(256),(0,1)):
    for machine in (m,gold):
        machine.reset();put(machine,h.SP+4,command,4);put(machine,0xff87e7,permission)
        machine.run(0x2a1d4)
    assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==gold.u.reg_read(h.mc.UC_M68K_REG_D0)
    assert m.get(0xff0000,65536)==gold.get(0xff0000,65536)
    count('postcat_heater_behavior_matches_stock')

# Stateful attempts across periodic calls; error flags and system-test requests recur.
m.reset();rng=random.Random(460019)
for tick in range(1000):
    calls[m].clear()
    put(m,0xff830a,rng.randrange(65536),2)
    put(m,0xff96a8,rng.choice((0,0x20000,0x40000,0xffffffff)),4)
    put(m,0xff8929,rng.randrange(2));put(m,0xff892a,rng.randrange(2))
    put(m,h.SP+4,255,4);m.run(rng.choice((0x2c29e,0x2c21a,0x25068)))
    m.run(0x2b9b6);m.run(0x2c336)
    assert calls[m]==[0] and get(m,0xff8928)==128 and not get(m,0xff8926)&0x7f
    count('stateful_repeated_start_attempts')
assert a.rom.read_bytes()==original
out={'status':'PASS','readiness':'EMULATOR_ONLY_NOT_FLASH_READY','canonical_rom_sha256':hashlib.sha256(original).hexdigest(),
     'candidate_memory_sha256':hashlib.sha256(candidate).hexdigest(),'cases':counts,'total':sum(counts.values()),
     'manifest_span_bytes':len(declared),'actual_differing_bytes':sum(x!=y for x,y in zip(original,candidate)),
     'restoration_to_original_verified':True,'calibration_region_unchanged':True,
     'limits':['Pump TPU wrapper substituted to capture commands, not physical hardware execution.',
               'Native off initializer runs every task invocation; runtime cost and interrupt races not measured.',
               'Does not simulate complete ECU boot, all interrupt contexts or every indirect caller.',
               'DTC/readiness behavior and checksum acceptance not validated; fault and monitor code not disabled.',
               'No patched BIN created, no ECU connection or flash performed.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],'cases',counts)
