"""Offline executable-byte tests. No ECU, serial, or flashing operations."""
from pathlib import Path
from itertools import product
import sys, json, hashlib, re
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'patch_audit_20261115'))
from audit_patch import Machine,mc,REGS,REG_VALUES,SP,STOP
from build_candidate import CAP,STOCK,OUTPUT,FACTOR,RESTORE,STATE,TIMING,crc
from capstone import Cs,CS_ARCH_M68K,CS_MODE_BIG_ENDIAN,CS_MODE_M68K_020

def snapshot(m):
    return {'common':m.get(0xFF8418)[0],'cylinders_and_average':m.get(0xFF8472,5).hex(),
            'tpu_parameters':m.get(0xFFFF20,64).hex()}

def normalized(m):
    b=bytearray(m.get(0xFF0000,65536))
    for a,z in [(0x83D8,0x83DC),(0x9A00,0x9C04)]:b[a:z]=bytes(z-a)
    return b

def initialize(m,base,direct):
    m.reset()
    for a,v in [(0xFF8419,base),(0xFF8478,30),(0xFF8489,30),(0xFF8464,30),
                (0xFF840D,128),(0xFF84A2,direct),(0xFF83D8,128)]:m.put(a,v)

def reference_ignition(m,apply):
    # Execute unmodified stock prefix, inject policy at an instruction boundary,
    # then execute unmodified stock cylinder calculations and TPU-RAM writer.
    # A prior continuation run can cache a block spanning this run's intermediate
    # stop. Invalidate translations so the requested prefix boundary is honored.
    m.u.ctl_remove_cache(0,0x40000)
    m.u.reg_write(mc.UC_M68K_REG_A7,SP);m.put(SP,STOP.to_bytes(4,'big'))
    m.u.emu_start(0x17314,0x173D4,count=20000)
    assert m.u.reg_read(mc.UC_M68K_REG_PC)==0x173D4
    baseline=m.get(0xFF8418)[0]
    if apply:m.put(0xFF8418,6)
    m.u.emu_start(0x173D4,STOP,count=20000)
    assert m.u.reg_read(mc.UC_M68K_REG_PC)==STOP
    assert m.u.reg_read(mc.UC_M68K_REG_A7)==SP+4
    return baseline

