"""Generate mask-helper and reference-writer research annotations."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_FLAGS_20261119_V1]'
RENAMES={0x19992:('UNKNOWN_FUN_019992','Output_SetMaskAllFourChannels'),0x19a1c:('UNKNOWN_FUN_019A1C','Output_ClearMaskAllFourChannels'),0x199b0:('UNKNOWN_FUN_0199B0','Output_SetMaskMappedChannel')}
NOTES={
0x19992:'Complete 11-instruction helper ORs the low16 argument mask into four consecutive channel flag words FF8280/82/84/86. It does not queue an event or directly write peripheral registers. Every mask0..65535 tested against four complementary initial words; high argument bits ignored.',
0x19a1c:'Complete 12-instruction helper clears the low16 argument mask from all four channel flag words, preserving other bits. Every16-bit mask tested. Earlier reports treated this as an opaque returning event callback; actual effect is only RAM mask clearing.',
0x199b0:'Complete 13-instruction helper ORs low16 mask into FF8274+2*(6+ROM14B7E[low8(index)]). Canonical indices0..3 map to channels6..9. Every mask bit and each valid index tested, including dirty upper argument bits. Out-of-range indices not validated.',
0x1c494:'Follow-up executes original flag helpers:84E5.bit2 sets mask2 on all channels and zeros common calculation; clear condition clears mask2 on all channels. These low mask bits are not the4000/8000 inhibit bits read by phase/value routines. Original arithmetic zeroing remains separate from flag updates.',
0x1c4b8:'Nonzero84EF clears mask4 on all channels. Zero84EF sets mask4 only for logical indices1,2 later in the loop and zeros their values; flags of the other two channels retain their prior mask4 state. Canonical mapping is identity. No automatic event dispatch is performed by these helpers.',
0x1c4dc:'Canonical85C9 enabled:84E8==0 sets mask1 on all channels and zeros common intermediate; nonzero clears mask1 and applies the gain. Tests now run these actual helpers, real lookup, four output submissions and signed slew without returning call stubs.',
0x1ab00:'Original writer slice1AB00..1AB16 replaces low byte of FFFF1A with low8(D2), preserving the old high byte. Every initial16-bit register word tested with a varied replacement byte. Parent1A820 control flow and D2 producer remain outside this slice proof.',
0x1baaa:'Original slice1BAAA..1BAD2: old low byte>60 selects119; <=60 selects59. Preserve original high byte. All65536 initial words tested, including exact60 boundary. This is not a physical angle conversion and parent synchronization lifecycle is not emulated.',
0x1b57e:'Selected original paths read unsigned word FF9808 or FF980A after clearing D4, shift right8, and replace wholeFFFF1A word. Thus high byte ofFFFF1A becomes0, unlike the other two preserving writers.1024 high/low combinations per source tested. Selection by upstream18B1C and complete synchronization remain unverified.',
0x1c346:'Follow-up 1000 pipeline scenarios execute original1C052 ->1C346 ->1C052 with real curves/maps, phase routine, three flag helpers, four bounded value submissions and slew; no call stubs. Complete non-stack memory and preserved registers compared after each call. Memory-backed registers do not simulate TPU execution or electrical output.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputPhaseFindings.java').read_text().replace('ApplyOutputPhaseFindings','ApplyOutputFlagsFindings').replace('[BMWLAB_OUTPUT_PHASE_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-phase-and-gates.md; native-output-phase.json; output-phase-evidence.json.','output-flags-and-reference.md; native-output-flags.json; output-flags-evidence.json.').replace('BMS46_OUTPUT_PHASE_','BMS46_OUTPUT_FLAGS_')
    (ROOT/'ghidra_scripts/ApplyOutputFlagsFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','output flag helper and reference slice notes').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==265256').replace('len(notes)==9','len(notes)==10').replace('new_notes=9','new_notes=10')
    s,e=src.index("    assert native['evidence_sha256']"),src.index('    seen=')
    src=src[:s]+'''    for key,file in {'evidence':'output-flags-evidence.json','sources':'output-sources-evidence.json','chain':'output-chain-evidence.json','phase':'output-phase-evidence.json'}.items():
        assert native['inputs_sha256'][key]==hashlib.sha256(args.native.with_name(file).read_bytes()).hexdigest()
    assert native['stubs']==[]
'''+src[e:]
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x19992,11,11),(0x19a1c,12,12),(0x199b0,13,13))')
    src=src.replace('output-driver-instruction-coverage.json','output-flags-instruction-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Complete mask helpers and selected reference-writer slices; no-stub pipeline checks. Parent synchronization lifecycle and hardware are not validated.')
    at=src.index("    args.output.with_name('output-flags-instruction-coverage.json')")
    src=src[:at]+'''    for lo,hi,n in ((0x1ab00,0x1ab16,6),(0x1baaa,0x1bad2,11),(0x1b558,0x1b562,3),(0x1b576,0x1b586,4)):
        subset=[r for r in instructions if lo<=int(r['address'],16)<hi]
        assert len(subset)==n and all(int(r['address'],16) in seen for r in subset)
        coverage.append(dict(slice_start=f'{lo:08X}',exclusive_end=f'{hi:08X}',instructions=n,executed=n,missing=[]))
'''+src[at:]
    (ROOT/'tools/verify_output_flags_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
