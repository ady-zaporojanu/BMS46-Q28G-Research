// Annotate an existing Q28G SAP-links project; preserve firmware and prior analysis.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyThermostatTransitionFindings extends GhidraScript {
    private static final String MARK="[BMWLAB_THERMOSTAT_TRANSITIONS_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Exact annotated Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x1ec14,0x1ecb8,0x1ecf0,0x1ed16,0x1ed4e,0x1edb6,0x1ee0e,0x1f0b0,0x33cfa,0x33d7a,0x33e86,0x1f0fa,0x1ebb8,0x1eaea,0x8257};
        String[] notes={
            "Initial controller selection with no modebits3/4/5: coolant<ROM8257(204,~105C) selects bits3+4; coolant>=204 selects bits5/2/1/0, captures referenceFF8564 and clears counters. Native complete-task tests show hot eligible entry requests100% duty for either equipment-selected target. Not a physical thermal simulation.",
            "Hot-entry response sequence: bit2 waits for >=2 raw counts of coolant drop or elapsed>60; then measure half-drop-to-target or255-count timeout; initialize duration/integral from actual lookup823C; transition to proportional/integral mode after duration. Full task and native interpolation executed without substitutions.",
            "Response-wait exit: referenceFF8564-currentFF8316 >=2 OR elapsedFF8568>60 clears bit2. With constant105C input and fresh counters, transition happens on taskcall62; measurement begins on subsequent call.",
            "Measurement counterFF8569 saturates255. Completion when reference-current >= arithmetic_shift_right(reference-target,1), or measurement255. Counts are task calls, not verified seconds.",
            "FF856A=min(255,floor(measurement*gain/4)); detected A/C selects ROM8256=10, absent selects ROM8276=6. Real table823C then sets FF8558=-10*FF856D. Equipment affects target AND adaptation duration.",
            "ElapsedFF8568 saturates255. After measurement bit0 clears, elapsed>=durationFF856A clears bit1; next1EC14 call changes bit5-only mode into bits3+4. With held105C input: measurement finishes317, PI mode318, demand remains100% in this artificial no-response sequence.",
            "Full-task release tests: loss of speed request keeps activity300 calls; external request60 calls; both lost together selects300 because speed assignment follows. First release call already decrements. Low-IAT inhibition from already-active state has a separate zero-counter-wrap edge case; see1F0B0.",
            "REPRODUCED SYNTHETIC EDGE CASE: active speed request, releasecounterFF8570=0 from normal native flow, gradual IAT descent100..71 -> low-IAT branch sets releasebit7 without loading timer; this decrement wraps0->65535. Full unchanged task held active until65536th cold-state call in test. Not established as real-vehicle defect; no physical timing claim.",
            "ICL615 byte0.bit5 supplies cooling request; byte0.bit7 supplies live equipment signal. Failure branch may assert cooling request when equipment previously detected. Transport copy, DTC APIs and unrelated tail substituted in receiver tests; native branch logic and all256 first-byte values exercised.",
            "Message byte0.bit5 -> FF8554.bit4 request. Separate from byte0.bit7 equipment-detected input; not evidence that dashboard A/C button alone always controls this bit.",
            "Conditional message-failure fallback: if FF9805.bit0 set, OR cooling requestbit4. Otherwise retain prior requestbit4. Earlier DTC-helper zero return can exit before fallback unless FF885E bypass is nonzero. Live equipment signal clears separately; learned equipment persists.",
            "Full original task tested across1024 fresh coolant/equipment/speed states, held and decreasing injected-temperature trajectories, release delays and65536-step cold-entry wrap. Native lookup helpers retained. Cooling-system response, hardware and revision7510883 equivalence not modeled.",
            "Target114C does NOT imply heater OFF: fresh eligible coolant raw216 selects high-coolant target216 yet full task demands100%, verified through100-phase output routine. This is a software counterexample to an unconditional114C=unheated-cruise interpretation.",
            "Six complete-task->100-output-phase cases confirm software demand reaches output shadow under eligible gates. MMIOFE60EF modeled as passive memory only; actual transistor polarity, heater current and thermostat opening remain unverified.",
            "Raw204 (~105C) is initial controller-phase threshold, not an additional cooling-request speed threshold. At/above it initial reference-based response phase is selected if no modebits3/4/5 already set."
        };
        if(addresses.length!=notes.length)throw new IllegalStateException("Note count");
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/thermostat-vmax/controller-transitions.md;68858 bounded cases/steps. Original ROM unchanged.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing transition note at "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting transition note");
        }
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Program changed");
        println("BMS46_THERMOSTAT_TRANSITIONS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
