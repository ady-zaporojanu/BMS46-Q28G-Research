"""Generate integrated SAP system-test annotations and cumulative verifier."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_SYSTEM_TEST_20261119_V1]'
RENAMES={0x252da:('lookup_and_call_CallbackEntry5a','SAP_DispatchSystemTestStart'),0x2537c:('lookup_and_call_CallbackEntry5b','SAP_DispatchSystemTestStop'),0x2541e:('lookup_and_call_CallbackEntry5c','SAP_DispatchSystemTestResult')}
NOTES={
0x252da:'Original dispatcher now runs real25068,2D936,2C118, eight table lookups and pump-off helper without call stubs. Selector02 record150D2. Unknown selector returns1 at response+3; eligibility failure returns4. Eligible calls refresh8858=30 before callback, including busy-state rejection. Response length89A0=1. Three unavailable start-return instructions excluded because canonical85D4.bit4 is set.',
0x2537c:'Actual selector02 stop chain through250AE, record150D8. Response status at+3, length1. Stop clears8929/892A requests, sets88B0=5 and88B1=0, but does not call initializer or output helper. Native full-memory comparison preserves active pump parameters and valve shadow. Subsequent output shutdown requires controller execution, not proven by this request alone.',
0x2541e:'Actual selector02 result chain through250CC, record150DE. Eligible response+3/+4 contain pre-read state/result; callback may then consume state6/7. Length2. Unknown selector returns1 and zero result; ineligible returns4 and zero result. All65536 state/result byte pairs tested, without claiming all states reachable in normal operation.',
0x25068:'With canonical feature gate,88B0==0 returns4 without initialization; any nonzero state runs monitor reset2D936 then off-state initialization2C118, finally requests892A=1,8929=1 and state88B0=0, returning0. This arms later controller work rather than directly starting pump output. Previous result88B1 is not cleared by this start path; state must qualify interpretation of that byte.',
0x250cc:'Integrated read confirmation: state6 or7 returns old state/result then writes state5 and result0. A second read returns5/0.512 second-read checks cover both terminal states and every result byte. Other states preserve state/result. This is a state-changing acknowledgement, not a passive query.',
0x2c118:'Initializer now executes real190B6 and actual byte/word interpolation in the start-request chain. Valve shadow bit0 set and portFE60EF written; pump-off parameter applied only if8290.bit15 clear.8926 retains onlybit7,8927.bit0 clears, factor8928=128 and8922/891C/8934 clear. Eight initializer/monitor descriptors verified independently by a numeric model; prior diagnostic override885A remains unchanged.',
0x2d936:'Original monitor reset in integrated system-test start runs word descriptor99E2 then clears8953,8952,8954,8958,8959 and clears85EF.bit0. Canonical99E2 has four equal axis knots32768 and equal outputs4000; this is a degenerate constant table, not an ordered four-point curve. Start test varies coolant inputs; learned input8654 remains zero in this harness.',
0x25368:'Negative control starts at252DA with no modeled TPU acknowledgement: after2000 instructions execution waits at185CA, response status still pre-callCC,88B0 still5 and8929/892A both0. Initialization cleared request bytes before waiting; final start-request commit occurs only after initializer returns. This is not atomic rollback and does not establish physical timing.',
0x250ae:'256 integrated sequences execute start attempt -> stop -> read. Stop returns0 and read gives5/0 for every initial state byte. No controller progression is inserted. A cleared request and stopped test-state do not establish physical pump-off completion.'}
def main():
    src=(ROOT/'ghidra_scripts/ApplySapActuationChainFindings.java').read_text().replace('ApplySapActuationChainFindings','ApplySapSystemTestFindings').replace('[BMWLAB_SAP_ACTUATION_CHAIN_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('q28g-actuation-chain.md; q28g-actuation-chain-native.json; q28g-actuation-chain-evidence.json.','q28g-system-test-chain.md; q28g-system-test-native.json; q28g-system-test-evidence.json.').replace('BMS46_SAP_ACTUATION_CHAIN_','BMS46_SAP_SYSTEM_TEST_')
    (ROOT/'ghidra_scripts/ApplySapSystemTestFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_sap_actuation_project.py').read_text().replace('SAP actuation-chain notes','SAP system-test chain notes').replace('[BMWLAB_SAP_ACTUATION_CHAIN_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('==26632','==75584').replace('len(notes)==8','len(notes)==9').replace('new_notes=8','new_notes=9').replace('q28g-actuation-chain-evidence.json','q28g-system-test-evidence.json').replace("['response_status_not_completed']","['start_request_not_committed']")
    s,e=src.index('    for entry,total,wanted in '),src.index(':\n        subset=',src.index('    for entry,total,wanted in '))
    src=src[:s]+'    for entry,total,wanted in ((0x252da,47,47),(0x2537c,47,47),(0x2541e,52,52),(0x25068,20,17),(0x250ae,6,6),(0x250cc,16,16),(0x2c118,59,59),(0x2d936,10,10))'+src[e:]
    s,e=src.index('        excluded='),src.index('\n        assert missing==excluded')
    src=src[:s]+"        excluded=['000250a8','000250aa','000250ac'] if entry==0x25068 else []"+src[e:]
    src=src.replace('q28g-actuation-chain-coverage.json','q28g-system-test-coverage.json').replace('Native dispatcher, SAP callbacks and real output helpers; six canonical-gate exclusions. Internal request chain only, explicit TPU acknowledgement model and passive valve output port.','Three system-test dispatchers, actual callbacks, reset/init/table/pump helpers. Three canonical-gate exclusions; no controller progression or physical output validation.')
    (ROOT/'tools/verify_sap_system_test_project.py').write_bytes(src.encode());print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
