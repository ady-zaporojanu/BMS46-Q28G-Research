"""Native request-table dispatch, eligibility gates and argument forwarding; callbacks intercepted."""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes()
    sha='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    assert hashlib.sha256(rom).hexdigest()==sha
    routes=[(0x25106,0x150ba,0x2c29e,4),(0x25106,0x150c0,0x2c21a,4),
            (0x252da,0x150d2,0x25068,3),(0x2537c,0x150d8,0x250ae,3),(0x2541e,0x150de,0x250cc,4)]
    m=h.Machine(rom);seen=[];callbacks={r[2] for r in routes}
    def intercept(u,pc,size,data):
        if pc not in callbacks:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        seen.append((pc,int.from_bytes(m.get(sp+4,4),'big')&255))
        u.reg_write(h.mc.UC_M68K_REG_D0,0x5a)
        u.reg_write(h.mc.UC_M68K_REG_PC,int.from_bytes(m.get(sp,4),'big'))
        u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,intercept)
    results=[]
    for entry,record,callback,response_offset in routes:
        assert int.from_bytes(rom[record+2:record+6],'big')==callback
        cases=0
        for flag in (0,1):
            for override in (0,0x40):
                for value in range(256):
                    m.reset();seen.clear()
                    m.put(0xff8998,(0xff9000).to_bytes(4,'big'))
                    m.put(0xff899c,(0xff9100).to_bytes(4,'big'))
                    m.put(0xff9003,rom[record]);m.put(0xff9004,value)
                    m.put(0xff8a40,flag);m.put(0xff885a,override.to_bytes(2,'big'))
                    m.run(entry)
                    eligible=flag==1 and override==0
                    assert seen==([(callback,value)] if eligible else [])
                    # Ineligible read-result returns status4 in response byte3 and clears byte4.
                    if entry==0x2541e:
                        assert m.get(0xff9103,2)==bytes([rom[record] if eligible else 4,0])
                    else:assert m.get(0xff9100+response_offset)[0]==(0x5a if eligible else 4), (entry,flag,override,value)
                    assert int.from_bytes(m.get(0xff8858,2),'big')==(30 if eligible else 0)
                    cases+=1
        results.append({'dispatcher':f'{entry:08X}','record':f'{record:08X}',
                        'selector':f'{rom[record]:02X}','callback':f'{callback:08X}','cases':cases})
    result={'canonical_sha256':sha,'cases':sum(r['cases'] for r in results),'routes':results,
            'limits':['Dispatchers execute canonical instructions; SAP callback bodies return a marker and are not executed here.',
                      'All256 argument bytes and all4 combinations of 8A40.bit0/885A.bit6 tested for each selected route.',
                      'This establishes internal request dispatch, not end-to-end serial/DS2 transport or physical actuation.']}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
