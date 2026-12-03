"""Generate cumulative Q28G load-parameter and mapped-estimate annotations."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_AIRLOAD_PARAMETERS_20261119_V1]'
notes={
0x1D388:'Refreshes eight calibration outputs unconditionally, in order9048,8FCE,910E,8F94,8F62,912C,9036,8FB8. All21 instructions and all real lookups tested. Direct call10CF8 in task10C26. This is a refresh body, not proof of all startup initialization or real task period. Produces gains8391/92/93, filter weights838C/E, replacement loads8394/95 and cap8396.',
0x1D3E8:'Stopped-sensor plausibility check,34/34 instructions tested: only speed8338==0, !83A0.bit2 and !8276.word.bit12. Raw836E<2240=>254CE(0x14,2,1), >63680=>(0x14,1,1), inclusive valid range plus9620.bit5=>(0x14,0,1). Sets/clears guard bit2 around check.254CE persistence substituted; arguments/temporary guard checked. Direct call10A88. Raw thresholds differ from averaged running thresholds10/3300.',
0x1CF5C:'Former handle_Lambda2 name refined by native body evidence. Runs8FF0(8334,848E)->8379; ordinary path8379*8391 gain/128 with rounding and saturation->8385, then byte filter17E66 with ROM8FB6 weight10->8386. If96A4.bit19 or96A8.bit1, copy837C to both8385/8386, bypass filter. No direct lambda sensor input or lambda integrator here.38/38 instructions reached, no substituted calls. Direct call10856.',
0x17E66:'Byte filter: weight0 holds. Otherwise step=signed16(low16((target-old)*weight+128)) ASR8; if step0 and unequal inputs take unit step toward target; byte(old+step). All65536 target/old pairs checked at canonical load-estimate weight10, plus zero hold.36/36 instructions reached, including both unit-step directions. Other weights are not newly validated.',
0x9048:'Byte curve8322->8391, raw X0,128,255; all Y128. Canonical gain is unity when1CF5C uses(estimate*gain+64)>>7. Does not establish physical scale of8322. Refreshed by1D388 with native15A42.',
0x8FCE:'3x4 gain table: inputs8322 and previous filtered/reconstructed airflow byte8378, output8392. Values126..132 used with divisor128 in1CFE8. Establishes feedback across calls, not instantaneous algebraic iteration.8378 can wrap or be retained; do not assign a globally monotonic kg/h axis.8322 units remain unverified. Real1557E tested on every byte pair.',
0x910E:'Byte curve8322->8393, raw X11,91,197 and Y144,128,113. Gain on coarse speed8334 before9058 lookup: byte((8334*gain+64)>>7); range113/128..144/128. Does not establish8322 physical units or a direct RPM axis after gain/wrap.',
0x8F94:'Word curve8336->838C: raw X50,90,170,220,300,480; Y344,365,350,374,377,441.8336 nominal10 rpm/unit at prior tested speed-producer outputs, giving500..4800 rpm endpoints. Default1CFE8 filter coefficient with divisor4096. Every16-bit input tested using real15ABC. No millisecond time constant without task timing.',
0x8F62:'Word curve8336->838E: raw X40,48,60,72,96,128,160,188,220,260; Y543,430,331,331,331,351,336,287,233,164. Nominal RPM axis400,480,600,720,960,1280,1600,1880,2200,2600. Alternative filter selected by8498.bit0, denominator4096. All16-bit inputs checked; flag source/meaning not fully decoded here.',
0x912C:'6x8 replacement-load table8334,848E->8394.8334 raw20,30,50,80,110,150 has conditional nominal RPM800,1200,2000,3200,4400,6000.848E raw3,13,41,51,64,92,194,253 remains without a verified angle/percentage scale.1CFE8 uses this byte when fault replacement selected and8498.bit0 clear. Every byte pair checked.',
0x9036:'Control-temperature curve8316->8395. X25,38,74,114 => nominal -29.25,-19.5,7.5,37.5 C using prior filtered/substituted temperature evidence. Y118,106,75,56 used as load byte when84A2!=0; diagnostic load factor3 gives354,318,225,168 mg/AS/Zylinder. Branch selector operating meaning remains separate.',
0x8FB8:'Speed curve8334->8396: X12,15,18,20,30,33; every Y255. After refresh, normal load-word cap8396<<4 is4080, packed max255 (diagnostic765 mg/AS/Zylinder). This canonical curve does not lower the cap with speed. Not an AFR or fuel-mass target.',
0xFF8378:'Upstream linkage established: used as second input of gain table8FCE to refresh8392. It is previous filtered/reconstructed flow packing from1CFE8; may be retained on replacement paths or wrap to byte. Feedback timing depends on tasks; no global instantaneous flow invariant.',
0xFF848E:'Direct writer18524 belongs to182C8 (inherited throttle-related name). Used as second raw axis in replacement912C and mapped estimate8FF0 as well as measured correction9058. Complete182C8 producer and physical scale remain follow-up; do not infer pedal percent or angle from inherited function name.',
0x10CF8:'Direct call to AirLoad_RefreshCalibrationParameters in task10C26; task previously calls speed producer1A5FE. This edge is static evidence only in this stage: no full task timing, scheduling or concurrent-state proof.',
0x1D418:'Guard83A0.bit2 is set before stopped raw-sensor diagnosis and cleared at1D45E after optional254CE request. Native call recorder asserts bit2 is set when called. Persistence/debounce side effects remain stub boundary; skipped checks preserve original guard state.'}
renames={0x1D388:('PROVISIONAL_CAL_CONSUMER_01D388','AirLoad_RefreshCalibrationParameters'),
         0x1D3E8:('handler_HFM2','Airflow_CheckStoppedSensorPlausibility'),
         0x1CF5C:('handle_Lambda2','AirLoad_UpdateMappedEstimate')}
src=(ROOT/'ghidra_scripts/ApplyAirloadFindings.java').read_text()
src=src.replace('ApplyAirloadFindings','ApplyAirloadParameterFindings').replace('[BMWLAB_AIRLOAD_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'        long[] entries={'+','.join(hex(ad) for ad in renames)+'};\n        String[] oldNames={'+','.join(json.dumps(n[0]) for n in renames.values())+'};\n        String[] names={'+','.join(json.dumps(n[1]) for n in renames.values())+'};\n'+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('airload-producer.md; native-airload.json; airload-evidence.json.','airload-parameter-sources.md; native-airload-parameters.json; native-load-estimate.json; airload-parameters-evidence.json.').replace('BMS46_AIRLOAD_','BMS46_AIRLOAD_PARAMETERS_')
(ROOT/'ghidra_scripts/ApplyAirloadParameterFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_airload_project.py').read_text().replace('airflow/load notes','load parameter notes').replace('[BMWLAB_AIRLOAD_20261119_V1]',MARK)
src=src.replace("'gzf','native','output'","'gzf','native','estimate','output'")
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+'    expected='+repr({f'{ad:08x}':names for ad,names in renames.items()})+'\n'+src[e:]
src=src.replace('len(notes)==20','len(notes)==16').replace('new_notes=20','new_notes=16').replace('==145975','==204088').replace("with_name('airload-evidence.json')","with_name('airload-parameters-evidence.json')")
needle="    seen={int(x,16) for x in native['executed_addresses']}"
src=src.replace(needle,"""    estimate=json.loads(args.estimate.read_text(encoding='utf-8'))
    assert estimate['status']=='PASS' and estimate['firmware_sha256']==SHA
    assert estimate['total_cases']==sum(estimate['counts'].values())==131145
    assert native['load_evidence_sha256']==hashlib.sha256(args.native.with_name('airload-evidence.json').read_bytes()).hexdigest()
    seen={int(x,16) for x in native['executed_addresses']+estimate['executed_addresses']}""")
s=src.index('    for entry,total,wanted,excluded in ');e=src.index('\n        subset=',s)
src=src[:s]+"    for entry,total,wanted,excluded in ((0x1D388,21,21,[]),(0x1D3E8,34,34,[]),(0x1CF5C,38,38,[]),(0x17E66,36,36,[]),(0x15A42,45,44,['00015a86']),(0x15ABC,45,44,['00015b06']),(0x1557E,150,148,['0001567a','000156c4'])):"+src[e:]
src=src.replace('airload-instruction-coverage.json','airload-parameters-instruction-coverage.json').replace("coverage=coverage,scope=","estimate_result_sha256=hashlib.sha256(args.estimate.read_bytes()).hexdigest(),\n        coverage=coverage,scope=")
src=src.replace("native_cases=native['total_cases']","native_cases=native['total_cases']+estimate['total_cases']")
(ROOT/'tools/verify_airload_parameters_project.py').write_text(src,encoding='utf-8')
print('Generated16 notes,3 alias-preserving renames and cumulative verifier')
