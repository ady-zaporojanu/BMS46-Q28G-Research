"""Generate scoped overrun-trigger Ghidra notes and cumulative preservation verifier."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_OVERRUN_TRIGGER_20261119_V1]'
notes={
0x1C80A:'Complete original body checked against independent model in92232 cases;280/286 instructions reached. Six excluded by unchanged calibration constants.1910E hardware helper is return-only boundary in full-domain tests;752 cases run its real quiescent path.1863A executes register writes in emulated RAM. Multiple roles: vehicle-speed limiting, engine-speed state and overrun-cut transitions. Oldactivate_RPM_limiter alias preserved.',
0x1CB08:'Overrun set predicate after threshold/state preparation: (raw837C<byte84DE OR8498.bit0) AND raw8334>computed84EB AND NOT8594.bit5 AND84ED.bit5. Onnewentry set84E5.bits7/1,clearbit5,load84E6=84DF,set8414.bit0/clear4,clear84ED.bits0/1,clear84EC. Existingactive state skipsrepeatentry actions. Verified under stated1910E boundary.',
0x1CB72:'Overrun clear predicate, evaluated only if set predicate false: raw8334<computed84E9 OR (NOT8498.bit0 AND raw837C>min(255,84DE+15)) OR8594.bit5. Otherwise retainbit7. Activeexit clears84E5.bits7/4 and84E7; may setreturnbit6 andextra threshold. Strict boundaries and branchpriority modeled.',
0xFF84E5:'BIT7 IDENTIFIED: diagnostic software status Schubabschaltung (overrun fuel cut). Native24830 at24BBA maps it toresponsebyte3.bit5; BMS46DS1 BITS STAT_SCHUB mapslocalS4[0]&20, resultSTAT_SCHUBAB_EIN.1024 fullresponsecases. Not measured injectorcurrent. Distinctfrombit2 engine-speed limit state andbits6/4 transitionflags.',
0xFF84E9:'Raw lower overrun threshold=min(255,byte84DC+(byte84DD if8359==FF else0)). Storedat1CA6C. Clearpredicate uses8334 strictlybelowthis. Calibration loader/physicalscale remainfollowup; not a new RPMcalibration recommendation.',
0xFF84EB:'Raw activation threshold=min(255,computed84E9+ROMA3B1(8)+byte84EC). Storedbefore laterentry/exit extra-byte resets; changes to84EC later in call do not retroactively change84EB. Activationrequires8334 strictlygreater. Exitextra8 and laterextra12 from canonicalA3B2/A3B3 differences.',
0x1C8DE:'Common VMAX bit2 branch can processdelay84F1 again after intermediate-speed branch processed it. Do not assume one decrement percall. StockA3B6=0 makes incrementblocks1C8D4/D6 and1C920/922 unreachable. Other unreachableclrs1CAAE/1CBFC require falseconstantrelations20<=8/16<=8. No ROMpatched toforcecoverage.',
0x1C936:'Validation boundary:1910E high-speed/peripheral effects not validated by thisstage. Full-domain1C80A tests recordandreturn here;752 additionalcases runreal1910E quiescentpath8334<=187 and8276.bit13clear. Model includes caller RAMstate with thisexplicitboundary. Do not treat completecallerbodycoverage as fullECUvalidation.',
0x1863A:'For1C80A channel13 arguments0/1, original helper changesFFFE1C bits26/27 withmask3<<26. Native execution andargcheck performed inemulatedRAM; physical TPU/injector behavior not modeled. Earlier notes remain stage-specific.',
0x24BBA:'Verified diagnostic identity: test84E5.bit7,OR20 intoresponsebyte3 at24BC4. Full24830 tested1024 cases. PRGSTATUS_DIGITAL extractsresponse3..7; BITS STAT_SCHUB byte0 mask/value20; storesS0[A] thenexportsSTAT_SCHUBAB_EIN (Schubabschaltung). PRGmapping staticchecked, not VMexecuted.',
0x105E2:'Third lambda-related task: callback108C2,repeat20,initialphase3,firsttick23; directcall1C80Aat10902. Native3descriptor registration/queue/dispatch over2000ticks yields99trigger,199front,20secondary callbacks. Callbackbodies and107B0 substituted; no wall-clock/IRQ/backlogproof.',
0x2B2C0:'Input84E5.bit7 now traced to software overrun fuel-cut status via fullproducerbody tests and diagnostic mapping. Previouslygenerictrigger wording is historical. Bias qualification uses thisstate; it is not proof of a physical injector signal. Distinct20-tick producer and98-tick secondarycallbacks.'}
src=(ROOT/'ghidra_scripts/ApplySecondaryProducerFindings.java').read_text()
src=src.replace('ApplySecondaryProducerFindings','ApplyOverrunTriggerFindings').replace('[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x1c80a};
        String[] oldNames={"activate_RPM_limiter"};
        String[] names={"Fuel_UpdateSpeedRpmAndOverrunState"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('secondary-lambda-producers.md; native-secondary-lambda-state.json; native-lambda-schedule.json; secondary-lambda-producer-links.json.','overrun-trigger.md; native-lambda-trigger.json; native-overrun-diagnostic.json; native-lambda-trigger-schedule.json.').replace('BMS46_SECONDARY_PRODUCERS_','BMS46_OVERRUN_TRIGGER_')
(ROOT/'ghidra_scripts/ApplyOverrunTriggerFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_secondary_producers_project.py').read_text().replace('secondary-producer notes','overrun-trigger notes').replace('[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0001c80a':('activate_RPM_limiter','Fuel_UpdateSpeedRpmAndOverrunState')}\n"+src[e:]
src=src.replace('len(notes)==14','len(notes)==12').replace('new_notes=14','new_notes=12').replace('==209262','==92232').replace('((0x2AD0A,345),(0x2ACE4,8))','((0x1C80A,280),)').replace('secondary-producers-instruction-coverage.json','overrun-trigger-instruction-coverage.json')
s=src.index('    args.output.with_name(')
src=src[:s]+'''    assert set(coverage[0]['missing'])=={'0001c8d4','0001c8d6','0001c920','0001c922','0001caae','0001cbfc'}
    assert {k:native['calibration'][k] for k in ('0000A3B6','0000A3B1','0000A3B2','0000A3B3')}=={'0000A3B6':0,'0000A3B1':8,'0000A3B2':16,'0000A3B3':20}
    diagnostic=json.loads(args.native.with_name('native-overrun-diagnostic.json').read_text())
    schedule=json.loads(args.native.with_name('native-lambda-trigger-schedule.json').read_text())
    assert diagnostic['status']==schedule['status']=='PASS'
    assert diagnostic['firmware_sha256']==schedule['firmware_sha256']==SHA
    assert diagnostic['cases']==1024 and schedule['ticks']==2000
    assert [x['dispatches'] for x in schedule['descriptors']]==[199,99,20]
'''+src[s:]
src=src.replace("native_cases=native['total_cases'],firmware_modified=False,ecu_access=False)","native_cases=native['total_cases'],diagnostic_cases=1024,scheduler_ticks=2000,firmware_modified=False,ecu_access=False)")
(ROOT/'tools/verify_overrun_trigger_project.py').write_text(src,encoding='utf-8')
print('Generated12 notes and one preserved-alias rename; native and diagnostic/scheduler evidence required.')