def main():
    rom=OUTPUT.read_bytes();source=CAP.read_bytes();stock=STOCK.read_bytes()
    manifest=json.loads((BASE/'candidate_manifest.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(rom).hexdigest()==manifest['sha256']
    allowed={0x37560,0x37561}
    for e in manifest['edits']:
        a=int(e['start'],16);b=int(e['end_exclusive'],16)
        assert source[a:b].hex()==e['before'] and rom[a:b].hex()==e['after']
        allowed.update(range(a,b))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(source,rom)))
    for interval in manifest['synthetic_ranges_unchanged']:
        a,b=map(lambda x:int(x,16),interval.split('-'));assert rom[a:b]==source[a:b]
    assert crc(rom[0x10000:0x14454]+rom[0x144D0:0x37560])==int.from_bytes(rom[0x37560:0x37562],'big')
    assert crc(rom[0x8040:0xFFFA])==int.from_bytes(rom[0xFFFA:0xFFFC],'big')
    assert crc(rom[:0x3F46])==int.from_bytes(rom[0x3F46:0x3F48],'big')
    cs=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020);branches=[]
    for e in manifest['edits']:
        a=int(e['start'],16);code=bytes.fromhex(e['after']);ins=list(cs.disasm(code,a))
        assert sum(i.size for i in ins)==len(code)
        starts={i.address for i in ins}
        for i in ins:
            if i.mnemonic.startswith(('beq','bne','bra')):
                target=int(re.search(r'\$([0-9a-f]+)',i.op_str)[1],16)
                assert target in starts
                branches.append({'from':f'{i.address:06X}','to':f'{target:06X}'})
    m=Machine(rom);ref=Machine(stock);counts={};n=0
    for valid,active,prev,current,timer in product(range(2),range(2),range(2),range(2),range(256)):
        m.reset();d8=0xA0|(valid<<6)|active
        m.put(0xFF83D8,bytes([d8,0x95|(prev<<6),timer,0xA5]));m.put(0xFF85DB,0x29|(current<<6))
        m.run(STATE);m.intact()
        edge=prev!=current;act=active^int(edge and bool(timer))
        timer2=(0 if timer else 60) if edge else max(0,timer-1)
        assert m.get(0xFF83D8,4)==bytes([(d8&0xFE)|act,0x95|(current<<6),timer2,0xA5])
        n+=1
    counts['state_transitions']=n
    for ac in range(256):
        m.reset();m.put(0xFF85DB,ac);m.run(STATE);m.intact()
        assert m.get(0xFF83D8,4)==bytes([128,ac,0,0])
    counts['cold_initialization']=256
    n=0
    for active,closed,flags,factor in product(range(2),range(2),range(256),(0,4,64,255)):
        m.reset();m.put(0xFF83D8,128|active);m.put(0xFF8498,closed)
        m.put(0xFF84E5,flags);m.put(0xFF84E8,factor)
        before=m.get(0xFF8000,0x1900);m.run(FACTOR)
        expected=4 if active and closed and flags&128 and flags&16 else factor
        assert m.u.reg_read(mc.UC_M68K_REG_D0)==(REG_VALUES[0]&0xFFFFFF00)|expected
        assert m.get(0xFF8000,0x1900)==before
        assert [m.u.reg_read(r) for r in REGS[1:]]==REG_VALUES[1:]
        n+=1
    counts['local_factor_truth_table']=n
    # Combined native calculation, including nontrivial per-cylinder correction,
    # both clamp selectors and original history/filtering modes.
    n=0;examples=[]
    for direct,base,active,closed,flags,factor,clamp in product((0,1),(30,60,80,120),(0,1),(0,1),(0,0x80,0x90),(0,64),(0,128)):
        for x in (m,ref):
            initialize(x,base,direct);x.put(0xFF83D8,128|active)
            x.put(0xFF8498,closed);x.put(0xFF84E5,flags);x.put(0xFF84E8,factor)
            x.put(0xFF8594,clamp);x.put(0xFF8464,32)
        selected=4 if active and closed and flags&128 and flags&16 else factor
        apply=bool(active and closed and flags&128 and selected)
        try:
            baseline=reference_ignition(ref,apply);m.run(RESTORE)
        except Exception as exc:
            raise RuntimeError(('ignition_case',direct,base,active,closed,flags,factor,clamp,
                hex(ref.u.reg_read(mc.UC_M68K_REG_PC)),hex(m.u.reg_read(mc.UC_M68K_REG_PC)))) from exc
        assert snapshot(m)==snapshot(ref),(direct,base,active,closed,flags,factor,clamp,snapshot(m),snapshot(ref))
        assert normalized(m)==normalized(ref)
        assert [m.u.reg_read(r) for r in REGS]==[ref.u.reg_read(r) for r in REGS]
        assert m.get(0xFF83DB)[0]==baseline and m.get(0xFF84E8)[0]==factor
        if direct==0 and base==80 and active==closed==1 and flags==0x90 and factor==clamp==0:
            examples.append({'kind':'active_native_output','input_base':base,'saved_stock_baseline':baseline,'output':snapshot(m)})
        n+=1
    counts['native_ignition_integration']=n
    # Keep the stock-only reference running across ON/OFF transitions. Candidate
    # must maintain its original history independently of its forced output.
    n=0
    for direct,base in product((0,1),(30,60,80,120)):
        for x in (m,ref):initialize(x,base,direct)
        trace=[]
        for cycle,(active,closed,flags,factor) in enumerate([(1,1,0x90,0)]*3+[(0,1,0x90,0)]*2+[(1,1,0x90,0),(1,0,0x90,0),(1,1,0,64),(0,1,0,64)]):
            for x in (m,ref):
                x.put(0xFF8498,closed);x.put(0xFF84E5,flags);x.put(0xFF84E8,factor)
                x.put(0xFF8419,base+cycle)
            m.put(0xFF83D8,(m.get(0xFF83D8)[0]&0xFE)|active)
            ref.run(0x17314);m.run(RESTORE)
            selected=4 if active and closed and flags&128 and flags&16 else factor
            apply=bool(active and closed and flags&128 and selected)
            assert m.get(0xFF83DB)==ref.get(0xFF8418)
            assert m.get(0xFF84E8)[0]==factor
            if not apply:
                assert snapshot(m)==snapshot(ref)
                assert normalized(m)==normalized(ref)
            trace.append({'cycle':cycle,'active':active,'closed':closed,'override':apply,'stock_common':ref.get(0xFF8418)[0],**snapshot(m)})
            n+=1
        if direct==0 and base==80:examples.append({'kind':'on_off_history','cycles':trace})
    counts['native_history_transition_cycles']=n
    # Actual fuel slice: compare to stock with the independently selected factor.
    n=0
    for active,closed,flags,factor,quantity in product((0,1),(0,1),(0,4,0x80,0x90,0x94),(0,4,64,255),(0,1,63,64,1000,65535)):
        selected=4 if active and closed and flags&128 and flags&16 else factor
        for x in (m,ref):
            x.reset();x.put(0xFF83D8,128|active);x.put(0xFF8498,closed);x.put(0xFF84E5,flags)
            x.put(0xFF84E8,factor if x is m else selected);x.u.reg_write(mc.UC_M68K_REG_D2,quantity)
            x.run(0x1C494,0x1C518)
        assert m.u.reg_read(mc.UC_M68K_REG_D2)==ref.u.reg_read(mc.UC_M68K_REG_D2)
        assert [m.u.reg_read(r) for r in REGS]==[ref.u.reg_read(r) for r in REGS], ('fuel_registers',active,closed,flags,factor,quantity,[(i,hex(m.u.reg_read(r)),hex(ref.u.reg_read(r))) for i,r in enumerate(REGS) if m.u.reg_read(r)!=ref.u.reg_read(r)])
        left=normalized(m);right=normalized(ref);right[0x84E8]=left[0x84E8]
        assert left==right
        assert m.get(0xFF84E8)[0]==factor
        n+=1
    counts['native_fuel_integration']=n
    result={'all_assertions_passed':True,'candidate_sha256':manifest['sha256'],'counts':counts,
        'total_execution_cases':sum(counts.values()),'branch_targets':branches,'examples':examples,
        'scope':'Offline M68020 common instruction subset, native stock routines; no CPU32 peripheral, interrupt or vehicle simulation.',
        'flash_allowed':False,'test_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (BASE/'test_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('all_assertions_passed','counts','total_execution_cases','flash_allowed')}))

if __name__=='__main__':main()
