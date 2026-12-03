"""Q28G SAP driver transaction setup, receive/callback and report preprocessing.

Real instructions and helpers; passive QSPI register memory and explicitly invoked
completion handler. No actual interrupt, peripheral, pump or ECU connection.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import native_machine as h

if not __debug__:raise RuntimeError('Assertions required')
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();rom=a.rom.read_bytes()
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
assert len(rom)==262144 and hashlib.sha256(rom).hexdigest()==SHA
counts={}
def put(m,addr,value,width=1):m.put(addr,value.to_bytes(width,'big'))
def get(m,addr,width=1):return int.from_bytes(m.get(addr,width),'big')
def count(name):counts[name]=counts.get(name,0)+1

m=h.Machine(rom)
for position,value in itertools.product(range(8),range(256)):
    m.reset()
    put(m,0xff88c2,0xa5)
    m.run(0x287dc)  # Native prepare, queue/launch and QSPI transfer setup.
    assert get(m,0xff82da,4)==0xff88dc
    assert m.get(0xff88dc,12)==bytes.fromhex('000151aa000150e4000287a2')
    assert get(m,0xff88e8)&0x80
    assert get(m,0xff82de)&0x80 and get(m,0xff82e4)&0x40
    assert m.get(0xfffc18,6)==bytes.fromhex('a02081018700')
    for slot in range(8):assert get(m,0xfffd20+slot*2,2)==rom[0xabff+slot]
    expected=[0x30+i for i in range(8)];expected[position]=value
    for slot,low in enumerate(expected):put(m,0xfffd00+slot*2,((255-value)<<8)|low,2)
    m.run(0x21614)  # Simulate notification that hardware completed receiving.
    assert m.get(0xff88b4,8)==bytes(expected)
    assert get(m,0xff88c6)==0xa5 and get(m,0xff88c2)==0
    assert get(m,0xff88ca)==5
    assert get(m,0xff88e8)&1 and not get(m,0xff82de)&0x80
    count('real_qspi_setup_receive_all_byte_values_per_slot')

# Preprocessing slice: shift the collected words and apply two-bit transition
# correction to each field of the 32-bit driver status word.
s=h.Machine(rom)
for field,previous,current in itertools.product(range(16),range(4),range(4)):
    s.reset();shift=field*2
    desired=current<<shift;old=previous<<shift
    put(s,0xff88b4,0xa55a,2)
    put(s,0xff88b6,desired>>1,4)
    put(s,0xff88ba,0x8000 if desired&1 else 0,2)
    put(s,0xff88d8,old,4)
    s.run(0x27d0c,0x27d78)
    expected=(3 if previous==0 and current==1 else current)<<shift
    assert get(s,0xff88b6,4)==expected
    assert get(s,0xff88d8,4)==expected
    assert get(s,0xff88b4,2)==0x4ab4
    assert get(s,0xff88ba,2)==0
    count('all_two_bit_fields_previous_and_current_values')

# Native transaction submission when already busy: a request is queued rather
# than overwriting the active descriptor; saturation reports failure.
q=h.Machine(rom)
for occupied in range(7):
    q.reset()
    put(q,0xff82de,0x80)
    put(q,0xff82e3,occupied)
    for slot in range(occupied):
        put(q,0xff82e6+slot*6,0xff7000+slot*16,4)
    q.run(0x287dc)
    result=q.u.reg_read(h.mc.UC_M68K_REG_D0)
    if occupied<6:
        assert result==0
        assert get(q,0xff82e6+occupied*6,4)==0xff88dc
        assert get(q,0xff82e6+occupied*6+4)==0x7e
        assert get(q,0xff82e3)==occupied+1
    else:
        assert result==0xffffffff and get(q,0xff82e0)&0x80
        assert get(q,0xff82e2)==1
    assert get(q,0xff82da,4)==0
    count('busy_transaction_queue_and_full_queue')

assert a.rom.read_bytes()==rom
out={'status':'PASS','canonical_rom_sha256':SHA,'cases':counts,'total':sum(counts.values()),
     'findings':{'receive_count':8,'receive_destination':'00FF88B4','completion_callback':'000287A2',
                 'format':'low byte of each QSPI receive word',
                 'transition_filter':'For each two-bit field: previous 0 and current 1 becomes 3; otherwise current is retained.',
                 'queue_capacity':6},
     'limits':['Receive handler explicitly called with synthetic register data; actual interrupt and SPI hardware not modeled.',
               'Status preprocessing and decoder tests are separate slices; no physical fault classification claim.',
               'No ECU communication, ROM modification or flash write.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],'Q28G driver cases')
