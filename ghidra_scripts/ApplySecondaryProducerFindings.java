// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySecondaryProducerFindings extends GhidraScript {
    final String MARK="[BMWLAB_SECONDARY_PRODUCERS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x2ad0a,0x2ace4};
        String[] oldNames={"handler_Lambda2","init_Lambda2"};
        String[] names={"Lambda_UpdateSecondaryReadinessAndDiagnostics","Lambda_InitializeSecondaryState"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x2ad0a,0x2ace4,0xff85fc,0xff85fd,0xff85fe,0xff8619,0x97ca,0x97dc,0xff8602,0xff8606,0x105d8,0x105f6,0x10a58,0x1cb3a};
        String[] notes={
            "Complete original status/diagnostic producer modeled and executed,345 instructions. Real15A42 curves97CA/97DC; only254CE diagnostic persistence intercepted.209262 total cases including initializer, exhaustive selected input grids and bounded random/boundary cases. Physical scales and complete upstream flag meanings remain unproven. Old handler_Lambda2 alias retained.",
            "Selective initializer,8 instructions: writes85FC=10,85FD=F8,word8610=8000,bytes863A/863B=ROM9189. Does not itself clear85FE,8619,bias8615 or all counters. Five whole-RAM fills verify other non-stack bytes preserved. Called by init_Vehicle10784 and DTC_clear_all26FB8; surrounding caller/reset effects are separate.",
            "Upper nibble exact dispatch phases1,2,4,8, not independent ready booleans. Signal window66..120; phase4 enters8 only strictly inside, phase8 retains at equalbounds. Phase2bytewait>=10,phase8wordwait>=2496. Lower bits3/2/1 qualify independently; bit0 additionally requires no reason/external masks and state4E or8E. Bias2B2AE supportbits6/7 differs from2B212 enablebit0.",
            "Priority reason accumulator from2AD0A: first failing branch ORs bit7/6/5/4/3/1 into OLD byte; only all checks passing clears it. Raw operating windows and external words96A4/96A8/96AC govern branches. Not a simple freshly computed bitset. See report masks; physical fault names not assigned.",
            "Bit1 bias blocker is set in low-signal diagnostic branch: state85FC.bit6 and monitorbit3, signalbyte<5, shared8602>=40. Requests254CE(27,2,1). High>241 setsbit0/request(27,1,1). Eligible normal5..241 clears low3bits/count; otherwise prior lowbits may persist. Setting one extreme bit does not clear opposite. Only requests observed, not fault persistence.",
            "Bit6 bypass/support producer in2AD0A phase10: previous85FE.bit3 sets requestbit6 if neither6/7set; activebit0 setsackbit7; completed/inactive handshake clears6 and requests254CE(27,4,1). Upper phase leaving signal window clears6/7. Reads previous monitorbit3 before later same-call recomputation. Full producer now natively checked.",
            "Verified raw lower operating-window curve: byte8334->8603; X35,50,75,100; values30,33,37,40. Complete2AD0A calls real15A42. Inclusive comparison against837C; physical axis scale unassigned. Separate from prior ten-entry parameter catalog.",
            "Verified raw upper operating-window curve: byte8334->8604; X35,50,75,100; values138,145,155,135. Complete2AD0A calls real15A42; inclusive bound for837C. This table is not a mixture or AFR target.",
            "Shared low/high signal diagnostic byte count. Both extreme branches increment until currentcount>=40; switching extremes alone does not reset it. Earlier reason ormissingstate0E resets count before diagnosis; eligible normal-signal branch also clears it. The value40 is raw calls at this branch, not proven seconds.",
            "Monitoring qualification word: requires85E4.bit6 and specified external mask clearance. Until>=ROM97A2<<3=1008 incrementsword; then byte8630 must be>ROM97C8=10 toset85FE.bit3. Ineligibility clearsmonitorbit andbothcounters. Earlierstate/reason logic can reset8630 in samecall.",
            "Native registered periodic descriptor: callback107FA,repeat10,initialphase5 => firstdispatchtick15. Frontcontroller1D9CE calledat10818.2000ticks yield199callbacks. Realregistration/queue/dispatch; callbackbodies andhardwarehelper107B0 substituted. No wall-clock measurement.",
            "Native registered periodic descriptor: callback1096E,repeat98,initialphase1 => firstdispatchtick99.2000ticks yield20callbacks. Secondary group differs from10-tick front group. Only two descriptors registered; no full engine scheduling or IRQ/backlog validation.",
            "Consecutive direct calls verified inROM:2AD0A status producer,2B212 phase contribution,2B2AE bias state at10A58/5E/64. Front1D9CE is in separatecallback107FA. Prior coupled every-step sequence was synthetic, not scheduler proof.",
            "Static trigger writer: sets84E5.bit7 in existingactivate_RPM_limiter1C80A; clearat1CBA0. Multiple raw operating/status comparisons gate both branches. Full routine not natively validated here; historical functionname alone is insufficient to labelbit7 asRPMlimiting. Extracted references/code insecondary-lambda-producer-links.json."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/secondary-lambda-producers.md; native-secondary-lambda-state.json; native-lambda-schedule.json; secondary-lambda-producer-links.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SECONDARY_PRODUCERS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
