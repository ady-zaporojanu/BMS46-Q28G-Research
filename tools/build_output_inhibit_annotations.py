"""Generate cumulative annotations and preservation checks for inhibit transitions."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_INHIBIT_20261119_V1]'
RENAMES={0x18b4e:('UNKNOWN_FUN_018B4E','Output_HoldChannelAndSetInhibit'),0x18bf0:('UNKNOWN_FUN_018BF0','Output_RestorePriorityAndClearInhibit'),0x19bc0:('UNKNOWN_FUN_019BC0','Output_TransitionMappedPendingChannel')}
NOTES={
0x18b4e:'Complete 48-instruction routine, channels 6..9: default zero parameter word FFFF06+16*ch to100; copy it to phase word if mode low byte is nonzero, else clear phase. Real helpers issue request2, set priority3, wait, then priority0. OR8000 into FF8274+2*ch, preserving4000 and other bits. Captured SR restored through FF8232. Tests explicitly simulate request completion; no physical stop/timing claim.',
0x18bf0:'Complete 15-instruction routine sets selected priority through1863A and clears only8000 from channel flags. It does not clear4000, submit a request or wait. Validated priority0..3 and channels6..9; helper does not safely constrain arbitrary larger priority values.',
0x19bc0:'Complete 64-instruction routine: logical low-byte index0..3 maps through ROM14B7E to channel6..9. If corresponding FF8298 bit absent, returns low byte1 without mutation. Otherwise clear pending bit, call18B4E(ch,1), set4000, select function11, copy16-byte template14B5A to channel parameter RAM, clear sequence field, issue request2 and disable selected interrupt. If entire FF8298 becomes0, set channel1 priority3. Returns low byte0; tested flags end old|C000.',
0x1989c:'Complete 33-instruction four-channel setup: channels6..9 get priority0, flags OR4000, function selector11, 16-byte template from14B5A, sequence0, request2 and interrupt disabled. It preserves existing8000. Request2 remains pending at zero priority; wait helper returns immediately in this state. Existing setup name retained.',
0x18530:'Original request helper executed, not stubbed. Selected existing pending request is awaited; if priority zero, temporarily enable priority1 for that wait then return to0. Submit requested value into two-bit field at FFFE18, then call185A8. Completion model clears only selected request bits at original wait read185C4. Unrelated request fields preserved.',
0x185a8:'If selected two-bit priority in FFFE1C is zero, return even with pending request. Otherwise poll selected FFFE18 request bits until zero. No local timeout. Two bounded negative controls (channels6,9, 2000 instructions each) remain at185C4 with request pending when modeled completion is disabled. TPU execution and asynchronous hardware timing not emulated.',
0x1863a:'Two-bit selected channel priority field in FFFE1C: clear mask3<<(2*ch), OR argument<<(2*ch). Actual original helper runs in transition tests. Only priorities0..3 validated; this helper itself does not constrain larger argument values to the field width.',
0x186a2:'Original function selector helper executed by setup/transition: channel<=7 uses long FFFE10, higher channel uses FFFE0C; nibble shift4*(ch&7). Selected nibble becomes11, unrelated nibbles retained. Native coverage is for channels6..9 only.',
0x1bc96:'Single original ANDI.W clears4000 only, preserving every other bit; exhaustive65536 input words checked. Static surrounding recovery branch reaches this only after186FE returns selector11 and then calls18B4E(ch,1), which sets8000. Entire parent recovery lifecycle is NOT natively validated by this stage.',
0x1a250:'Inhibit producer follow-up:1989C sets4000,18B4E sets8000,18BF0 clears8000 only,19BC0 transitions selected pending channels to both bits set. Existing C000 submission gate therefore cannot be treated as one boolean lifecycle. See original transition tests with explicit peripheral completion model.'}

def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputFlagsFindings.java').read_text().replace('ApplyOutputFlagsFindings','ApplyOutputInhibitFindings').replace('[BMWLAB_OUTPUT_FLAGS_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-flags-and-reference.md; native-output-flags.json; output-flags-evidence.json.','output-inhibit-transitions.md; native-output-inhibit.json; output-inhibit-evidence.json.').replace('BMS46_OUTPUT_FLAGS_','BMS46_OUTPUT_INHIBIT_')
    (ROOT/'ghidra_scripts/ApplyOutputInhibitFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','output inhibit transitions').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==79680').replace('len(notes)==9','len(notes)==10').replace('new_notes=9','new_notes=10').replace('output-chain-evidence.json','output-inhibit-evidence.json')
    src=src.replace('    seen={',"    assert native['call_stubs']==[]\n    assert len(native['negative_controls'])==2 and all(r['request_still_pending'] for r in native['negative_controls'])\n    seen={")
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x18b4e,48,48),(0x18bf0,15,15),(0x19bc0,64,64),(0x1989c,33,33))')
    src=src.replace('output-driver-instruction-coverage.json','output-inhibit-instruction-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Four complete transition bodies; single4000-clear instruction; actual helpers with explicit immediate request completion model. No TPU microcode or full recovery proof.')
    at=src.index("    args.output.with_name('output-inhibit-instruction-coverage.json')")
    src=src[:at]+"    assert 0x1bc96 in seen\n    coverage.append(dict(slice_start='0001BC96',exclusive_end='0001BC9A',instructions=1,executed=1,missing=[]))\n"+src[at:]
    (ROOT/'tools/verify_output_inhibit_project.py').write_bytes(src.encode())
    print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
