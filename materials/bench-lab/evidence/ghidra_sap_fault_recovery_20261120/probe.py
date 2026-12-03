import sys
from pathlib import Path
sys.path.insert(0,r'D:\BMW Lab\github\BMS46-Q28G-Research-upload\tests')
import native_machine as h
r=Path(r'D:\BMW Lab\github\BMS46-Q28G-Research-upload')
m=h.Machine((r/'materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin').read_bytes());m.u.mem_map(0xfe6000,4096)
def p(a,v,n=1):m.put(a,v.to_bytes(n,'big'))
def g(a,n=1):return int.from_bytes(m.get(a,n),'big')
trace=[]
def hook(u,pc,size,data):
 trace.append(pc)
 if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
for ign in [0,1]:
 m.reset();trace.clear()
 for ad,v,n in [(0xff8a40,ign,1),(0xff980c,128,1),(0xfff3d2,64<<8,2),(0xff8276,96,2),(0xff8344,4,1),(0xfffe1c,4,4)]:p(ad,v,n)
 try:
  m.run(0x1a820)
  print('PASS',ign,'faultmask',hex(g(0xff96a8,4)),'flags',hex(g(0xff833b)),'timer',g(0xff8360),'dtc',hex(g(0xff9630)),'counter',g(0xff8886),'secondentry',0x1a976 in trace,'resets',trace.count(0x1bc48))
 except Exception as ex:print('FAIL',ign,ex,[hex(x) for x in trace[-15:]])
