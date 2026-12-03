"""Q28G temperature producers and coupled fan/thermostat paths, offline only."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
def put(m,a,v,n=1):m.put(a,(v&((1<<(8*n))-1)).to_bytes(n,'big'))
def get(m,a,n=1):return int.from_bytes(m.get(a,n),'big')
def smooth(target,previous,gain):
    delta=((target-previous)*gain)>>8
    if target!=previous and delta==0:delta=1 if target>previous else -1
    return (previous+delta)&65535 if gain else previous
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();rom=a.rom.read_bytes();assert hashlib.sha256(rom).hexdigest()==SHA
    m=h.Machine(rom);dtc_return=0;dtc=[];counts={}
    def count(k):counts[k]=counts.get(k,0)+1
    def hook(u,pc,size,data):
        if pc!=0x254ce:return
        sp=u.reg_read(h.mc.UC_M68K_REG_A7)
        dtc.append([get(m,sp+k,4) for k in (4,8,12)])
        u.reg_write(h.mc.UC_M68K_REG_D0,dtc_return)
        u.reg_write(h.mc.UC_M68K_REG_PC,get(m,sp,4));u.reg_write(h.mc.UC_M68K_REG_A7,sp+4)
    m.u.hook_add(h.uc.UC_HOOK_CODE,hook)
    sensors=[('engine',0x1786e,0xfff3cc,0x150f2,0xff8314,0xff830a,0xff8316,0x8583),
             ('intake',0x17bb0,0xfff3ce,0x15166,0xff8320,0xff830c,0xff8322,0x8584),
             ('outlet',0x17ae2,0xfff3d0,0x15130,0xff8326,0xff830e,0xff8328,0x8585)]
    curves=[]
    for name,entry,adc,table,diagnostic,filtered,out,gain in sensors:
        n=int.from_bytes(rom[table+8:table+10],'big')
        words=[int.from_bytes(rom[x:x+2],'big') for x in range(table+10,table+10+4*n,2)]
        curves.append({'sensor':name,'descriptor':f'{table:08X}','adc_register':f'{adc:08X}',
                       'diagnostic_word':f'{diagnostic:08X}','filtered_word':f'{filtered:08X}',
                       'controller_byte':f'{out:08X}','axis':words[:n],'values':words[n:],'filter_gain':rom[gain]})
        for raw,old in product(range(0,65536,64),(0,32768,65535)):
            m.reset();dtc.clear();put(m,adc,raw,2);put(m,filtered,old,2);put(m,0xff8256,65535,2)
            m.run(entry)
            want=smooth(get(m,diagnostic,2),old,rom[gain])
            assert get(m,filtered,2)==want,(name,raw,old,get(m,diagnostic,2),get(m,filtered,2),want)
            assert get(m,out)==want>>8
            count('native_lookup_and_filtered_sensor_path')
    # Real lookup and filter stay active; DTC response controls fallback branch only.
    faults=[];dtc_return=1
    for estimate,raw in product((0,100,138,139,200),(0,65535)):
        m.reset();dtc.clear();put(m,0xfff3cc,raw,2);put(m,0xff831c,estimate<<8,2);put(m,0xff8256,65535,2)
        m.run(0x1786e)
        expected=estimate if estimate<139 else 207
        assert get(m,0xff8316)==expected and get(m,0xff830a,2)==expected<<8
        assert get(m,0xff8319)==255
        faults.append({'sensor':'engine','adc':raw,'estimated_raw':estimate,'controller_raw':get(m,0xff8316),'dtc_calls':list(dtc)})
        count('engine_fault_substitution')
    for raw in (0,65535):
        m.reset();dtc.clear();put(m,0xfff3ce,raw,2);m.run(0x17bb0)
        assert get(m,0xff8322)==132 and get(m,0xff830c,2)==132<<8
        faults.append({'sensor':'intake','adc':raw,'controller_raw':132,'dtc_calls':list(dtc)})
        count('intake_fault_substitution')
        m.reset();dtc.clear();put(m,0xfff3d0,raw,2);put(m,0xff830e,32768,2);m.run(0x17ae2)
        assert get(m,0xff830e,2)==smooth(get(m,0xff8326,2),32768,3)
        faults.append({'sensor':'outlet','adc':raw,'controller_raw':get(m,0xff8328),'dtc_calls':list(dtc)})
        count('outlet_dtc_return_does_not_replace_filtered_input')
    # Same software cooling request and sensor bytes, different vehicle-speed influence.
    coupled=[];fan=h.Machine(rom);fan.u.mem_map(0xfe6000,0x1000)
    for speed,extra in product((0,70,160,165,169,170,186),(0,1)):
        fan.reset()
        for ad,v in ((0xff8a40,1),(0xff8316,204),(0xff8328,204),(0xff8322,100),(0xff8334,50),
                     (0xff832d,speed),(0xff832c,145),(0xff8804,15),(0xff85d1,1),(0xff8554,16)):
            put(fan,ad,v)
        put(fan,0xff96a4,(1<<23) if extra else 0,4)
        for call in range(320):
            for entry in (0x23bd2,0x1f0fa,0x23ef2,0x1eaea):fan.run(entry)
            count('coupled_thermal_and_fan_task_steps')
        assert get(fan,0xff855c)==177 and get(fan,0xff8574)==100
        if speed>=170:assert get(fan,0xff8814)==0 and get(fan,0xff8818)==0
        coupled.append({'speed':speed,'extra_fault_request':bool(extra),'target_raw':get(fan,0xff855c),
                        'heater_demand_percent':get(fan,0xff8574),'fan_speed_factor':get(fan,0xff8814),
                        'fan_command_raw':get(fan,0xff8818),'tpu_parameter':get(fan,0xffffc4,2)})
    # Actual analog response packs lookup words, not the filtered/substituted bytes.
    diagnostic=h.Machine(rom)
    for value in range(256):
        diagnostic.reset();put(diagnostic,0xff8998,0xff9000,4);put(diagnostic,0xff899c,0xff9100,4)
        put(diagnostic,0xff9003,3)
        words=(value*257,(255-value)*257,(value*257)^0x1234)
        for ad,word in zip((0xff8314,0xff8320,0xff8326),words):put(diagnostic,ad,word,2)
        for ad in (0xff8316,0xff8322,0xff8328):put(diagnostic,ad,55)
        put(diagnostic,0xff8818,value);put(diagnostic,0xff8574,100)
        diagnostic.run(0x24830)
        assert [get(diagnostic,0xff9100+off,2) for off in (5,7,44)]==list(words)
        assert get(diagnostic,0xff912e)==value and get(diagnostic,0xff912f)==100
        count('diagnostic_raw_words_distinct_from_controller_bytes')
    out={'status':'PASS','canonical_sha256':SHA,'cases':counts,'total':sum(counts.values()),
         'temperature_producers':curves,'fault_cases':faults,'coupled_scenarios':coupled,
         'limits':['Native temperature lookup/filter routines execute; DTC storage is substituted with explicit return values and does not create real fault-state bits.',
                   'ADC register contents are injected, not voltages or sensor wiring; table output is not a measured physical sensor response.',
                   'Coupled calls use explicit sequential ordering and synthetic constant inputs, not the complete IRQ scheduler or physical cooling system.',
                   'Fan command and TPU parameter are not measured fan RPM. No firmware modification or ECU communication.']}
    a.output.write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps({'total':out['total'],'cases':counts}))
if __name__=='__main__':main()
