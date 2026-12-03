"""Original Q28G air-flow accumulation and complete load calculation, bounded synthetic RAM."""
import argparse
import hashlib
import json
import random
from itertools import product
from pathlib import Path
import native_machine as h
from native_lambda_integrator import SHA
from native_lambda_parameters import lookup


def s32(v):
    v&=0xFFFFFFFF
    return v if v<0x80000000 else v-0x100000000


def filter_word(target,old,weight):
    if not weight:return old
    step=s32((target-old)*weight)>>12
    if not step and target!=old:step=1 if target>old else -1
    return (old+step)&65535


def model(memory,rom,ev,entry):
    out=bytearray(memory);calls=[]
    def g(ad,n=1):return int.from_bytes(out[ad&65535:(ad&65535)+n],'big')
    def p(ad,v,n=1):out[ad&65535:(ad&65535)+n]=(v&((1<<(8*n))-1)).to_bytes(n,'big')
    def r(ad,n=1):return int.from_bytes(rom[ad:ad+n],'big')
    if entry==0x1CECC:
        # Snapshot exchange bits are observable memory, not a simulated interrupt lock.
        flags=g(0xFF83A0)&~2;total=g(0xFF8398,4);count=g(0xFF83A2,2)
        p(0xFF83A0,flags);sensor=g(0xFFF3CA,2);p(0xFF836E,sensor,2)
        sample=ev['sensor_table']['signed_values'][(sensor+64)>>7]
        if flags&1:p(0xFF839C,sample,4)
        else:
            total+=sample;count+=1
            if g(0xFF839C,4):total+=g(0xFF839C,4);count+=1;p(0xFF839C,0,4)
            p(0xFF8398,total,4);p(0xFF83A2,count,2)
        return out,calls
    assert entry==0x1CFE8
    rpm=g(0xFF8338,2);k=r(0x8F60,2)
    p(0xFF83A1,0 if rpm<r(0x9124,2) else min(255,g(0xFF83A1)+1))
    if not g(0xFF83A0)&2:
        total=g(0xFF8398,4);count=g(0xFF83A2,2)
        p(0xFF83A2,0,2);p(0xFF8398,0,4);p(0xFF83A0,g(0xFF83A0)&~1)
        assert s32(total)<=0 or count, 'positive accumulator with zero count'
        average=total//count if s32(total)>0 else 0
        p(0xFF8370,min(65535,average),2)
        if not g(0xFF83A0)&4 and not g(0xFF8276,2)&4096:
            reason=None
            if g(0xFF8370,2)<r(0x911E,2):
                if rpm>r(0x9122,2) and g(0xFF83A1)>=r(0x9126):reason=2
            elif g(0xFF8370,2)>r(0x9120,2):reason=1
            elif g(0xFF9620)&32:reason=0
            if reason is not None:calls.append([0x14,reason,1])
            p(0xFF83A0,g(0xFF83A0)&~4)
        flow=((average*g(0xFF8392)+64)&0xFFFFFFFF)>>7
        p(0xFF8388,(g(0xFF8334)*g(0xFF8393)+64)>>7)
        t=ev['table'];correction=lookup(t,g(int(t['input_addresses'][0],16)),g(int(t['input_addresses'][1],16)))
        p(int(t['output_address'],16),correction)
        flow=min(65535,((flow*correction+64)&0xFFFFFFFF)>>7)
        raw_load=min(65535,k*flow//rpm) if rpm else 65535
        p(0xFF837E,raw_load,2);p(0xFF8380,min(255,(raw_load+8)>>4))
        p(0xFF8372,flow,2);p(0xFF8374,min(255,(flow+8)>>4))
    if g(0xFF84A2):
        load=g(0xFF8395);p(0xFF837C,load);p(0xFF837A,load<<4,2)
    elif g(0xFF96A4,4)&(1<<20) or g(0xFF96A8,4)&1:
        if g(0xFF8498)&1:
            demand=r(0x917A,2) if g(0xFF96A4,4)&(1<<17) else g(0xFF8430,2)
            assert rpm, 'computed replacement load divides by zero speed'
            load=(2*demand*r(0x9178)//rpm)&255
        else:load=g(0xFF8394)
        p(0xFF837C,load);p(0xFF837A,load<<4,2);p(0xFF8380,load);p(0xFF837E,load<<4,2)
        flow=((load<<4)*rpm+k//2)//k
        p(0xFF8372,flow,2);p(0xFF8374,(flow+8)>>4) # deliberate byte wrap, no saturation
    else:
        weight=g(0xFF838E if g(0xFF8498)&1 else 0xFF838C,2)
        load=min(filter_word(g(0xFF837E,2),g(0xFF837A,2),weight),g(0xFF8396)<<4)
        flow=((load*2*rpm)//k+2)>>1
        p(0xFF837A,load,2);p(0xFF837C,(load+8)>>4)
        p(0xFF8376,min(65535,flow),2);p(0xFF8378,(min(65535,flow)+8)>>4)
    p(0xFF8382,g(0xFF837A,2),2);p(0xFF8384,(g(0xFF837A,2)+8)>>4)
    return out,calls


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('rom','evidence','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    ev=json.loads(a.evidence.read_text(encoding='utf-8'));assert ev['firmware_sha256']==SHA
    for row in ev['instructions']:
        off=int(row['address'],16);assert rom[off:off+row['length']].hex()==row['bytes']
    m=h.Machine(rom);seen=set();calls=[];counts={};answer=0;examples=[]
    def g(ad,n=1):return int.from_bytes(m.get(ad,n),'big')
    def put(ad,v,n=1):m.put(ad,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
    def hook(u,pc,size,data):
        if 0x1CECC<=pc<=0x1CF5A or 0x1CFE8<=pc<=0x1D386 or 0x17FB2<=pc<=0x18004:seen.add(pc)
        if pc!=0x254CE:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7);calls.append([g(sp+i,4) for i in (4,8,12)])
        u.reg_write(h.mc.UC_M68K_REG_D0,answer);u.reg_write(h.mc.UC_M68K_REG_PC,g(sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    def init():
        m.reset();put(0xFF8338,12800,2);put(0xFF8334,50);put(0xFF8392,128);put(0xFF8393,128)
        put(0xFF8396,255);put(0xFF838C,4096,2);put(0xFF838E,4096,2);put(0xFF83A2,1,2)
    def run(group,entry):
        calls.clear();expected,wanted=model(m.get(0xFF0000,65536),rom,ev,entry)
        saved={r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:15]}
        m.run(entry);actual=bytearray(m.get(0xFF0000,65536));expected[0x9A00:0x9C04]=actual[0x9A00:0x9C04]
        assert actual==expected,(group,hex(entry),[(hex(i+0xFF0000),expected[i],actual[i]) for i in range(65536) if actual[i]!=expected[i]][:10])
        assert calls==wanted,(group,calls,wanted)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())
        counts[group]=counts.get(group,0)+1
    for sensor in range(65536):
        init();put(0xFFF3CA,sensor,2);put(0xFF8398,0x7FFFFF00,4);put(0xFF83A2,sensor,2)
        put(0xFF83A0,sensor&7);put(0xFF839C,(0,300,0xFFFFFF00)[sensor%3],4)
        run('accumulator_full_sensor_grid',0x1CECC)
    for x,y in product(range(256),repeat=2):
        init();put(0xFF8334,x);put(0xFF848E,y);put(0xFF8398,((x+y)*131)&65535,4)
        run('correction_all_axis_pairs',0x1CFE8)
    for total,count,mode in product((0,1,9,10,3300,3301,65535,65536,0x7FFFFFFF,0x80000000,0xFFFFFFFF),(1,2,255,65535),(0,2,4,6)):
        init();put(0xFF8398,total,4);put(0xFF83A2,count,2);put(0xFF83A0,mode)
        put(0xFF83A1,17);put(0xFF9620,32);run('average_saturation_and_lock_flags',0x1CFE8)
    for rpm,counter,total,oldfault,gate in product((1279,1280,2560,2561),(0,16,17,18,254,255),(9,10,3300,3301),(0,32),(0,4096)):
        init();put(0xFF8338,rpm,2);put(0xFF83A1,counter);put(0xFF8398,total,4)
        put(0xFF9620,oldfault);put(0xFF8276,gate,2);run('diagnostic_request_boundaries',0x1CFE8)
    for mode,error,secondary,throttle,const,rpm in product((0,1),(0,1),(0,1),(0,1),(0,1),(1,12800,65535)):
        init();put(0xFF84A2,mode);put(0xFF96A4,(error<<20)|(const<<17),4);put(0xFF96A8,secondary,4);put(0xFF8498,throttle)
        put(0xFF8338,rpm,2);put(0xFF8430,65535,2);put(0xFF8394,254);put(0xFF8395,253);put(0xFF8398,3000,4)
        run('replacement_priority_and_modes',0x1CFE8)
    # Explicit wrapped flow byte on fallback versus saturated measured flow byte.
    init();put(0xFF83A0,2);put(0xFF96A4,1<<20,4);put(0xFF8394,255);put(0xFF8338,65535,2)
    run('fallback_flow_byte_wrap',0x1CFE8)
    examples.append(dict(case='fallback load255 speed65535',flow_word=g(0xFF8372,2),flow_byte=g(0xFF8374),load_byte=g(0xFF837C)))
    # The zero-speed measured branch shares a destination with load saturation;
    # instruction coverage alone does not establish this particular edge.
    for total in (0,100,65535):
        init();put(0xFF8338,0,2);put(0xFF8398,total,4)
        run('zero_speed_measured_path',0x1CFE8)
        assert g(0xFF837E,2)==65535
    init();put(0xFF8338,0,2);put(0xFF96A4,1<<20,4);put(0xFF8394,100)
    run('zero_speed_byte_replacement',0x1CFE8)
    assert g(0xFF8372,2)==0 and g(0xFF837C)==100
    init();put(0xFF83A0,2);put(0xFF8338,65535,2);put(0xFF837E,4080,2)
    run('maximum_filtered_flow_bound',0x1CFE8)
    assert g(0xFF8376,2)==4701 and g(0xFF8378)==38
    examples.append(dict(case='filtered load4080 speed65535',flow_word=g(0xFF8376,2),flow_byte=g(0xFF8378)))
    rng=random.Random(0x1CFE8)
    for _ in range(12000):
        init()
        for ad in (0xFF8334,0xFF848E,0xFF8392,0xFF8393,0xFF8394,0xFF8395,0xFF8396,0xFF83A0,0xFF83A1,0xFF84A2,0xFF8498,0xFF9620):put(ad,rng.randrange(256))
        for ad in (0xFF8338,0xFF83A2,0xFF837A,0xFF837E,0xFF8430,0xFF838C,0xFF838E):put(ad,rng.randrange(1,65536),2)
        put(0xFF8398,rng.getrandbits(32),4);put(0xFF96A4,rng.getrandbits(32),4);put(0xFF96A8,rng.getrandbits(32),4);answer=rng.getrandbits(32)
        run('random_full_load_states',0x1CFE8)
    for target,old,weight in product((0,1,4095,4096,32768,65534,65535),(0,1,4095,4096,32768,65534,65535),(0,1,2,4095,4096,4097,32767,32768,65535)):
        init();put(h.SP+4,target,4);put(h.SP+8,old,4);put(h.SP+12,weight,4);m.run(0x17FB2)
        assert m.u.reg_read(h.mc.UC_M68K_REG_D0)&65535==filter_word(target,old,weight)
        counts['filter_word_weight_boundaries']=counts.get('filter_word_weight_boundaries',0)+1
    # Sequential producer/consumer handoff, no claim of asynchronous interrupt simulation.
    init()
    for i in range(1500):
        put(0xFFF3CA,(i*7919)&65535,2);put(0xFF83A0,1 if i%3==0 else 0)
        run('sequential_accumulation',0x1CECC)
        if i%5==4:put(0xFF83A0,0);run('sequential_consumption',0x1CFE8)
    traps=[]
    for name,computed,const in (('positive_sum_zero_count',False,False),('zero_speed_dynamic_replacement',True,False),('zero_speed_constant_replacement',True,True)):
        init()
        if computed:
            put(0xFF83A0,2);put(0xFF96A4,(1<<20)|((1<<17) if const else 0),4);put(0xFF8498,1);put(0xFF8338,0,2)
        else:put(0xFF8398,1,4);put(0xFF83A2,0,2)
        try:m.run(0x1CFE8)
        except h.uc.UcError as ex:
            pc=m.u.reg_read(h.mc.UC_M68K_REG_PC)
            assert ex.errno==h.uc.UC_ERR_EXCEPTION and pc==(0x1D24E if computed else 0x1D060),(name,pc,str(ex))
            traps.append(dict(case=name,instruction=f'{pc:08X}',fixture_exception=str(ex)))
        else:raise AssertionError('Expected unguarded divide by zero: '+name)
    coverage=[]
    for entry in ('0001cecc','0001cfe8','00017fb2'):
        rows=[r for r in ev['instructions'] if r['function']==entry]
        missing=[r['address'] for r in rows if int(r['address'],16) not in seen]
        expected={'0001cecc':(40,[]),'0001cfe8':(260,['0001d348','0001d350']),
                  '00017fb2':(36,['00017ff8','00017ffa'])}
        assert (len(rows),missing)==expected[entry],(entry,len(rows),missing)
        coverage.append(dict(function=entry,instructions=len(rows),executed=len(rows)-len(missing),missing=missing))
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
        total_cases=sum(counts.values()),counts=counts,coverage=coverage,divide_by_zero_checks=traps,examples=examples,
        executed_addresses=[f'{v:08X}' for v in sorted(seen)],
        limits=['254CE diagnostic storage substituted; call arguments checked. Original1557E table lookup and17FB2 filter execute.',
                'SensorFFF3CA supplied as RAM. Sequential handoff checks are not asynchronous interrupt/hardware validation.',
                'Positive accumulator requires nonzero count; computed replacement requires nonzero speed. Three invalid-state divides tested separately as fixture exceptions.',
                'Coverage is bounded instruction reachability, not exhaustive state/branch coverage. No firmware modification or ECU access.'])
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print('PASS',out['total_cases'],'cases;',coverage,'traps',traps)


if __name__=='__main__':main()
