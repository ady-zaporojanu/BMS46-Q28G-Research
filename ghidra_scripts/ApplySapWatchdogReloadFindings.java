// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapWatchdogReloadFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_WATCHDOG_RELOAD_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x1a87e,0x1a976,0x1aa26,0x1b3e6,0x1b610,0x1b7c8,0x1b636};
        String[] notes={
            "Selected whole CH0 entry verified:96A8.bit4 set,833B.bit7 clear,980C.bit7 set and actual17C92 raw F3D2 high byte strictly greater than ROM85C3=63. Sets833B/980D bit7, runs full1BC48, then loads8360=120 at1A8C4. This is shared channel recovery, not a SAP enable calibration. Units here are raw bytes, not volts.",
            "Static second entry sets833B/980D bit7 and later reloads8360=120 at1A9BC after recovery. Not dynamically covered by the reload suite. With stable qualification inputs the earlier entry is selected or its low-voltage branch skips this path; investigate intervening state/IRQ changes before claiming reachability. Preserve this uncertainty rather than treating it as an independently tested entry.",
            "Whole CH0 path tested with all16 masks of bit15 in wordsFF8280/82/84/86, with96A8.bit4 clear/set. Existing833B.bit7 exits only when request bit4 is clear and all four records have bit15 set: clear whole833B byte then complete1BC48 recovery. Other masks retain the special mode and call1B3E6.",
            "Original157-instruction body now fully covered across selected invocations, with real callees. First stage sets833B.bit5, saves11842 ticks to8366, clearsFFFF08 and does NOT refresh8360. Next stage setsbit4 and computes unsigned32-bit tick delta*250; later stage uses2*((FFFF08<<16)|FFFF0A). Store period at8362. Coverage is not exhaustive event/IRQ behavior; no physical time-unit claim.",
            "Shared watchdog reload is byte(((unsigned32 period8362)>>11)+4), wrapping at256, not saturation. Full producer tests cover capture boundaries and timestamp/multiply wrap. Ifperiod>1FFFF and833B.bit6 set, preceding recovery clears833B before this reload; a fresh8360 value does not alone imply enabled countdown. Synthetic capture258048 yieldsperiod516096 and reload0; physical reachability unproved.",
            "Whole1B6C8 loads82D8=255 but also sets8276.bit6, inhibiting fallback watchdog. Integrated session confirms no decrement immediately after setup; actual1B7D6 final path withFFFF13=0 clearsbit6 and resumes via1B8B2, then expiry occurs on enabled call256 without refresh. Low-ROM00822/0096A word writes belong to a different scheduler lifetime and are not assumed concurrent application reloads.",
            "Producer integration: capture0/1023 reload4 expires after5 watchdog calls;1024 reload5 after6;65535 reload67 after68; actual initialCH0 reload120 after121. Three hundred actual producer/watchdog pairs withcapture1024 refresh5 then decrement4, never expire in that chosen order. Seven sessions,1745cases/2807top-level invocations overall; actual nested callees, modeled TPU completion only. Real IRQ cadence and full callback trajectories remain open."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-watchdog-reload.md; q28g-watchdog-reload-native.json; q28g-watchdog-reload-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_WATCHDOG_RELOAD_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
