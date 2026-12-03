// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputSourcesFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_SOURCES_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1c052};
        String[] oldNames={"calculate_Engine_Injection"};
        String[] names={"Output_LoadFactorOffsetAndTarget"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1c052,0x1c06e,0x1c0b8,0x1c0f8,0x1c136,0x940e,0xff84b1,0x1b500,0x1b746,0x95c6};
        String[] notes={
            "Complete78-instruction producer checked with real byte-curve15A42 and2D1557E helpers. Selects84B0 gain source, computes84B2 target precursor, clamps precursor-128 to[-47,47], adds88 to84BA/84B4, submits OLD84B6 to19F96 forchannels6..9, then updates84B1 fromvoltagecurve940E.19F96 is a returning stub in native tests; no physical phase scale claimed.",
            "Gain selection priority:8498.bit0 ->96A4.bit17 selects95C6 else953E. Otherwise8498.bit2 AND rawRPM8334>15 selects93B8; else9454. All four rawRPM/load pair domains tested. Gain output84B0 is used /128 by1C346 normal path; startup still calculates it but1C346 selects84A4/256 instead.",
            "Target precursor84B2: any nonzero84A2 writesROM9391=138. Else8498.bit0 invokesconstant145 curve93E2. Else add outputs93F8(coolant) and9568(RPM/load), subtract128, and retainlowbyte. Canonical ranges128..163 and93..155 give93..190, no byte wrap for this ROM.",
            "Target: clamp(byte84B2-128,-47,47)+ROM9390(88), stored84BA/84B4; signed correction84B8. Canonicalprecursor>=93 impliescorrection>=-35, so1C112 lower-clamp assignment cannot execute. Reachable canonical target bounds53..135; startup98 and8498.bit0 nonstartup105. Numbers are raw, not established degrees.",
            "Four19F96 calls receive current84B6 lowword, channel6..9 lowbyte, thirdargument0. Newly computed84B4 is not passed here.1A05E later moves84B6 toward84B4 when1C346 calls it. This establishes separate target/state use, not physical scheduling or pin timing.",
            "Curve: diagnostic battery byteFF832A ->FF84B1. Rawaxis74,96,128,147,170;values125,93,58,41,24. Existing STATUS_UBATT evidence gives nominalinputraw*0.0948V.1A250 adds4*84B1 fornonzero submissions; outputraw-to-time conversion remainsunverified. All256rawbattery inputs exercised through originalproducer.",
            "Writer is indirect via15A42 descriptor940E called at1C156; direct-reference search alone misses it. Battery-derived additive correction, appliedas4*byte in1A250. Not the separate maximum/filtered voltagebyteFF832C. Physical outputunits are not established by the diagnostic voltageaxis.",
            "Original divide/store slice1B500..1B50E tested for everyD3=0..1FFFF:FFFFFC=lowword(unsignedD3/120). Earlier branch1B49E excludeslargerD3 fromthisupdate. Fullsynchronizationhandler notemulated. Captureassemblyslice1B474..1B49E buildsD3=low32(2*((wordFFFF08<<16)|wordFFFF0A)), clearsFFFF08 andstoresFF8362.",
            "Static reset/setup writesFFFFFC=FFFF. This is separatefromboundednormalupdate,whoseD3<=1FFFF givesFFFFFC<=1092. Do notclaimthat everyconsumer alwaysreceives0..1092; setupandotherwritersmatter.1B3E6 alternate initialmeasurement branchstatically computes timestampdelta*250 beforecommonprocessing; clockscale notvalidated.",
            "Oneof four84B0 factors. RPMaxisraw10,15,20,25,30,35,40,45;Y128,128,128,128,128,102,102,102.8498.bit0 AND96A4.bit17 selectsit. RatioY/128 establishedbyconsumer; usepriorRPM-axisquantizationreport fornominal40rpm/rawunit, notan exactinverse tachometerreading."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-parameter-sources.md; native-output-sources.json; output-sources-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_SOURCES_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
