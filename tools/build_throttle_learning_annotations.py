"""Generate cumulative Q28G throttle learning annotations and preservation verifier."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_THROTTLE_LEARNING_20261119_V1]'
notes={
0x18172:'Complete canonical throttle reference updater:97/102 instructions reached; five ROM-disabled instructions excluded because85CB=1. Checks highbytes8494 range139..244 and8492 range9..251 through254CE indices0x21/0x13. Then fault gates96A4.bit19/96A8.bit1 hold9802; state8498.bit0 learns toward8496 with real18006 weight3 and clamps9<<8..50<<8. Otherwise flag84A0 nonzero to84A2 zero increments3<<8 with word wrap. Always84A0=84A2. Diagnostic side effects stubbed, so same-call real fault propagation is not proven.',
0x18156:'Refreshes state thresholds, not a commanded throttle angle: real15A42(858A) writes8499 from8334, then real15A42(859A) writes849A. All6 instructions reached for all256 speed bytes. Canonical8499=2 for0..32,3 for33..69,4 for70..255;849A always160. Called10C8C and1813A. Task cadence remains unknown.',
0x1813A:'Initializer: call18156,call182C8,then overwrite filter8496 with normalized8492 and force state8498=1. All5 instructions plus real children checked, including fault paths.848E/848F are not recomputed after these final overwrites; immediate state can differ from an ordinary processing call. Does not reset9802. Called10690 context.',
0x18006:'Original unsigned-word reference smoother tested at caller weight3: step=floor(((target-old)*weight+2048)/4096); zero step and unequal inputs takes signed unit step; word(old+step). Weight0 holds in generic code. All37 instructions reached at canonical learning weight3, both unit-step directions included. Clamp belongs to18172, not this helper. No time constant in milliseconds established.',
0x858A:'Byte curve8334->8499. X25,40,100, Y2,3,4. Conditional nominal RPM1000,1600,4000 using previously established coarse40-rpm step. Output is a threshold in internal relative848E units, not degrees or percent. Original rounding verified across every speed byte; interpolation switches at33 and70.',
0x859A:'Byte curve8334->849A. X25,48,63,75,103,130; all six Y160, so refreshed threshold is160 at every speed byte. Output is internal848E units. Integer lookup exercised; no physical full-throttle angle claim.',
0xFF9802:'Learned throttle reference word used by182C8 as highbyte subtraction.18172 learns/clamps only on permitted bit0 branch; flag-edge branch adds768 without clamp; reset-group bit5 at2DD96 writes12800. Analog response exposes highbyte at0x23. BEST2 STATUS_DK_ADAPTION uses literal0.3922 and unit[1], not physical angle or percent. Nonvolatile persistence not traced here.',
0x1829C:'Non-bit0 branch: if previous84A0!=0 and current84A2==0, addROM85B1<<8=768 to9802. No clamp here; word0xFD00 wraps to0. Fault gates earlier skip increment but final history update still consumes edge. Synthetic boundary verified; not proof healthy hardware reaches extreme word.',
0x182B8:'Unconditional84A0=84A2 after learning, holding, disabled branch or increment. Fault-gated falling edge is consumed rather than deferred. Native full non-stack RAM check covers fault/history priorities.',
0x2DD86:'Selected reset-group bit5 of first argument sets9802 toROM85B0<<8=12800.48 native cases check bit5/no supported group plus ignored bit31 with second mask0; other reset groups not newly validated. No ECU command executed, no claim all service reset entry paths are mapped.',
0x249C6:'Response selector3 serializes highbyte9802 at offset0x23, discarding low byte.768 native cases span every high byte and lowbytes0/127/255. BEST2 STATUS_DK_ADAPTION literal0.3922 and unit[1]; default highbyte50 maps numerically to19.61. Do not label this as percent/degrees.',
0x24B90:'Digital selector4 maps8498.bits0/1/2 to response byte3 masks04/08/10. All256 state bytes checked. BEST2 BITS table calls theseSTAT_LL/TL/VL; exportsSTAT_LL_EIN/TL_EIN/VL_EIN. LL metadataLeerlauf,TLTeillast; VL comment conflicts by saying acceleration enrichment, so retain exactVL label without unique physical interpretation.',
0x18220:'Canonical ROM85CB=1 enables adaptation. Branch at18228..18230 would reset9802 to50<<8 if byte0. Those five instructions are static-only in this stage; canonical ROM is never patched to force them. All97 other updater instructions reached.',
0x1098C:'Direct task1096E call to Throttle_CheckSignalsAndLearnReference, before coolant/intake handlers. Static call edge verified; no task period or relation to the separate182C8 task is inferred. Coupled tests use an explicit synthetic order.',
0x10C8C:'Direct task10C26 call to Throttle_RefreshStateThresholds. Native threshold body and all coarse-speed inputs tested; surrounding task scheduling and interrupts are outside this stage.',
0xFF84A0:'Previous84A2 flag byte owned by18172 history copy. Used only in selected non-bit0 branch here to detect nonzero-to-zero edge and add768 to9802; updated even while fault gates block adaptation. Full84A2 producer/lifecycle remains follow-up.'}
renames={0x18172:('get_TPS','Throttle_CheckSignalsAndLearnReference'),
         0x18156:('calculate_required_Throttle_Angle','Throttle_RefreshStateThresholds'),
         0x1813A:('init_Throttle','Throttle_InitializeThresholdsAndState')}

def main():
    src=(ROOT/'ghidra_scripts/ApplyIntakeThrottleFindings.java').read_text()
    src=src.replace('ApplyIntakeThrottleFindings','ApplyThrottleLearningFindings').replace('[BMWLAB_INTAKE_THROTTLE_20261119_V1]',MARK)
    s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
    src=src[:s]+'        long[] entries={'+','.join(hex(ad) for ad in renames)+'};\n        String[] oldNames={'+','.join(json.dumps(n[0]) for n in renames.values())+'};\n        String[] names={'+','.join(json.dumps(n[1]) for n in renames.values())+'};\n'+src[e:]
    s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
    src=src[:s]+'        long[] addresses={'+','.join(hex(ad) for ad in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in notes.values())+'\n        };\n'+src[e:]
    src=src.replace('intake-throttle-signals.md; native-intake-throttle.json; intake-throttle-evidence.json.','throttle-reference-learning.md; native-throttle-adaptation.json; throttle-adaptation-evidence.json.').replace('BMS46_INTAKE_THROTTLE_','BMS46_THROTTLE_LEARNING_')
    (ROOT/'ghidra_scripts/ApplyThrottleLearningFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_intake_throttle_project.py').read_text().replace('intake/throttle notes','throttle learning notes').replace('[BMWLAB_INTAKE_THROTTLE_20261119_V1]',MARK)
    s=src.index('    expected={');e=src.index('    assert set(renames)',s)
    src=src[:s]+'    expected='+repr({f'{ad:08x}':v for ad,v in renames.items()})+'\n'+src[e:]
    src=src.replace('len(notes)==17',f'len(notes)=={len(notes)}').replace('new_notes=17',f'new_notes={len(notes)}').replace('==348760','==216484')
    src=src.replace("with_name('intake-throttle-evidence.json')","with_name('throttle-adaptation-evidence.json')")
    needle="    seen={int(x,16) for x in native['executed_addresses']}"
    src=src.replace(needle,"    assert native['previous_evidence_sha256']==hashlib.sha256(args.native.with_name('intake-throttle-evidence.json').read_bytes()).hexdigest()\n"+needle)
    s=src.index('    for entry,total,wanted,excluded in ');e=src.index('\n        subset=',s)
    src=src[:s]+"    for entry,total,wanted,excluded in ((0x18172,102,97,['00018228','0001822a','0001822c','0001822e','00018230']),(0x18156,6,6,[]),(0x1813A,5,5,[]),(0x18006,37,37,[]),(0x15A42,45,41,['00015a86','00015aa0','00015aa2','00015ab0'])):"+src[e:]
    src=src.replace('intake-throttle-instruction-coverage.json','throttle-learning-instruction-coverage.json')
    (ROOT/'tools/verify_throttle_learning_project.py').write_bytes(src.encode())
    print('Generated',len(notes),'notes and',len(renames),'alias-preserving renames')

if __name__=='__main__':main()
