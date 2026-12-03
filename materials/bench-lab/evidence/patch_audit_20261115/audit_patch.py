"""Offline machine-code audit of captured v1.34F fragments, not a whole ECU emulator.
Run with local deps: unicorn 2.1.4 / capstone 5.0.6. No serial or firmware writes.
"""
from pathlib import Path
import sys, ctypes, hashlib, json, re, random, csv
from itertools import product

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'deps'))
import unicorn as uc
import unicorn.m68k_const as mc
from capstone import Cs,CS_ARCH_M68K,CS_MODE_BIG_ENDIAN,CS_MODE_M68K_020

CAP=Path(r'D:\BMW Lab\reads\WBA00000000000001_BMS46_20261115_134500_342_951d1518_full_logical.bin')
ROOT=Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER')
ASM=ROOT/'ghidra_exports/BMS46_Q28G_CURRENT_ANNOTATED.asm'
STOCK=ROOT/'firmware/01119700F000Q28G_CANONICAL.bin'
STOP=0x14000
SP=0xFF9C00
REGS=[getattr(mc,'UC_M68K_REG_D'+str(n)) for n in range(8)]+[getattr(mc,'UC_M68K_REG_A'+str(n)) for n in range(7)]
REG_VALUES=[0x10203040+0x10101*n for n in range(15)]


class Machine:
    def __init__(self, rom):
        self.u=uc.Uc(uc.UC_ARCH_M68K,uc.UC_MODE_BIG_ENDIAN)
        self.u.ctl_set_cpu_model(mc.UC_CPU_M68K_M68020)
        self.u.mem_map(0,0x40000)
        self.u.mem_write(0,rom)
        self.u.mem_protect(0,0x40000,uc.UC_PROT_READ|uc.UC_PROT_EXEC)
        self.ram=ctypes.create_string_buffer(65536)
        # CPU32 short absolute operands sign-extend; model 24-bit bus aliases.
        for address in (0xFF0000,0xFFFF0000):
            self.u.mem_map_ptr(address,65536,uc.UC_PROT_ALL,ctypes.addressof(self.ram))
        self.reset()

    def reset(self):
        ctypes.memset(ctypes.addressof(self.ram),0,65536)
        self.u.reg_write(mc.UC_M68K_REG_SR,0x2700)
        for r,v in zip(REGS,REG_VALUES):self.u.reg_write(r,v)
        self.u.reg_write(mc.UC_M68K_REG_A7,SP)

    def put(self,address,value):
        self.u.mem_write(address,bytes([value]) if isinstance(value,int) else value)

    def get(self,address,size=1):return bytes(self.u.mem_read(address,size))

    def run(self,start,end=STOP):
        self.u.reg_write(mc.UC_M68K_REG_A7,SP)
        self.put(SP,STOP.to_bytes(4,'big'))
        self.u.emu_start(start,end,count=20000)
        assert self.u.reg_read(mc.UC_M68K_REG_PC)==end, f'Unexpected stop at {self.u.reg_read(mc.UC_M68K_REG_PC):X}'
        assert self.u.reg_read(mc.UC_M68K_REG_A7)==SP+(4 if end==STOP else 0)

    def intact(self):
        assert [self.u.reg_read(r) for r in REGS]==REG_VALUES


