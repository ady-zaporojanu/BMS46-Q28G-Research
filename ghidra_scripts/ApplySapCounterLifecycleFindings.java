// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapCounterLifecycleFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_COUNTER_LIFECYCLE_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x10576,0x108da,0x1a550,0x1c048,0x1b8d4,0x1b9b4,0x10c68};
        String[] notes={
            "Boot clear10550..1057C coversFF8000..FF98FC inclusive, clearing elapsed8254, startup-state84A2 and SAP accumulator891C together. Four filled-range native checks verify every cleared byte and adjacent guards. This is distinct from runtime reset1B8D4, which retains8254. Explicit-reference inventory is not a proof over all bootloader/debugger or computed aliases.",
            "Counter freeze is coupled to multi-bit engine-start state84A2, not an independent SAP switch. New4096 original1BE92-to-counter checks span all temperature bytes, two startup states, event-count boundaries and speed boundaries. The original five-instruction elapsed slice is run with callerA3 supplied; full108C2 is not executed.",
            "Writer enters startup-state10hex only when prior84A2==0 and unsigned raw speedD4>>8 <=ROM8BC7(1). The comparison precedes speed smoothing/rounding. Real1A44A with synthetic overflow captureFFFFFC=5000 produces raw159, coarse8334=1 and state10; original1BE92 then producesstate12hex. No direct state injection is needed for these selected low-speed witnesses, but real capture timing remains unproved.",
            "For stock temperature bytes90 and100, exit curve8C0C is19. At coarse speed20, real1BE92 clears injected state1, permits8254 progression, and prevents the prior frozen-counter cap witness. At synthetic coarse speed1, low-speed-produced state10 becomes12hex and remains nonzero. Six integrated sessions distinguish producer-cleared freeze, low-speed freeze and subsequent runtime reset; not complete callback scheduling.",
            "Complete original55-instruction reset body now runs with real1F2E8 and190B6 helpers, with only TPU completion modeled. Across240 seeded state/accumulator/factor/counter cases it zeroes speed, sets8276.bit6, keeps nonzero84A2 or sets10hex, switches SAP outputs off, clears8926 bits0..6, setsF128 and clears891C. Elapsed8254 is retained. Static calls occur at193A6 in1929C and1BD10 in1BC48; their full dispatch timing is not tested here.",
            "This accumulator clear invalidates an assumption of merely freezing time while preserving a running SAP ramp. In two producer-driven low-speed sessions, inserting real1B8D4 blocks subsequent growth and cap even with continuing synthetic832C off/re-entry requests. Without this reset, two selected low-speed sessions still reach cap. Whether and when real upstream dispatch takes this reset remains open.",
            "Actual task context calls1B7D6 and fallback speed1A5FE before guarded1BE92; it may call1A0D6 and then guarded1BE92 again. New integration calls selected state/speed/reset routines, not these complete parents. Therefore a reachable sequence in the bounded harness is not yet a physically reachable engine sequence; next reconcile1BC48 dispatch and preceding task side effects."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-counter-lifecycle.md; q28g-counter-lifecycle-native.json; q28g-counter-lifecycle-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_COUNTER_LIFECYCLE_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
