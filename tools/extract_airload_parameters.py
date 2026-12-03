"""Extract exact Q28G calibration-loader and stopped-sensor evidence from a saved snapshot."""
import argparse
import hashlib
import json
from pathlib import Path

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
SPECS=[(0x9048,1,1),(0x8FCE,2,1),(0x910E,1,1),(0x8F94,1,2),
       (0x8F62,1,2),(0x912C,2,1),(0x9036,1,1),(0x8FB8,1,1)]

def table(rom,ad,dim,width):
    u=lambda p,n:int.from_bytes(rom[p:p+n],'big')
    inputs=[u(ad+4*i,4) for i in range(dim)];out=u(ad+4*dim,4)
    if dim==2:nx,ny=rom[ad+12:ad+14];p=ad+14
    else:nx=u(ad+8,2);ny=0;p=ad+10
    xs=[u(p+i*width,width) for i in range(nx)];p+=nx*width
    ys=[u(p+i*width,width) for i in range(ny)];p+=ny*width
    if dim==2:values=[list(rom[p+i*ny:p+(i+1)*ny]) for i in range(nx)]
    else:values=[u(p+i*width,width) for i in range(nx)]
    assert all(a<b for a,b in zip(xs,xs[1:])) and all(a<b for a,b in zip(ys,ys[1:]))
    return dict(descriptor=f'{ad:08X}',dimensions=dim,width=width,input_addresses=[f'{v:08X}' for v in inputs],
                output_address=f'{out:08X}',x_axis=xs,y_axis=ys,values=values,values_address=f'{p:08X}')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    funcs={'0001d388','0001d3e8','00015a42','00015abc','0001557e'}
    ins=[r for r in rows('instructions.jsonl') if r['function'] in funcs]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    refs=[r for r in rows('all_references.jsonl') if r['to'] in funcs or r['to']=='00ff848e']
    result=dict(firmware_sha256=SHA,instructions=ins,references=refs,tables=[table(rom,*s) for s in SPECS],
        stopped_thresholds={f'{p:08X}':int.from_bytes(rom[p:p+2],'big') for p in (0x9128,0x912A)},
        limits=['Direct references are not exhaustive alias analysis. Earlier boot code reuses these RAM addresses.',
                'FF848E has a direct writer in182C8; its complete producer and physical scale are not validated here.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for t in result['tables']:print(t['descriptor'],t['input_addresses'],'->',t['output_address'],t['x_axis'],t['y_axis'],t['values'])

if __name__=='__main__':main()
