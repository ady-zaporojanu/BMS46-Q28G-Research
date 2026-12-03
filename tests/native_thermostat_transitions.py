"""Q28G full controller trajectories and ICL615 fallback, original ROM only.

Temperature sequences are injected inputs, not a model of a cooling system.
"""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def put(m,a,v,n=1):m.put(a,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
def get(m,a,n=1):return int.from_bytes(m.get(a,n),'big')
def seed(m,equipment=1,temp=204,speed=186,iat=100):
    m.reset()
    for a,v in ((0xff8a40,1),(0xff8316,temp),(0xff8322,iat),(0xff832d,speed),(0xff8334,50),(0xff9805,equipment)):
        put(m,a,v)
def snapshot(m):
    return {'requests':get(m,0xff8554),'modes':get(m,0xff8555),'target':get(m,0xff855c),
            'demand_percent':get(m,0xff855e),'reference':get(m,0xff8564),
            'elapsed':get(m,0xff8568),'measurement':get(m,0xff8569),'duration':get(m,0xff856a),
            'release_counter':get(m,0xff8570,2)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    counts={};m=h.Machine(rom);m.u.mem_map(0xfe6000,0x1000)
    def count(k):counts[k]=counts.get(k,0)+1
    # Full original request -> target -> mode/adaptation -> demand task, no hooks.
    for eq,temp,speed in product((0,1),range(256),(70,186)):
        seed(m,eq,temp,speed);m.run(0x1f0fa)
        s=snapshot(m);active=(speed==186 or temp>=216)
        assert bool(s['requests']&1)==active
        if active:
            assert s['target']==(216 if temp>=216 else 177 if eq else 197)
            if temp>=204:assert s['modes']&0x20 and s['demand_percent']==100
            else:assert s['modes']&0x38==0x18
        else:assert s['demand_percent']==0
        assert 0<=s['demand_percent']<=100
        count('complete_task_initial_states')
    # High speed cannot bypass the low-IAT latch; high coolant has separate precedence.
    cold=[]
    for prior,iat,temp in product((0,0x80),(70,71,72,90,91,92),(204,216)):
        seed(m,temp=temp,iat=iat);put(m,0xff8555,prior);m.run(0x1f0fa)
        s=snapshot(m);inhibited=(iat<=71 or (prior==0x80 and iat<=91))
        assert bool(s['modes']&0x80)==inhibited
        assert bool(s['requests']&1)==(not inhibited or temp>=216)
        if inhibited and temp==204:assert s['demand_percent']==0
        cold.append({'prior_inhibit':bool(prior),'iat_raw':iat,'coolant_raw':temp,**s})
        count('low_iat_latch_and_hot_override')
    trajectories=[]
    outputs=[]
    for eq,temp in product((0,1),(203,204,216)):
        seed(m,eq,temp);m.run(0x1f0fa);demand=get(m,0xff855e);asserted=0
        for phase in range(100):
            m.run(0x1eaea);asserted+=bool(get(m,0xfe60ef)&2)
        assert asserted==demand and get(m,0xff8574)==demand
        outputs.append({'equipment':eq,'coolant_raw':temp,'target':get(m,0xff855c),
                        'demand_percent':demand,'asserted_output_phases_of_100':asserted})
        count('full_task_to_100_phase_output')
    for eq,profile in product((0,1),('constant_105C','injected_decreasing_temperature')):
        seed(m,eq);events=[];previous=None
        for call in range(1,331):
            temp=204 if profile=='constant_105C' else 204-min(27,(call-1)//3)
            put(m,0xff8316,temp);m.run(0x1f0fa);s=snapshot(m)
            assert s['target']==(177 if eq else 197)
            assert 0<=s['demand_percent']<=100
            key=(s['modes'],s['demand_percent'])
            if key!=previous:events.append({'call':call,'coolant_raw':temp,**s});previous=key
            if profile=='constant_105C':
                expected=0x27 if call<=61 else 0x23 if call<=316 else 0x20 if call==317 else 0x18
                assert s['modes']==expected and s['demand_percent']==100
            count('complete_task_trajectory_steps')
        trajectories.append({'equipment':eq,'input_profile':profile,'events':events})
    releases=[]
    for request,period in (('speed',300),('external',60),('both',300)):
        seed(m,speed=186 if request!='external' else 70)
        if request!='speed':put(m,0xff8554,0x10)
        m.run(0x1f0fa);assert get(m,0xff8554)&1
        put(m,0xff832d,70);put(m,0xff8554,get(m,0xff8554)&~0x10)
        for call in range(1,period+1):
            m.run(0x1f0fa)
            assert bool(get(m,0xff8554)&1)==(call<period),(request,call,snapshot(m))
            assert get(m,0xff8570,2)==period-call
            count('release_delay_task_steps')
        assert get(m,0xff855e)==0
        releases.append({'request':request,'calls_until_inactive':period,'final':snapshot(m)})
    # Reach the cold inhibit from an already active request, without editing timers.
    # Gradual synthetic IAT descent leaves the normal zero release timer intact.
    seed(m);m.run(0x1f0fa)
    for iat in range(99,71,-1):
        put(m,0xff8322,iat);m.run(0x1f0fa)
        assert get(m,0xff8570,2)==0 and get(m,0xff8554)&1
    put(m,0xff8322,71);wrap_events=[]
    for call in range(1,65537):
        m.run(0x1f0fa)
        assert get(m,0xff8570,2)==((65536-call)&65535)
        assert bool(get(m,0xff8554)&1)==(call<65536)
        if call in (1,2,65535,65536):wrap_events.append({'call_after_cold_entry':call,**snapshot(m)})
        count('cold_entry_from_active_zero_timer')
    assert get(m,0xff855e)==0
    # Complete ICL615 receiver: substitute message-copy helper, DTC APIs, unrelated tail.
    rx=h.Machine(rom);packet=bytes(8);dtc_return=1;dtc_calls=[]
    def hook(u,pc,size,data):
        if pc not in (0x32ed2,0x259ee,0x254ce,0x1f3de):return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        if pc==0x32ed2:rx.put(get(rx,sp+4,4),packet)
        if pc==0x254ce:dtc_calls.append([get(rx,sp+k,4) for k in (4,8,12)])
        u.reg_write(h.mc.UC_M68K_REG_D0,dtc_return if pc==0x254ce else 0)
        u.reg_write(h.mc.UC_M68K_REG_PC,get(rx,sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    rx.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def rxseed():
        rx.reset();dtc_calls.clear();put(rx,h.SP+4,0xff9200,4);put(rx,0xff9206,0xff9300,4)
    for byte0 in range(256):
        rxseed();packet=bytes([byte0,0,0,0,0,0,0,0]);put(rx,0xff8554,0xef)
        rx.run(0x33cfa)
        assert get(rx,0xff8554)==(0xef | (0x10 if byte0&0x20 else 0))
        assert get(rx,0xff85d1)&1==byte0>>7
        count('icl615_first_byte_decode')
    fallbacks=[]
    for eq,prior,bypass,fault_result,kind in product((0,1),(0,16),(0,1),(0,1),(0,0x80)):
        rxseed();dtc_return=fault_result
        for ad,v,n in ((0xff9300,1,1),(0xff9805,eq,1),(0xff8554,prior,1),
                       (0xff885e,bypass,1),(0xff89a8,kind,2),(0xff8804,9,1),(0xff8317,77,1),(0xff85d1,1,1)):
            put(rx,ad,v,n)
        rx.run(0x33cfa);applied=bool(bypass or fault_result)
        assert get(rx,0xff9300)==0
        assert get(rx,0xff8554)==(prior|(16 if eq else 0) if applied else prior)
        assert get(rx,0xff85d1)==(0 if applied else 1)
        assert get(rx,0xff8804)==(0 if applied else 9)
        assert dtc_calls==([] if bypass else [[0x1e,8 if kind else 4,1]])
        fallbacks.append({'equipment':eq,'prior_request':prior,'dtc_bypass':bypass,'dtc_return':fault_result,
                          'fault_kind_flag':kind,'fallback_applied':applied,'request_after':get(rx,0xff8554)})
        count('icl615_timeout_conditional_fallback')
    result={'status':'PASS','canonical_sha256':SHA,'cases':counts,'total':sum(counts.values()),
            'calibrations':{f'{x:04X}':rom[x] for x in (0x8257,0x8256,0x8276,0x825d,0x825e)},
            'cold_inhibit':cold,'trajectories':trajectories,'release_delays':releases,'receive_fallbacks':fallbacks,
            'output_cycles':outputs,
            'cold_inhibit_zero_timer_wrap':wrap_events,
            'limits':['Full thermostat task runs unchanged without hooks; coolant/vehicle inputs are synthetic, not a physical plant model.',
                      'ICL615 receive tests substitute transport-copy, DTC storage/query and unrelated final handler; failure-return gates are explicitly tested.',
                      'Calls are not seconds. No changed calibration, ECU communication or proof for firmware7510883.']}
    assert hashlib.sha256(a.rom.read_bytes()).hexdigest()==SHA
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({'status':'PASS','total':result['total'],'cases':counts}))
if __name__=='__main__':main()
