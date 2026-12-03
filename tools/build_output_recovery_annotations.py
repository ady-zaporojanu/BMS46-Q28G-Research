"""Generate verified channel-rebuild notes and cumulative preservation checks."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_RECOVERY_20261119_V1]'
RENAMES={0x187ae:('start_action','Output_HoldChannelWithRequest3'),0x1990c:('UNKNOWN_FUN_01990C','Output_RebuildChannelFunction14')}
NOTES={
0x187ae:'Complete46-instruction routine on channels6..9: save selected priority and SR, OR8000 in flags, priority0, original delay1552A(30), write parameter word5 and next word0, request3, priority3, wait, request3 again, restore old priority and SR. Under explicit completion model, selected request ends0 and other fields are preserved. Historical start_action alias retained; no electrical activation claim.',
0x1990c:'Complete39-instruction rebuild: priority0, original delay1552A(30), select function14, copy16-byte ROM14B4A template to FFFF00+16*ch, host sequence1, request3, disable selected interrupt. Flags become(old & DFFF)|0020: clears2000 only, sets20, preserves4000/8000. At priority0 final request3 remains pending. Channels6..9 tested; no call stubs.',
0x186fe:'Complete22-instruction selector read: low8 channel0..15 chooses nibble shift4*(ch&7), reading longFFFE10 for0..7 orFFFE0C for8..15. Return selected unsigned nibble0..15. All16 selectors on16 channels with four unrelated-bit patterns tested; no state change.',
0x1bc7a:'Bounded native recovery slice1BC7A..1BCDC exclusive, all33 instructions reached. A3 supplied asFF8274 from preceding parent prefix. First loop channels6..9 OR20; selector11 clears4000 then actual18B4E(ch,1), other selectors execute actual187AE. Both set8000. Each iteration then rebuilds with1990C. Tests include all16 combinations of selector11/14 across four channels, request/priority/flag/parameter variations.',
0x1bcb6:'First rebuild pass: actual1990C replaces channel parameter RAM with ROM14B4A, function14, sequence1 and pending request3 at priority0. Earlier hold-path parameter writes are overwritten. Flags preserve4000 except when preceding selector11 branch cleared it;8000 remains set and2000 clears.',
0x1bcca:'Second loop unconditionally calls1990C on channels6..9 again. Native trace requires call order6,7,8,9,6,7,8,9. Repeated final configuration is the same in the modeled register state, but requests are issued again; this is not evidence that the second pass is redundant on hardware.',
0x1552a:'Recovery helpers execute this original busy-loop with argument30. Low-word multiply375, subtract3120, arithmetic shift8 yields31; DBF executes32 iterations. No instruction bypass or function stub used. Physical time units and frequency are not established by this native test.',
0x18bf0:'Follow-up integration after bounded recovery:8192 original resume calls clear8000 and set priority3. Remaining C000 bits equal0 when initial selector was11; for initial selector14, old4000 survives. Thus resume alone does not universally enable submission. Any pending request remains pending until hardware services it; this stage does not model autonomous execution upon a priority write.',
0x1bc48:'Parent remains partially verified: complete central channel loops1BC7A..1BCDC (33 of60 parent instructions) now execute with actual dependencies and modeled request completion. Initial channels2..5 setup and trailing channels10/11/1 and synchronization-state reset are outside execution scope. Static callers span1964E,1A820,1B3E6,1B636,1B7D6,1B9C8; their event semantics and full reset lifecycle remain open.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputInhibitFindings.java').read_text().replace('ApplyOutputInhibitFindings','ApplyOutputRecoveryFindings').replace('[BMWLAB_OUTPUT_INHIBIT_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-inhibit-transitions.md; native-output-inhibit.json; output-inhibit-evidence.json.','output-recovery-loops.md; native-output-recovery.json; output-recovery-evidence.json.').replace('BMS46_OUTPUT_INHIBIT_','BMS46_OUTPUT_RECOVERY_')
    (ROOT/'ghidra_scripts/ApplyOutputRecoveryFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','output recovery-loop notes').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==12544').replace('output-chain-evidence.json','output-recovery-evidence.json')
    src=src.replace('    seen={',"    assert native['call_stubs']==[] and native['modeled_acknowledgements']>0\n    seen={")
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x187ae,46,46),(0x1990c,39,39),(0x186fe,22,22))')
    src=src.replace('output-driver-instruction-coverage.json','output-recovery-instruction-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Complete187AE,1990C,186FE plus central recovery slice1BC7A..1BCDC. Actual dependencies, explicit request completion. Parent1BC48 and physical behavior not fully validated.')
    at=src.index("    args.output.with_name('output-recovery-instruction-coverage.json')")
    src=src[:at]+"    subset=[r for r in instructions if 0x1bc7a<=int(r['address'],16)<0x1bcdc]\n    assert len(subset)==33 and all(int(r['address'],16) in seen for r in subset)\n    coverage.append(dict(slice_start='0001BC7A',exclusive_end='0001BCDC',instructions=33,executed=33,missing=[]))\n"+src[at:]
    (ROOT/'tools/verify_output_recovery_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
