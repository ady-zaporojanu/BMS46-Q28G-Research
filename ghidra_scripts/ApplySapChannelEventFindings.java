// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapChannelEventFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_CHANNEL_EVENTS_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x1b9e2,0x1ba82,0x1bb40,0x1bbd8,0x19668,0x196f0,0x10e42};
        String[] notes={
            "Captures FFFF14 once in D4; subsequent dispatch/history use that snapshot high byte. If first18792(channel1) pending test is clear, clears live high byte; if second test becomes set, writes snapshot OR8100. Explicit modeled arrival at1BA04 with snapshot025A produces live835A but still dispatches02, not83. Static pending states and all256 input status bytes tested. Physical IRQ arrival not emulated.",
            "Raw channel event84 chooses local repair only when835E.bit4 clear andbit7 set, independently of startup84A2. Local path preserves parameter high bytes, setsFFFF18.low=59 andFFFF1A.low=59 if oldlow<=60 else119, submits channel1 request1. Other flag combinations call complete1BC48 ->1B8D4 SAP reset. Event counter82CD saturates; speed8334>20/startup0 additionally increments9845 unless already255 and then sets82D9=255.",
            "Raw event83 checks phase only when84A2!=0. Remainder r=FFFF18.low modulo30; q=FFFF54.high for canonical ROM14B36=3, selecting channel5. Accept inclusive q-2<=r<=q+3 in long arithmetic; outside calls complete1BC48 then set_DTC(24,8,1).2048 phase/reference cases verify modulo and both margins. No circular reference wrapping or physical angle inferred.82CC saturates;8276.bit4 set.",
            "Raw event82 skips complete recovery only for startup84A2!=0 AND835E.bit4 clear ANDbit7 set. Otherwise calls1BC48/1B8D4 then actual set_DTC(24,8,1). Event81 always calls complete recovery. Event counters82CB/82CA saturate. Five82 events through complete10DBC commit published96A8.bit4 on fifth evaluation in tested state; actual DTC children, no call stubs.",
            "Complete CH2..5 handler1964E tested for channels2..5. Per-channel word8274+2*channel: low15 nonzero/highbitclear calls187AE; only8000 set calls1884C with829A period; bit0020 calls18766 to disable selected IRQ bit. Helpers execute original bodies.320 state/tick/gate combinations, selected word/period/IRQ effects checked separately from nested full-recovery changes.",
            "Recovery condition is equal sampled systemticks: actual11842 reads822C and compares against829C+4*(channel-2). If equal AND833B.bit7 clear, calls complete1BC48 ->1B8D4, clearing SAP accumulator/factor/phase while retaining8254. Stores sampledticks after recovery. Four two-event sequences demonstrate initial changedtick then duplicate-triggeredreset. This is not evidence of a long inactivity timeout or calibrated time duration.",
            "Whole10DBC nonzero/non-one event path now executed with real1B9C8 and recovery/DTC children. Selected paths of all six statically resolved1BC48 callers have cumulative executable evidence:1964E,1A820,1B3E6,1B636,1B7D6,1B9C8. This closes the remaining two direct caller links only; normal10DBC scheduling, complete10C26/10D8A IRQ progression, arbitrary interleavings and physical SAP behavior remain open."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-channel-events.md; q28g-channel-events-native.json; q28g-channel-events-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_CHANNEL_EVENTS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
