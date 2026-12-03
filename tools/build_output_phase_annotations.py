"""Generate cumulative annotations for original channel phase wrapping and write gates."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OUTPUT_PHASE_20261119_V1]'
RENAMES={0x19f96:('PROVISIONAL_CAL_CONSUMER_019F96','Output_WrapAndGateChannelPhase')}
NOTES={
0x19f96:'Complete 67-instruction body verified against an independent integer model. Signed low-word input, low-byte channel and low-byte force argument. Channels 6..9 only. Wrap (base[channel]-128*input) modulo 30720, then conditionally write the channel word. All instructions reached; 2000 producer integrations use real 19F96 and lookup helpers with no call stubs. Physical phase units and TPU execution remain unverified.',
0x14b7a:'Canonical channel indices for channels 6..9 are [0,1,2,3], used by 19F96 to select word bases at 14B8A. This mapping is separate from the output-value submission table at 14B7E. Channel numbers are not independently mapped to cylinders by this analysis.',
0x14b8a:'Canonical phase bases: [0x0100,0x5B00,0x1F00,0x3D00] for channels 6..9. Subtract signed input*128, then repeatedly subtract/add 0x7800 until result lies in 0..30719. All canonical results are multiples of 128. Raw input periodicity is 240 where signed-domain comparison does not cross representation wrap; no degrees-per-unit claim.',
0x19fd2:'Modulo normalization uses signed comparisons and repeated +/-30720. For all signed 16-bit inputs, the intermediate remains within signed 32-bit bounds. Both positive and negative loop paths are tested, including endpoints. Mathematical nonnegative modulo is the independent reference model.',
0x1a000:'Gate reads existing word at FFFF04+16*channel, takes its unsigned high byte, and compares with low byte of word FFFF1A. Distance is ordinary absolute difference, not circular distance and not the difference between old and newly computed phase.',
0x1a030:'Nonzero low byte of third argument forces the write, bypassing both channel flag4000 and distance threshold. Argument0x100 has low byte zero and does not force. Without force, flag4000 blocks; flag8000 alone does not. All selected force/flag boundaries tested.',
0x95e3:'Canonical distance threshold 30. Normal write requires abs(highbyte(existing channel word)-lowbyte(FFFF1A)) strictly greater than30; equality preserves old word. A software write gate, not an established angular hysteresis in physical degrees.',
0x1a056:'Writes wrapped phase word to FFFF64,FFFF74,FFFF84,FFFF94 for channels6..9. Distinct from 1A250 value words at FFFF62/72/82/92. Peripheral storage is memory-backed in tests; no TPU microcode, pin output or electrical timing is simulated.',
0x1c13e:'Follow-up integration now executes original 19F96 for all four producer calls, replacing the previous returning stub. It still receives current84B6, channel6..9, force0. New84B4 target is separate. 2000 seeded producer cases compare complete non-stack memory with original curves/maps and no call stubs.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputDriverFindings.java').read_text().replace('ApplyOutputDriverFindings','ApplyOutputPhaseFindings').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('output-driver-and-slew.md; native-output-driver.json; output-chain-evidence.json.','output-phase-and-gates.md; native-output-phase.json; output-phase-evidence.json.').replace('BMS46_OUTPUT_DRIVER_','BMS46_OUTPUT_PHASE_')
    (ROOT/'ghidra_scripts/ApplyOutputPhaseFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','output phase wrapping and gate notes').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==136528').replace('output-chain-evidence.json','output-phase-evidence.json')
    at=src.index('    seen=')
    src=src[:at]+"    assert native['sources_sha256']==hashlib.sha256(args.native.with_name('output-sources-evidence.json').read_bytes()).hexdigest()\n    assert native['stubs']==[]\n"+src[at:]
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x19f96,67,67),)')
    src=src.replace('output-driver-instruction-coverage.json','output-phase-instruction-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Complete19F96 and real producer integration without call stubs; channels6..9 and memory-backed registers only. Not physical timing validation or exhaustive state-space proof.')
    (ROOT/'tools/verify_output_phase_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'rename')
if __name__=='__main__':main()
