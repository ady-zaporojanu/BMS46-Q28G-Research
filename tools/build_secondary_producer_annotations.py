"""Generate cumulative secondary-lambda producer annotations and preservation checks."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]'
notes={
0x2AD0A:'Complete original status/diagnostic producer modeled and executed,345 instructions. Real15A42 curves97CA/97DC; only254CE diagnostic persistence intercepted.209262 total cases including initializer, exhaustive selected input grids and bounded random/boundary cases. Physical scales and complete upstream flag meanings remain unproven. Old handler_Lambda2 alias retained.',
0x2ACE4:'Selective initializer,8 instructions: writes85FC=10,85FD=F8,word8610=8000,bytes863A/863B=ROM9189. Does not itself clear85FE,8619,bias8615 or all counters. Five whole-RAM fills verify other non-stack bytes preserved. Called by init_Vehicle10784 and DTC_clear_all26FB8; surrounding caller/reset effects are separate.',
0xFF85FC:'Upper nibble exact dispatch phases1,2,4,8, not independent ready booleans. Signal window66..120; phase4 enters8 only strictly inside, phase8 retains at equalbounds. Phase2bytewait>=10,phase8wordwait>=2496. Lower bits3/2/1 qualify independently; bit0 additionally requires no reason/external masks and state4E or8E. Bias2B2AE supportbits6/7 differs from2B212 enablebit0.',
0xFF85FD:'Priority reason accumulator from2AD0A: first failing branch ORs bit7/6/5/4/3/1 into OLD byte; only all checks passing clears it. Raw operating windows and external words96A4/96A8/96AC govern branches. Not a simple freshly computed bitset. See report masks; physical fault names not assigned.',
0xFF85FE:'Bit1 bias blocker is set in low-signal diagnostic branch: state85FC.bit6 and monitorbit3, signalbyte<5, shared8602>=40. Requests254CE(27,2,1). High>241 setsbit0/request(27,1,1). Eligible normal5..241 clears low3bits/count; otherwise prior lowbits may persist. Setting one extreme bit does not clear opposite. Only requests observed, not fault persistence.',
0xFF8619:'Bit6 bypass/support producer in2AD0A phase10: previous85FE.bit3 sets requestbit6 if neither6/7set; activebit0 setsackbit7; completed/inactive handshake clears6 and requests254CE(27,4,1). Upper phase leaving signal window clears6/7. Reads previous monitorbit3 before later same-call recomputation. Full producer now natively checked.',
0x97CA:'Verified raw lower operating-window curve: byte8334->8603; X35,50,75,100; values30,33,37,40. Complete2AD0A calls real15A42. Inclusive comparison against837C; physical axis scale unassigned. Separate from prior ten-entry parameter catalog.',
0x97DC:'Verified raw upper operating-window curve: byte8334->8604; X35,50,75,100; values138,145,155,135. Complete2AD0A calls real15A42; inclusive bound for837C. This table is not a mixture or AFR target.',
0xFF8602:'Shared low/high signal diagnostic byte count. Both extreme branches increment until currentcount>=40; switching extremes alone does not reset it. Earlier reason ormissingstate0E resets count before diagnosis; eligible normal-signal branch also clears it. The value40 is raw calls at this branch, not proven seconds.',
0xFF8606:'Monitoring qualification word: requires85E4.bit6 and specified external mask clearance. Until>=ROM97A2<<3=1008 incrementsword; then byte8630 must be>ROM97C8=10 toset85FE.bit3. Ineligibility clearsmonitorbit andbothcounters. Earlierstate/reason logic can reset8630 in samecall.',
0x105D8:'Native registered periodic descriptor: callback107FA,repeat10,initialphase5 => firstdispatchtick15. Frontcontroller1D9CE calledat10818.2000ticks yield199callbacks. Realregistration/queue/dispatch; callbackbodies andhardwarehelper107B0 substituted. No wall-clock measurement.',
0x105F6:'Native registered periodic descriptor: callback1096E,repeat98,initialphase1 => firstdispatchtick99.2000ticks yield20callbacks. Secondary group differs from10-tick front group. Only two descriptors registered; no full engine scheduling or IRQ/backlog validation.',
0x10A58:'Consecutive direct calls verified inROM:2AD0A status producer,2B212 phase contribution,2B2AE bias state at10A58/5E/64. Front1D9CE is in separatecallback107FA. Prior coupled every-step sequence was synthetic, not scheduler proof.',
0x1CB3A:'Static trigger writer: sets84E5.bit7 in existingactivate_RPM_limiter1C80A; clearat1CBA0. Multiple raw operating/status comparisons gate both branches. Full routine not natively validated here; historical functionname alone is insufficient to labelbit7 asRPMlimiting. Extracted references/code insecondary-lambda-producer-links.json.'}
src=(ROOT/'ghidra_scripts/ApplySecondaryBiasFindings.java').read_text()
src=src.replace('ApplySecondaryBiasFindings','ApplySecondaryProducerFindings').replace('[BMWLAB_SECONDARY_BIAS_20261119_V1]',MARK)
s=src.index('        long[] entries=');e=src.index('        for(int i=0;i<entries.length',s)
src=src[:s]+'''        long[] entries={0x2ad0a,0x2ace4};
        String[] oldNames={"handler_Lambda2","init_Lambda2"};
        String[] names={"Lambda_UpdateSecondaryReadinessAndDiagnostics","Lambda_InitializeSecondaryState"};
'''+src[e:]
s=src.index('        long[] addresses=');e=src.index('        for(int i=0;i<addresses.length',s)
src=src[:s]+'        long[] addresses={'+','.join(hex(x) for x in notes)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(x) for x in notes.values())+'\n        };\n'+src[e:]
src=src.replace('secondary-bias-state.md; native-secondary-bias-gate.json; lambda-parameter-catalog.json.','secondary-lambda-producers.md; native-secondary-lambda-state.json; native-lambda-schedule.json; secondary-lambda-producer-links.json.').replace('BMS46_SECONDARY_BIAS_','BMS46_SECONDARY_PRODUCERS_')
(ROOT/'ghidra_scripts/ApplySecondaryProducerFindings.java').write_text(src,encoding='utf-8')
src=(ROOT/'tools/verify_secondary_bias_project.py').read_text().replace('secondary-bias notes','secondary-producer notes').replace('[BMWLAB_SECONDARY_BIAS_20261119_V1]',MARK)
s=src.index('    expected={');e=src.index('    assert set(renames)',s)
src=src[:s]+"    expected={'0002ad0a':('handler_Lambda2','Lambda_UpdateSecondaryReadinessAndDiagnostics'),\n              '0002ace4':('init_Lambda2','Lambda_InitializeSecondaryState')}\n"+src[e:]
src=src.replace('len(notes)==11','len(notes)==14').replace('new_notes=11','new_notes=14').replace('==23628','==209262').replace('((0x2B2AE,117),)','((0x2AD0A,345),(0x2ACE4,8))').replace('secondary-bias-instruction-coverage.json','secondary-producers-instruction-coverage.json')
(ROOT/'tools/verify_secondary_producers_project.py').write_text(src,encoding='utf-8')
print('Generated14 notes and two preserved-alias renames; verifier expects209262 cases.')
