"""Native registration, periodic queue and dispatch for the two Q28G lambda task groups."""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--include-trigger',action='store_true',help='Also register the20-tick overrun-trigger callback')
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);events=[];tick=0;descriptors=[]
    for ad in ((0x105D8,0x105E2,0x105F6) if a.include_trigger else (0x105D8,0x105F6)):
        descriptors.append(dict(address=f'{ad:08X}',callback=f'{int.from_bytes(rom[ad:ad+4],"big"):08X}',
            period=int.from_bytes(rom[ad+6:ad+8],'big'),phase=int.from_bytes(rom[ad+8:ad+10],'big')))
    jobs={int(d['callback'],16) for d in descriptors}
    def hook(u,pc,size,data):
        if pc not in jobs and pc!=0x107B0:return
        if pc in jobs:events.append(dict(tick=tick,callback=f'{pc:08X}'))
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        u.reg_write(h.mc.UC_M68K_REG_PC,int.from_bytes(m.get(sp,4),'big'));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    for d in descriptors:
        m.put(h.SP+4,int(d['address'],16).to_bytes(4,'big'));m.run(0x116C8)
    for tick in range(1,2001):
        m.run(0x117CC);m.run(0x1138C)
        assert int.from_bytes(m.get(0xFF822C,4),'big')==tick
    for d in descriptors:
        actual=[e['tick'] for e in events if e['callback']==d['callback']]
        assert actual==list(range(d['period']+d['phase'],2001,d['period']))
        d['dispatches']=len(actual)
    calls=[(0x10818,0x1D9CE),(0x10A58,0x2AD0A),(0x10A5E,0x2B212),(0x10A64,0x2B2AE)]
    if a.include_trigger:calls.append((0x10902,0x1C80A))
    for site,target in calls:assert rom[site:site+6]==b'\x4e\xb9'+target.to_bytes(4,'big')
    out=dict(status='PASS',firmware_sha256=SHA,ticks=2000,descriptors=descriptors,events=events,
        direct_calls=[dict(site=f'{site:08X}',target=f'{target:08X}') for site,target in calls],
        limits=['Original116C8 registration,117CC periodic loop,11300 enqueue and1138C dispatcher executed.',
                '107B0 hardware helper and registered callback bodies replaced by return-only recording hooks.',
                f'Only{len(descriptors)} descriptors registered; immediate dispatcher after each tick, no backlog/IRQ simulation.',
                'Ticks are periodic service calls, not measured seconds; call order within callbacks checked statically.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(descriptors))


if __name__=='__main__':main()
