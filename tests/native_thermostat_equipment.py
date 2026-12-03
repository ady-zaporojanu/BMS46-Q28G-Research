"""Offline Q28G equipment latch and periodic scheduler tests; no ECU connection."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

if not __debug__:
    raise RuntimeError('Assertions must remain enabled')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
rom=a.rom.read_bytes()
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(rom)==262144 and hashlib.sha256(rom).hexdigest()==SHA
counts={}
def count(name):counts[name]=counts.get(name,0)+1
def put(m,addr,value,size=1):m.put(addr,value.to_bytes(size,'big'))
def get(m,addr,size=1):return int.from_bytes(m.get(addr,size),'big')

# Separate translation caches per slice avoid overlapping-stop TB reuse.
decode=h.Machine(rom);latch=h.Machine(rom);target=h.Machine(rom)
for byte0,prior,enabled in product(range(256),(0,1,0xa4,0xa5),(0,1)):
    decode.reset();decode.put(0xff9000,bytes([byte0,0,0,0,0,0,0,0]))
    decode.u.reg_write(h.mc.UC_M68K_REG_A3,0xff9000)
    decode.u.reg_write(h.mc.UC_M68K_REG_A5,0xff9000)
    decode.put(0xff85d1,0xa4)
    decode.run(0x33d5a,0x33de4)
    incoming=get(decode,0xff85d1)
    assert incoming==(0xa4 | (byte0>>7))
    latch.reset();latch.put(0xff85d1,incoming);latch.put(0xff8a40,enabled)
    latch.put(0xff9805,prior);latch.run(0x23ed0,0x23eec)
    learned=prior | int(bool(enabled and byte0&128))
    assert get(latch,0xff9805)==learned
    target.reset();target.put(0xff9805,learned);target.put(0xff8554,3)
    target.run(0x1ebb8)
    assert get(target,0xff855c)==(177 if learned&1 else 197)
    count('icl615_byte0_bit7_to_latched_equipment_to_target')

m=h.Machine(rom)
for prior,request in product(range(256),(0,1,2,3)):
    m.reset();m.put(0xff9805,prior)
    m.u.reg_write(h.mc.UC_M68K_REG_D3,request)
    m.run(0x2de58,0x2de64)
    assert get(m,0xff9805)==(0 if request&1 else prior)
    count('equipment_reset_request_bit0')

m=h.Machine(rom)
for equipment,other in product(range(256),(0,0x7f)):
    m.reset();m.put(0xff9805,equipment);put(m,0xff9000,0xff9100,4)
    m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff9000)
    m.u.reg_write(h.mc.UC_M68K_REG_D2,other)
    m.run(0x24db0,0x24dc4)
    assert get(m,0xff9107)==(other | (128 if equipment&1 else 0))
    count('equipment_to_status_digital_response7_bit7')

# Execute unchanged periodic registration and timer loop. Abstract the queue enqueue
# and interrupt-mask helper ONLY; callbacks, preemption, latency and PIT hardware
# are not simulated. Enqueue timestamps are scheduler ticks, not wall-clock times.
m=h.Machine(rom);events=[]
def substitute_calls(u,address,size,user):
    if address not in (0x107b0,0x11300):return
    sp=u.reg_read(h.mc.UC_M68K_REG_A7)
    if address==0x11300:
        events.append({'tick':get(m,0xff822c,4),'descriptor':hex(get(m,sp+4,4))})
    ret=get(m,sp,4)
    u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    u.reg_write(h.mc.UC_M68K_REG_PC,ret)
m.u.hook_add(h.uc.UC_HOOK_CODE,substitute_calls)
for desc in (0x105d8,0x10600):
    put(m,h.SP+4,desc,4)
    m.run(0x116c8)
    count('native_periodic_registration')
for tick in range(1,3001):
    m.run(0x117cc)
    assert get(m,0xff822c,4)==tick
    count('native_scheduler_tick')
for desc,period,phase in [(0x105d8,10,5),(0x10600,977,8)]:
    actual=[e['tick'] for e in events if e['descriptor']==hex(desc)]
    expected=list(range(period+phase,3001,period))
    assert actual==expected,(hex(desc),actual[:10],expected[:10])
    count('periodic_enqueue_timeline')
assert hashlib.sha256(bytes(m.u.mem_read(0,len(rom)))).hexdigest()==SHA
out={'schema':'bms46-thermostat-equipment-native-v1','status':'PASS',
     'rom_sha256':SHA,'cases':counts,'total':sum(counts.values()),
     'scheduler_enqueues':events,
     'limits':['Bounded unchanged M68020 instruction execution, not full CPU32 emulation.',
               'Scheduler queue enqueue and interrupt-mask helper substituted, explicitly.',
               'No callbacks dispatched by scheduler test; no physical clock or latency measured.',
               'No ECU communication, firmware write or calibration modification.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],'cases',counts)
