"""Generate cumulative SAP request-chain annotations and preservation verifier."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_ACTUATION_CHAIN_20261119_V1]'
RENAMES={0x18c22:('UNKNOWN_FUN_018C22','Output_SetChannelComplementParameter')}
NOTES={
0x25106:'SAP follow-up executes internal request dispatcher through actual pump/valve callbacks,190B6,18C22 and peripheral helpers without call stubs. Selectors58/74 use canonical150BA/150C0 records. Gate8A40.bit0 and !885A.bit6; eligible requests refresh8858 to30 even when command byte is rejected. Unknown selectorFE returns1; failed eligibility returns4. Serial transport remains outside test scope.',
0x251ba:'Actual table-selected SAP callbacks execute rather than returning test markers. Callback return0 reaches response byte4 even if low-level pump channel inhibition prevented parameter/register changes. Request acceptance is not physical actuation feedback. The whole request chain is native-tested with explicit TPU completion at185C4 and passiveFE60EF output memory.',
0x2c29e:'Native request-chain integration: accepted0/255 set885A mask0400 and invoke real190B6. FFFF E6/E4 equality check precedes the inhibited wrapper; FF88C2.bit1 may change even when8290.bit15 blocks the output. Return0 still reports acceptance in that case. Commands1..254 set8926.bit7 then return2 without adding the override mask or calling the wrapper. CanonicalAA15/AA16 are20; unavailable branch remains excluded.',
0x2c21a:'Actual dispatcher-to-valve chain preserves all shadow bits except89A6.bit0:255 clears it,0 sets it; writes full updated shadow toFE60EF.88C2.bit0 is set only if bit0 changes. Accepted repeat commands still perform the output write. Physical pin polarity and movement remain unverified; native model observes software shadow/port only.',
0x190b6:'Actual pump callback now reaches this wrapper during request dispatch.8290.bit15 returns without modifyingTPU priority/request/parameter, while upstream callback can still report0. Otherwise command is normalized to0/255, priority1 set,18C22 called, request2 awaited and priority returned0. Selected request completion modeled at original185C4; unrelated request/priority bits preserved.',
0x18c22:'Complete23-instruction shared helper: low-byte channel selectsFFFF00+16*ch; P=word at+6. For low-byte argument255, store0 at+4; otherwise store P-floor(P*argument/256). The255 endpoint is special, not generic raw/256 rounding. All256 arguments, all16 channels, periods0/1/1000/65535 checked; other memory preserved. This is parameter arithmetic, not proven physical PWM duty or pump speed.',
0x185c4:'SAP request-chain negative control removes modeled completion: after2000 original instructions from25106, channel14 request2 is still pending and response status byte remains its pre-call sentinel. Poll loop has not returned to dispatcher. Harness instruction budget is not firmware timeout. No claim about real TPU completion timing.',
0x2c2c4:'Invalid SAP command integration confirms side effects before rejection:8926.bit7 set; eligible dispatcher has already refreshed8858=30. Existing flags/override bits are otherwise preserved. Rejected command is therefore not a complete no-op; acceptance and requested action must be interpreted separately.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplyOutputRecoveryFindings.java').read_text().replace('ApplyOutputRecoveryFindings','ApplySapActuationChainFindings').replace('[BMWLAB_OUTPUT_RECOVERY_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('research/mixture/output-recovery-loops.md; native-output-recovery.json; output-recovery-evidence.json.','research/secondary-air/q28g-actuation-chain.md; q28g-actuation-chain-native.json; q28g-actuation-chain-evidence.json.').replace('BMS46_OUTPUT_RECOVERY_','BMS46_SAP_ACTUATION_CHAIN_')
    (ROOT/'ghidra_scripts/ApplySapActuationChainFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_output_driver_project.py').read_text().replace('output driver and signed slew notes','SAP actuation-chain notes').replace('[BMWLAB_OUTPUT_DRIVER_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==136917','==26632').replace('len(notes)==9','len(notes)==8').replace('new_notes=9','new_notes=8').replace('output-chain-evidence.json','q28g-actuation-chain-evidence.json')
    src=src.replace('    seen={',"    assert native['call_stubs']==[] and native['negative_control']['response_status_not_completed']\n    seen={")
    src=src.replace('((0x1a250,77,77),(0x1a05e,46,46))','((0x25106,60,60),(0x2c29e,44,41),(0x2c21a,37,34),(0x190b6,24,24),(0x18c22,23,23))')
    src=src.replace('        assert missing==[]',"        excluded={0x2c29e:['0002c32e','0002c330','0002c334'],0x2c21a:['0002c296','0002c298','0002c29c']}.get(entry,[])\n        assert missing==excluded")
    src=src.replace('output-driver-instruction-coverage.json','q28g-actuation-chain-coverage.json').replace('Complete1A250 and1A05E bodies; memory-backed peripheral registers, channels6..9 and explicit event stubs. Not physical TPU validation or exhaustive state-space proof.','Native dispatcher, SAP callbacks and real output helpers; six canonical-gate exclusions. Internal request chain only, explicit TPU acknowledgement model and passive valve output port.')
    (ROOT/'tools/verify_sap_actuation_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
