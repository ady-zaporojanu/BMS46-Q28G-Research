"""Bounded tests of Q28G integral, reference and summed heater-control terms."""
import argparse
import hashlib
import json
from itertools import product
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
def count(k):counts[k]=counts.get(k,0)+1
def s16(v):return ((v+32768)&65535)-32768
def put(m,addr,v,n=1):m.put(addr,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
def get(m,addr,n=1):return int.from_bytes(m.get(addr,n),'big',signed=n==2)
def div0(a,b):return (abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
def clamp(v,lo,hi):return min(hi,max(lo,v))
def word(a):return int.from_bytes(rom[a:a+2],'big',signed=True)
temps=(0,1,71,177,197,216,254,255)
m=h.Machine(rom)
for target,current,old,enabled,load in product(temps,temps,(-32768,-1001,-1000,-500,0,1,32767),(0,16),(0,128)):
    m.reset();m.u.reg_write(h.mc.UC_M68K_REG_A5,0xff8558)
    for ad,v,n in [(0xff855c,target,1),(0xff8316,current,1),(0xff8558,old,2),(0xff8555,enabled,1),(0xff84e5,load,1),(0xff8576,123,2)]:put(m,ad,v,n)
    m.run(0x1e9ce,0x1ea42)
    integral=clamp(s16(old+div0(rom[0x8222]*(target-current),rom[0x8228]+1)),word(0x822a),word(0x822c)) if enabled else old
    offset=(word(0x8278) if load else 0) if enabled else 123
    assert (get(m,0xff8558,2),get(m,0xff8576,2))==(integral,offset)
    count('integral_and_retained_offset')

m=h.Machine(rom)
for target,reference,enabled in product(temps,temps,(0,32)):
    m.reset();m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff8562)
    for ad,v in [(0xff855c,target),(0xff8564,reference),(0xff8555,enabled)]:put(m,ad,v)
    put(m,0xff8562,123,2);m.run(0x1ea42,0x1ea9c)
    term=clamp(s16(div0(rom[0x8223]*(target-reference),rom[0x8224])),word(0x822e),word(0x8230)) if enabled else 0
    assert get(m,0xff8562,2)==term
    count('reference_term_stock_equal_clamps')

m=h.Machine(rom)
values=(-32768,-1000,-200,0,1000,32767)
for proportional,integral,reference,offset in product(values,repeat=4):
    m.reset()
    for reg,addr,value in [('A2',0xff8556,proportional),('A5',0xff8558,integral),('A3',0xff8562,reference),('A4',0xff855a,123)]:
        m.u.reg_write(getattr(h.mc,'UC_M68K_REG_'+reg),addr);put(m,addr,value,2)
    put(m,0xff8576,offset,2);m.run(0x1ea9c,0x1ead8)
    total=clamp(s16(proportional+integral+reference+offset),word(0x8232),word(0x8234))
    assert (get(m,0xff855a,2),get(m,0xff855e))==(total,div0(total,-10))
    count('signed_word_sum_wrap_clamp_and_duty')
out={'status':'PASS','rom_sha256':SHA,'cases':counts,'total':sum(counts.values()),
     'limits':['Selected boundary states, not exhaustive RAM states.',
               'Proportional nonlinear lookup and controller mode selection are outside this test.',
               'No physical thermal response or ECU communication modeled.']}
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print('PASS',out['total'],counts)
