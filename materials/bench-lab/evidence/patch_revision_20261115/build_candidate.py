"""Build an OFFLINE-ONLY Q28G experiment from the exact saved logical read.
Does not communicate with an ECU. Output is deliberately not approved for flashing.
"""
from pathlib import Path
import json, hashlib, sys

BASE=Path(__file__).resolve().parent
AUDIT=BASE.parent/'patch_audit_20261115'
sys.path.insert(0,str(AUDIT/'deps'))
from capstone import Cs,CS_ARCH_M68K,CS_MODE_BIG_ENDIAN,CS_MODE_M68K_020
CAP=Path(r'D:\BMW Lab\reads\WBA00000000000001_BMS46_20261115_134500_342_951d1518_full_logical.bin')
EXPECTED='79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5'
STOCK=Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER\firmware\01119700F000Q28G_CANONICAL.bin')
OUTPUT=BASE/'Q28G_R1_OFFLINE_ONLY_NOT_FOR_FLASH.bin'
FACTOR=0x2DF16
RESTORE=0x2DF42
STATE=0x2E020
TIMING=0x2E09A


class Asm:
    def __init__(self,base):self.base=base;self.b=bytearray();self.labels={};self.fixups=[]
    def emit(self,h):self.b.extend(bytes.fromhex(h))
    def label(self,name):self.labels[name]=self.base+len(self.b)
    def branch(self,opcode,label):
        self.fixups.append((len(self.b),label));self.b.extend([opcode,0])
    def call(self,address):self.b.extend(b'\x4e\xb9'+address.to_bytes(4,'big'))
    def jump(self,address):self.b.extend(b'\x4e\xf9'+address.to_bytes(4,'big'))
    def done(self):
        for i,name in self.fixups:
            delta=self.labels[name]-(self.base+i+2)
            assert -128<=delta<=127 and delta!=0
            self.b[i+1]=delta&255
        return bytes(self.b)


def crc(data):
    c=0
    for b in data:
        c^=b
        for _ in range(8):c=(c>>1)^(0xA001 if c&1 else 0)
    return c


def assemble():
    # No persistent override of FF84E8. Wrapper still updates the A/C state and
    # then invokes exactly the original continuation, preserving its call frame.
    wrapper=Asm(0x2DF0A);wrapper.call(STATE);wrapper.jump(0x21114)
    factor=Asm(FACTOR)
    factor.emit('10 38 84 e8')  # D0 byte only; preserve upper bits for original reason helpers
    for bit,address in [(0,0x83D8),(7,0x84E5),(4,0x84E5),(0,0x8498)]:
        factor.emit(f'08 38 00 {bit:02x} {address:04x}')
        factor.branch(0x67,'return')
    factor.emit('10 3c 00 04')
    factor.label('return');factor.emit('4a 00 4e 75') # TST supplies original test's Z
    factor_code=factor.done();assert len(factor_code)==44
    restore=Asm(RESTORE)
    restore.emit('08 38 00 06 83 d8');restore.branch(0x67,'stock')
    restore.emit('11 f8 83 db 84 18') # previous original common advance
    restore.label('stock');restore.call(0x17314);restore.emit('4e 75')
    assert len(restore.done())==22
    body=wrapper.done()+factor_code+restore.done()
    assert len(body)==78
    body+=bytes.fromhex('4e71')*4

    # D8 bit7=initialized, bit6=baseline valid, bit0=ACTIVE. DB is original
    # advance history. D9 bit6 and DA retain their prior A/C/timer meanings.
    state=Asm(STATE)
    state.emit('08 38 00 07 83 d8');state.branch(0x66,'ready')
    state.emit('08 f8 00 07 83 d8 11 f8 85 db 83 d9');state.branch(0x60,'end')
    state.label('ready');state.emit('08 38 00 06 85 db');state.branch(0x67,'low')
    state.emit('08 38 00 06 83 d9');state.branch(0x66,'wait')
    state.emit('08 f8 00 06 83 d9');state.branch(0x60,'edge')
    state.label('low');state.emit('08 38 00 06 83 d9');state.branch(0x67,'wait')
    state.emit('08 b8 00 06 83 d9')
    state.label('edge');state.emit('4a 38 83 da');state.branch(0x67,'arm')
    state.emit('08 78 00 00 83 d8 42 38 83 da');state.branch(0x60,'end')
    state.label('arm');state.emit('11 fc 00 3c 83 da');state.branch(0x60,'end')
    state.label('wait');state.emit('4a 38 83 da');state.branch(0x67,'end')
    state.emit('53 38 83 da')
    state.label('end');state.emit('4e 75')
    state_code=state.done();assert len(state_code)==98
    state_code+=bytes.fromhex('4e71')

    timing=Asm(TIMING)
    timing.emit('11 d5 83 db 08 f8 00 06 83 d8') # save stock history; mark valid
    for bit,address in [(0,0x83D8),(7,0x84E5),(0,0x8498)]:
        timing.emit(f'08 38 00 {bit:02x} {address:04x}');timing.branch(0x67,'stock_load')
    timing.call(FACTOR);timing.emit('4a 00');timing.branch(0x67,'stock_load')
    timing.emit('1a bc 00 06') # common request before cylinder calculations/clamps
    timing.label('stock_load');timing.emit('7c 00 1c 15 70 00 4e 75')
    timing_code=timing.done();assert len(timing_code)==56
    timing_code+=bytes.fromhex('4e71')*2
    return body,state_code,timing_code