def write(name,obj):
    (BASE/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')


def main():
    rom=CAP.read_bytes();stock=STOCK.read_bytes()
    assert hashlib.sha256(rom).hexdigest()=='79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5'
    assert hashlib.sha256(stock).hexdigest()=='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    cs=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020)
    fragments=[(0x2DF0A,0x2DF3C),(0x2DFFA,0x2E020),(0x2E020,0x2E084),(0x2E09A,0x2E0C4)]
    dis=[];edges=[]
    for a,b in fragments:
        decoded=list(cs.disasm(rom[a:b],a))
        assert sum(i.size for i in decoded)==b-a
        starts={i.address for i in decoded}
        for i in decoded:
            dis.append(f'{i.address:06X}  {i.bytes.hex(" "):28} {i.mnemonic:10} {i.op_str}')
            if i.mnemonic.startswith(('bne','beq','bra')):
                target=int(re.search(r'\$([0-9a-f]+)',i.op_str)[1],16)
                assert target in starts
                edges.append({'source':f'{i.address:06X}','target':f'{target:06X}','instruction_boundary':True})
    (BASE/'patch_disassembly.txt').write_text('\n'.join(dis),encoding='utf-8')
    machine=Machine(rom)
    counts={}

    # State transitions across all timer values, both sampled levels and active states.
    n=0
    for active,prev,current,timer in product(range(2),range(2),range(2),range(256)):
        machine.reset()
        machine.put(0xFF83D8,bytes([0xA0|active,0x95|(prev<<6),timer,1]))
        machine.put(0xFF85DB,0x29|(current<<6))
        machine.run(0x2E020);machine.intact()
        edge=prev!=current
        want_active=active^(1 if edge and timer else 0)
        want_timer=(0 if timer else 60) if edge else max(timer-1,0)
        assert machine.get(0xFF83D8,4)==bytes([0xA0|want_active,0x95|(current<<6),want_timer,1])
        n+=1
    counts['state_transition_cases']=n
    for ac in range(256):
        machine.reset();machine.put(0xFF85DB,ac);machine.run(0x2E020);machine.intact()
        assert machine.get(0xFF83D8,4)==bytes([0,ac,0,1])
    counts['cold_zero_initialized_state_cases']=256

    n=0
    for active,closed,flags,old in product(range(2),range(2),range(256),(0,4,64,255)):
        machine.reset();machine.put(0xFF83D8,bytes([active,0,0,1]))
        machine.put(0xFF84E5,flags);machine.put(0xFF8498,closed);machine.put(0xFF84E8,old)
        machine.run(0x2DF0A,0x21114);machine.intact()
        applies=active and closed and flags&0x80 and flags&0x10
        assert machine.get(0xFF84E8)==bytes([4 if applies else old])
        n+=1
    counts['fuel_gate_cases']=n

    n=0
    for active,closed,flags,fuel in product(range(2),range(2),range(256),(0,4,64,255)):
        machine.reset();machine.put(0xFF83D8,active);machine.put(0xFF84E5,flags)
        machine.put(0xFF8498,closed);machine.put(0xFF84E8,fuel);machine.put(0xFF8418,91)
        machine.run(0x2E09A,0x2034E);machine.intact()
        applies=active and closed and flags&0x80 and fuel!=0
        assert machine.get(0xFF8418)==bytes([6 if applies else 91])
        n+=1
    counts['timing_gate_cases']=n

    # Real rejection prefix: checks MOVEM save/restore and RTS, not a mocked response.
    for seed in range(32):
        machine.reset();machine.put(0xFF899C,(0xFF8800).to_bytes(4,'big'))
        machine.put(0xFF89A0,seed);machine.put(0xFF8802,seed)
        machine.run(0x2DFFA)
        assert machine.get(0xFF8802)==b'\xb0' and machine.get(0xFF89A0)==b'\0'
        for reg,value in zip(REGS,REG_VALUES):
            if reg!=mc.UC_M68K_REG_A0:assert machine.u.reg_read(reg)==value
    counts['service42_rejection_cases']=32

    # Reproduce edge window in scheduler calls, not assumed milliseconds.
    windows=[]
    for gap in (0,1,59,60,61,120):
        machine.reset();machine.run(0x2E020)
        machine.put(0xFF85DB,64);machine.run(0x2E020)
        for _ in range(gap):machine.run(0x2E020)
        machine.put(0xFF85DB,0);machine.run(0x2E020)
        result=machine.get(0xFF83D8,4).hex()
        assert bool(machine.get(0xFF83D8)[0]&1)==(gap<60)
        windows.append({'unchanged_calls_between_edges':gap,'state_hex':result})

    # An OFF transition does not undo E8 in the wrapper itself; stock writer is separate.
    machine.reset();machine.put(0xFF83D8,bytes([1,64,1,1]));machine.put(0xFF85DB,0)
    machine.put(0xFF84E5,0x90);machine.put(0xFF8498,1);machine.put(0xFF84E8,4)
    machine.run(0x2DF0A,0x21114)
    off_case={'active_after':machine.get(0xFF83D8)[0],'fuel_factor_after':machine.get(0xFF84E8)[0],
              'interpretation':'Local wrapper has no immediate restore. Time until stock DFCO task rewrites E8 is not measured.'}
    assert off_case['active_after']==0 and off_case['fuel_factor_after']==4

    # Execute stock output computation + real patched continuation. No TPU behavior
    # emulated: compare writes to parameter RAM only. These are constructed RAM states.
    sequences=[]
    for direct_restore,base_advance in product((0,1),(30,60,80,120)):
        machine.reset()
        for a,v in [(0xFF8419,base_advance),(0xFF8478,30),(0xFF8489,30),
                    (0xFF8464,30),(0xFF840D,0x80),(0xFF84A2,direct_restore),
                    (0xFF83DB,1),(0xFF83D8,1),(0xFF84E5,0x90),(0xFF8498,1),(0xFF84E8,4)]:machine.put(a,v)
        def snapshot():return {'common_8418':machine.get(0xFF8418)[0],
            'cylinder_and_diagnostic_8472_8476':machine.get(0xFF8472,5).hex(),
            'tpu_parameter_20_5f':machine.get(0xFFFF20,64).hex()}
        machine.run(0x17314);before=snapshot()
        machine.run(0x2E09A);after=snapshot()
        assert after['common_8418']==6
        assert before['cylinder_and_diagnostic_8472_8476']==after['cylinder_and_diagnostic_8472_8476']
        assert before['tpu_parameter_20_5f']==after['tpu_parameter_20_5f']
        machine.run(0x17314);next_cycle=snapshot()
        sequences.append({'input_84A2':direct_restore,'input_base_advance':base_advance,
                          'after_stock_output':before,'after_patch_and_real_2034E':after,
                          'after_next_stock_output':next_cycle})
    counts['stock_output_then_patch_sequences']=len(sequences)

    # Differential execution with real original continuations: preserve behavior
    # outside intended fields, excluding dead stack bytes and private patch state.
    original=Machine(stock)
    rng=random.Random(134)
    n=0
    for kind,active,trial in product(('fuel','timing'),(0,1),range(32)):
        memory=bytearray(rng.randbytes(65536))
        memory[0x83D8:0x83DC]=bytes([active,0,0,1]);memory[0x85DB]=0
        memory[0x84E5]=0x90;memory[0x8498]=1;memory[0x84E8]=64
        for target in (machine,original):
            target.reset();ctypes.memmove(ctypes.addressof(target.ram),bytes(memory),65536)
        machine.run(0x2DF0A if kind=='fuel' else 0x2E09A)
        original.run(0x21114 if kind=='fuel' else 0x2034E)
        assert [machine.u.reg_read(r) for r in REGS]==[original.u.reg_read(r) for r in REGS]
        left=bytearray(machine.get(0xFF0000,65536));right=bytearray(original.get(0xFF0000,65536))
        changed=0x84E8 if kind=='fuel' else 0x8418
        assert left[changed]==(4 if kind=='fuel' else 6) if active else left[changed]==right[changed]
        for a,b in [(0x83D8,0x83DC),(0x9B00,0x9C04),(changed,changed+1)]:left[a:b]=right[a:b]
        assert left==right
        n+=1
    counts['differential_real_continuation_cases']=n

    # Static cross-references with source sites, plus raw long-pointer candidates.
    lines=ASM.read_text(encoding='utf-8-sig').splitlines();refs=[];pending=[];fn=''
    for line in lines:
        if line.startswith('; FUNCTION '):fn=line
        if 'XREF OUT:' in line:pending.extend(re.findall(r'([A-Z_]+) to ([0-9a-fA-F]{8})',line))
        if re.match(r'^[0-9A-F]{8} ',line):
            for kind,target in pending:
                t=int(target,16)
                if any(a<=t<b for a,b in fragments):refs.append({'source':line[:8],'function':fn,'kind':kind,'target':target,'instruction':line})
            pending=[]
    write('original_reused_region_references.json',refs)
    pointer_candidates=[]
    for offset in range(0,len(stock)-3,2):
        target=int.from_bytes(stock[offset:offset+4],'big')
        if any(a<=target<b for a,b in fragments):
            pointer_candidates.append({'offset':f'{offset:06X}','target':f'{target:06X}',
                'capture_same_bytes':rom[offset:offset+4]==stock[offset:offset+4],
                'warning':'Raw aligned four-byte match; not automatically a live code pointer.'})
    write('raw_pointer_candidates.json',pointer_candidates)
    write('execution_cases.json',{'window_cases':windows,'off_case':off_case,'output_sequences':sequences})
    result={'scope':'Offline fragment emulation and static analysis, no ECU connection.',
        'capture_sha256':hashlib.sha256(rom).hexdigest(),'stock_sha256':hashlib.sha256(stock).hexdigest(),
        'emulator':uc.__version__,'cpu_model':'M68020 for common M68K subset; NOT complete CPU32/TPU/interrupt emulation',
        'memory_model':'ROM read/execute only; shared aliases FF0000 and FFFF0000 for 24-bit short absolute addressing; RAM/TPU parameter bytes only.',
        'counts':counts,'branch_targets':edges,'all_assertions_passed':True,
        'limitations':['No real sensor inputs, interrupts, scheduler timing, electrical outputs or engine behavior simulated.',
            'Gate truth tables stop at original continuation entry; original continuations run separately in integration scenarios.',
            'All finite gate/timer combinations tested are limited to stated input dimensions.',
            'Read coverage excludes synthetic FF; whole-chip indirect entry absence not proved.'],
        'sources':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [CAP,STOCK,ASM,Path(__file__)]],
        'tool_references':['https://github.com/unicorn-engine/unicorn','https://github.com/capstone-engine/capstone']}
    write('audit_results.json',result)
    print(json.dumps({'counts':counts,'branches':len(edges),'references':len(refs),'raw_pointer_candidates':len(pointer_candidates),'all_assertions_passed':True}))

if __name__=='__main__':main()
