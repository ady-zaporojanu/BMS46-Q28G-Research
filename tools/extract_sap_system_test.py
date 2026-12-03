"""Extract unchanged Q28G system-test dispatch, callbacks and initialization dependencies."""
import argparse,hashlib,json
from pathlib import Path
SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES={f'{x:08x}' for x in (0x252da,0x2537c,0x2541e,0x25068,0x250ae,0x250cc,0x2d936,0x2c118,0x15abc,0x15a42,0x190b6,0x18c22,0x18530,0x185a8,0x1863a)}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('snapshot','output'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();rom=(a.snapshot/'rom_readback.bin').read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(l) for l in (a.snapshot/f).read_text().splitlines()]
    ins=[r for r in rows('instructions.jsonl') if r['function'] in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    tables=[]
    for ad,width in ((0x99e2,2),(0x98da,2),(0x9904,2),(0x9996,1),(0x99a8,1),(0x9984,1),(0x9950,2),(0x996a,2)):
        read=lambda p,n:int.from_bytes(rom[p:p+n],'big')
        n=read(ad+8,2);axis=[read(ad+10+i*width,width) for i in range(n)];vals=[read(ad+10+(n+i)*width,width) for i in range(n)]
        assert all(x<=y for x,y in zip(axis,axis[1:]))
        if len(set(axis))!=len(axis):assert ad==0x99e2 and len(set(axis))==len(set(vals))==1
        tables.append(dict(descriptor=f'{ad:08x}',width=width,input=read(ad,4),output=read(ad+4,4),axis=axis,values=vals,bytes=rom[ad:ad+10+2*n*width].hex()))
    out=dict(firmware_sha256=SHA,instructions=ins,tables=tables,functions=[r for r in rows('functions.jsonl') if r['address'] in ENTRIES],records={f'{x:08x}':rom[x:x+6].hex() for x in (0x150d2,0x150d8,0x150de)},gate85d4=rom[0x85d4])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode());print('Instructions:',len(ins),'tables:',len(tables));print(json.dumps(tables,indent=2))
if __name__=='__main__':main()
