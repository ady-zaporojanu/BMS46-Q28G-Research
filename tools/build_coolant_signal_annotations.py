"""Build cumulative Q28G coolant/load annotations and preservation verification."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_COOLANT_SIGNALS_20261119_V1]'
notes={
0x1786E:'Complete 123-instruction coolant handler checked against whole non-stack RAM model. Real15ABC word lookup and17F0E filter;254CE diagnostic persistence substituted with checked arguments/controlled return. Copies sensorFFF3CC to8312, translates to8314, then filters or substitutes control8316. Direct calls10992/17AD2. Sensor hardware and diagnostic persistence not emulated.',
0x17A10:'Complete54-instruction initializer plus real nested1786E checked. Reference831C selects min(converted high byte,139) only for valid primary sensor and !96A4.bit22; otherwise valid secondary831E and !bit21 select8322 WITHOUT cap; else65. Calls handler, then copies8316 to831A. Validity endpoints strict; direct calls106C0/26F7C.',
0x17F0E:'Word filter: weight0 holds old; otherwise delta=floor((target-old)*weight/256), arithmetic signed shift. If delta0 and target differs, take unit step. With nonzero byte weight, negative difference cannot round to0, making17F52/17F54 unreachable for these input types. Positive small differences reach+1 path. Canonical coolant weight5; all256 weights tested at boundaries.',
0x150F2:'Canonical13-point word curve, inputFF8312 outputFF8314. Real15ABC executed over full unsigned sensor grid. Ascending X2624..64704, decreasing Y65535..2731; endpoint clamps. Internal interpolation rounds magnitude with half segment width before applying negative slope. No sensor voltage/resistance calibration established.',
0x15B06:'Zero-width fallback is not reachable with canonical150F2 strictly increasing X points. All other44/45 helper instructions reached; generic malformed/duplicate-X tables are outside this stage.',
0x17F52:'Explicit negative unit-step fallback and followingBRA17F54 are unreachable for unsigned word inputs and byte weight: when target<old and weight>0, ASR8 of negative product is <=-1, never0. Weight0 exits earlier. Not a missing tested normal branch.',
0xFF8314:'Unfiltered table-converted coolant word serialized by24830 at response bytes5/6. BEST/2 STATUS_MOTORTEMPERATUR literal conversion word*0.0029297-48 Grad C. Control8316 may be filtered or substituted instead. Nominal binary factor0.75/256 differs by at most0.0008192 C over word range; do not silently replace the diagnostic literal.',
0xFF8316:'Control-temperature byte: normal1786E writes high byte of filtered830A; substitution uses high byte831C below139, else207. Nominal scale0.75*byte-48 C. Thus A420/A444 input is filtered/substituted control temperature, not necessarily current diagnostic8314. Substitution207 nominal107.25 C.',
0xFF8318:'Filtered-path high-temperature state: enable8A40.bit0 AND8316>230 AND((8256>=15 AND84A2==0) OR9806>230) sets1. Else clear if disabled or8316<228, otherwise retain. Substitution early return retains this byte. Counter units and downstream physical effects not newly established.',
0xFF8319:'Normal handler stores same coarse temperature as8316. Substitution stores255. Do not call255 an unambiguous fault flag: normal high-byte conversion can also reach255 in synthetic states. Full context/path required.',
0xFF831C:'Initializer reference word: primary valid path clamps high byte at139; secondary valid path uses8322 without cap; fallback65; all shifted left8. Periodic handler uses high byte minus27 (zero-clamped) for plausibility and high byte for replacement selection. Not current diagnostic temperature.',
0x17ABE:'CMP against139 does not clamp secondary backup: flags discarded by subsequent instructions and unconditional branch;8322 is used unchanged. Native initializer tests cover138,139,255. Do not copy primary-path min139 into this path.',
0xA420:'InputFF8316 now established as filtered/substituted control temperature. Raw X24,80,104,171 => nominal -30,12,30,80.25 C using0.75*x-48. Output remains base coarse RPM threshold as previously traced; no automatic tuning recommendation.',
0xA444:'InputFF8316 raw X64,78,98,171 => nominal0,10.5,25.5,80.25 C. It is filtered/substituted control temperature. Output9,8,6,5 is still a counter/delay with no newly established time unit.',
0xFF837C:'Direct diagnostic anchor: analog response byte9, STATUS_LAST multiplier3.0, offset0, literal unit mg/AS/Zylinder. This is load per intake stroke per cylinder, not AFR or injected fuel quantity. Serialization checked for all byte values; complete1CFE8 producer not natively tested in this stage.',
0xFF8372:'Analog response bytes21/22, STATUS_LL_LUFTBEDARF multiplier0.2, offset0, kg/h. Full word serialization checked. Static1CFE8 code packs this word into8374 in ordinary path; producer validation remains separate.',
0xFF8374:'Static1CFE8 ordinary path1D1BE..1D1E4 stores8372 and computes min(255,(word+8)>>4), implying nominal3.2 kg/h step from diagnostic8372 factor0.2. Fallback1D2A0..1D2AC lacks saturation; other code reuses storage. Conditional scale, not a proven all-path invariant or a time unit. Full load producer remains follow-up.',
0x2487A:'Analog selector3 serializes word8314 at bytes5/6; later837C at9 and8372 at21/22. Full builder tested across65536 temperature/airflow values, covering all load bytes. Unrelated1E8F6 query stubbed; no transport hardware or BEST/2 VM execution.'}
src=(ROOT/'ghidra_scripts/ApplyRpmSignalFindings.java').read_text(encoding='utf-8').replace('ApplyRpmSignalFindings','ApplyCoolantSignalFindings').replace('[BMWLAB_RPM_SIGNALS_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x1786e,0x17a10};
        String[] oldNames={"handler_Engine_Coolant_Temp","get_Engine_Coolant_Temp"};
        String[] names={"Coolant_UpdateFilteredOrSubstitute","Coolant_InitializeReferenceAndUpdate"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('rpm-signal-scaling.md; native-rpm-signals.json; rpm-signal-evidence.json.','coolant-load-scaling.md; native-coolant-signals.json; coolant-load-evidence.json.').replace('BMS46_RPM_SIGNALS_','BMS46_COOLANT_SIGNALS_')
(ROOT/'ghidra_scripts/ApplyCoolantSignalFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_rpm_signals_project.py').read_text(encoding='utf-8').replace('RPM-signal notes','coolant-signal notes').replace('[BMWLAB_RPM_SIGNALS_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0001786e':('handler_Engine_Coolant_Temp','Coolant_UpdateFilteredOrSubstitute'),\n              '00017a10':('get_Engine_Coolant_Temp','Coolant_InitializeReferenceAndUpdate')}\n"+src[e:]
src=src.replace('==204776','==221344').replace('len(notes)==16','len(notes)==18').replace('new_notes=16','new_notes=18').replace('rpm-signal-evidence.json','coolant-load-evidence.json').replace('rpm-signals-instruction-coverage.json','coolant-signals-instruction-coverage.json')
src=src.replace('for entry,wanted in ((0x1A44A,131),(0x1A5FE,56)):',"for entry,total,wanted,excluded in ((0x1786E,123,123,[]),(0x17A10,54,54,[]),(0x17F0E,35,33,['00017f52','00017f54']),(0x15ABC,45,44,['00015b06'])):")
src=src.replace('assert reached==len(subset)==wanted',"assert reached==wanted and len(subset)==total\n        assert [r['address'] for r in subset if int(r['address'],16) not in seen]==excluded")
(ROOT/'tools/verify_coolant_signals_project.py').write_text(src,encoding='utf-8')
print('Generated18 notes,2 alias-preserving renames and cumulative verifier')
