// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapActuationChainFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_ACTUATION_CHAIN_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x18c22};
        String[] oldNames={"UNKNOWN_FUN_018C22"};
        String[] names={"Output_SetChannelComplementParameter"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x25106,0x251ba,0x2c29e,0x2c21a,0x190b6,0x18c22,0x185c4,0x2c2c4};
        String[] notes={
            "SAP follow-up executes internal request dispatcher through actual pump/valve callbacks,190B6,18C22 and peripheral helpers without call stubs. Selectors58/74 use canonical150BA/150C0 records. Gate8A40.bit0 and !885A.bit6; eligible requests refresh8858 to30 even when command byte is rejected. Unknown selectorFE returns1; failed eligibility returns4. Serial transport remains outside test scope.",
            "Actual table-selected SAP callbacks execute rather than returning test markers. Callback return0 reaches response byte4 even if low-level pump channel inhibition prevented parameter/register changes. Request acceptance is not physical actuation feedback. The whole request chain is native-tested with explicit TPU completion at185C4 and passiveFE60EF output memory.",
            "Native request-chain integration: accepted0/255 set885A mask0400 and invoke real190B6. FFFF E6/E4 equality check precedes the inhibited wrapper; FF88C2.bit1 may change even when8290.bit15 blocks the output. Return0 still reports acceptance in that case. Commands1..254 set8926.bit7 then return2 without adding the override mask or calling the wrapper. CanonicalAA15/AA16 are20; unavailable branch remains excluded.",
            "Actual dispatcher-to-valve chain preserves all shadow bits except89A6.bit0:255 clears it,0 sets it; writes full updated shadow toFE60EF.88C2.bit0 is set only if bit0 changes. Accepted repeat commands still perform the output write. Physical pin polarity and movement remain unverified; native model observes software shadow/port only.",
            "Actual pump callback now reaches this wrapper during request dispatch.8290.bit15 returns without modifyingTPU priority/request/parameter, while upstream callback can still report0. Otherwise command is normalized to0/255, priority1 set,18C22 called, request2 awaited and priority returned0. Selected request completion modeled at original185C4; unrelated request/priority bits preserved.",
            "Complete23-instruction shared helper: low-byte channel selectsFFFF00+16*ch; P=word at+6. For low-byte argument255, store0 at+4; otherwise store P-floor(P*argument/256). The255 endpoint is special, not generic raw/256 rounding. All256 arguments, all16 channels, periods0/1/1000/65535 checked; other memory preserved. This is parameter arithmetic, not proven physical PWM duty or pump speed.",
            "SAP request-chain negative control removes modeled completion: after2000 original instructions from25106, channel14 request2 is still pending and response status byte remains its pre-call sentinel. Poll loop has not returned to dispatcher. Harness instruction budget is not firmware timeout. No claim about real TPU completion timing.",
            "Invalid SAP command integration confirms side effects before rejection:8926.bit7 set; eligible dispatcher has already refreshed8858=30. Existing flags/override bits are otherwise preserved. Rejected command is therefore not a complete no-op; acceptance and requested action must be interpreted separately."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-actuation-chain.md; q28g-actuation-chain-native.json; q28g-actuation-chain-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_ACTUATION_CHAIN_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
