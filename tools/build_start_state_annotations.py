"""Generate cumulative start-state annotations; preserve historical aliases."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_START_STATE_20261119_V1]'
RENAMES={
 0x1be92:('PROVISIONAL_CAL_CONSUMER_01BE92','EngineStart_UpdateStateAndMappedWord'),
 0x1be88:('enable_Engine_Starter','EngineStart_SetInitialStateBit'),
 0x1c6a8:('get_Ignition_Switch','Shutdown_EvaluateInputAndSpeedGate')}
NOTES={
 0x1be92:'Complete125-instruction startup-state updater tested against independent model with real15A42 lookups and11602/11842 getters. FF84A2 is a multi-bit startup state, not a single throttle flag. Speed/elapsed branches setbit1 and reasonbit2/3; bit4 takes a separate initialization path; speed above8C0C withbit1 clears the whole state. Also writes mapped word84A4 and transition side effects. Physical units of84A4 and counter period remain unassigned.',
 0x1be88:'Two instructions OR1 intoFF84A2 and return. All256 incoming byte values checked. This routine alone does not drive a starter output; historical enable_Engine_Starter preserved as alias. Called106D8 in initialization.',
 0xff84a2:'Startup-state lifecycle: initialization1BE88 setsbit0; stopped/reset context1B8D4 sets10 only when zero; RPM routine1A44A can set10 when zero and coarse computed speed<=ROM8BC7;1BE92 changes flags and can clear whole byte. Explicit-reference inventory is not exhaustive alias analysis. Task10C26 calls1BE92 only when state nonzero, at two sites; coupled tests use explicit synthetic sequencing.',
 0x1beee:'If entry statebit4 clear: compare8334 to byte curve8BFE(control coolant8316). Strictly above threshold andbit1 clear setsbits2/1, clearsbit0. Then elapsed84A6>ROM8BCA=14 andbit1 clear setsbits3/1, clearsbit0. Speed qualification has priority over elapsed reason when both apply.',
 0x1bece:'Original getter11602 returns RAMlongFF8270. Updater stores min255,(value>>1) in84A6. Native tests span odd/even,14/15,32/33,255 saturation andFFFFFFFF. No seconds or milliseconds assigned to these counts.',
 0x1bf7c:'Entrybit4 withbit1 clear copies control coolant8316 to retained9806 and clears9804.bits2/1. Subsequent branch forcesstatebit1. Already-bit1 path skips this copy/flag clearing. Native model checks complete non-stack RAM, including lookup scratch outputs.',
 0x1bfdc:'Mapped word84A4 is computed before final state exit: start256*lookup8BCC; optional multiply8C22>>8 when9804.bit6 andelapsed<=32; whenstatebit1 or4 multiply8BE2 and8BF0 (32-bit arithmetic), then>>3, and extra>>16 whenbit1. Storelowword. Final exit can clear state without recomputing this word. Not yet labeled fuel quantity or physical units.',
 0x1bff6:'When8334>lookup8C0C andstatebit1 set, clear allFF84A2 flags; copy real system ticks822C to84AC; refresh8D3A/8D54/8D26/8C4A; set847C.bit3 and9804.bit0;84BE=(unsigned84C4>>7)+256. All branch instructions reached. Curve axis is control coolant8316; coarse speed scale nominal40rpm from prior study.',
 0x10c68:'Static scheduling context:10C26 calls1BE92 at10C6C only if84A2!=0, and checks state again before second call10C86. First-call exit tozero suppresses second call unless intervening code changes state. Whole task and actual cadence are not executed in this stage.',
 0x1829c:'Coupled follow-up executes real1BE92 then18172: startup nonzero-tozero transition enables separate768 increment when8498.bit0 clear and faults absent.84A0 history then becomeszero, avoiding repeated increments. Fault gate holds reference but consumes history edge; FD00+0300 wraps to0. Synthetic sequencing is not real-task timing validation.',
 0x1c6a8:'All46 gate instructions reached with original raw input reads;13126 shutdown and199DA/19A1C event helpers explicitly stubbed. ADCFFF3C6>=3F40 sets8A40.bit0;<=2A40 clearsbit0, setsbit2 and reloads8A41=250, then decrements to249 same call. Middle band preservesbit0. Exact dispatch truth table in report; ADC not labeled volts or physical ignition polarity.',
 0x1c744:'Computed shutdown call targets13126 viaA3 initialized1C6B2. 9216 gate boundary cases verify dispatch with a returning stub; actual hardware shutdown is not executed. No direct inference that every low input sample immediately saves: eventbit1 and speed affect dispatch.',
 0x13194:'Static direct call to retained-state writer2EEE8 in shutdown13126, following13222 and other shutdown preparation calls. This establishes a shutdown save path but not the behavior of hardware preparation, actual power retention, complete callers or a real-time saving delay.',
 0x8bfe:'Startup qualification curve: control coolantFF8316 -> scratchFF8389. Raw axes38,117; output9,11 in coarse8334 speed units (nominal40rpm each).8C0C supplies a separate exit threshold18..23; strict greater-than comparisons. Temperature mapping0.75*x-48 follows prior control-coolant study; table is not directly a coolant thermostat target.'}

def main():
    src=(ROOT/'ghidra_scripts/ApplyThrottleRetentionFindings.java').read_text()
    src=src.replace('ApplyThrottleRetentionFindings','ApplyStartStateFindings').replace('[BMWLAB_THROTTLE_RETENTION_20261119_V1]',MARK)
    s,e=src.index('        long[] entries='),src.index('        for(int i=0;i<entries.length')
    src=src[:s]+'        long[] entries={'+','.join(hex(x) for x in RENAMES)+'};\n        String[] oldNames={'+','.join(json.dumps(v[0]) for v in RENAMES.values())+'};\n        String[] names={'+','.join(json.dumps(v[1]) for v in RENAMES.values())+'};\n'+src[e:]
    s,e=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(v) for v in NOTES.values())+'\n        };\n'+src[e:]
    src=src.replace('throttle-retention.md; native-throttle-retention.json; throttle-retention-evidence.json.','start-state-lifecycle.md; native-start-state.json; start-state-evidence.json.').replace('BMS46_THROTTLE_RETENTION_','BMS46_START_STATE_')
    (ROOT/'ghidra_scripts/ApplyStartStateFindings.java').write_bytes(src.encode())
    src=(ROOT/'tools/verify_throttle_retention_project.py').read_text().replace('throttle retention notes','startup state notes').replace('[BMWLAB_THROTTLE_RETENTION_20261119_V1]',MARK)
    s,e=src.index('    expected={'),src.index('    assert set(renames)')
    src=src[:s]+'    expected='+repr({f'{a:08x}':n for a,n in RENAMES.items()})+'\n'+src[e:]
    src=src.replace('len(notes)==12','len(notes)==14').replace('new_notes=12','new_notes=14').replace('==64','==42328').replace('throttle-retention-evidence.json','start-state-evidence.json')
    s,e=src.index('    for entry,total in '),src.index('        coverage.append(')
    src=src[:s]+'''    for entry,total,wanted in ((0x1be92,125,125),(0x1be88,2,2),(0x1c6a8,46,46),(0x11602,2,2),(0x11842,2,2),(0x15a42,45,44)):
        subset=[r for r in instructions if int(r['function'],16)==entry]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert len(subset)==total and reached==wanted
        if entry==0x15a42:
            assert [r['address'] for r in subset if int(r['address'],16) not in seen]==['00015a86']
'''+src[e:]
    src=src.replace('throttle-retention-instruction-coverage.json','start-state-instruction-coverage.json')
    anchor="    seen={int(x,16) for x in native['executed_addresses']}"
    src=src.replace(anchor,"    assert native['learning_evidence_sha256']==hashlib.sha256(args.native.with_name('throttle-adaptation-evidence.json').read_bytes()).hexdigest()\n    assert native['intake_evidence_sha256']==hashlib.sha256(args.native.with_name('intake-throttle-evidence.json').read_bytes()).hexdigest()\n"+anchor)
    (ROOT/'tools/verify_start_state_project.py').write_bytes(src.encode())
    print('Generated',len(NOTES),'notes and',len(RENAMES),'renames')

if __name__=='__main__':main()