def build():
    original=CAP.read_bytes();stock=STOCK.read_bytes()
    assert hashlib.sha256(original).hexdigest()==EXPECTED
    assert hashlib.sha256(stock).hexdigest()=='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    meta=json.loads(CAP.with_suffix('.json').read_bytes())
    coverage=bytearray(len(original))
    for r in meta['ReadRangesExclusive']:
        a,b=[int(v,16) for v in r.split('-')];coverage[a:b]=b'\1'*(b-a)
    assert original[0x173D4:0x173DA]==bytes.fromhex('7c001c157000')
    assert original[0x1C4E4:0x1C4EA]==bytes.fromhex('4a3900ff84e8')
    assert original[0x1C508:0x1C510]==bytes.fromhex('7000103900ff84e8')
    assert original[0x10BEC:0x10BF2]==bytes.fromhex('4eb900017314')
    assert original[0x10BF2:0x10BF8]==bytes.fromhex('4eb90002e09a')
    assert original[0x15280]==original[0x15292]==0
    body,state,timing=assemble()
    def jsr(a):return b'\x4e\xb9'+a.to_bytes(4,'big')
    edits=[(0x2DF0A,body,'state wrapper, local factor selector, baseline restore wrapper'),
           (STATE,state,'A/C state layout revised within same four RAM bytes'),
           (TIMING,timing,'advance request inserted before cylinder calculations'),
           (0x10BEC,jsr(RESTORE),'restore original advance history before stock update'),
           (0x10BF2,stock[0x10BF2:0x10BF8],'restore original continuation call'),
           (0x173D4,jsr(TIMING),'replace three instructions with hook; replay in stub'),
           (0x1C4E4,jsr(FACTOR),'test selected local fuel factor instead of persistent factor'),
           (0x1C508,b'\x70\x00'+jsr(FACTOR),'zero extend and multiply with same selected factor')]
    out=bytearray(original);manifest=[];touched=set()
    for a,data,why in edits:
        assert all(coverage[a:a+len(data)])
        assert not touched.intersection(range(a,a+len(data)))
        touched.update(range(a,a+len(data)))
        manifest.append({'start':f'{a:06X}','end_exclusive':f'{a+len(data):06X}',
            'before':original[a:a+len(data)].hex(),'after':data.hex(),'reason':why})
        out[a:a+len(data)]=data
    value=crc(out[0x10000:0x14454]+out[0x144D0:0x37560])
    out[0x37560:0x37562]=value.to_bytes(2,'big');touched.update([0x37560,0x37561])
    assert all(out[i]==original[i] for i in range(len(out)) if i not in touched)
    assert out[:0x10000]==original[:0x10000] and out[0x3F000:]==original[0x3F000:]
    cs=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020)
    dis=[]
    for a,data,_ in edits:
        ins=list(cs.disasm(data,a));assert sum(i.size for i in ins)==len(data)
        dis.extend(f'{i.address:06X} {i.bytes.hex(" "):28} {i.mnemonic:9} {i.op_str}' for i in ins)
    BASE.mkdir(exist_ok=True)
    OUTPUT.write_bytes(out)
    (BASE/'candidate_disassembly.txt').write_text('\n'.join(dis),encoding='utf-8')
    report={'version':'Q28G R1 OFFLINE CANDIDATE','flash_allowed':False,
        'reason_not_flashable':'Derived from a logical read with 51008 synthetic bytes; full ECU/interrupt/stack/hardware validation not performed.',
        'source':str(CAP),'source_sha256':EXPECTED,'output':str(OUTPUT),
        'sha256':hashlib.sha256(out).hexdigest(),'program_crc':f'{value:04X}',
        'edits':manifest,'changed_bytes':sum(a!=b for a,b in zip(out,original)),
        'additional_flash_allocation':0,'additional_ram_allocation':0,
        'reserved_code_bodies_exclusive':['02DF0A-02DF60','02DFFA-02E084','02E09A-02E0D6'],
        'ram_layout':{'FF83D8':'bit0 ACTIVE; bit7 state initialized; bit6 baseline valid',
            'FF83D9':'previous A/C bit6','FF83DA':'double-edge countdown','FF83DB':'previous original common advance'},
        'compatibility':'Old logger interpretation of FF83DB as initialization marker is no longer valid. ACTIVE bit0 unchanged.',
        'semantic_limits':['Raw ignition request06 remains subject to original corrections and clamps; exact physical −18 degrees is not promised.',
            'No temperature/RPM/duration guards added; inherited activation policy retained.',
            'Original diagnostic services40/0E remain removed and42 remains rejected.',
            'Extra nested calls require up to12 additional stack bytes on the inserted timing path, excluding interrupts; full stack margin unverified.'],
        'synthetic_ranges_unchanged':meta['FilledRangesExclusive']}
    (BASE/'candidate_manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['sha256','program_crc','changed_bytes','additional_flash_allocation','additional_ram_allocation','flash_allowed']}))
    return bytes(out)

if __name__=='__main__':build()
