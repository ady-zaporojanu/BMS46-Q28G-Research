// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputPhaseFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_PHASE_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x19f96};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_019F96"};
        String[] names={"Output_WrapAndGateChannelPhase"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x19f96,0x14b7a,0x14b8a,0x19fd2,0x1a000,0x1a030,0x95e3,0x1a056,0x1c13e};
        String[] notes={
            "Complete 67-instruction body verified against an independent integer model. Signed low-word input, low-byte channel and low-byte force argument. Channels 6..9 only. Wrap (base[channel]-128*input) modulo 30720, then conditionally write the channel word. All instructions reached; 2000 producer integrations use real 19F96 and lookup helpers with no call stubs. Physical phase units and TPU execution remain unverified.",
            "Canonical channel indices for channels 6..9 are [0,1,2,3], used by 19F96 to select word bases at 14B8A. This mapping is separate from the output-value submission table at 14B7E. Channel numbers are not independently mapped to cylinders by this analysis.",
            "Canonical phase bases: [0x0100,0x5B00,0x1F00,0x3D00] for channels 6..9. Subtract signed input*128, then repeatedly subtract/add 0x7800 until result lies in 0..30719. All canonical results are multiples of 128. Raw input periodicity is 240 where signed-domain comparison does not cross representation wrap; no degrees-per-unit claim.",
            "Modulo normalization uses signed comparisons and repeated +/-30720. For all signed 16-bit inputs, the intermediate remains within signed 32-bit bounds. Both positive and negative loop paths are tested, including endpoints. Mathematical nonnegative modulo is the independent reference model.",
            "Gate reads existing word at FFFF04+16*channel, takes its unsigned high byte, and compares with low byte of word FFFF1A. Distance is ordinary absolute difference, not circular distance and not the difference between old and newly computed phase.",
            "Nonzero low byte of third argument forces the write, bypassing both channel flag4000 and distance threshold. Argument0x100 has low byte zero and does not force. Without force, flag4000 blocks; flag8000 alone does not. All selected force/flag boundaries tested.",
            "Canonical distance threshold 30. Normal write requires abs(highbyte(existing channel word)-lowbyte(FFFF1A)) strictly greater than30; equality preserves old word. A software write gate, not an established angular hysteresis in physical degrees.",
            "Writes wrapped phase word to FFFF64,FFFF74,FFFF84,FFFF94 for channels6..9. Distinct from 1A250 value words at FFFF62/72/82/92. Peripheral storage is memory-backed in tests; no TPU microcode, pin output or electrical timing is simulated.",
            "Follow-up integration now executes original 19F96 for all four producer calls, replacing the previous returning stub. It still receives current84B6, channel6..9, force0. New84B4 target is separate. 2000 seeded producer cases compare complete non-stack memory with original curves/maps and no call stubs."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-phase-and-gates.md; native-output-phase.json; output-phase-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_PHASE_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
