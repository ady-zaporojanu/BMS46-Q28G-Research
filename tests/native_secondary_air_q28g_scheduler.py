"""Native periodic countdown, enqueue and dispatch; timer IRQ and jobs substituted."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
import native_machine as h

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes()
    sha='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    assert hashlib.sha256(rom).hexdigest()==sha
    m=h.Machine(rom);events=[];tick=0
    descriptors=[0x105e2,0x105ec,0x105f6,0x10600]
    jobs={int.from_bytes(rom[d:d+4],'big'):int.from_bytes(rom[d+6:d+8],'big') for d in descriptors}
    for i,d in enumerate(descriptors):m.put(0xff81e4+i*6,d.to_bytes(4,'big')+rom[d+6:d+8])
    def hook(u,pc,size,data):
        if pc not in jobs and pc!=0x107b0:return
        if pc in jobs:events.append({'tick':tick,'callback':f'{pc:08X}'})
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        u.reg_write(h.mc.UC_M68K_REG_PC,int.from_bytes(m.get(sp,4),'big'))
        u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    for tick in range(1,1001):
        m.run(0x117cc)
        m.run(0x1138c)
    counts=Counter(e['callback'] for e in events)
    assert counts=={f'{pc:08X}':1000//period for pc,period in jobs.items()}
    for pc,period in jobs.items():
        assert [e['tick'] for e in events if e['callback']==f'{pc:08X}']==list(range(period,1001,period))
    result={'canonical_sha256':sha,'ticks':1000,'dispatch_counts':counts,'events':events,
            'limits':['117CC,11300,1138C execute original instructions; 107B0 hardware housekeeping and callback bodies are substituted.',
                      'Timer interrupt exception entry/RTE is not emulated. Timing is measured in calls to the periodic service, not milliseconds.',
                      'Four real descriptors are seeded; tests do not establish behavior with every other scheduled engine job or IRQ interleaving.']}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(counts))
if __name__=='__main__':main()
