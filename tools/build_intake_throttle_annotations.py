"""Generate cumulative intake/throttle notes and a strict preservation verifier."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_INTAKE_THROTTLE_20261119_V1]'
notes={
0x17BB0:'Complete intake-temperature producer,53/53 instructions reached against whole non-stack RAM model. Raw FFF3CE->831E; native15ABC curve15166->8320. Diagnostic254CE arguments checked with controlled return. Normal native17F0E filter weight48->830C, high byte->8322. Returned diagnostic low byte nonzero substitutes132 and0x8400, but leaves unfiltered8320. Sensor electrical behavior and diagnostic persistence not simulated.',
0x15166:'Canonical ten-point word curve converts831E to8320 in17BB0. Input points3648,8960,12800,18304,28544,41024,52416,56704,59840,62080; outputs57344..2731 descending. Real15ABC checked over full16-bit sensor range. BEST2 temperature conversion applies to unfiltered output; no input volts/resistance scale established.',
0x17BE2:'Intake plausibility compares raw sensor with1280/64512, strict below/above; in-range including endpoints may request clear when9621.bit5 set. Request254CE(0x15,reason,1), reason2 low,1 high,0 in-range. Substitution depends on returned low byte, not merely a request. See complete17BB0 evidence; no debounce/persistence model.',
0xFF8320:'Unfiltered converted intake-temperature word. Analog response selector3 bytes7/8, BEST2 STATUS_AN_LUFTTEMPERATUR literal word*0.0029297-48 Grad C. Separate filtered/substituted control byte8322. Fallback in17BB0 retains this sensor-derived word, so diagnostic/control values may differ.',
0xFF8322:'Intake control byte=highbyte(filtered830C), or replacement132. Nominal0.75*byte-48 C; replacement51 C. This follow-up supplies the previously unverified temperature representation for9048,8FCE,910E. Not necessarily instantaneous sensor temperature. Byte fraction is discarded after filtering.',
0x9048:'Follow-up to raw-only annotation:8322 is filtered/substituted intake control temperature, nominal0.75*x-48 C. Axis0,128,255=>-48,48,143.25 C. Y128 remains unity gain. This does not validate real sensor electrical calibration.',
0x8FCE:'Follow-up:8322 axis31,91,157 has nominal control temperatures-24.75,20.25,69.75 C. Second input8378 remains path-dependent filtered/reconstructed airflow packing, with previously documented retention/wrap. No universal physical scaling of second axis.',
0x910E:'Follow-up:8322 axis11,91,197=>nominal control temperatures-39.75,20.25,99.75 C. Output remains gain144,128,113 applied to coarse speed; corrected speed axis may wrap. No direct RPM label inferred for downstream gain-adjusted byte.',
0x182C8:'Complete throttle-position processing,187/187 instructions reached. Normalization uses divisor=floor(141*FFF3D4/256); raw FFF3D6<<15 divided and saturated65535. Zero divisor clears8492 but retains raw word as input to filter. Native17F0E weight48->8496; subtract highbyte9802 from filtered highbyte, clamp0=>848E. State/history and replacement branches tested; physical angle and full adaptation sources remain open. Old pedal-based alias retained only for provenance.',
0x18358:'Zero-divisor path in182C8 must not be modeled as zero filter input:8492 is cleared while D2 retains raw sensor. The normal branch later filters D2. Exact reference range exhaustively swept with other inputs fixed; arbitrary joint states not exhaustive.',
0xFF848E:'Internal relative throttle-position byte from182C8, not diagnostic percentage or physical angle. Ordinary=max(0,highbyte8496-highbyte9802); fault branch255. Inputs to9058,912C,8FF0 retain internal units. Diagnostic byte is848F with separate rounded/clipped355/256 conversion. Earlier raw-source uncertainty is narrowed by complete native producer checks.',
0x184F8:'Exact diagnostic conversion of relative D3.byte: x->5x;5x<<3+5x=45x;45x<<3-5x=355x. Add128,ASR8,cap254=>848F. The independent model initially used315; native comparison rejected it and corrected factor355 passes. No tuning change or ROM edit.',
0xFF848F:'Ordinary min(254,(355*848E+128)>>8); replacement255. Analog response selector3 offset0x30 uses this byte. BEST2 STATUS_DKP_WINKEL literal0,393701,offset0,unit%. BEST2 inspected, not VM-executed.255 is replacement context, not ordinary full throttle. At internal183 output254; higher ordinary inputs saturate.',
0xFF8498:'State from182C8: ordinary guard8594.bits5/6=>2; relative>=849A=>4; old bit1 plus relative<8499-1=>1; old bit0 plus relative>=8499=>2; old bit2 plus relative<849A-1=>2; otherwise retain. Threshold-minus-one is signed, not byte wrap. Replacement uses separate airflow/load/speed thresholds. State consumers and complete semantic names remain follow-up.',
0xFF849B:'Positive raw-sensor difference from182C8: clamp((rawFFF3D6-old849E) ASR7,0,255). Then849E=old849C,849C=raw. Replacement writes0 and retains both history words. No derivative per second without cadence evidence.',
0x24890:'Intake diagnostic serialization:8320 word copied into selector3 response bytes7/8, exhaustive65536 word values checked. BEST2 STATUS_AN_LUFTTEMPERATUR reads these offsets and converts word*0.0029297-48 Grad C. This is not the filtered/substituted8322 byte.',
0x24A58:'Throttle diagnostic serialization:848F byte into selector3 response offset0x30, checked with all byte values in65536 response tests. STATUS_DKP_WINKEL applies literal0,393701 and percent unit. Does not serialize848E directly. Unrelated query1E8F6 substituted only for response-builder test.'}
renames={0x17BB0:('handler_Engine_IAT','IntakeTemperature_UpdateFilteredControl'),
         0x182C8:('get_Engine_Throttle_Pedal','Throttle_UpdateNormalizedPositionAndState')}

def main():
    src=(ROOT/'ghidra_scripts/ApplyAirloadFindings.java').read_text()
    src=src.replace('ApplyAirloadFindings','ApplyIntakeThrottleFindings').replace('[BMWLAB_AIRLOAD_20261119_V1]',MARK)
    s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
    src=src[:s]+'        long[] entries={'+','.join(hex(ad) for ad in renames)+'};\n        String[] oldNames={'+','.join(json.dumps(n[0]) for n in renames.values())+'};\n        String[] names={'+','.join(json.dumps(n[1]) for n in renames.values())+'};\n'+src[e:]
    s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
    src=src[:s]+'        long[] addresses={'+','.join(hex(ad) for ad in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in notes.values())+'\n        };\n'+src[e:]
    src=src.replace('airload-producer.md; native-airload.json; airload-evidence.json.','intake-throttle-signals.md; native-intake-throttle.json; intake-throttle-evidence.json.').replace('BMS46_AIRLOAD_','BMS46_INTAKE_THROTTLE_')
    (ROOT/'ghidra_scripts/ApplyIntakeThrottleFindings.java').write_bytes(src.encode('utf-8'))
    src=(ROOT/'tools/verify_airload_project.py').read_text().replace('airflow/load notes','intake/throttle notes').replace('[BMWLAB_AIRLOAD_20261119_V1]',MARK)
    s=src.index('    expected={');e=src.index('    assert set(renames)',s)
    src=src[:s]+'    expected='+repr({f'{ad:08x}':names for ad,names in renames.items()})+'\n'+src[e:]
    src=src.replace('len(notes)==20',f'len(notes)=={len(notes)}').replace('new_notes=20',f'new_notes={len(notes)}').replace('==145975','==348760').replace("with_name('airload-evidence.json')","with_name('intake-throttle-evidence.json')")
    s=src.index('    for entry,total,wanted,excluded in ');e=src.index('\n        subset=',s)
    src=src[:s]+"    for entry,total,wanted,excluded in ((0x17BB0,53,53,[]),(0x182C8,187,187,[]),(0x17F0E,35,33,['00017f52','00017f54']),(0x15ABC,45,44,['00015b06'])):"+src[e:]
    src=src.replace('airload-instruction-coverage.json','intake-throttle-instruction-coverage.json')
    src=src.replace("'instruction_count','is_thunk','no_return'", "'instruction_count','is_thunk','no_return','variables','signature_source','namespace','callers','callees','RAM_refs','ROM_refs','MMIO_refs'")
    src=src.replace("f[key]==new[addr][key]==fresh[addr][key]", "f.get(key)==new[addr].get(key)==fresh[addr].get(key)")
    src=src.replace("'memory.jsonl','datatypes.jsonl','defined_data.jsonl'", "'memory.jsonl','datatypes.jsonl','defined_data.jsonl','all_references.jsonl','references.jsonl','calls.jsonl','bookmarks.jsonl'")
    (ROOT/'tools/verify_intake_throttle_project.py').write_bytes(src.encode('utf-8'))
    print(f'Generated{len(notes)} notes,{len(renames)} alias-preserving renames and verifier')

if __name__=='__main__':main()
