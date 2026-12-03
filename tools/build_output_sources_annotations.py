"""Generate cumulative annotations for output parameter sources."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_SOURCES_20261119_V1]'
RENAMES={0x1c052:('calculate_Engine_Injection','Output_LoadFactorOffsetAndTarget')}
NOTES={
0x1c052:'Complete78-instruction producer checked with real byte-curve15A42 and2D1557E helpers. Selects84B0 gain source, computes84B2 target precursor, clamps precursor-128 to[-47,47], adds88 to84BA/84B4, submits OLD84B6 to19F96 forchannels6..9, then updates84B1 fromvoltagecurve940E.19F96 is a returning stub in native tests; no physical phase scale claimed.',
0x1c06e:'Gain selection priority:8498.bit0 ->96A4.bit17 selects95C6 else953E. Otherwise8498.bit2 AND rawRPM8334>15 selects93B8; else9454. All four rawRPM/load pair domains tested. Gain output84B0 is used /128 by1C346 normal path; startup still calculates it but1C346 selects84A4/256 instead.',
0x1c0b8:'Target precursor84B2: any nonzero84A2 writesROM9391=138. Else8498.bit0 invokesconstant145 curve93E2. Else add outputs93F8(coolant) and9568(RPM/load), subtract128, and retainlowbyte. Canonical ranges128..163 and93..155 give93..190, no byte wrap for this ROM.',
0x1c0f8:'Target: clamp(byte84B2-128,-47,47)+ROM9390(88), stored84BA/84B4; signed correction84B8. Canonicalprecursor>=93 impliescorrection>=-35, so1C112 lower-clamp assignment cannot execute. Reachable canonical target bounds53..135; startup98 and8498.bit0 nonstartup105. Numbers are raw, not established degrees.',
0x1c136:'Four19F96 calls receive current84B6 lowword, channel6..9 lowbyte, thirdargument0. Newly computed84B4 is not passed here.1A05E later moves84B6 toward84B4 when1C346 calls it. This establishes separate target/state use, not physical scheduling or pin timing.',
0x940e:'Curve: diagnostic battery byteFF832A ->FF84B1. Rawaxis74,96,128,147,170;values125,93,58,41,24. Existing STATUS_UBATT evidence gives nominalinputraw*0.0948V.1A250 adds4*84B1 fornonzero submissions; outputraw-to-time conversion remainsunverified. All256rawbattery inputs exercised through originalproducer.',
0xff84b1:'Writer is indirect via15A42 descriptor940E called at1C156; direct-reference search alone misses it. Battery-derived additive correction, appliedas4*byte in1A250. Not the separate maximum/filtered voltagebyteFF832C. Physical outputunits are not established by the diagnostic voltageaxis.',
0x1b500:'Original divide/store slice1B500..1B50E tested for everyD3=0..1FFFF:FFFFFC=lowword(unsignedD3/120). Earlier branch1B49E excludeslargerD3 fromthisupdate. Fullsynchronizationhandler notemulated. Captureassemblyslice1B474..1B49E buildsD3=low32(2*((wordFFFF08<<16)|wordFFFF0A)), clearsFFFF08 andstoresFF8362.',
0x1b746:'Static reset/setup writesFFFFFC=FFFF. This is separatefromboundednormalupdate,whoseD3<=1FFFF givesFFFFFC<=1092. Do notclaimthat everyconsumer alwaysreceives0..1092; setupandotherwritersmatter.1B3E6 alternate initialmeasurement branchstatically computes timestampdelta*250 beforecommonprocessing; clockscale notvalidated.',
0x95c6:'Oneof four84B0 factors. RPMaxisraw10,15,20,25,30,35,40,45;Y128,128,128,128,128,102,102,102.8498.bit0 AND96A4.bit17 selectsit. RatioY/128 establishedbyconsumer; usepriorRPM-axisquantizationreport fornominal40rpm/rawunit, notan exactinverse tachometerreading.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputDriverFindings.java').read_text().replace('ApplyOutputDriverFindings','ApplyOutputSourcesFindings').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-driver-and-slew.md; native-output-driver.json; output-chain-evidence.json.','output-parameter-sources.md; native-output-sources.json; output-sources-evidence.json.').replace('BMS46_OUTPUT_DRIVER_','BMS46_OUTPUT_SOURCES_')
    (ROOT/'ghidra_scripts/ApplyOutputSourcesFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','output source notes').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==396501').replace('len(notes)==9','len(notes)==10').replace('new_notes=9','new_notes=10').replace('output-chain-evidence.json','output-sources-evidence.json')
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x1c052,78,77),(0x15a42,45,44),(0x1557e,150,148))').replace('assert missing==[]',"assert missing=={0x1c052:['0001c112'],0x15a42:['00015a86'],0x1557e:['0001567a','000156c4']}[entry]")
    src=src.replace('output-driver-instruction-coverage.json','output-sources-instruction-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Complete1C052 with real lookup helpers and four canonical exclusions. Period-handler arithmetic slices only; no synchronization lifecycle or hardware timing proof.')
    insertion='''    for start,stop,total in ((0x1b474,0x1b49e,11),(0x1b500,0x1b50e,4)):
        subset=[r for r in instructions if start<=int(r['address'],16)<stop]
        assert len(subset)==total and all(int(r['address'],16) in seen for r in subset)
        coverage.append(dict(slice_start=f'{start:08X}',exclusive_end=f'{stop:08X}',instructions=total,executed=total,missing=[]))
'''
    at=src.index("    args.output.with_name('output-sources-instruction-coverage.json')")
    src=src[:at]+insertion+src[at:]
    (ROOT/'tools/verify_output_sources_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'rename')
if __name__=='__main__':main()
