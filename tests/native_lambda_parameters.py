"""Q28G original lambda parameter lookup and secondary phase routines, no patched ROM."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA


def table(rom,address,dimension):
    u32=lambda p:int.from_bytes(rom[p:p+4],'big')
    if dimension==2:
        x,y,d=(u32(address+i) for i in (0,4,8));nx,ny=rom[address+12:address+14];p=address+14
        xs=list(rom[p:p+nx]);ys=list(rom[p+nx:p+nx+ny]);p+=nx+ny
        values=[list(rom[p+i*ny:p+(i+1)*ny]) for i in range(nx)]
        inputs=[x,y]
    else:
        x,d=u32(address),u32(address+4);nx=int.from_bytes(rom[address+8:address+10],'big');p=address+10
        xs=list(rom[p:p+nx]);ys=[];p+=nx;values=list(rom[p:p+nx]);inputs=[x]
    assert all(a<b for a,b in zip(xs,xs[1:])) and all(a<b for a,b in zip(ys,ys[1:]))
    return dict(descriptor=f'{address:08X}',input_addresses=[f'{i:08X}' for i in inputs],
                output_address=f'{d:08X}',x_axis=xs,y_axis=ys,values=values,
                values_full_offset=f'{p:08X}',dimensions=dimension,physical_axis_units=None)


def bracket(axis,value):
    if value<=axis[0]:return 0,0
    if value>=axis[-1]:return len(axis)-1,len(axis)-1
    for i,v in enumerate(axis):
        if value==v:return i,i
        if value<v:return i-1,i
    raise AssertionError('Invalid axis')


def linear(a,b,position,span):
    delta=(abs(b-a)*position+span//2)//span
    return a+delta if b>=a else a-delta


def lookup(t,x,y=0):
    xs,ys,v=t['x_axis'],t['y_axis'],t['values'];i,j=bracket(xs,x)
    if not ys:return v[i] if i==j else linear(v[i],v[j],x-xs[i],xs[j]-xs[i])
    k,l=bracket(ys,y)
    if i==j and k==l:return v[i][k]
    if i==j:return linear(v[i][k],v[i][l],y-ys[k],ys[l]-ys[k])
    if k==l:return linear(v[i][k],v[j][k],x-xs[i],xs[j]-xs[i])
    dx,dy=xs[j]-xs[i],ys[l]-ys[k];a,b=x-xs[i],y-ys[k]
    numerator=(v[i][k]*(dx-a)+v[j][k]*a)*(dy-b)+(v[i][l]*(dx-a)+v[j][l]*a)*b
    return (numerator+(dx*dy)//2)//(dx*dy)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    front=[table(rom,ad,d) for ad,d in [(0x91A4,2),(0x92DA,2),(0x91FE,2),(0x9258,2),(0x918E,1),(0x92C8,1)]]
    rear=[table(rom,ad,d) for ad,d in [(0x9828,2),(0x9802,2),(0x97EE,1)]]
    assert set(sum(rear[0]['values'],[]))=={0}
    m=h.Machine(rom);seen=set();counts={}
    def hook(u,pc,size,data):
        if 0x1D50A<=pc<0x1D552 or 0x2B212<=pc<0x2B2AE or 0x2AC5C<=pc<0x2ACA2:seen.add(pc)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def put(ad,v,n=1):m.put(ad,(v&((1<<(n*8))-1)).to_bytes(n,'big'))
    def get(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def compare(before):
        after=bytearray(m.get(0xFF0000,65536));before[0x9A00:0x9C04]=after[0x9A00:0x9C04]
        assert before==after,[(hex(0xFF0000+i),before[i],after[i]) for i in range(65536) if before[i]!=after[i]][:8]
        for reg in h.REGS[2:8]+h.REGS[10:14]:assert m.u.reg_read(reg)==h.REG_VALUES[h.REGS.index(reg)]
    def count(k):counts[k]=counts.get(k,0)+1
    for x,y in product(range(256),repeat=2):
        m.reset();put(0xFF8334,x);put(0xFF837C,y)
        before=bytearray(m.get(0xFF0000,65536))
        for t in front:before[int(t['output_address'],16)&65535]=lookup(t,x,y)
        m.run(0x1D50A);compare(before);count('front_all_raw_axis_pairs')
    def rear_case(x,y,z,enabled,signal,old):
        m.reset();put(0xFF8334,x);put(0xFF837C,y);put(0xFF8374,z);put(0xFF85FC,enabled)
        put(0xFF8608,signal,2);put(0xFF8610,old,2)
        put(0xFF860E,77);put(0xFF860D,33);put(0xFF8614,99);put(0xFF8612,0x1234,2)
        before=bytearray(m.get(0xFF0000,65536));before[0x860F]=lookup(rear[0],x,y)
        if enabled&1:
            threshold=lookup(rear[1],x,y);step=lookup(rear[2],z)
            high=(signal>>6)>=threshold
            candidate=old+(-step if high else step)
            updated=candidate if 0<=candidate<=65535 else old
            before[0x860E]=threshold;before[0x8614]=step;before[0x860D]=255 if high else 1
            before[0x8610:0x8612]=updated.to_bytes(2,'big')
        before[0x8612:0x8614]=b'\0\0'
        m.run(0x2B212);compare(before);count('secondary_original_body')
    for x,y in product(range(256),repeat=2):
        threshold=lookup(rear[1],x,y)
        rear_case(x,y,(x+y)&255,(x^y)&1,((threshold+((x%3)-1))<<6)&65535,(x*257+y)&65535)
    for z,enabled,old,signal in product(range(256),(0,1),(0,1,49,50,90,32768,65445,65485,65534,65535),(0,65535)):
        rear_case(50,74,z,enabled,signal,old)
    # Original helper independently checks direction mode, rejection of overflow and byte step.
    for old,mode,step in product((0,1,49,50,90,32768,65445,65485,65534,65535),
                                (0,0x3333,0x8000,0x8001,0xFEFE,0xFFFF),(0,1,50,90,255)):
        m.reset();put(h.SP+4,old,4);put(h.SP+8,mode,4);put(h.SP+12,step,4)
        candidate=old+(step if mode>32768 else -step)
        wanted=candidate if 0<=candidate<=65535 else old
        m.run(0x2AC5C);assert get(h.SP+4,4)==old
        assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&65535==wanted
        count('secondary_step_helper_boundaries')
    result=dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{pc:08X}' for pc in sorted(seen)],front_tables=front,secondary_tables=rear,stubs=[],
        findings=['Every raw pair0..255 for front inputs tested through all six original lookups.',
                  'Stock descriptor9828 scale table is all zero, so this routine writes FF8612=0 on both enabled and disabled paths.',
                  'Other secondary influences, including FF8615/FF8619, are separate and not thereby disabled.'],
        limits=['Original ROM only; nonzero values in the zero scale table were not invented or flashed.',
                'Physical axis conversions and all upstream producers are not newly established here.',
                'Synthetic RAM inputs, no hardware connection or nonvolatile write.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status='PASS',total_cases=result['total_cases'],counts=counts)))


if __name__=='__main__':main()
