// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyStartStateFindings extends GhidraScript {
    final String MARK="[BMWLAB_START_STATE_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1be92,0x1be88,0x1c6a8};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01BE92","enable_Engine_Starter","get_Ignition_Switch"};
        String[] names={"EngineStart_UpdateStateAndMappedWord","EngineStart_SetInitialStateBit","Shutdown_EvaluateInputAndSpeedGate"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1be92,0x1be88,0xff84a2,0x1beee,0x1bece,0x1bf7c,0x1bfdc,0x1bff6,0x10c68,0x1829c,0x1c6a8,0x1c744,0x13194,0x8bfe};
        String[] notes={
            "Complete125-instruction startup-state updater tested against independent model with real15A42 lookups and11602/11842 getters. FF84A2 is a multi-bit startup state, not a single throttle flag. Speed/elapsed branches setbit1 and reasonbit2/3; bit4 takes a separate initialization path; speed above8C0C withbit1 clears the whole state. Also writes mapped word84A4 and transition side effects. Physical units of84A4 and counter period remain unassigned.",
            "Two instructions OR1 intoFF84A2 and return. All256 incoming byte values checked. This routine alone does not drive a starter output; historical enable_Engine_Starter preserved as alias. Called106D8 in initialization.",
            "Startup-state lifecycle: initialization1BE88 setsbit0; stopped/reset context1B8D4 sets10 only when zero; RPM routine1A44A can set10 when zero and coarse computed speed<=ROM8BC7;1BE92 changes flags and can clear whole byte. Explicit-reference inventory is not exhaustive alias analysis. Task10C26 calls1BE92 only when state nonzero, at two sites; coupled tests use explicit synthetic sequencing.",
            "If entry statebit4 clear: compare8334 to byte curve8BFE(control coolant8316). Strictly above threshold andbit1 clear setsbits2/1, clearsbit0. Then elapsed84A6>ROM8BCA=14 andbit1 clear setsbits3/1, clearsbit0. Speed qualification has priority over elapsed reason when both apply.",
            "Original getter11602 returns RAMlongFF8270. Updater stores min255,(value>>1) in84A6. Native tests span odd/even,14/15,32/33,255 saturation andFFFFFFFF. No seconds or milliseconds assigned to these counts.",
            "Entrybit4 withbit1 clear copies control coolant8316 to retained9806 and clears9804.bits2/1. Subsequent branch forcesstatebit1. Already-bit1 path skips this copy/flag clearing. Native model checks complete non-stack RAM, including lookup scratch outputs.",
            "Mapped word84A4 is computed before final state exit: start256*lookup8BCC; optional multiply8C22>>8 when9804.bit6 andelapsed<=32; whenstatebit1 or4 multiply8BE2 and8BF0 (32-bit arithmetic), then>>3, and extra>>16 whenbit1. Storelowword. Final exit can clear state without recomputing this word. Not yet labeled fuel quantity or physical units.",
            "When8334>lookup8C0C andstatebit1 set, clear allFF84A2 flags; copy real system ticks822C to84AC; refresh8D3A/8D54/8D26/8C4A; set847C.bit3 and9804.bit0;84BE=(unsigned84C4>>7)+256. All branch instructions reached. Curve axis is control coolant8316; coarse speed scale nominal40rpm from prior study.",
            "Static scheduling context:10C26 calls1BE92 at10C6C only if84A2!=0, and checks state again before second call10C86. First-call exit tozero suppresses second call unless intervening code changes state. Whole task and actual cadence are not executed in this stage.",
            "Coupled follow-up executes real1BE92 then18172: startup nonzero-tozero transition enables separate768 increment when8498.bit0 clear and faults absent.84A0 history then becomeszero, avoiding repeated increments. Fault gate holds reference but consumes history edge; FD00+0300 wraps to0. Synthetic sequencing is not real-task timing validation.",
            "All46 gate instructions reached with original raw input reads;13126 shutdown and199DA/19A1C event helpers explicitly stubbed. ADCFFF3C6>=3F40 sets8A40.bit0;<=2A40 clearsbit0, setsbit2 and reloads8A41=250, then decrements to249 same call. Middle band preservesbit0. Exact dispatch truth table in report; ADC not labeled volts or physical ignition polarity.",
            "Computed shutdown call targets13126 viaA3 initialized1C6B2. 9216 gate boundary cases verify dispatch with a returning stub; actual hardware shutdown is not executed. No direct inference that every low input sample immediately saves: eventbit1 and speed affect dispatch.",
            "Static direct call to retained-state writer2EEE8 in shutdown13126, following13222 and other shutdown preparation calls. This establishes a shutdown save path but not the behavior of hardware preparation, actual power retention, complete callers or a real-time saving delay.",
            "Startup qualification curve: control coolantFF8316 -> scratchFF8389. Raw axes38,117; output9,11 in coarse8334 speed units (nominal40rpm each).8C0C supplies a separate exit threshold18..23; strict greater-than comparisons. Temperature mapping0.75*x-48 follows prior control-coolant study; table is not directly a coolant thermostat target."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/start-state-lifecycle.md; native-start-state.json; start-state-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_START_STATE_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
