"""Bounded execution of unchanged Q28G thermostat/VMAX instructions, entirely offline."""
import argparse
import hashlib
from itertools import product
import json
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
m=h.Machine(rom)
# Only a passive byte store for output writes, not an external-chip simulation.
m.u.mem_map(0xfe6000,0x1000)
counts={}
def put(addr,v,n=1):m.put(addr,v.to_bytes(n,'big'))
def get(addr,n=1):return int.from_bytes(m.get(addr,n),'big')
def count(name):counts[name]=counts.get(name,0)+1
def reset():
    m.reset();put(0xff8322,100);put(0xff8316,180);put(0xff8334,50)

# Native speed-limiter slice, before RPM/peripheral processing. Unrelated flag bits retained.
for speed,old,load,old_f7 in product(range(256),(0,4,8,12),(63,64,65,255),(0,255)):
    reset()
    m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff84ed)
    m.u.reg_write(h.mc.UC_M68K_REG_A4,0xff84f0)
    m.u.reg_write(h.mc.UC_M68K_REG_A5,0xff84f6)
    m.u.reg_write(h.mc.UC_M68K_REG_D6,load)
    flags=old|0xa1
    for addr,v in [(0xff832d,speed),(0xff84ed,flags),(0xff84f7,old_f7),
                   (0xff84e3,64),(0xff84e4,91),(0xff84f0,0),(0xff84f1,50)]:put(addr,v)
    m.run(0x1c838,0x1c936)
    expected_flags=flags; expected_f7=old_f7
    if speed<202:expected_flags&=~12;expected_f7&=~8
    elif speed<205:expected_flags&=~8
    elif speed>208:expected_flags|=12;expected_f7|=8
    elif speed>205 and load>64:expected_flags|=4;expected_f7|=8
    expected_factor=128 if not expected_flags&4 else 0 if expected_flags&8 else 91
    assert (get(0xff84ed),get(0xff84f7),get(0xff84ef))==(expected_flags,expected_f7,expected_factor),(speed,old,load)
    count('vmax_speed_flags_and_factor')

# Complete thermostat-request routine including native lookup, with other requests neutral.
for speed,prior in product(range(256),(0,2)):
    reset();put(0xff832d,speed);put(0xff8554,prior)
    m.run(0x1ee0e)
    expected=2 if speed>=186 else 0 if speed<183 else prior
    assert get(0xff8554)&2==expected,(speed,prior,get(0xff8554))
    if expected:assert get(0xff8554)&1
    count('thermostat_speed_hysteresis')

