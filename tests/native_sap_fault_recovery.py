"""Q28G DTC producers -> shared CH0 recovery -> SAP, with original callees."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
ENTRIES=(0x254ce,0x26d3e,0x2dd0c,0x1a820,0x1acc6,0x1b3b8,0x1bc48,0x1b8d4,0x2b9b6)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','snapshot','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    rows=lambda f:[json.loads(s) for s in (a.snapshot/f).read_text(encoding='utf-8').splitlines()]
    ins=[r for r in rows('instructions.jsonl') if int(r['function'],16) in ENTRIES]
    for r in ins:
        ad=int(r['address'],16);assert rom[ad:ad+r['length']].hex()==r['bytes']
    ep=a.output.with_name('q28g-fault-recovery-evidence.json')
    ep.write_bytes((json.dumps(dict(firmware_sha256=SHA,instructions=ins,
        fault_tables={f'{i:02x}':dict(assert_threshold=rom[0xa9e4+i],release_threshold=rom[0xaa30+i],increment=rom[0xaa7c+i]) for i in (0x23,0x24,0x31,0x32)},
        references=[r for r in rows('all_references.jsonl') if r['to'] in ('00ff96a8','00ff96b4','00ff980c')],
        functions=[dict(address=r['address'],name=r['current_name'],callers=r['callers'],callees=r['callees']) for r in rows('functions.jsonl') if int(r['address'],16) in ENTRIES]),indent=2)+'\n').encode('utf-8'))
    assert rom[0x85cf]==1 and (rom[0xaa08],rom[0xaa54],rom[0xaaa0])==(5,180,1)
    m=h.Machine(rom);m.u.mem_map(0xfe6000,4096)
    seen=set();trace=[];masks=[];pump=[];calls={};counts={};sessions=[]
    def p(ad,v,n=1):m.put(ad,v.to_bytes(n,'big'))
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def hook(u,pc,size,data):
        seen.add(pc)
        if pc in (0x254ce,0x1a976,0x1a9bc,0x1bc48,0x1b8d4,0x1a87e,0x1abfc):trace.append(pc)
        if pc in (0x1a848,0x1a95e):masks.append(dict(pc=f'{pc:08x}',value=g(0xff96a8,4)))
        if pc==0x190b6:pump.append(g(u.reg_read(h.mc.UC_M68K_REG_A7)+4,4))
        if pc==0x185c4:p(0xfffe18,g(0xfffe18,4)&~u.reg_read(h.mc.UC_M68K_REG_D2),4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def run(entry,*args):
        for i,v in enumerate(args):p(h.SP+4+4*i,v,4)
        m.run(entry);key=f'{entry:08x}';calls[key]=calls.get(key,0)+1
    def count(name):counts[name]=counts.get(name,0)+1
    def base():
        m.reset();m.put(0xfe6000,bytes(4096));trace.clear();masks.clear();pump.clear()
        p(0xff891c,33760,2);p(0xff8928,143);p(0xff8926,0x5f);p(0xff8254,3098,2);p(0xffffe6,1000,2)
    def ch0(ign=1,voltage=64,permit=128,priority=1,age=4,other=0,accrued=0):
        base()
        for ad,v,n in ((0xff8a40,ign,1),(0xff980c,permit,1),(0xfff3d2,voltage<<8,2),
                       (0xff8276,96,2),(0xff8344,age,1),(0xfffe1c,priority<<2,4),
                       (0xff96a8,other,4),(0xff96b4,other,4),(0xff8886,accrued,1)):
            p(ad,v,n)
        if accrued:p(0xff967c,64);p(0xff9630,0x22)
    def reset_sap():
        assert g(0xff891c,2)==0 and g(0xff8928)==128 and g(0xff8926)&127==0
        assert g(0xff8254,2)==3098

    # Runtime summary is a COPY of the three committed-mask words. A zero
    # weight takes the no-update path but still executes the summary publication.
    patterns=[(1<<i,0,0) for i in range(32)]+[(0,1<<i,0) for i in range(32)]+[(0,0,1<<i) for i in range(32)]+[(0,0,0),(0xffffffff,)*3,(0xaaaaaaaa,0x55555555,0x12345678)]
    for words in patterns:
        base()
        for j,w in enumerate(words):p(0xff96b0+j*4,w,4);p(0xff96a4+j*4,0xdeadbeef,4)
        run(0x254ce,0x24,2,0)
        assert tuple(g(0xff96a4+j*4,4) for j in range(3))==words
        assert tuple(g(0xff96b0+j*4,4) for j in range(3))==words
        count('published_mask_copy')

    # Index24 has assertion threshold5, weight multiplier1. Use the actual
    # pending-state byte; preserve a separate pre-existing index23 bit.
    for accrued,weight,ign in product(range(256),(0,1,2,255),(0,1)):
        base();p(0xff8a40,ign);p(0xff8886,accrued);p(0xff967c,64);p(0xff9630,0x22)
        p(0xff96b4,8,4);p(0xff96a8,8,4)
        run(0x254ce,0x24,2,weight)
        committed=bool(ign and weight and accrued+weight>=5)
        assert g(0xff96b4,4)==g(0xff96a8,4)==(24 if committed else 8)
        assert bool(g(0xff9630)&64)==committed
        expected=0 if committed else accrued+weight if ign and weight else accrued
        assert g(0xff8886)==expected
        count('dtc24_debounce_boundaries')

    # Assertion and release are not symmetric:5 bad evaluations, then78/180
    # good evaluations for index23/24 respectively, with weight1.
    for index in (0x23,0x24):
        base();p(0xff8a40,1);bit=1<<(index-32);release=rom[0xaa30+index]
        for k in range(1,6):
            run(0x254ce,index,2,1);assert g(0xff96a8,4)==(bit if k==5 else 0)
        for k in range(1,release+1):
            run(0x254ce,index,0,1);assert g(0xff96a8,4)==(0 if k==release else bit)
        assert g(0xff960c+index)&128 and not g(0xff960c+index)&64
        sessions.append(dict(kind='fault_debounce',index=f'{index:02x}',assert_calls=5,release_calls=release,summary_final=0))
        count('fault_assert_release_session')

    # EntireCH0 can commit index24 inside set_DTC and observe its new mask in
    # the SAME call. No interrupt, injected mask update or child substitution.
    for ign,voltage,permit,priority,age,other,accrued in product((0,1),(63,64),(0,128),(0,1,3),(0,4,255),(0,8),(0,3,4)):
        ch0(ign,voltage,permit,priority,age,other,accrued)
        run(0x1a820)
        reports=age>=4 and priority!=0 and voltage>63
        committed=reports and ign==1 and accrued==4
        enters=committed and permit!=0 and other==0
        assert g(0xff96a8,4)==other|(16 if committed else 0)
        assert (0x1a976 in trace)==enters and (0x1bc48 in trace)==enters
        assert 0x1a87e not in trace
        if enters:
            reset_sap();assert g(0xff8360)==120 and g(0xff833b)==0xa0
            assert masks==[dict(pc='0001a848',value=0),dict(pc='0001a95e',value=16)]
        count('ch0_dtc_recovery_gate_grid')
    for accrued in range(5):
        ch0(accrued=accrued);events=[]
        for k in range(1,6-accrued):
            trace.clear();masks.clear();run(0x1a820)
            events.append(dict(call=k,counter=g(0xff8886),mask=g(0xff96a8,4),second_entry=0x1a976 in trace))
            assert (0x1a976 in trace)==(k==5-accrued)
        reset_sap();assert g(0xff8360)==120
        sessions.append(dict(kind='ch0_same_call_commit_recovery',initial_counter=accrued,events=events,mask_observations=masks.copy(),trace=[f'{x:08x}' for x in trace]))
        count('ch0_commit_recovery_session')

    # Actual normal CH0 phase producer: FFFF04/FC/FE and1B inputs are
    # synthetic stable capture registers, but no computed result is injected.
    for phase,fault3,mode5,prior_marker,inhibit1 in product(range(120),(0,8),(0,32),(0,128),(0,2)):
        base();p(0xff8926,0);p(0xfffffc,256,2);p(0xffff04,phase<<8,2)
        p(0xff96a8,fault3,4);p(0xff96b4,fault3,4);p(0xff833a,mode5)
        p(0xff980c,prior_marker);p(0xff8276,inhibit1,2)
        p(0xff9808,0x1111,2);p(0xff980a,0x2222,2)
        run(0x1a820)
        initialized=92<=phase<=100 and fault3==0 and mode5==0 and inhibit1==0 and prior_marker==0
        assert (0x1abfc in trace)==initialized
        assert g(0xff980c)==(128 if initialized else prior_marker)
        if initialized:assert g(0xff980a,2)==0x5f00 and g(0xff9808,2)==0x2300
        count('phase_marker_producer')

    # The marker is cleared by adaptation GROUP bit6, not a globally applied
    # operation. Execute complete dispatcher and actual20648 child for bit1.
    for group,secondary in product(range(128),range(4)):
        base();p(0xff980c,0xad);p(0xff9808,0x1111,2);p(0xff980a,0x2222,2)
        run(0x2dd0c,group,secondary)
        assert g(0xff980c)==(0 if group&64 else 0xad)
        assert g(0xff9808,2)==(0x2300 if group&64 else 0x1111)
        assert g(0xff980a,2)==(0x5f00 if group&64 else 0x2222)
        count('adaptation_marker_clear')
    for pattern in (0,0xffffffff,0xaaaaaaaa,0x55555555):
        base()
        for j in range(3):p(0xff96a4+4*j,pattern,4);p(0xff96b0+4*j,pattern,4)
        run(0x26d3e)
        assert all(g(ad,4)==0 for ad in range(0xff96a4,0xff96bc,4))
        count('whole_dtc_clear_masks')

    # Real index31/32 posting reaches direct SAP fault bits17/18. Keep the
    # observed one-call transition explicit; do not describe it as instant off.
    for index in (0x31,0x32):
        base();m.reset()
        for ad,v,n in ((0xffffe6,1000,2),(0xffffe4,1000,2),(0xff830a,25600,2),(0xff8316,100,1),(0xff8334,20,1),(0xff837c,50,1),(0xff8498,1,1),(0xff8a40,1,1)):
            p(ad,v,n)
        run(0x2c118);p(0xff8254,3100,2);run(0x2b9b6)
        assert g(0xffffe4,2)==0 and g(0xff8926)==0x13
        for k in range(1,11):
            run(0x254ce,index,2,1);assert g(0xff96a8,4)==(1<<(index-32) if k==10 else 0)
        states=[]
        for k in range(3):
            pump.clear();run(0x2b9b6)
            assert g(0xff8936)==7
            assert pump==([0,255] if k==0 else [0]), (index,k,pump,g(0xff8926),g(0xff8927))
            assert g(0xffffe4,2)==(0 if k==0 else 1000)
            assert g(0xff89a6)&1==(0 if k==0 else 1)
            states.append(dict(call=k+1,reason=g(0xff8936),commands=pump.copy(),pump_parameter=g(0xffffe4,2),valve_shadow=g(0xff89a6),flags=g(0xff8926)))
        sessions.append(dict(kind='dtc_to_sap_controller',index=f'{index:02x}',assert_calls=10,mask=1<<(index-32),states=states))
        count('dtc_sap_controller_session')

    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    coverage=[]
    for entry in ENTRIES:
        subset=[r for r in ins if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(ep.read_bytes()).hexdigest(),counts=counts,total_cases=sum(counts.values()),calls=calls,total_calls=sum(calls.values()),sessions=sessions,coverage=coverage,call_stubs=[],executed_addresses=[f'{x:08x}' for x in sorted(seen)],
        limits=['Synthetic register/RAM state; selected whole routine paths and actual children, not full interrupt scheduling.',
                'M68020 instruction engine, passive port/register memory, selected TPU request bits acknowledged at185C4.',
                'Fault IDs are internal indices, not asserted external BMW/P-code descriptions.',
                'DTC-clear/adaptation operations execute offline only. No ECU writes or access.',
                'Prior CH0 reachability uncertainty is resolved by the synchronous set_DTC child; no IRQ required for the demonstrated path.',
                'Controller transient proven only for selected normal-session states; physical pump timing and other modes unverified.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:out[k] for k in ('status','counts','total_cases','calls','total_calls')},indent=2))


if __name__=='__main__':main()
