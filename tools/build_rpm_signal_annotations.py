"""Build reproducible cumulative RPM-signal notes and archive preservation verifier."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_RPM_SIGNALS_20261119_V1]'
notes={
0x1A44A:'Full 131-instruction producer checked against independent whole-RAM model. Real helper 11842 reads timestamp FF822C; capture hardware is supplied RAM. Uses two capture-ring words, alternate period paths on overflow, reciprocal, then two-sample average with previous unfiltered FF835A. Produces filtered FF8338/FF835C, packed FF8336/FF8334 and signed change FF8358/FF8359. Direct callers 10B84 and 1B5C4; no sample period assigned.',
0x1A5FE:'Full 56-instruction fallback producer checked without helper substitutions, including all 65536 capture-counter inputs. FF8276.bit5 gates updates; bit2 selects zero. Otherwise use word(FFFFFC*8), with 16-bit wrap; <=97 yields 65535, else integer 0x619000/period. Writes FF835A/FF8338 and packed outputs; resets eight ring words to FFFF. Does NOT refresh FF8358/FF8359/FF835C. Callers 10C62 and 1AB2E.',
0x11842:'Original helper executed in RPM producer tests: returns long FF822C. Supplied timestamp RAM, not a modeled hardware clock or proof of tick duration.',
0xFF8334:'RPM coarse byte at tested producer outputs. If speed word w<65408, byte=(w+128)>>8; otherwise byte=w>>8 to avoid wrap. Diagnostic FF8338 scale is 0.15625 rpm/word unit, therefore nominal coarse factor40 rpm. Rounding means byte*40 is not exactly diagnostic RPM. Other overlapping writers exist; no global every-instruction invariant claimed.',
0xFF8336:'Packed speed word at outputs of 1A44A/1A5FE: (w+32)>>6 when w<65408, else w>>6. Nominal 10 rpm/unit follows from diagnostic word factor0.15625; preserve rounding and upper guard.',
0xFF8338:'Diagnostic engine speed word: 24864 serializes big-endian response bytes3/4 for selector3. Local BMS46DS1 STATUS_MOTORDREHZAHL multiplies unsigned word by0.15625, offset0, unit1/min. Original analog builder verified for all65536 values; unrelated1E8F6 query stubbed. BEST/2 mapping inspected, not VM-executed. Interrupt/overlapping writers are separate scope.',
0xFF8358:'Signed speed-change magnitude from 1A44A. d=clamp((new_filtered>>2)-(previous_FF835C>>2),-254,255). Nonnegative: magnitude=d, sign FF8359=1. Negative: magnitude=-d-1, sign=255. Thus -1 gives magnitude0, -254 gives253. Not rpm/s; sample interval unverified. Fallback1A5FE retains this value.',
0xFF8359:'Sign tag paired with FF8358: 1 for nonnegative quarter-word difference, 255 for negative. 1C80A only applies A432/FF84DD when tag255. Fallback1A5FE leaves tag untouched; do not assume it describes the current fallback speed sample.',
0x1A5B2:'Negative change uses low-byte ADDQ1 followed by NEG: magnitude=-d-1, not abs(d). Lower clamp is -254; encoded maximum negative magnitude253. Native boundary tests include -1, zero and saturation.',
0xA40E:'Input FF8334 now linked to diagnostic RPM via tested producers. Raw X25,63,100,125 gives nominal RPM1000,2520,4000,5000. This establishes input-axis scale only; output load thresholds remain raw. Preserve coarse rounding.',
0xA456:'Input FF8334 raw X30,50,75,125 gives nominal RPM1200,2000,3000,5000. Output values9,24,27,16 remain raw; the loader subtracts them from FF8422 with zero clamp. No output physical unit established.',
0xA468:'Input FF8334 raw X25,100,133,156 gives nominal RPM1000,4000,5320,6240. Output load-qualification values remain raw. Scale follows diagnostic word0.15625 and packed coarse byte, not guessed axis spacing.',
0xA432:'Input FF8358 is magnitude of signed filtered-speed change, with separate sign FF8359. In the negative branch selected by1C80A, X10,16,32,56 corresponds to quarter-word differences -11,-17,-33,-57. Each quarter-word bin is nominal0.625 rpm, but truncation precedes subtraction. No established rpm/s time base.',
0xFF84EA:'Update to earlier raw-only note: thresholds100,140,157 have nominal RPM4000,5600,6280. Because FF8334 rounds, comparison byte>=threshold first holds at speed words25472,35712,40064, diagnostic RPM3980,5580,6260, at the tested producer outputs. These are software boundaries, not measured intervention speeds.',
0x24864:'Original diagnostic response builder copies unsigned FF8338 into bytes3/4. Full selector3 builder checked over65536 words; response length field46 hex. BEST/2 request12050B03 decodes word with multiplier0.15625 and unit1/min.',
0x1B8F8:'Static reset-block evidence: clears FF8336, FF8334, FF8338, FF8358, FF835A, FF835C at1B8F8..1B916. These instructions do not clear FF8359. Whole containing reset routine not natively validated in this stage.'}
src=(ROOT/'ghidra_scripts/ApplyOverrunSourceFindings.java').read_text(encoding='utf-8').replace('ApplyOverrunSourceFindings','ApplyRpmSignalFindings').replace('[BMWLAB_OVERRUN_SOURCES_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x1a44a,0x1a5fe};
        String[] oldNames={"handle_Engine_RPM","calculate_Engine_RPM"};
        String[] names={"EngineSpeed_UpdateFilteredAndDelta","EngineSpeed_UpdateFromFallbackCapture"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('overrun-calibration-asc.md; native-overrun-sources.json.','rpm-signal-scaling.md; native-rpm-signals.json; rpm-signal-evidence.json.').replace('BMS46_OVERRUN_SOURCES_','BMS46_RPM_SIGNALS_')
(ROOT/'ghidra_scripts/ApplyRpmSignalFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_overrun_sources_project.py').read_text(encoding='utf-8').replace('overrun-source notes','RPM-signal notes').replace('[BMWLAB_OVERRUN_SOURCES_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0001a44a':('handle_Engine_RPM','EngineSpeed_UpdateFilteredAndDelta'),\n              '0001a5fe':('calculate_Engine_RPM','EngineSpeed_UpdateFromFallbackCapture')}\n"+src[e:]
src=src.replace('==348421','==204776').replace('((0x1CD5E,30),(0x1CDCC,5),(0x1CDF0,59),(0x20E54,76),(0x33634,145))','((0x1A44A,131),(0x1A5FE,56))').replace('overrun-sources-instruction-coverage.json','rpm-signals-instruction-coverage.json')
src=src.replace("    seen={int(x,16)","    assert native['evidence_sha256']==hashlib.sha256(args.native.with_name('rpm-signal-evidence.json').read_bytes()).hexdigest()\n    seen={int(x,16)").replace('assert reached==wanted','assert reached==len(subset)==wanted')
(ROOT/'tools/verify_rpm_signals_project.py').write_text(src,encoding='utf-8')
print('Generated16 notes,2 alias-preserving renames and cumulative verifier')