# Exact table lookup: no inferred throttle-angle units needed for comparison.
axis=list(rom[0x826a:0x8270]); values=list(rom[0x8270:0x8276])
def threshold(rpm):
    if rpm<=axis[0]:return values[0]
    if rpm>=axis[-1]:return values[-1]
    i=max(i for i in range(len(axis)-1) if axis[i]<=rpm)
    span=axis[i+1]-axis[i];delta=values[i+1]-values[i]
    step=(span//2+(rpm-axis[i])*abs(delta))//span
    return values[i]+(step if delta>=0 else -step)

# Compare both WOT entry and the lower release boundary; pending counter carries history.
for rpm,throttle,old,timer in product((0,18,34,50,70,90,117,122,128,255),range(256),(0,0x20,0x40),(0,11)):
    reset();put(0xff8334,rpm);put(0xff848e,throttle);put(0xff8554,old);put(0xff8573,timer)
    t=threshold(rpm); expected=old;counter=timer
    if throttle<(t*115)//128:
        expected&=~0x60;counter=max(0,counter-1)
    elif not expected&0x40:
        if throttle>=t:expected|=0x20
        if expected&0x20:
            counter=(counter+1)&255
            if counter>=12:counter=0;expected=(expected&~0x20)|0x40
    m.run(0x1ee0e)
    assert get(0xff8572)==t
    assert (get(0xff8554)&0x60,get(0xff8573))==(expected&0x60,counter),(rpm,throttle,old,timer)
    count('thermostat_rpm_throttle_qualification')

timelines=[]
for fault_address,fault_mask in [(0xff96a4,1<<19),(0xff96a8,2)]:
    for flag in (0,4):
        reset();put(fault_address,fault_mask,4);put(0xff8498,flag)
        states=[]
        for call in range(1,14):
            m.run(0x1ee0e);states.append({'call':call,'flags':get(0xff8554),'counter':get(0xff8573)})
            assert bool(get(0xff8554)&0x40)==bool(flag and call>=12)
            count('thermostat_alternative_wot_status_path')
        timelines.append({'fault_address':hex(fault_address),'fault_mask':fault_mask,'wot_flag':flag,'states':states})

# Native request-bit slices isolate the branch conditions from the ambient inhibit.
for start,end,address,mask,high,hysteresis in [(0x1eefe,0x1ef34,0xff8322,4,144,7),
                                            (0x1ef34,0x1ef6a,0xff8328,8,254,1)]:
    # A fresh translation cache isolates this stop boundary from earlier full-function runs.
    m=h.Machine(rom);m.u.mem_map(0xfe6000,0x1000)
    for value,prior in product(range(256),(0,mask)):
        reset();m.u.reg_write(h.mc.UC_M68K_REG_A2,0xff8554);put(address,value);put(0xff8554,prior)
        m.run(start,end)
        expected=mask if value>=high else 0 if value<high-hysteresis else prior
        assert get(0xff8554)&mask==expected
        count('thermostat_other_temperature_request_slices')

m=h.Machine(rom);m.u.mem_map(0xfe6000,0x1000)
for iat,prior in product(range(256),(0,0x80)):
    reset();put(0xff8322,iat);put(0xff8555,prior)
    # No stack operations in this bounded ambient gate.
    m.run(0x1ee2a,0x1ee68)
    expected=0 if iat>91 else 0x80 if iat<=71 else prior
    assert get(0xff8555)&0x80==expected
    count('thermostat_low_ambient_hysteresis')

for coolant,prior in product(range(256),(0,0x40)):
    reset();put(0xff8316,coolant);put(0xff8555,prior)
    m.run(0x1ee0e)
    expected=0 if coolant<214 else 0x40 if coolant>=216 else prior
    assert get(0xff8555)&0x40==expected
    count('thermostat_high_coolant_hysteresis')

# Prove the XDF's two historical Bit0 captions are reversed relative to native selection.
for flags,mode,high,old_target in product(range(256),(0,1),(0,0x40),(0,123,255)):
    reset();put(0xff8554,flags);put(0xff9805,mode);put(0xff8555,high);put(0xff855c,old_target)
    m.run(0x1ebb8)
    expected=old_target
    if flags&1:
        if high:expected=216
        elif flags&0x5e:expected=177 if mode else 197
    assert get(0xff855c)==expected,(flags,mode,high,old_target)
    count('thermostat_target_selection')

# Scheduler output routine. The MMIO byte is a passive store; physical polarity/frequency not tested.
for duty in range(101):
    reset();put(0xff8a40,1);put(0xff855e,duty);put(0xff89a6,0xa5)
    asserted=0
    for tick in range(100):
        m.run(0x1eaea)
        assert get(0xff8574)==duty
        assert get(0xfe60ef)==get(0xff89a6)
        assert get(0xff89a6)&0xfd==0xa5
        asserted+=bool(get(0xff89a6)&2)
        count('thermostat_output_pwm_ticks')
    assert get(0xff855d)==0 and asserted==duty,(duty,asserted)

for feature,suppress,override,duty in product((0,1),(0,1),(0,0x80),(0,25,100)):
    reset();put(0xff8a40,feature);put(0xff84a2,suppress);put(0xff885a,override,2)
    put(0xff855e,25);put(0xff855f,duty);put(0xff8574,77);put(0xff89a6,0xff)
    m.run(0x1eaea)
    if not feature:
        assert get(0xff8574)==77 and get(0xff89a6)&2==0  # telemetry retained on disabled path
    else:
        expected=duty if override else 0 if suppress else 25
        assert get(0xff8574)==expected
        assert bool(get(0xff89a6)&2)==bool(expected)
    count('thermostat_output_gating_and_override')

# Previously missing function: DS2 actuator ID 0x4C, record 10 in a six-byte table.
assert rom[0x150a8:0x150ae]==bytes.fromhex('4c000001f0ca')
assert 0x1506c+10*6==0x150a8
for command,previous in product(range(256),(0,0xffff)):
    reset();put(h.SP+4,command,4);put(0xff885a,previous,2)
    m.run(0x1f0ca)
    assert get(0xff855f)==command*100//255,(command,get(0xff855f))
    assert get(0xff885a,2)==previous|0x80
    assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==0
    count('thermostat_diagnostic_actuator_conversion')

for command in range(256):
    reset();put(0xff8a40,1);put(0xff8998,0xff9000,4);put(0xff899c,0xff9100,4)
    m.put(0xff9000,bytes([0x12,7,0x0c,0x4c,command,1,0]))
    m.run(0x25106)
    assert get(0xff855f)==command*100//255
    assert get(0xff885a,2)&0x80
    assert m.get(0xff9102,3)==bytes([0xa0,0x4c,0])
    count('thermostat_native_actuator_dispatch')

result={'status':'PASS','rom_sha256':SHA,'emulator':'Unicorn '+h.uc.__version__+' M68020 common subset',
        'cases':counts,'total':sum(counts.values()),'wot_table':{'descriptor':'0x8260','rpm_axis_raw':axis,'throttle_threshold_raw':values},
        'alternative_wot_timelines':timelines,
        'limits':['Canonical ROM bytes unmodified; no ECU, serial or EDIABAS access.',
                  'M68020 common-subset execution, not full CPU32/peripheral validation.',
                  'Thermostat output register is passive memory; no physical pin, polarity or frequency proof.',
                  'Qualification/release timings are calls, not seconds.',
                  'VMAX tests stop at 0x1C936, before the remaining RPM/DFCO paths.',
                  'Thermostat controller arithmetic at 0x1E934 and adaptive state at 0x1ECB8 are not exhaustively modeled.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('PASS thermostat/VMAX native cases:',result['total'])
