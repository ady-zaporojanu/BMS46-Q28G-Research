// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputFlagsFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_FLAGS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x19992,0x19a1c,0x199b0};
        String[] oldNames={"UNKNOWN_FUN_019992","UNKNOWN_FUN_019A1C","UNKNOWN_FUN_0199B0"};
        String[] names={"Output_SetMaskAllFourChannels","Output_ClearMaskAllFourChannels","Output_SetMaskMappedChannel"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x19992,0x19a1c,0x199b0,0x1c494,0x1c4b8,0x1c4dc,0x1ab00,0x1baaa,0x1b57e,0x1c346};
        String[] notes={
            "Complete 11-instruction helper ORs the low16 argument mask into four consecutive channel flag words FF8280/82/84/86. It does not queue an event or directly write peripheral registers. Every mask0..65535 tested against four complementary initial words; high argument bits ignored.",
            "Complete 12-instruction helper clears the low16 argument mask from all four channel flag words, preserving other bits. Every16-bit mask tested. Earlier reports treated this as an opaque returning event callback; actual effect is only RAM mask clearing.",
            "Complete 13-instruction helper ORs low16 mask into FF8274+2*(6+ROM14B7E[low8(index)]). Canonical indices0..3 map to channels6..9. Every mask bit and each valid index tested, including dirty upper argument bits. Out-of-range indices not validated.",
            "Follow-up executes original flag helpers:84E5.bit2 sets mask2 on all channels and zeros common calculation; clear condition clears mask2 on all channels. These low mask bits are not the4000/8000 inhibit bits read by phase/value routines. Original arithmetic zeroing remains separate from flag updates.",
            "Nonzero84EF clears mask4 on all channels. Zero84EF sets mask4 only for logical indices1,2 later in the loop and zeros their values; flags of the other two channels retain their prior mask4 state. Canonical mapping is identity. No automatic event dispatch is performed by these helpers.",
            "Canonical85C9 enabled:84E8==0 sets mask1 on all channels and zeros common intermediate; nonzero clears mask1 and applies the gain. Tests now run these actual helpers, real lookup, four output submissions and signed slew without returning call stubs.",
            "Original writer slice1AB00..1AB16 replaces low byte of FFFF1A with low8(D2), preserving the old high byte. Every initial16-bit register word tested with a varied replacement byte. Parent1A820 control flow and D2 producer remain outside this slice proof.",
            "Original slice1BAAA..1BAD2: old low byte>60 selects119; <=60 selects59. Preserve original high byte. All65536 initial words tested, including exact60 boundary. This is not a physical angle conversion and parent synchronization lifecycle is not emulated.",
            "Selected original paths read unsigned word FF9808 or FF980A after clearing D4, shift right8, and replace wholeFFFF1A word. Thus high byte ofFFFF1A becomes0, unlike the other two preserving writers.1024 high/low combinations per source tested. Selection by upstream18B1C and complete synchronization remain unverified.",
            "Follow-up 1000 pipeline scenarios execute original1C052 ->1C346 ->1C052 with real curves/maps, phase routine, three flag helpers, four bounded value submissions and slew; no call stubs. Complete non-stack memory and preserved registers compared after each call. Memory-backed registers do not simulate TPU execution or electrical output."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-flags-and-reference.md; native-output-flags.json; output-flags-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_FLAGS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
