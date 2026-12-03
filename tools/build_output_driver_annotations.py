"""Generate cumulative bounded output submission and signed-slew annotations."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_DRIVER_20261119_V1]'
RENAMES={0x1a250:('PROVISIONAL_CAL_CONSUMER_01A250','Output_SubmitBoundedChannelValue'),0x1a05e:('PROVISIONAL_CAL_CONSUMER_01A05E','Output_SlewSignedTarget')}
NOTES={
0x1a250:'Complete77-instruction routine tested with canonical ROM and memory-backed registers. Low16 input, low8 channel; caller channels6..9. Nonzero input adds4*byte84B1, caps against unsigned32(240*wordFFFFFC-375), then65535, then floors375. Zero bypasses all bounds. Does not establish milliseconds, cylinder order or physical TPU behavior.',
0x1a29a:'Dynamic cap subtraction is unsigned32. Canonical minimum938A=375: periodword0 or1 underflows, so this cap does not constrain the bounded input. Period2 yields105, but subsequent floor375 overrides it. Tested as native arithmetic edge behavior, not asserted reachable engine states.',
0xff82ac:'1A250 records bounded word in82AC+2*(low8(channel)-6), before checking inhibit flags. Tests restrict channels6..9. Updated shadow does not prove peripheral register was updated: bits8000/4000 skip both register write and accumulator.',
0x1a2d6:'Flags at8274+2*channel:8000 or4000 inhibits register write and accumulator update, while the82AC shadow still changes. Bit0020 alone does not inhibit this routine. Original MOVE SR value is captured, interrupt mask raised to7, and saved SR restored through8232; no asynchronous interrupts modeled.',
0x1a2fc:'For unblocked channel6..9, write floor(bounded_value/2) toFFFF02+16*channel, addressesFFFF62/FFFF72/FFFF82/FFFF92. Register storage is memory-backed in native tests; TPU microcode, clocks and electrical pin behavior remain unverified.',
0xff82be:'1A250 accumulates floor((bounded_value-4*byte84B1)/4) only when bounded_value exceeds offset AND channel is not inhibited.32-bit addition wraps. Zero input contributes0. This is an integer accumulation, not independently established fuel mass or duration.',
0x1a05e:'Complete46-instruction routine tested. Signedword84B6 moves toward signedword84B4 by at most canonicalbyte95E2=10 per call, snapping at distance<=10. Flagsword8280 bits0020 or4000 bypass the slew and copy target immediately; they do not freeze output. Bit8000 alone does not bypass.',
0xff84b6:'Signed slew state consumed by1A05E. Covers every16-bit state with target0 plus signed extrema, near-target cases and flag combinations. Original1C346 also executed with real1A250 and1A05E in2000 synthetic integrated cases; event helpers19992/19A1C/199B0 remain returning stubs.',
0x95e2:'Canonical raw slew step10 per1A05E call. A per-call increment is not a physical time unit. Target source1C052 and its scaling, peripheral timing and event-helper effects remain follow-up work.'}

def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputChainFindings.java').read_text().replace('ApplyOutputChainFindings','ApplyOutputDriverFindings').replace('[BMWLAB_OUTPUT_CHAIN_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-correction-chain.md; native-output-chain.json; output-chain-evidence.json.','output-driver-and-slew.md; native-output-driver.json; output-chain-evidence.json.').replace('BMS46_OUTPUT_CHAIN_','BMS46_OUTPUT_DRIVER_')
    (ROOT/'ghidra_scripts/ApplyOutputDriverFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_chain_project.py').read_text().replace('complete output chain notes','output driver and signed slew notes').replace('[BMWLAB_OUTPUT_CHAIN_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==76239','==136917').replace('len(notes)==12','len(notes)==9').replace('new_notes=12','new_notes=9')
    src=src.replace('((0x1c346,206,206),(0x15abc,45,39))','((0x1a250,77,77),(0x1a05e,46,46))')
    src=src.replace("assert missing==([] if entry==0x1c346 else ['00015aea','00015aee','00015b06','00015b1c','00015b1e','00015b30'])","assert missing==[]")
    src=src.replace('output-chain-instruction-coverage.json','output-driver-instruction-coverage.json').replace('Complete1C346 body with documented external-call stubs and six canonical lookup exclusions; reachability is not exhaustive state-space proof','Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.')
    (ROOT/'tools/verify_output_driver_project.py').write_bytes(src.encode())
    print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
