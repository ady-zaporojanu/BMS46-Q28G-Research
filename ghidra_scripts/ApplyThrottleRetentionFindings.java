// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyThrottleRetentionFindings extends GhidraScript {
    final String MARK="[BMWLAB_THROTTLE_RETENTION_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x2f820,0x2e116,0x2eee8};
        String[] oldNames={"UNKNOWN_FUN_02F820","get_checksums","UNKNOWN_FUN_02EEE8"};
        String[] names={"RetainedState_InitializeBlockLayout","RetainedState_RestoreValidatedBlocks","RetainedState_WriteRecord"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x2f820,0xff9802,0xff8a60,0x4f9a,0x2e116,0x2e32e,0x2de96,0x2eee8,0x2f352,0x2f40e,0x2dd86,0xff8a76};
        String[] notes={
            "Initializes four retained RAM block descriptors: FF95F0/1A, FF960C/196, FF97A4/A8, FF984C/18. Sizes are hexadecimal bytes. FF8A60/FF8A64 select the adaptation block. All 39 canonical reachable instructions execute; four odd-length alignment increments are excluded by even fixed sizes.",
            "Retention follow-up supersedes the earlier open storage question: this WORD is offset5E in retained RAM block FF97A4 lengthA8. Both bytes survive original writer/CRC/restore, including low byte omitted by diagnosis. 26 boundary/single-bit values and complete block patterns roundtrip without clamping; this is retention behavior, not a permitted calibration range.",
            "RAM payload pointer for retained adaptation block, initialized to FF97A4; length word FF8A64=A8. Writer computes CRC over all168 bytes, including FF9802. Restore validates each candidate block before copying it.",
            "Canonical dump retained reference bytes at4F9A:1B14 (6932), restored toFF9802 from primary record4D5C, block payload4F3C plus5E. This is a learned snapshot value, NOT factory reset value. Selected adaptation reset restores3200 (12800). Address belongs to this record in this dump; it is not a fixed calibration address.",
            "Restores retained state after real record discovery and CRC validation. Targeted tests exercise original block-copy and default paths; not full routine state-space coverage. For adaptation block: primary valid -> copy; primary corrupt -> secondary valid -> copy; both invalid ->2DE96 defaults. A wholly erased scratch store also defaults FF9802 to12800. Historical get_checksums name retained as alias.",
            "Two-candidate adaptation restore: record+10 points to block header; header+4 points to payload; header+2 holds CRC. Primary FF8A76 is validated with1478A, then A8 bytes copied to FF97A4. On failure branch2E392 validates secondary FF8A7A; on second failure2E3F0 calls defaults2DE96. Native single-bit corruption of each of16 reference bits restores entire previous block.",
            "Calls2DD0C with both reset masksFF. Invalid retained adaptation blocks reach this default path. Native erased-store and both-block-corrupt checks restore FF9802 to3200; this observation does not independently characterize every other default field.",
            "Retained-state writer; real layout/discovery/CRC/header and copy logic executed with ONLY relocated flash entryFF8000 substituted. Model supports program op2 using old AND payload and success status. No erase/error/electrical timing claims. Native second record has17 programming calls; boundary tests retain old adaptation block through call16 and new block after17.",
            "Adaptation block writer: computes1478A CRC over RAM FF97A4..FF984B; builds8-byte header with payload pointer; programs header, allA8 payload bytes, then2-byte block marker. Subsequent whole-record finalization is required for tested discovery to select the new record; the block marker alone is insufficient.",
            "Relocated programming call for complete adaptation payload. New scratch records have payload atrecord+1E0 and reference atrecord+23E, derived and checked from header pointers. These are retained-record offsets, not XDF map offsets or fixed physical storage addresses.",
            "Persistence follow-up: selected reset first-mask bit5 (20), secondmask0, then original record writer and restore retains12800. Reset invocation and write are explicitly sequenced by the test; automatic on-vehicle save scheduling is not established.",
            "Primary retained-record pointer; FF8A7A is secondary. In two-record tests,4000 is predecessor and42AC successor. Corrupt payload leaves discovery pointers intact while adaptation CRC selects fallback independently. Boundary16 can expose primaryFFFFFFFF/secondary4000 while old adaptation remains recoverable. Not a physical power-loss guarantee."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/throttle-retention.md; native-throttle-retention.json; throttle-retention-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_THROTTLE_RETENTION_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
