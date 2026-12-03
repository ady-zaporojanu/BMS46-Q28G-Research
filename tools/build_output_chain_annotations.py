"""Generate cumulative complete output-chain findings and preservation verifier."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_CHAIN_20261119_V1]'
RENAMES={0x1c346:('PROVISIONAL_CAL_CONSUMER_01C346','Output_ApplyCorrectionsAndSubmitChannels')}
NOTES={
0x1c346:'Full206-instruction body now checked against independent integer model in76239 cases, extending earlier21-instruction prefix. Real15ABC lookup;19992/19A1C/199B0/1A250/1A05E are explicit returning stubs. Applies factor chain, signed offset, cut/gain gates,16-bit cap, piecewise conversion and4 channel words. Physical output timing and callback side effects remain outside scope.',
0xff84cc:'Common corrected word produced by1C346 after factor chain, selected signed offset and gate/gain branches. Unsigned32-bit intermediate then clamp65535; copied to84DA. Not yet a physical duration. All65536 base words exercised at unity factors; synthetic overflow inputs are not tuning limits.',
0xff84ca:'Converted common output:84DA<3214 invokes real word curve9422; at3214 andabove uses lowword(asr32(unsigned84DA*53290,15)). Exactly3213->5228,3214->5226,3215->5228 with canonical calibration. Upper-range word truncation exists:65535->41042. Do not smooth these native behaviors in a matching model or infer milliseconds.',
0x1c438:'Canonical85CF=1: skip853E/32768 factor if96A4 intersects001A20FF or96A8 intersects1F81E003. Otherwise applylow32(product)>>15. Every single bit in both32-bit fault words checked; callback side effects are not modeled.',
0x1c46e:'Canonical85C5.bit1 enables signedword8514 additive correction only if current unsignedD2 is strictly greater than signextended magnitude. Equality skips. Word-NEG edge8000 remains8000; signextension givesFFFF8000 comparison value, so bounded tested inputs skip this correction. Native signed-boundary tests include8000.',
0x1c494:'84E5.bit2 zeros common intermediate and requests19992(2); otherwise19A1C(2). The callback is stubbed; verified behavior is request selection and arithmetic, not actual event/output state.',
0x1c4b8:'84EF nonzero requests19A1C(4) and multiplies common intermediate bybyte84EF/128.84EF zero skips this common multiplier, but later zeros only logical channels1 and2 and requests199B0(4,index). Zero here does not independently zero all4 channels.',
0x1c4dc:'Canonical85C9=1:84E8 zero zeros common intermediate and requests19992(1); nonzero requests19A1C(1) and multiplies by84E8/64. Final common cap happens after this. Source/physical meaning of this gate is not newly established here.',
0x1c542:'Select conversion by comparing84DA to last axis word of9422, canonical3214. Strictly lower uses lookup15ABC; equality takes linear53290/32768 path. Hence lookup upper-clamp instructions15AEA/15AEE cannot execute from this canonical caller. Last table Y5230 is used by interpolation below endpoint, not directly at endpoint.',
0x1c582:'Loop logical indices3,2,1,0. Converted84CA multiplied bybyte83C4[index]/128 then canonical85CA-enabled word85B0[index]/16384, low32 products. Clamp each result65535, store84D2+2*index, call1A250(value,ROM14B7E[index]+6). Canonical physical argument bytes9,8,7,6; no cylinder-order assignment.',
0x1c604:'Native output call boundary: four1A250 calls are intercepted and value plus low channel byte verified. Callee reads low channel byte; upper argument bits are not assumed clean. Final1A05E callback also intercepted. No TPU register programming or electrical pulse generation tested here.',
0x9422:'Unsignedword curve84DA->84CA. X0,138,300,531,762,991,1220,1450,1757,3214;Y0,230,480,855,1230,1605,1980,2355,2855,5230. Real lookup tested for every lower-than3214 input. Strict axes exclude15B06 equal-axis fallback; increasingY excludes15B1C/15B1E/15B30 decrease path.39/45 helper instructions reached; all6 exclusions documented.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyStartFactorCounterFindings.java').read_text().replace('ApplyStartFactorCounterFindings','ApplyOutputChainFindings').replace('[BMWLAB_START_FACTOR_COUNTER_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('start-factor-event-counter.md; native-start-factor-counter.json; start-factor-counter-evidence.json.','output-correction-chain.md; native-output-chain.json; output-chain-evidence.json.').replace('BMS46_START_FACTOR_COUNTER_','BMS46_OUTPUT_CHAIN_')
    (ROOT/'ghidra_scripts/ApplyOutputChainFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_start_factor_counter_project.py').read_text().replace('startup factor and event counter notes','complete output chain notes').replace('[BMWLAB_START_FACTOR_COUNTER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==70042','==76239').replace('start-factor-counter-evidence.json','output-chain-evidence.json')
    src='\n'.join(l for l in src.split('\n') if "assert native['start_evidence_sha256']" not in l)
    s,e=src.index('    for entry,total in '),src.index('        coverage.append(')
    src=src[:s]+'''    for entry,total,wanted in ((0x1c346,206,206),(0x15abc,45,39)):
        subset=[r for r in instructions if int(r['function'],16)==entry]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert len(subset)==total and reached==wanted
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        assert missing==([] if entry==0x1c346 else ['00015aea','00015aee','00015b06','00015b1c','00015b1e','00015b30'])
'''+src[e:]
    src=src.replace('start-factor-counter-instruction-coverage.json','output-chain-instruction-coverage.json').replace('Instruction reachability across bounded cases;1C346 is only prefix before1C390, not full function. Not exhaustive states or branch edges','Complete1C346 body with documented external-call stubs and six canonical lookup exclusions; reachability is not exhaustive state-space proof')
    (ROOT/'tools/verify_output_chain_project.py').write_bytes(src.encode())
    print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
