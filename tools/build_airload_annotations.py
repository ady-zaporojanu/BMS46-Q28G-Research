"""Generate reproducible cumulative Q28G airflow/load notes and archive verifier."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_AIRLOAD_20261119_V1]'
notes={
0x1CECC:'Complete 40-instruction signed sensor accumulator checked on every 16-bit sensor input and sequential handoffs. Copies FFF3CA to FF836E; table14BC2 index=(sensor+64)>>7. Normal path adds signed sample plus nonzero deferred slot to32-bit sum8398 and word count83A2, with wrap. Bit0 selects deferred-only overwrite. Sensor hardware and asynchronous interrupts not emulated. Direct call107DE.',
0x1CFE8:'Complete 260-instruction measured/filtered/substitute load producer tested against whole non-stack RAM model;258 instructions reached, two excluded by canonical arithmetic bounds. Real1557E lookup and17FB2 filter execute. Diagnostic254CE substituted with argument checks; no persistence side effects. Priority:84A2 replacement, then96A4.bit20/96A8.bit0 replacement, else filtered/capped load. Direct call10B8A. No AFR or fuel-quantity target established.',
0x17FB2:'Unsigned word target/old/weight filter: weight0 holds; otherwise step=signed32((target-old)*weight) ASR12; zero step with unequal inputs takes unit step; returns word(old+step). Large weights can overflow product or overshoot;4096 gives target. Negative unit-step17FF8/17FFA excluded for these word ranges,34/36 reached. Caller1CFE8 caps result at8396<<4.',
0x14BC2:'Canonical513-entry signed16 sensor table, addressed by1CECC with(sensor_word+64)>>7, including index512 at upper end. Values -370..3722; negative entries sign-extended before accumulation. No volts/ADC electrical transfer or sampling frequency established.',
0x9058:'12x12 byte correction table executed by real1557E inside1CFE8 for all65536 input pairs. InputsFF8388,FF848E; outputFF8390.8388=byte((8334*8393+64)>>7), which can wrap.8334 coarse RPM is known, but do not assign direct RPM or physical units to both adjusted axes without upstream gain/signal evidence.',
0xFF8398:'Airflow sample sum,32-bit wrapping, from1CECC.1CFE8 snapshots and clears with word count83A2. Signed sum<=0 becomes average0; positive sum divided unsigned by count, unguarded if count0. Converted average saturation at8370 does not cap the average used for later gain multiplication.',
0xFF839C:'Single signed deferred airflow sample. Producer overwrites while consumer bit0 is set; otherwise nonzero value is added and counted once then cleared. Zero is empty sentinel, so a deferred zero does not add a count. Not a lossless multi-sample queue; no asynchronous timing proof.',
0xFF83A0:'Observed flags: bit0 consumer snapshot / producer deferred selection; bit1 producer sum/count access / consumer measurement-skip; bit2 diagnostic section guard.1CFE8 may skip measurement while still selecting/updating final load. Sequential whole-RAM tests do not validate actual interrupt atomicity.',
0xFF83A2:'16-bit wrapping sample count paired with sum8398.1CECC increments once per current sample plus once for nonzero deferred839C.1CFE8 snapshots then clears. Positive sum requires nonzero count for unguarded DIV at1D060; scheduling invariant remains unproven.',
0xFF8370:'Saturated unsigned average diagnostic precursor: min(65535, positive signed sum/count), else0. Fault request254CE(0x14,reason,1): below10 plus speed>2560 and counter>=18 =>reason2; above3300=>1; in range plus9620.bit5=>0. Gated by83A0.bit2 or8276.word.bit12. Thresholds are raw; counter is invocations, not proven milliseconds.',
0xFF8372:'Diagnostic word remains0.2 kg/h per unit. Complete1CFE8 now verified: ordinary path stores corrected measured flow; fault replacement reconstructs flow from replacement load and speed. Measurement skip can retain prior value;84A2 load replacement does not itself replace this flow. Do not assume it always represents a current physical sensor measurement.',
0xFF8374:'Path-dependent packed airflow: ordinary1CFE8 min(255,(8372+8)>>4), nominal3.2 kg/h step before saturation. Fault replacement uses low byte without saturation. Verified replacement load255,speed65535 gives word4700 but byte38. Thus not globally monotonic and not an all-path physical conversion. Earlier static-only limitation is superseded by this bounded native producer check.',
0xFF8376:'Filtered-load reconstructed flow word in normal branch: (floor(capped_load*2*speed/56889)+2)>>1. Canonical cap<=4080 and speed<=65535 imply maximum4701; word saturation branch1D348/1D350 unreachable here. Packed8378 is low byte((word+8)>>4), so maximum example4701 becomes38. Replacement branches retain8376/78.',
0xFF837A:'Final load word:84A2=>8395<<4; fault flags=>replacement byte<<4; otherwise17FB2(raw837E,old837A,weight838C/838E) capped at8396<<4. Final mirror8382 and packed8384 updated on all paths. Normal branch also packs837C and conditionally refreshes8376/78 after fault flags rechecked.',
0xFF837C:'Direct diagnostic load byte has3 mg/AS/Zylinder per unit. Complete producer now natively checked across measured/filter/replacement priorities. Represents air mass per intake stroke per cylinder, not injected fuel mass or AFR. Replacement byte computed from demand can truncate; physical plausibility not established for arbitrary RAM states.',
0xFF8388:'Gain-adjusted coarse speed input for correction9058: low byte((FF8334*FF8393+64)>>7). FF8334 nominal40 rpm step established previously; unknown gain producer and byte wrap prevent a universal direct RPM label for this table axis.',
0x1D060:'Unsigned average division has no count-zero guard after signed sum>0. Synthetic positive sum/count0 raises native fixture divide exception. No claim real scheduler reaches state or real exception recovery has been analyzed. Nonpositive sum bypasses division.',
0x1D24E:'Computed replacement load divides2*demand*85 by speed word without zero guard; both dynamic8430 and constant917A demand tested at speed0 as fixture exceptions. Low quotient byte stored, no saturation. Static byte replacement and normal measured load handle speed0 separately.',
0x1D348:'Saturation write plus BRA1D350 excluded by canonical bound: filtered load<=4080,speed<=65535,k=56889 => reconstructed flow<=4701. All other258/260 main-body instructions reached. Fault-bit recheck may suppress update if state changes asynchronously; no interrupt-edge validation.',
0x17FF8:'Negative unit-step fallback and BRA17FFA unreachable for unsigned16 target/old/weight: nonzero negative product magnitude<=65535^2 leaves>=131071 before32-bit wrap to0, so signed product cannot be0..4095. Arithmetic ASR12 cannot yield0 on that path. Positive unit-step fallback is exercised.'}

src=(ROOT/'ghidra_scripts/ApplyCoolantSignalFindings.java').read_text(encoding='utf-8')
src=src.replace('ApplyCoolantSignalFindings','ApplyAirloadFindings').replace('[BMWLAB_COOLANT_SIGNALS_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x1cecc,0x1cfe8};
        String[] oldNames={"UNKNOWN_FUN_01CECC","PROVISIONAL_CAL_CONSUMER_01CFE8"};
        String[] names={"Airflow_AccumulateSensorSample","AirLoad_UpdateMeasuredAndSubstitute"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('coolant-load-scaling.md; native-coolant-signals.json; coolant-load-evidence.json.','airload-producer.md; native-airload.json; airload-evidence.json.').replace('BMS46_COOLANT_SIGNALS_','BMS46_AIRLOAD_')
(ROOT/'ghidra_scripts/ApplyAirloadFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_coolant_signals_project.py').read_text(encoding='utf-8').replace('coolant-signal notes','airflow/load notes').replace('[BMWLAB_COOLANT_SIGNALS_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0001cecc':('UNKNOWN_FUN_01CECC','Airflow_AccumulateSensorSample'),\n              '0001cfe8':('PROVISIONAL_CAL_CONSUMER_01CFE8','AirLoad_UpdateMeasuredAndSubstitute')}\n"+src[e:]
src=src.replace('==221344','==145975').replace('len(notes)==18','len(notes)==20').replace('new_notes=18','new_notes=20').replace('coolant-load-evidence.json','airload-evidence.json').replace('coolant-signals-instruction-coverage.json','airload-instruction-coverage.json')
s=src.index('    for entry,total,wanted,excluded in ');e=src.index('\n        subset=',s)
src=src[:s]+"    for entry,total,wanted,excluded in ((0x1CECC,40,40,[]),(0x1CFE8,260,258,['0001d348','0001d350']),(0x17FB2,36,34,['00017ff8','00017ffa'])):"+src[e:]
(ROOT/'tools/verify_airload_project.py').write_text(src,encoding='utf-8')
print('Generated20 notes,2 alias-preserving renames and cumulative verifier')
