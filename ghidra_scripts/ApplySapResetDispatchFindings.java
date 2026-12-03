// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapResetDispatchFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_RESET_DISPATCH_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x18674,0x1b7d6,0x1b874,0x1b636,0x1b698,0x1bc48,0x1bd10};
        String[] notes={
            "Original reader returns the selected channel two-bit priority field fromFFFE1C. Dispatcher1B7D6 tests zero versus nonzero. This is configuration/priority evidence, not a physical sensor-status or request-completion measurement. Whole18-instruction reader runs with both dispatcher channel arguments0/1.",
            "Complete63-instruction dispatcher now executes with real selected children in3072 cases. For8682.bit7 set, local setup occurs only when8A40.bit0 is set and channel priority is0. For8682.bit7 clear and priority nonzero,980D.bit7 selects complete recovery1BC48 versus local setup. CheckCH1 first, thenCH0 using state after the first child; do not assume independent entry-state decisions.",
            "Final dispatcher path requires8276.bit5 and833B.bit7 clear. FFFF13==0 clears8276 bits6/2 then calls actual1B8B2; nonzeroFFFF13 sets bits6/2 without the resume call. Inputs here are observed after prior setup/recovery effects; synthetic entry flags may have changed. All final-branch instructions reached in the new dispatcher grid.",
            "Complete38-instruction watchdog tested with real full1BC48 recovery. If833B.bit7 is set, decrement8360 when nonzero; reset only on a subsequent zero-entry call, first clearing833B. Otherwise require8276.bit5 set and bit6 clear, then decrement82D8 or reset on zero. This branch order gives833B.bit7 precedence. Call-count duration is not physical time.",
            "Fallback-counter expiry runs complete1BC48, then increments82CE and9847 with saturation255, and sets82D9=255. This bookkeeping is absent from the833B.bit7 expiry branch. Boundary tests include prior counters0/254/255. Ten countdown sessions prove reset occurs at invocationN+1 when the selected counter startsN and no external reload occurs.",
            "Complete60-instruction recovery now runs, replacing the older1BC7A..1BCDC-only evidence for this stage. Actual channel loops, setups1B6C8/1A7EE, busy delay1552A and final1B8D4 execute; no call stubs. Function selections0/11/14 are covered. Request completion is modeled only at185C4. The final SAP reset clears accumulation/factor/flags but retains elapsed8254.",
            "Final call1B8D4 is reached only if preceding channel reconfiguration completes. Negative control with completion modeling disabled stalls in185C4/185CA/185CC before this call, retaining SAP accumulator33760 and factor143 within3000 instructions. Do not claim cleanup is instantaneous or guaranteed merely because1BC48 was entered. Other callers, IRQ timing and physical hardware remain unverified."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-reset-dispatch.md; q28g-reset-dispatch-native.json; q28g-reset-dispatch-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_RESET_DISPATCH_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
