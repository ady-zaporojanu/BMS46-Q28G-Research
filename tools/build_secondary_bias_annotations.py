"""Generate the narrowly scoped annotation and preservation verifier for this research stage."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SECONDARY_BIAS_20261119_V1]'
notes={
0x2B2AE:'Complete original secondary phase-bias state routine: 23628 bounded native/model cases, all117 instructions reached. Real15A42 lookup; no helper substitution in this routine. Bit0 ofFF8619 enables the separate phase contribution. Activation, curve loading and front-phase selection occur on distinct calls; this is not an instantaneous correction switch. Upstream flag meanings and actual scheduler timing remain unproven.',
0xFF8619:'Secondary bias flags: bit3 qualification started; bit2 weighted qualification reached; bit1 set while awaiting front permission; bit0 active bias selection; bit4 signal-stop marker; bit5 weighted-expiry marker; bit6 bypass/support input. These are code-derived roles, not physical operating-mode labels. AND F0 clears all low4 bits and retains upper markers.',
0xFF8618:'Unsigned byte arming count. Trigger84E5.bit7 or flag8619.bit6 enters initial branch when bit3 is clear. Count strictly greater than ROM97B6=3 starts qualification; bit6 bypasses this wait. Arming sets bit3, clears bits4/5 and zeroes8616. Other branches can clear this count.',
0xFF8616:'Unsigned word weighted accumulator, incremented bybyteFF8374 with16-bit wrap. Qualification uses strict >281; active expiry strict >10000. Zero weight stalls progress. These are weighted counts, not proven milliseconds, seconds or fixed invocation counts.',
0x97B2:'Canonical unsignedword281: strict > comparison during qualification. At equality, adds currentFF8374 and returns; cannot activate on the same call.',
0x97B4:'Canonical unsignedword10000: strict > comparison in active branch after loading70. Expiry clears low4 flags, setsbit5 and clears8618. Signal-stop processing still follows, allowing both upper markers.',
0x97B6:'Canonical byte3: arming requires current8618 >3 unless8619.bit6 bypasses. Adjacent byte97B7=123 supplies signal-stop threshold123<<6=7872; comparison is unsigned strict >.',
0x9882:'FOLLOW-UP: complete original caller2B2AE and real15A42 now executed. All256 input bytes checked; five canonical values remain70. Earlier static-only note is historical. Active flag can be set before this curve is loaded. See secondary-bias-state.md for sequence evidence.',
0xFF8615:'Retained unsigned byte bias. Active path loads70 from9882; activation branch returns before writing it. Stops do not clear it. Front1D9CE uses it only when8619.bit0 at its permitted phase refresh, then retains the selected phase through hold logic.',
0x2B3E6:'Real curve9882 lookup executed here in complete caller tests. Trigger in active branch clears bits0/1/2 and zeroes counter but flow continues: lookup may still occur in that same call. A fresh70 in8615 alone therefore does not establish that bias selection is active.',
0xFF850C:'Front selected phase remains latched through controller hold/refresh. Coupled synthetic2B2AE then1D9CE sequences show active flag can select a retained oldbias23 before70 loads; clearing active flag may leave selectedphase70 until a later permitted refresh. No real scheduler period inferred.'}

src=(ROOT/'ghidra_scripts/ApplyLambdaParameterFindings.java').read_text()
src=src.replace('ApplyLambdaParameterFindings','ApplySecondaryBiasFindings').replace('[BMWLAB_LAMBDA_PARAMETERS_20261119_V1]',MARK)
start=src.index('        long[] entries=');end=src.index('        for(int i=0;i<entries.length',start)
src=src[:start]+'''        long[] entries={0x2b2ae};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_02B2AE"};
        String[] names={"Lambda_UpdateSecondaryBiasState"};
'''+src[end:]
start=src.index('        long[] addresses=');end=src.index('        for(int i=0;i<addresses.length',start)
src=src[:start]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[end:]
src=src.replace('lambda-parameter-sources.md; native-lambda-parameters.json; lambda-parameter-catalog.json.','secondary-bias-state.md; native-secondary-bias-gate.json; lambda-parameter-catalog.json.').replace('BMS46_LAMBDA_PARAMETERS_','BMS46_SECONDARY_BIAS_')
(ROOT/'ghidra_scripts/ApplySecondaryBiasFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_lambda_parameters_project.py').read_text()
src=src.replace('lambda-parameter notes','secondary-bias notes').replace('[BMWLAB_LAMBDA_PARAMETERS_20261119_V1]',MARK)
start=src.index('    expected={');end=src.index('    assert set(renames)',start)
src=src[:start]+"    expected={'0002b2ae':('PROVISIONAL_CAL_CONSUMER_02B2AE','Lambda_UpdateSecondaryBiasState')}\n"+src[end:]
src=src.replace('len(notes)==15','len(notes)==11').replace('new_notes=15','new_notes=11').replace('==141612','==23628').replace('((0x1D50A,17),(0x2B212,42),(0x2AC5C,26))','((0x2B2AE,117),)').replace('parameters-instruction-coverage.json','secondary-bias-instruction-coverage.json')
(ROOT/'tools/verify_secondary_bias_project.py').write_text(src,encoding='utf-8')
print('Generated 11 cumulative annotations and preservation verifier.')
