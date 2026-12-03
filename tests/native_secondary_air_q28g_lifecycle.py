"""Q28G-only SAP electrical decoding, initialization, RAM clearing and restore paths.

No ECU I/O. Firmware remains read-only. Scoped interception is reported per case.
Synthetic retained records are not proof of real flash persistence.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import native_machine as h

if not __debug__:
    raise RuntimeError('Assertions required')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
rom=a.rom.read_bytes()
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(rom)==262144 and hashlib.sha256(rom).hexdigest()==SHA
counts={}
findings={}

def put(m,addr,value,width=1):
    m.put(addr,value.to_bytes(width,'big'))

def get(m,addr,width=1):
    return int.from_bytes(m.get(addr,width),'big')

def count(name):
    counts[name]=counts.get(name,0)+1

def return_from_hook(m,value=0):
    sp=m.u.reg_read(h.mc.UC_M68K_REG_A7)
    ret=get(m,sp,4)
    m.u.reg_write(h.mc.UC_M68K_REG_D0,value)
    m.u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.reg_write(h.mc.UC_M68K_REG_PC,ret)

def run_long(m,start,end=h.STOP,budget=250000):
    m.u.reg_write(h.mc.UC_M68K_REG_A7,h.SP)
    put(m,h.SP,h.STOP,4)
    m.u.emu_start(start,end,count=budget)
    assert m.u.reg_read(h.mc.UC_M68K_REG_PC)==end,hex(m.u.reg_read(h.mc.UC_M68K_REG_PC))

# Electrical-decode slice, after driver collection/preprocessing. Real DTC storage
# is intercepted here: these assertions identify calls and their source fields.
e=h.Machine(rom)
dtc=[]
def capture_dtc(u,addr,size,user):
    if addr==0x254ce:
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        dtc.append(tuple(get(e,sp+i,4)&255 for i in (4,8,12)))
        return_from_hook(e)
e.u.hook_add(h.uc.UC_HOOK_CODE,capture_dtc)
for raw,changed,valve_prior,pump_prior in itertools.product(range(256),range(4),range(2),range(2)):
    e.reset();dtc.clear()
    put(e,0xff88b9,raw)
    put(e,0xff88c6,changed)
    put(e,0xff963d,valve_prior<<5)
    put(e,0xff963e,pump_prior<<5)
    e.run(0x282ba,0x283c2)
    expected=[]
    inv=(~raw)&255
    for index,field,flag,prior in [(0x31,(inv>>4)&3,1,valve_prior),(0x32,inv&3,2,pump_prior)]:
        if field:
            expected.append((index,{1:1,2:4,3:2}[field],1))
        elif changed&flag and prior:
            expected.append((index,0,1))
    assert dtc==expected,(raw,changed,valve_prior,pump_prior,dtc,expected)
    count('electrical_decode_slice_all_raw_flags')

# Asynchronous driver callback transfers output-change history; it does not
# measure a pump. Incoming flags are consumed and the polling phase advances.
c=h.Machine(rom)
for flags in range(256):
    c.reset()
    put(c,0xff88c2,flags)
    put(c,0xff88c0,0xa55a,2)
    put(c,0xff8294,0x1200,2)
    put(c,0xff88c8,0x00f0,2)
    put(c,0xff88ca,254)
    c.run(0x287a2)
    assert get(c,0xff88c6)==flags and get(c,0xff88c2)==0
    assert get(c,0xff88c4,2)==0xa55a and get(c,0xff88c0,2)==15
    assert get(c,0xff88c8,2)==0x12f0 and get(c,0xff8294,2)==0
    assert get(c,0xff88ca)==3
    count('driver_callback_consumes_change_flags')

# Real interpolation in the SAP initializer for every coolant BYTE with aligned
# word input. Low eight bits of the word are explicitly zero in this grid.
cal=h.Machine(rom)
cal.u.mem_map(0xfe6000,0x1000)
pump=[]
cap_hits=[]
def cal_hook(u,addr,size,user):
    if addr==0x190b6:
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        pump.append(get(cal,sp+4,4)&255)
        return_from_hook(cal)
    elif addr==0x2c3fe:
        cap_hits.append(True)
cal.u.hook_add(h.uc.UC_HOOK_CODE,cal_hook)
profiles=[]
for coolant in range(256):
    cal.reset();pump.clear();cap_hits.clear()
    put(cal,0xff830a,coolant<<8,2)
    put(cal,0xff8316,coolant)
    put(cal,0xff8926,0xff)
    put(cal,0xff8927,0xff)
    put(cal,0xff8929,1);put(cal,0xff892a,1)
    cal.run(0x2c118)
    assert pump==[0]
    assert get(cal,0xff8926)==0x80 and get(cal,0xff8927)==0xfe
    assert get(cal,0xff8928)==128 and get(cal,0xff891c,2)==0
    assert get(cal,0xff8929)==get(cal,0xff892a)==0
    assert get(cal,0xff89a6)&1 and get(cal,0xfe60ef)&1
    target,up,down=[get(cal,x) for x in (0xff8930,0xff8931,0xff8932)]
    assert 0<=target<=143 and 15<=up<=255 and 26<=down<=255
    profile={'coolant_byte':coolant,'target':target,'up_step':up,'down_step':down,
             'max_elapsed':get(cal,0xff891e,2),'start_delay':get(cal,0xff8924,2),
             'up_time':get(cal,0xff892c,2),'down_time':get(cal,0xff892e,2)}
    count('initializer_real_tables_all_coolant_bytes')
    # Isolate ramp convergence. Hold active flags and the up window; this is not
    # a complete physical engine trajectory or elapsed-time schedule.
    put(cal,0xff8926,0x48)
    put(cal,0xff892c,0,2);put(cal,0xff892e,65535,2);put(cal,0xff8254,0,2)
    for step in range(1000):
        before=(get(cal,0xff891c,2),get(cal,0xff8928))
        cal.run(0x2c336)
        after=(get(cal,0xff891c,2),get(cal,0xff8928))
        count('initialized_ramp_up_steps')
        if after==before:
            break
    else:
        raise AssertionError('Ramp failed to converge')
    assert after[1]==max(128,target)
    assert not cap_hits
    profile['peak_factor']=after[1];profile['peak_accumulator']=after[0]
    put(cal,0xff8254,65535,2)
    for step in range(1000):
        cal.run(0x2c336)
        count('initialized_ramp_down_steps')
        if get(cal,0xff891c,2)==0:
            break
    else:
        raise AssertionError('Ramp down failed to converge')
    assert get(cal,0xff8928)==128
    assert not cap_hits
    profiles.append(profile)
findings['coolant_profiles']=profiles
findings['cap_branch_reached_from_tested_initializations']=False

# Native application entry RAM-clear slice. It clears through FF98FC inclusive;
# the retained record loader later repopulates selected regions.
boot=h.Machine(rom)
for seed in (0,0x55,0xaa,0xff):
    boot.reset()
    boot.put(0xff8000,bytes([seed])*0x1900)
    run_long(boot,0x10550,0x1057c)
    assert boot.get(0xff8000,0x18fd)==bytes(0x18fd)
    assert boot.get(0xff98fd,3)==bytes([seed])*3
    count('native_application_ram_clear_bounds')

# Real initializer defines generic retained blocks. SAP working state is outside
# them, but diagnostic score and readiness history fall inside two blocks.
nv=h.Machine(rom)
nv.run(0x2f820)
blocks=[(get(nv,ptr,4),get(nv,ptr+4,2)) for ptr in (0xff8a54,0xff8a5a,0xff8a60,0xff8a66)]
assert blocks==[(0xff95f0,0x1a),(0xff960c,0x196),(0xff97a4,0xa8),(0xff984c,0x18)]
findings['retained_blocks']=[{'start':f'{start:08X}','length':length,'end':f'{start+length-1:08X}'} for start,length in blocks]
count('retained_block_descriptor_initialization')

# Native CRC + native restore function, using synthetic discovered-bank records.
# Discovery and unrelated identity interpretation are intercepted; no flash write.
banks=3
def nv_hook(u,addr,size,user):
    if addr==0x2e8c0:
        put(nv,0xff8a76,0xff4000,4)
        put(nv,0xff8a7a,0xff4100,4)
        return_from_hook(nv,banks)
    elif addr==0x2da24:
        return_from_hook(nv)
nv.u.hook_add(h.uc.UC_HOOK_CODE,nv_hook)
for banks,bad_primary in itertools.product((1,2,3),(False,True)):
    if banks!=3 and bad_primary:
        continue  # Invalid single-bank fallbacks are not modeled by these cases.
    nv.reset()
    payloads={}
    for bank_id in range(2):
        table=0xff4000+bank_id*0x100
        for slot,(destination,length) in enumerate(blocks):
            header=0xff4200+bank_id*0x100+slot*0x10
            source=0xff5000+bank_id*0x1000+slot*0x200
            payload=bytes((i*17+slot*31+bank_id*73)&255 for i in range(length))
            payloads[(bank_id,slot)]=payload
            nv.put(source,payload)
            put(nv,table+8+slot*4,header,4)
            put(nv,header+4,source,4)
            put(nv,h.SP+4,source,4);put(nv,h.SP+8,source+length-1,4);put(nv,h.SP+12,0,4)
            run_long(nv,0x1478a)
            crc=nv.u.reg_read(h.mc.UC_M68K_REG_D0)&65535
            put(nv,header+2,crc^(1 if bad_primary and bank_id==0 and slot>0 else 0),2)
    nv.put(0xff891c,bytes([0xa5])*0x40)
    run_long(nv,0x2e116)
    selected=1 if banks==2 or bad_primary else 0
    for slot in (1,2,3):
        destination,length=blocks[slot]
        restored=nv.get(destination,length)
        expected=payloads[(selected,slot)]
        # When the primary block is invalid but the backup succeeds, this
        # routine also increments a general recovery counter at FF9863.
        if slot==3 and bad_primary:
            expected=expected[:-1]+bytes([min(255,expected[-1]+1)])
        assert restored==expected,(banks,bad_primary,slot)
    assert nv.get(0xff891c,0x40)==bytes([0xa5])*0x40
    count('native_retained_record_restore_with_real_crc')

# Native retained-record writer with the final programming callback captured.
# ROM is never written. Discovery/setup and storage-state classification are
# explicit substitutions; headers, CRCs and source-payload selection execute.
w=h.Machine(rom)
writes=[]
def writer_hook(u,addr,size,user):
    if addr==0x2f94c:
        put(w,0xff8a9a,0x14010,4)
        return_from_hook(w)
    elif addr==0x2f988:
        return_from_hook(w)
    elif addr in (0x2e8c0,0x2f8da):
        return_from_hook(w,0x0c)
    elif addr in (0x254ce,0x259ee):
        return_from_hook(w)
    elif addr==0x14010:
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        operation,destination,source,length,status=[get(w,sp+i,4) for i in (4,8,12,16,20)]
        writes.append({'operation':operation,'destination':destination,'source':source,
                       'bytes':w.get(source,length).hex()})
        put(w,status,0,2)
        return_from_hook(w)
w.u.hook_add(h.uc.UC_HOOK_CODE,writer_hook)
for seed in (0,0x55,0xaa,0xff):
    w.reset();writes.clear()
    for start,length in blocks:w.put(start,bytes([seed])*length)
    run_long(w,0x2eee8)
    for start,length in blocks:
        matches=[r for r in writes if r['source']==start and len(bytes.fromhex(r['bytes']))==length]
        assert len(matches)==1,(seed,hex(start),matches)
        assert matches[0]['operation']==2
        assert matches[0]['bytes']==(bytes([seed])*length).hex()
    assert any(r['source']==0xff960c and r['destination']==0x4042 for r in writes)
    assert any(r['source']==0xff97a4 and r['destination']==0x41e0 for r in writes)
    count('native_retained_record_writer_capture')
findings['writer_capture_last_case']=writes

# Literal sweep found a valid but unreferenced 28-byte monitor-snapshot candidate
# at2ABCC. Prove only its isolated semantics, not that normal execution reaches it.
candidate=h.Machine(rom)
for other_completion,sap_completion in itertools.product(range(256),repeat=2):
    candidate.reset()
    put(candidate,0xff891a,0xff)
    put(candidate,0xff85eb,other_completion);put(candidate,0xff85ef,sap_completion)
    put(candidate,0xff85ec,0xaa);put(candidate,0xff85f0,0x55)
    put(candidate,0xff980e,0x69);put(candidate,0xff9820,2)
    candidate.run(0x2abcc)
    assert get(candidate,0xff891a)==0
    assert get(candidate,0xff85ec)==other_completion
    assert get(candidate,0xff85f0)==sap_completion
    assert get(candidate,0xff980e)==0x69 and get(candidate,0xff9820)==2
    count('unreferenced_snapshot_candidate_all_completion_bytes')

assert a.rom.read_bytes()==rom
result={'status':'PASS','canonical_rom_sha256':SHA,'cases':counts,'total':sum(counts.values()),'findings':findings,
        'limits':['No ECU I/O; synthetic RAM and intercepted DTC storage in electrical slice.',
                  'Initializer uses real table helpers but intercepts pump wrapper; ramp flags/time window held explicitly.',
                  'Restore uses real CRC/copy paths; bank discovery and unrelated identity decode substituted.',
                  'No actual flash programming, brownout, power-cycle endurance or complete firmware execution.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('PASS',result['total'],'Q28G SAP lifecycle cases/steps')
