// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputRecoveryFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_RECOVERY_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x187ae,0x1990c};
        String[] oldNames={"start_action","UNKNOWN_FUN_01990C"};
        String[] names={"Output_HoldChannelWithRequest3","Output_RebuildChannelFunction14"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x187ae,0x1990c,0x186fe,0x1bc7a,0x1bcb6,0x1bcca,0x1552a,0x18bf0,0x1bc48};
        String[] notes={
            "Complete46-instruction routine on channels6..9: save selected priority and SR, OR8000 in flags, priority0, original delay1552A(30), write parameter word5 and next word0, request3, priority3, wait, request3 again, restore old priority and SR. Under explicit completion model, selected request ends0 and other fields are preserved. Historical start_action alias retained; no electrical activation claim.",
            "Complete39-instruction rebuild: priority0, original delay1552A(30), select function14, copy16-byte ROM14B4A template to FFFF00+16*ch, host sequence1, request3, disable selected interrupt. Flags become(old & DFFF)|0020: clears2000 only, sets20, preserves4000/8000. At priority0 final request3 remains pending. Channels6..9 tested; no call stubs.",
            "Complete22-instruction selector read: low8 channel0..15 chooses nibble shift4*(ch&7), reading longFFFE10 for0..7 orFFFE0C for8..15. Return selected unsigned nibble0..15. All16 selectors on16 channels with four unrelated-bit patterns tested; no state change.",
            "Bounded native recovery slice1BC7A..1BCDC exclusive, all33 instructions reached. A3 supplied asFF8274 from preceding parent prefix. First loop channels6..9 OR20; selector11 clears4000 then actual18B4E(ch,1), other selectors execute actual187AE. Both set8000. Each iteration then rebuilds with1990C. Tests include all16 combinations of selector11/14 across four channels, request/priority/flag/parameter variations.",
            "First rebuild pass: actual1990C replaces channel parameter RAM with ROM14B4A, function14, sequence1 and pending request3 at priority0. Earlier hold-path parameter writes are overwritten. Flags preserve4000 except when preceding selector11 branch cleared it;8000 remains set and2000 clears.",
            "Second loop unconditionally calls1990C on channels6..9 again. Native trace requires call order6,7,8,9,6,7,8,9. Repeated final configuration is the same in the modeled register state, but requests are issued again; this is not evidence that the second pass is redundant on hardware.",
            "Recovery helpers execute this original busy-loop with argument30. Low-word multiply375, subtract3120, arithmetic shift8 yields31; DBF executes32 iterations. No instruction bypass or function stub used. Physical time units and frequency are not established by this native test.",
            "Follow-up integration after bounded recovery:8192 original resume calls clear8000 and set priority3. Remaining C000 bits equal0 when initial selector was11; for initial selector14, old4000 survives. Thus resume alone does not universally enable submission. Any pending request remains pending until hardware services it; this stage does not model autonomous execution upon a priority write.",
            "Parent remains partially verified: complete central channel loops1BC7A..1BCDC (33 of60 parent instructions) now execute with actual dependencies and modeled request completion. Initial channels2..5 setup and trailing channels10/11/1 and synchronization-state reset are outside execution scope. Static callers span1964E,1A820,1B3E6,1B636,1B7D6,1B9C8; their event semantics and full reset lifecycle remain open."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-recovery-loops.md; native-output-recovery.json; output-recovery-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_RECOVERY_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
