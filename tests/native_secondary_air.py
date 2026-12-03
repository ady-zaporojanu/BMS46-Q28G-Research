"""Unchanged Q28G secondary-air diagnostic callbacks, entirely offline."""
import argparse, hashlib, json
from itertools import product
from pathlib import Path
import native_machine as h

if not __debug__:raise RuntimeError('Assertions required')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();rom=a.rom.read_bytes()
sha='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(rom)==262144 and hashlib.sha256(rom).hexdigest()==sha
assert rom[0x150ba:0x150c6].hex()=='58000002c29e74000002c21a'
assert rom[0xaa15] and rom[0xaa16]
counts={}
def put(m,addr,v,n=1):m.put(addr,v.to_bytes(n,'big'))
def get(m,addr,n=1):return int.from_bytes(m.get(addr,n),'big')
m=h.Machine(rom);m.u.mem_map(0xfe6000,0x1000)
calls=[]
def substitute_tpu_command(u,address,size,user):
    if address!=0x190b6:return
    sp=u.reg_read(h.mc.UC_M68K_REG_A7)
    calls.append(get(m,sp+4,4)&255)
    ret=get(m,sp,4)
    u.reg_write(h.mc.UC_M68K_REG_D0,0)
    u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    u.reg_write(h.mc.UC_M68K_REG_PC,ret)
m.u.hook_add(h.uc.UC_HOOK_CODE,substitute_tpu_command)
for callback,command,old,equal in product((0x2c29e,0x2c21a),range(256),(0xa4,0xa5),(False,True)):
    m.reset();calls.clear()
    put(m,h.SP+4,command,4)
    put(m,0xff89a6,old);put(m,0xff88c2,0x10)
    put(m,0xff8926,0x21);put(m,0xff885a,0x20,2)
    put(m,0xffffe4,123,2);put(m,0xffffe6,123 if equal else 456,2)
    put(m,0xfe60ef,0x5a)
    m.run(callback)
    valid=command in (0,255)
    assert m.u.reg_read(h.mc.UC_M68K_REG_D0)==(0 if valid else 2)
    assert get(m,0xff8926)==0xa1 # also set before rejecting intermediate commands
    mask=0x400 if callback==0x2c29e else 0x800
    assert get(m,0xff885a,2)==(0x20|(mask if valid else 0))
    if callback==0x2c29e:
        assert calls==([command] if valid else [])
        changed=valid and (equal if command==255 else not equal)
        assert get(m,0xff88c2)==(0x10|(2 if changed else 0))
        assert get(m,0xff89a6)==old and get(m,0xfe60ef)==0x5a
    else:
        assert calls==[]
        state=(old&~1 if command==255 else old|1) if valid else old
        changed=valid and state!=old
        assert get(m,0xff88c2)==(0x10|int(changed))
        assert get(m,0xff89a6)==state
        assert get(m,0xfe60ef)==(state if valid else 0x5a)
    key='pump_callback' if callback==0x2c29e else 'valve_callback'
    counts[key]=counts.get(key,0)+1
assert hashlib.sha256(bytes(m.u.mem_read(0,len(rom)))).hexdigest()==sha
out={'status':'PASS','rom_sha256':sha,'cases':counts,'total':sum(counts.values()),
     'limits':['Stock ROM only; calibration gates remain unchanged.',
               'Pump low-level TPU call190B6 intercepted and recorded, not executed.',
               'Valve FE60EF write uses passive mapped memory, not hardware.',
               'No physical pump/valve, diagnostic transport, state machine or permanent-disable validation.',
               'No vehicle interface was opened.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],counts)
