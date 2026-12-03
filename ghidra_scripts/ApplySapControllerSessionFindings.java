// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapControllerSessionFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_CONTROLLER_SESSIONS_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x2b9b6,0x2bb32,0x2bc02,0x2bb78,0x2d540,0x2d7cc,0x250ae,0x250cc};
        String[] notes={
            "Integrated request/controller/monitor/result sessions execute original callees including190B6 and254CE. Synthetic inputs and selected call orders only, not full scheduler/engine simulation. Pump request completion is modeled at185C4; FE60EF is passive output memory. See coverage report for unexecuted paths; these sessions do not establish whole-controller coverage.",
            "System-test count8934 below1200 increments before pump-on call. On return the controller clears valve-shadow bit0, sets8926 bits5/1/6/2 and factor154. A no-completion control waits in185C4..185CC with count already1 and bit5 set, while valve shadow remains off. This order is not an atomic hardware transaction.",
            "After monitor completion or explicit stop clears requests8929/892A, existing test flagbit5 causes pump-off/valve-off cleanup, but execution then FALLS THROUGH to normal control at2BC8E in the same call. Tested elapsed2000 with eligible inputs invokes pump helper0 then255, leaves valve-off shadow for normal phase delay, and factor128. Elapsed0 stays off; elapsed7000 calls off twice. Test completion is not a persistent output-off latch.",
            "At count1200 the controller drives off and resets active flags/factor, but leaves requests8929/892A set and count1200 unchanged. Selected timeout sessions show repeated controller calls stay in this off branch until explicit stop clears requests. Result consumption alone does not clear those request bytes.",
            "With system-test state0, count8934>=1200 produces state7/result0 before scoring. In tested blocked-lambda sessions the1200th controller call still drives on; following monitor reports7 while outputs retain that state. Next controller call performs off. Reading7 returns7/0 then consumes state to5 without clearing requests or directly touching outputs. Calls are counts, not calibrated seconds.",
            "Integrated monitor failure after20 settling plus200 accepted samples clears both requests and publishes6/0; success after20+100 qualifying samples publishes6/1. Original254CE executes (33,8,1) on failure and(33,0,1) on success only if prior963F.bit5 set; canonicalAA17=0 returns without changing seeded963F. Monitor completion itself leaves pump parameter/valve shadow active until controller executes.",
            "Stop-under-active-test sessions confirm this callback alone preserves output state. With885A masks0400/0800/0C00 introduced before stop, subsequent controller is diverted by earlier override gates and preserves active shadow/parameter. Clearing that override in the harness allows cleanup. Existing8926.bit5 yields reason8936=1 ahead of override reason5; reason byte is not a full inventory of inhibiting conditions.",
            "Result-read/controller integration: after monitor terminal6, first read returns6/result then consumes to5/0 without output changes; following controller cleans up test mode and may start normal SAP in the same invocation. Timeout7 read also consumes result, but requests stay1/1 and next controller takes timeout-off branch. Do not treat state5 alone as proof outputs are physically off."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-controller-sessions.md; q28g-controller-sessions-native.json; q28g-controller-sessions-coverage.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_CONTROLLER_SESSIONS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
