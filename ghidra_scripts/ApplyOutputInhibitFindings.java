// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputInhibitFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_INHIBIT_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x18b4e,0x18bf0,0x19bc0};
        String[] oldNames={"UNKNOWN_FUN_018B4E","UNKNOWN_FUN_018BF0","UNKNOWN_FUN_019BC0"};
        String[] names={"Output_HoldChannelAndSetInhibit","Output_RestorePriorityAndClearInhibit","Output_TransitionMappedPendingChannel"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x18b4e,0x18bf0,0x19bc0,0x1989c,0x18530,0x185a8,0x1863a,0x186a2,0x1bc96,0x1a250};
        String[] notes={
            "Complete 48-instruction routine, channels 6..9: default zero parameter word FFFF06+16*ch to100; copy it to phase word if mode low byte is nonzero, else clear phase. Real helpers issue request2, set priority3, wait, then priority0. OR8000 into FF8274+2*ch, preserving4000 and other bits. Captured SR restored through FF8232. Tests explicitly simulate request completion; no physical stop/timing claim.",
            "Complete 15-instruction routine sets selected priority through1863A and clears only8000 from channel flags. It does not clear4000, submit a request or wait. Validated priority0..3 and channels6..9; helper does not safely constrain arbitrary larger priority values.",
            "Complete 64-instruction routine: logical low-byte index0..3 maps through ROM14B7E to channel6..9. If corresponding FF8298 bit absent, returns low byte1 without mutation. Otherwise clear pending bit, call18B4E(ch,1), set4000, select function11, copy16-byte template14B5A to channel parameter RAM, clear sequence field, issue request2 and disable selected interrupt. If entire FF8298 becomes0, set channel1 priority3. Returns low byte0; tested flags end old|C000.",
            "Complete 33-instruction four-channel setup: channels6..9 get priority0, flags OR4000, function selector11, 16-byte template from14B5A, sequence0, request2 and interrupt disabled. It preserves existing8000. Request2 remains pending at zero priority; wait helper returns immediately in this state. Existing setup name retained.",
            "Original request helper executed, not stubbed. Selected existing pending request is awaited; if priority zero, temporarily enable priority1 for that wait then return to0. Submit requested value into two-bit field at FFFE18, then call185A8. Completion model clears only selected request bits at original wait read185C4. Unrelated request fields preserved.",
            "If selected two-bit priority in FFFE1C is zero, return even with pending request. Otherwise poll selected FFFE18 request bits until zero. No local timeout. Two bounded negative controls (channels6,9, 2000 instructions each) remain at185C4 with request pending when modeled completion is disabled. TPU execution and asynchronous hardware timing not emulated.",
            "Two-bit selected channel priority field in FFFE1C: clear mask3<<(2*ch), OR argument<<(2*ch). Actual original helper runs in transition tests. Only priorities0..3 validated; this helper itself does not constrain larger argument values to the field width.",
            "Original function selector helper executed by setup/transition: channel<=7 uses long FFFE10, higher channel uses FFFE0C; nibble shift4*(ch&7). Selected nibble becomes11, unrelated nibbles retained. Native coverage is for channels6..9 only.",
            "Single original ANDI.W clears4000 only, preserving every other bit; exhaustive65536 input words checked. Static surrounding recovery branch reaches this only after186FE returns selector11 and then calls18B4E(ch,1), which sets8000. Entire parent recovery lifecycle is NOT natively validated by this stage.",
            "Inhibit producer follow-up:1989C sets4000,18B4E sets8000,18BF0 clears8000 only,19BC0 transitions selected pending channels to both bits set. Existing C000 submission gate therefore cannot be treated as one boolean lifecycle. See original transition tests with explicit peripheral completion model."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-inhibit-transitions.md; native-output-inhibit.json; output-inhibit-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_INHIBIT_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
