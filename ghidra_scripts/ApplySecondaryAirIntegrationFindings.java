// Apply to a COPY of the SAP annotated original. No ROM writes. "verify" is read-only.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySecondaryAirIntegrationFindings extends GhidraScript {
    private static final String MARK="[BMWLAB_SAP_INTEGRATION_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private String hash() throws Exception {
        byte[] rom=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),rom);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(rom));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA))throw new IllegalStateException("Canonical Q28G required");
        if(!currentProgram.getLanguageID().toString().equals("68000:BE:32:CPU32_STATUS_V2"))throw new IllegalStateException("CPU32_STATUS_V2 required");
        if(!getFunctionAt(toAddr(0x2b9b6)).getName().equals("SAP_AutomaticController"))throw new IllegalStateException("Apply prior SAP findings first");
        boolean verify=getScriptArgs().length==1 && getScriptArgs()[0].equals("verify");
        long[] addresses={0x2aa36,0xff980e,0xff9820,0xff85f0,0x251ce,0xff978e,0x36950,0x3605e,
            0x24d0e,0x24d1c,0x24d6a,0x190b6,0x18c22,0x185a8,0x17d98,0x17d42,
            0xff832c,0x2cf1e,0xff8654,0x2dd0c,0x26d3e,0x85d4,0xaa15,0x85d7};
        String[] notes={
            "Native SAP readiness accounting: if FF980E!=0 and FF85EF.bit0 set, increment FF9820 on completion rising edge (priorFF85F0.bit0 clear), saturating at2. Clear FF980E.bit3 if current SAP failed-bit clear OR count==2. Therefore two failed completion events can clear incomplete bit; this is NOT proof of successful test or two physical drive cycles.",
            "Readiness incomplete mask. SAP is bit3. Mode01 PID01 emits this byte as response[8], with support byte69 at[7]. BMW read_vehicle_data selectorA3 emits same byte at[6]. Real native response-builder test covers all256 values. Hardcoded support is not equipment detection.",
            "SAP completed-event count, intended domain0..2; increments on FF85EF.bit0 rising edge while incomplete-mask byte is nonzero. Repeated calls with completion held high do not increment. Two events can complete readiness even with failed-bit set.",
            "Previous monitor completion snapshot. check_Tests_Monitor copies WHOLE FF85EF only while FF980E!=0; does not update when mask is zero. SAP uses bit0. No power-cycle persistence claim.",
            "Copies qualifying SAP sample count FF8954 into saved report byte FF978E only when completionFF85EF.bit0 set. Other branches handle unrelated monitors and diagnostic timeout.",
            "Saved SAP qualifying-sample score, not Boolean. Mode06 test03 response uses value0..255 and lower limit ROM99D8=100; copied from FF8954 on completed-monitor updates.",
            "Mode06 test03 emits response[3..9]=46,03,81,00,FF978E,00,99D8. Tests cover all256 score bytes; only final transport call substituted. No claim that cached value is fresh after power loss.",
            "SAP reporting: Mode01 PID01 returns support69 and incompleteFF980E; PID12 returns1 if FF8926.bit0 else4. PID12 reflects normal-session state, not physical pump/valve feedback and not the dedicated system-test bit5.",
            "BMW STATUS_DIGITAL valve bit response[6].bit4 is inverse of output shadowFF89A6.bit0. It is a software command indication, not measured valve position.",
            "BMW STATUS_DIGITAL pump bit response[6].bit5 is (TPU14_PARAM3 != TPU14_PARAM2), i.e. wordsFFFFE6 andFFFFE4 differ. Not pump motor feedback. A zero configured period produces false even after an ON command.",
            "PRG STATUS_SLS_TEST response[7].bit1 follows FF8926.bit0, NOT dedicated system-test bit5. Full native builder tested over all256 state bytes, both valve shadows and equal/unequal TPU parameters.",
            "Follow-up executes REAL190B6 + helpers. All nonzero byte commands map to full command; zero maps off. GateFF8290.bit15 suppresses operation. Test injects HSRR14 completion at185C4; no microengine/electrical proof. Final channel14 priority is zero; unrelated fields preserved.",
            "Real parameter helper: period=TPU_PARAM3[channel]. command255 -> PARAM2=0; otherwise PARAM2=period-((command*period)>>8). Wrapper190B6 only supplies0 or255. Period zero cannot distinguish commanded ON from OFF in status comparison.",
            "TPU poll: if selected channel priority nonzero, repeatedly reads HSRR until selected2-bit field clears. No timeout in this routine. Without injected completion, native wrapper remained here after2000 instructions; upper-layer timeout cannot unwind a firmware busy wait by itself.",
            "Voltage producer: high bytes of QADC wordsFFF3D2 andFFF3C6 -> FF832A/FF832B; FF832C=max(two raw bytes), FF8310=max<<8. Boundary tests confirm low ADC byte ignored. Hardware divider and both physical scales not established here.",
            "Voltage filtered producer selects max(FF832A,FF832B), moves FF8310 toward selected<<8 using ROM8586 step via helper, then high byte -> FF832C. This is a filtered raw two-input maximum, not a directly measured standalone battery value.",
            "SAP raw ceiling170 applies to a filtered/initialized maximum of two voltage-source ADC bytes. PRG STATUS_UBATT scales FF832A by0.0948V; do not assume that proves second-channel scaling or an exact physical limit for the combined byte.",
            "Native clamp slice: FF8654=clamp(FF981A, ROM85EB<<8, ROM85EA<<8). Canonical bounds23040..36096. SourceFF981A is high word of learned accumulatorFF865A. Bounded native grid includes all byte knots and gate boundaries.",
            "SAP monitor requires learned/clamped input word>23298 and uses it as99E2 axis. Not an elapsed-time counter. Used as a correction factor elsewhere; physical BARO interpretation remains provisional despite legacy routine names.",
            "Argument1.bit6 reset sets readinessFF980E=69 and zeroes event counters includingFF9820, but preserves SAP live completionFF85EF, previousFF85F0, flagsFF8958 and cached scoreFF978E. Test shows prior passed latch can clear SAP incomplete bit on next bookkeeping call. Broad adaptation reset, not dedicated SAP reset.",
            "Static clear-all path sets readiness69, zeroes SAP event counter and cached score, calls SAP_ResetMonitor and later clears FF85EF. Also resets many unrelated systems and writes external peripheral addresses. Unlike broad adaptation reset, not just readiness mask change. Not invoked on hardware.",
            "Cross-image evidence: canonical Q28G byte1D; collected Q22I67b44e4ad200 byte0D. Exact12 SAP/sharedDTC function bodies match, but feature and diagnostic calibration differ. Includes shared rear-heater effect; not advice to copy this bit or approve firmware interchange.",
            "Cross-image evidence: collected Q22I67b44e4ad200 and tuned Q22I9f3d88ca2297 have AA15/AA16=0, while canonical has20/20. Tuned image sets shared85D4.bit4 and85D7 but retains unavailable direct actuator gates. Software ID string alone does not determine behavior.",
            "Variant audit compares41 full-size candidates:37 exactly match12 named SAP/sharedDTC bodies at the same addresses. 4 are not decoded with Q28G calibration addresses. Q22I gate differences are observed file facts, not proof of factory intent. See variant-comparison.json."
        };
        if(addresses.length!=notes.length)throw new IllegalStateException("Note count mismatch");
        for(int i=0;i<addresses.length;i++){
            String old=getPlateComment(toAddr(addresses[i]));if(old==null)old="";
            if(verify){
                if(!old.contains(MARK)||!old.contains(notes[i]))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));
            }else if(!old.contains(MARK)){
                setPlateComment(toAddr(addresses[i]),old+(old.isEmpty()?"":"\n\n")+MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/integration-analysis.md;10935 bounded native cases. Firmware unchanged.");
            }
        }
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=757)throw new IllegalStateException("Program changed unexpectedly");
        println("BMS46_SAP_INTEGRATION_"+(verify?"VERIFIED":"APPLIED")+" notes="+addresses.length+" ROM_UNCHANGED="+SHA);
    }
}
