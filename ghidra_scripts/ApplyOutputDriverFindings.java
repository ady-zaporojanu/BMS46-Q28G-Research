// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputDriverFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_DRIVER_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1a250,0x1a05e};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01A250","PROVISIONAL_CAL_CONSUMER_01A05E"};
        String[] names={"Output_SubmitBoundedChannelValue","Output_SlewSignedTarget"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1a250,0x1a29a,0xff82ac,0x1a2d6,0x1a2fc,0xff82be,0x1a05e,0xff84b6,0x95e2};
        String[] notes={
            "Complete77-instruction routine tested with canonical ROM and memory-backed registers. Low16 input, low8 channel; caller channels6..9. Nonzero input adds4*byte84B1, caps against unsigned32(240*wordFFFFFC-375), then65535, then floors375. Zero bypasses all bounds. Does not establish milliseconds, cylinder order or physical TPU behavior.",
            "Dynamic cap subtraction is unsigned32. Canonical minimum938A=375: periodword0 or1 underflows, so this cap does not constrain the bounded input. Period2 yields105, but subsequent floor375 overrides it. Tested as native arithmetic edge behavior, not asserted reachable engine states.",
            "1A250 records bounded word in82AC+2*(low8(channel)-6), before checking inhibit flags. Tests restrict channels6..9. Updated shadow does not prove peripheral register was updated: bits8000/4000 skip both register write and accumulator.",
            "Flags at8274+2*channel:8000 or4000 inhibits register write and accumulator update, while the82AC shadow still changes. Bit0020 alone does not inhibit this routine. Original MOVE SR value is captured, interrupt mask raised to7, and saved SR restored through8232; no asynchronous interrupts modeled.",
            "For unblocked channel6..9, write floor(bounded_value/2) toFFFF02+16*channel, addressesFFFF62/FFFF72/FFFF82/FFFF92. Register storage is memory-backed in native tests; TPU microcode, clocks and electrical pin behavior remain unverified.",
            "1A250 accumulates floor((bounded_value-4*byte84B1)/4) only when bounded_value exceeds offset AND channel is not inhibited.32-bit addition wraps. Zero input contributes0. This is an integer accumulation, not independently established fuel mass or duration.",
            "Complete46-instruction routine tested. Signedword84B6 moves toward signedword84B4 by at most canonicalbyte95E2=10 per call, snapping at distance<=10. Flagsword8280 bits0020 or4000 bypass the slew and copy target immediately; they do not freeze output. Bit8000 alone does not bypass.",
            "Signed slew state consumed by1A05E. Covers every16-bit state with target0 plus signed extrema, near-target cases and flag combinations. Original1C346 also executed with real1A250 and1A05E in2000 synthetic integrated cases; event helpers19992/19A1C/199B0 remain returning stubs.",
            "Canonical raw slew step10 per1A05E call. A per-call increment is not a physical time unit. Target source1C052 and its scaling, peripheral timing and event-helper effects remain follow-up work."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-driver-and-slew.md; native-output-driver.json; output-chain-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_DRIVER_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
