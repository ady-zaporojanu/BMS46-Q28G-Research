// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyLambdaPermissionFindings extends GhidraScript {
    final String MARK="[BMWLAB_LAMBDA_PERMISSION_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1d552,0x19a94};
        String[] oldNames={"run_Lambda1_test","UNKNOWN_FUN_019A94"};
        String[] names={"Lambda_UpdateReadinessAndPermission","Lambda_CollectFourChannelStopBits"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1d552,0x1d5e2,0x1d66e,0x1d792,0x1d83c,0x1d8ce,0x1d8fc,0x1d944,0x1d998,0x19a94,0xff84f6,0xff84f7,0xff8504,0xff852c,0x9182};
        String[] notes={
            "Complete original permission/state routine tested in24960 cases including coupled calls to1D9CE. All309 instructions reached; real17F0E filter and19A94 helper. Only254CE DTC storage helper is stubbed and argument-checked. Full non-stack RAM checked. Controls actual permissionFF84F6.bit0, not just a passive lambda test. Old run_Lambda1_test alias retained. Known caller108C2; no physical scheduler period inferred.",
            "Prioritized retained inhibitionFF84F7: OR20 for operating trigger group; else OR80 for881E.bit2/nonzero8531/8504.bit5; else delayed OR40 when837C>8503 and8511>=ROM917E=15; otherwise AND1F and clear8511. Lower five bits are preserved, yet whole byte must be0 to permit control. Counter before threshold retains old inhibit bits. See report for full addresses.",
            "Signal high-nibble transitions:10->20 outside inclusive61..126;20->40 when pre-callFF8505>=10;40->80 strictly inside61..126;80->40 outside inclusive61..126;80->10 after pre-callFF8506>=250 inside inclusive window. Byte counters can wrap; bounds differ by path. Nonstandard high nibbles bypass these transitions, not the final permission calculation.",
            "Signal-monitor qualification is separate from loop permission. Requires85E4.bit2, fault mask gates, coolant>ROM9182+ROM9184=123. WordFF850A thresholdROM9181<<5=5024, then byteFF8527 pre-call>ROM92C7=25 qualifies8504.bit3. Inhibit/speed/load precheck can reset8527 and8508 first. Counts are executions, not seconds.",
            "Monitor runs when stateFF84F6.bit6 and monitorFF8504.bit3. Slower filtered signal fromwordFF8528: >241 requests internal19hex,type1 afterword8508>=250; <4 requests type2. Before count threshold increments additionally depend on output8500<689C or>970A respectively. Type4 monitor in state10 uses97EE and852A. Actual DTC requests observed for types0,1,2,4; no stored lifecycle tested.",
            "CRITICAL MASK: instruction1D8D2 AND #-0x18 means AND E8, NOT complement18. Clears8504 bits0/1/2/4; preserves bit3 and5/6/7. In-range filtered signal4..241 clears8508; type0 request254CE(19hex,0,1) only if9625.bit5. Thus signal recovery does not reset all monitor state or prove stored error cleared.",
            "Coolant readinessFF84F6.bit2: choose ROM9183 if8498.bit0 else9182 (both117 stock). Set for raw8316>117; clear for raw<111 (117-ROM9184=6); retain for111..117 inclusive. Upper/lower calibration temperatures39.75/35.25C under established scale; strict byte comparisons matter. Warm latch alone is insufficient for loop permission.",
            "Permission inhibitor bit3: nonzero(FF96A4&020000FF) or(FF96A8&1F81E000), ROM85D4.bit2clear, or nonzero real19A94 four-word bit mask. All individual fault-mask bits and all16 channel combinations tested. No physical actuator identity assigned to channel words.",
            "Now native-verified as part of whole1D552: permission=(FF84F7==0)&&(state.bit1)&&!state.bit3. bit1 requires warmbit2 and any statebit6/7. WritesFF84F6.bit0 and wordFF852C.bit8 in agreement, preserving other bits. Coupled original1D552->1D9CE sequences show neutral output when disabled and resumption after release. Explicit test ordering, not actual task scheduling.",
            "Reads bit15 of four words FF8280/82/84/86 and maps them to resultword bits6/7/8/9. All16 outputs checked exactly, all18 instructions reached, no non-stack RAM writes. Caller1D552 treats any nonzero result as inhibition. Old alias retained; no unverified physical channel assignment.",
            "Front lambda composite state. bit0 actual control permission;bit1 readiness conjunction;bit2 coolant hysteresis latch;bit3 fault/channel inhibitor;high nibble signal states10/20/40/80. Producer1D552 now executed completely; consumer1D9CE separately and jointly tested. Do not confuse bit3 here with monitor qualifierFF8504.bit3.",
            "Operating inhibition byte, retained across calls and updated by priority branches in1D552. Permission requires entire byte==0. Branches OR20/80/40; clearing branch AND1F preserves low5 bits. Upstream meanings/producers of all low bits still unresolved.",
            "Shared lambda monitor/limit flags. New1D552 proof includes monitor qualificationbit3, signal test bits0/1/2, rangeflagbit4; in-range recovery maskE8 preservesbit3 andbits5..7. Earlier front-control proof owns saturationbits7/6. These fields must be interpreted by path and history, not as independently fresh flags.",
            "word.bit8 mirrors actual front-loop permissionFF84F6.bit0 after1D552; other bits preserved. Verified in complete routine tests and three synthetic permission/controller sequences. This is not a battery/ignition indicator.",
            "Stock coolant readiness threshold117, paired with9183=117 selected by8498.bit0 and hysteresis9184=6. Verified set >117, clear <111, retain equality/band. This calibration alone does not select closed-loop operation. No firmware changes proposed."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/lambda-readiness-permission.md; native-lambda-permission.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_LAMBDA_PERMISSION_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
