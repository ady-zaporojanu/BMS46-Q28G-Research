"""Q28G thermostat electrical feedback and retained equipment selector; offline."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h
import native_secondary_air_q28g_retention as retained

SHA=retained.SHA
def put(m,a,v,n=1):m.put(a,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
def get(m,a,n=1):return int.from_bytes(m.get(a,n),'big')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    assert int.from_bytes(rom[0x85d0:0x85d2],'big')==0x68
    counts={};m=h.Machine(rom)
    def count(k):counts[k]=counts.get(k,0)+1
    # Only the sample accumulation slice: hardware acquisition is an injected register.
    for previous,current in product(range(256),repeat=2):
        m.reset();m.u.reg_write(h.mc.UC_M68K_REG_A2,0xff88cd);m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff88cc)
        put(m,0xff88cd,previous);put(m,0xff88cc,255);put(m,0xfffa19,current)
        m.run(0x107e4,0x107f4)
        assert get(m,0xff88cc)==(previous|current) and get(m,0xff88cd)==current
        count('feedback_adjacent_sample_pairs')
    for latch,previous,current in product(range(256),(0,255),(0,255)):
        m.reset();m.u.reg_write(h.mc.UC_M68K_REG_A2,0xff88cd);m.u.reg_write(h.mc.UC_M68K_REG_A3,0xff88cc)
        put(m,0xff88cd,previous);put(m,0xff88cc,latch);put(m,0xfffa19,current)
        m.run(0x107e4,0x107f4)
        assert get(m,0xff88cc)==(latch&(previous|current))
        count('feedback_latch_preserves_cleared_bits')
    decode=h.Machine(rom);calls=[];ack=False
    def hook(u,pc,size,data):
        if pc!=0x254ce:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        args=[get(decode,sp+k,4) for k in (4,8,12)];calls.append(args)
        if ack and args[:2]==[15,0]:put(decode,0xff961b,get(decode,0xff961b)&~32)
        u.reg_write(h.mc.UC_M68K_REG_D0,0)
        u.reg_write(h.mc.UC_M68K_REG_PC,get(decode,sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    decode.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    for sample,stamp,cache,prior,gate,ack in product(range(256),(0,8),(0,8),(0,32),(0,1),(False,True)):
        decode.reset();calls.clear()
        for ad,v in ((0xff88cc,sample),(0xff88ce,stamp),(0xff96be,cache),(0xff961b,prior),(0xff8a40,gate)):
            put(decode,ad,v)
        decode.run(0x28484)
        fault=not bool(sample&128)
        expected_calls=([[15,8,1]] if fault else [[15,0,1]] if stamp and cache and prior else []) if gate else []
        assert [c for c in calls if c[0]==15]==expected_calls
        expected_cache=cache
        if gate:
            if fault:expected_cache=8
            elif stamp and cache and (not prior or ack):expected_cache=0
            assert get(decode,0xff88cc)==255 and get(decode,0xff88ce)==0
        assert get(decode,0xff96be)&8==expected_cache
        count('electrical_decoder_set_clear_history_and_gate')
    persistence=[]
    for equipment in (0,1,0xaa,0xab):
        saved=retained.machine(rom);put(saved,0xff9805,equipment)
        retained.write(saved,[123,97,2]);retained.restored(saved)
        assert get(saved,0xff9805)==equipment
        put(saved,0xff8554,3);saved.run(0x1ebb8)
        assert get(saved,0xff855c)==(177 if equipment&1 else 197)
        persistence.append({'equipment_written':equipment,'equipment_restored':get(saved,0xff9805),'target_after_restore':get(saved,0xff855c)})
        count('equipment_writer_restore_target_chain')
    result={'status':'PASS','canonical_sha256':SHA,'cases':counts,'total':sum(counts.values()),
            'electrical_gate_word_85D0':'0068','fault_mapping':{'internal':'0F','external_bmw':'73','set_type':8,'clear_type':0},
            'equipment_persistence':persistence,
            'limits':['Sample accumulation slice uses injected MMIO bytes; no electrical voltage, physical chip or sample timing established.',
                      'Electrical decoder executes original function; DTC calls are captured, with explicit optional acknowledgement side effect for clear-path tests.',
                      'Equipment retention uses original writer/discovery/CRC/load and only substitutes electrical flash programming in memory; not physical persistence validation.']}
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({'total':result['total'],'cases':counts}))
if __name__=='__main__':main()
