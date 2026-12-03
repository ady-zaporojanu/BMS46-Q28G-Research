"""Link Q28G FF84E5.bit7 to the BMS46DS1 overrun-cut diagnostic result."""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','best2','integration','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    best=json.loads(a.best2.read_text());old=json.loads(a.integration.read_text())
    assert best['source_sha256']==old['source_prg_sha256']=='fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990'
    bits=next(t for t in best['tables'] if t['name']=='BITS')
    row=next(r for r in bits['values'] if r[0]=='STAT_SCHUB');assert row==['STAT_SCHUB','0','0x20','0x20']
    job=next(j for j in best['jobs'] if j['name']=='STATUS_DIGITAL')
    result=next(r for r in job['results'] if r['name']=='STAT_SCHUBAB_EIN')
    instr=next(j['instructions'] for j in old['best2_instructions'] if j['job']=='STATUS_DIGITAL')
    selected=[r for r in instr if 0x17D2C<=r['offset']<=0x17D4E or 0x1822A<=r['offset']<=0x18301 or 0x1A36F<=r['offset']<=0x1A38D]
    by={r['offset']:r for r in instr}
    assert by[0x17D3A]['operands']==['L0','#$3.L'] and by[0x17D41]['operands']==['L1','#$5.L']
    assert by[0x17D48]['operands']==['S4','S1[L0]L1']
    assert by[0x182FB]['operands']==['S0[#$A]','B0']
    assert by[0x1A372]['operands']==['I0','S0[#$A]']
    assert by[0x1A38D]['operands']==['"STAT_SCHUBAB_EIN"','I0']
    assert rom[0x24BBA:0x24BC2]==bytes.fromhex('0839000700ff84e5')
    m=h.Machine(rom);tx=[]
    def put(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        if pc!=0x373B8:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7);tx.append([get(sp+4,4),get(sp+8,4)])
        u.reg_write(h.mc.UC_M68K_REG_D0,0xFF9200);u.reg_write(h.mc.UC_M68K_REG_PC,get(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook);cases=0;samples=[]
    for flags in range(256):
        for neighbors in (0,1,127,255):
            m.reset();tx.clear()
            put(0xFF8998,0xFF9100,4);put(0xFF899C,0xFF9200,4);put(0xFF9103,4)
            put(0xFF84E5,flags)
            for ad in (0xFF8A40,0xFF84A2,0xFF8498,0xFF8534,0xFF853C,0xFF84F6):put(ad,neighbors)
            m.run(0x24830)
            byte=get(0xFF9203);decoded=int((byte&32)==32)
            assert decoded==int(bool(flags&128)),(flags,neighbors,byte)
            if flags in (0,127,128,255):samples.append(dict(flags=flags,neighbors=neighbors,response_byte3=byte,STAT_SCHUBAB_EIN=decoded))
            cases+=1
    out=dict(status='PASS',firmware_sha256=SHA,cases=cases,prg_sha256=best['source_sha256'],
        source_hashes=dict(best2=hashlib.sha256(a.best2.read_bytes()).hexdigest(),integration=hashlib.sha256(a.integration.read_bytes()).hexdigest()),
        table_row=row,job_result=result,bytecode_evidence=selected,samples=samples,
        chain='FF84E5.bit7 -> response byte3.bit5 -> S4[0]&0x20 -> S0[0xA] -> STAT_SCHUBAB_EIN',
        limits=['Original full24830 digital-response builder; final serial TX substituted if invoked.',
                'PRG mapping inspected from parsed bytecode and tables, not executed by an EDIABAS VM.',
                'Diagnostic label means overrun fuel cut; software state is not proof of physical injector output.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',cases,'full response cases; overrun-cut status link confirmed')


if __name__=='__main__':main()
