"""Generate cumulative startup-factor/event-counter notes and preservation checks."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_START_FACTOR_COUNTER_20261119_V1]'
RENAMES={0x115a2:('UNKNOWN_FUN_0115A2','Scheduler_TickEventCounterAndSlots'),
         0x11602:('get_00ff8270','Scheduler_ReadEventCounter')}
NOTES={
0xff84a4:'Consumer1C384 establishes unsigned startup multiplier with denominator256: active-state path uses low32(base*word84A4)>>8.256 is unity. Producer1BE92 described earlier. This clarifies arithmetic units, not final injection-time units; low32 multiplication may wrap for synthetic extreme inputs. Entire factor-word domain tested at a fixed high upstream input.',
0x1c36a:'State-dependent factor selection:84A2 nonzero uses word84A4 and>>8; zero uses byte84B0 and>>7. Both paths share prior scaling: ((ROM938C*8382)>>7), thenlow32(*84CE)>>7. Canonical938C=128. Native scope is21 instructions1C346..1C38E only, stopping before1C390; remainder of this large routine is NOT newly native-validated.',
0x1c384:'Zero-extend84A4 intoD0 before unsigned long multiply and logical>>8. No signed interpretation. Native checks cover all65536 factor values, mode selection and random arithmetic. Startup256 preserves upstream quantity; normal-state128 does the same. Final physical actuator calibration remains open.',
0x115a2:'Event tick and4 timer slots: increment32-bit8270 unconditionally with wrap; each6-byte slot at8258 has descriptorlong and remainingword. Decrement nonzero remaining; on expiry queue descriptor through11300. Descriptor+5.bit1 reloads remaining fromdescriptor+6, else clears slot pointer.28/28 instructions reached; queue callback stubbed explicitly.',
0x115c8:'Expired slot queues the descriptor, NOT immediate execution of its target. Native fixture records11300 calls and returns; descriptor metadata remains in RAM. Repeating reload0 leaves pointer intact but remaining0, so no automatic expiry on next tick. Other queue behavior outside this stage.',
0xff8270:'32-bit event counter reset by1149C and incremented by115A2. Getter11602 feeds1BE92. Direct caller115A2 is CH1 handler10DBC at10E24 in mode0 with odd derived slot index. No constant second/millisecond scale established. Earlier elapsed wording denotes count progression only, not wall-clock time.',
0x10dbc:'42/42 handler instructions reached with memory-supplied capture words. HighbyteFFFF14 mode0 advances low phase by15 with one subtraction120 when>=120, storesFFFF10 capture in8348+2*derivedindex, and ticks115A2 only for odd index. Mode1 calls1BD1C; other nonzero modes call1B9C8; those two callbacks are stubs in tests. No TPU timing emulated.',
0x10df8:'Exact index: repeatedly subtract15 from ORIGINAL lowbyte while >15, count subtractions k, thenindex=(k+7)&7. Strict > matters: low0 andlow15 both yield7. Native tests cover all256 lowbytes. Synthetic initialphase0 gives40ticks/64 calls; initialphase1 gives32ticks/64. Neither sequence is asserted to be real hardware cadence.',
0x10e24:'115A2 called only on odd derived capture-slot index in CH1 mode0. 8270 therefore counts selected handler events, not every task invocation. Channel-to-rotation/time mapping and hardware updates to capture fields remain unverified.',
0x1149c:'Original initializer clears8270 and all4 six-byte timer slots8258..826F.10/10 instructions reached with nonzero slot contents and counter boundary values. No elapsed-time calibration follows from initialization.',
0x11602:'Two-instruction getter returns RAMlong8270. Alias get_00ff8270 retained. Original getter executed in coupled CH1->event-counter->startup tests. Physical tick period is not established.',
0x1bece:'Follow-up resolves counter source: original11602 reads event count8270 produced throughCH1/115A2. min255,(count>>1)>14 first holds atcount30. Coupled mode0 sequences trigger elapsed-reason statebit3 at30increments (call48 for initialphase0,call59 forphase1); these are synthetic event sequences, not seconds.'}

def main():
    src=(ROOT/'ghidra_scripts/ApplyStartStateFindings.java').read_text().replace('ApplyStartStateFindings','ApplyStartFactorCounterFindings').replace('[BMWLAB_START_STATE_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('start-state-lifecycle.md; native-start-state.json; start-state-evidence.json.','start-factor-event-counter.md; native-start-factor-counter.json; start-factor-counter-evidence.json.').replace('BMS46_START_STATE_','BMS46_START_FACTOR_COUNTER_')
    (ROOT/'ghidra_scripts/ApplyStartFactorCounterFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_start_state_project.py').read_text().replace('startup state notes','startup factor and event counter notes').replace('[BMWLAB_START_STATE_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{ad:08x}':n for ad,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('len(notes)==14','len(notes)==12').replace('new_notes=14','new_notes=12').replace('==42328','==70042').replace("with_name('start-state-evidence.json')","with_name('start-factor-counter-evidence.json')")
    src='\n'.join(l for l in src.split('\n') if "assert native['learning_evidence_sha256']" not in l and "assert native['intake_evidence_sha256']" not in l)
    needle="    seen={int(x,16) for x in native['executed_addresses']}"
    src=src.replace(needle,"    assert native['start_evidence_sha256']==hashlib.sha256(args.native.with_name('start-state-evidence.json').read_bytes()).hexdigest()\n"+needle)
    s,e=src.index('    for entry,total,wanted in '),src.index('        coverage.append(')
    src=src[:s]+'''    for entry,total in ((0x1149c,10),(0x115a2,28),(0x11602,2),(0x10dbc,42),(0x1c346,21)):
        subset=[r for r in instructions if int(r['function'],16)==entry and (entry!=0x1c346 or int(r['address'],16)<0x1c390)]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert len(subset)==total and reached==total
'''+src[e:]
    src=src.replace('start-state-instruction-coverage.json','start-factor-counter-instruction-coverage.json').replace('Instruction reachability across bounded cases; not exhaustive states or branch edges','Instruction reachability across bounded cases;1C346 is only prefix before1C390, not full function. Not exhaustive states or branch edges')
    (ROOT/'tools/verify_start_factor_counter_project.py').write_bytes(src.encode())
    print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')
if __name__=='__main__':main()
