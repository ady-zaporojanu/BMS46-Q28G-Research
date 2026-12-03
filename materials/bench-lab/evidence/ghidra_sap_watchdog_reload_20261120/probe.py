import sys
from pathlib import Path
sys.path.insert(0,r'D:\BMW Lab\github\BMS46-Q28G-Research-upload\tests')
import native_machine as h
rom=Path(r'D:\BMW Lab\github\BMS46-Q28G-Research-upload\materials\library\firmware\d3c3abb52362_01119700F000Q28G_CANONICAL.bin').read_bytes()
m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
def p(a,v,n=1):m.put(a,v.to_bytes(n,'big'))
def g(a,n=1):return int.from_bytes(m.get(a,n),'big')
seen=[]
def hook(u,pc,size,data):
 seen.append(pc)
 if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
for flags,capture,ticks,prior in [(128,0,100,0),(160,0,100,99),(176,1000,100,0),(240,1000,100,0),(176,65536,100,0)]:
 m.reset();seen.clear();p(0xff833b,flags);p(0xffff0a,capture&65535,2);p(0xffff08,capture>>16,2);p(0xff822c,ticks,4);p(0xff8366,prior,4)
 try:
  m.run(0x1b3e6)
  print('PASS',flags,capture,'timer',g(0xff8360),'period',g(0xff8362,4),'flags',g(0xff833b),'calls',len(seen))
 except Exception as ex:print('FAIL',flags,capture,ex,[hex(x) for x in seen[-12:]])
print('Threshold85C3',rom[0x85c3])
for voltage in [0,rom[0x85c3],rom[0x85c3]+1,255]:
 m.reset();seen.clear();p(0xff96a8,16,4);p(0xff980c,128);p(0xfff3d2,voltage<<8,2)
 try:
  m.run(0x1a820)
  print('CH0 PASS',voltage,'flags',g(0xff833b),'timer',g(0xff8360),'resets',seen.count(0x1bc48),'calls',len(seen))
 except Exception as ex:print('CH0 FAIL',voltage,ex,[hex(x) for x in seen[-12:]])
