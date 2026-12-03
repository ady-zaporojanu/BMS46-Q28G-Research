// Add tested Q28G mixture-fault context findings; no firmware patches.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyMixtureContextFindings extends GhidraScript {
    final String MARK="[BMWLAB_MIXTURE_CONTEXT_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        String name="Mixture_DTC8D_TrackContextAndRequestClear";
        var f=getFunctionAt(toAddr(0x1e05a));
        if(verify){if(!f.getName().equals(name))throw new IllegalStateException("Function name mismatch");}
        else if(!f.getName().equals(name)){
            if(!f.getName().equals("handler_Lambda_Regulation"))throw new IllegalStateException("Unexpected prior name");
            f.setName(name,SourceType.USER_DEFINED);
            createLabel(toAddr(0x1e05a),"handler_Lambda_Regulation",false,SourceType.USER_DEFINED);
        }
        long[] addresses={0x1e05a,0x1e09a,0x1e138,0x1e15c,0xff9849,0xff984a,0xff984b,0x21fc4,0x2de46,0x85e2};
        String[] notes={
            "Former handler_Lambda_Regulation is a DTC8D context/conditional-clear-request routine, not the integrator or main injection calculation. Full original body tested in8982 native cases, all100 instructions reached. Only DTC helper254CE is stubbed; arguments checked, storage/debounce unproven. Caller1096E at10A8E. Non-stack RAM compared in each case; ROM unchanged.",
            "Each list iteration sets OR clears FF984B.bit2 according to ((byte-100)&255)==0x29. Consequently the LAST of FF96BF entries at FF96C0 decides; this is not an any-entry search. Empty list clears bit2. Do not patch this observation: upstream list ordering/invariant is not established here.",
            "Call254CE(0x29,0,1) only after stored context exists, FF84F6.bit0 set, FF984B.bit1 clear, FF875A/FF875C maxima meet stored thresholds, current coolant remains on stored side of ROM85E2, and FF9635.bit5 set. This is a clear-type REQUEST to the shared helper; it does not prove the stored fault disappears.",
            "When context bit0 is clear, capture FF9849=max(byteFF8334-9,0), FF984A=byteFF837C-floor((51*byteFF837C+128)/256), coolant side into bit7, then setbit0. Native sweeps cover every byte value for each raw input. Physical units of the two threshold inputs not newly established by this test.",
            "Retained context thresholdA for DTC8D; populated by1E05A from FF8334 minus9 clamped at0; compared to FF875A. NOT identified as additive fuel trim. Cleared along with FF984A/B when list result absent and by reset path2DE46..2DE52.",
            "Retained context thresholdB for DTC8D; populated by1E05A from FF837C minus rounded51/256 fraction; compared to FF875C. NOT identified as multiplicative fuel trim.",
            "DTC8D context flags in1E05A: bit2 reflects final list entry8D; bit0 context initialized; bit7 coolant above ROM85E2 at capture; bit1 latched when FF8504 bits6/7 are set. Absence of bit2 clears entire FF9849..4B group. init_Lambda1 clears bits1/2; reset branch clears all three bytes. Retained-block membership is existing evidence, no new flash-persistence test.",
            "Static incoming link: producer compares D6b to FF875A and updates only if larger; likewise D4b to FF875C. These historical maxima feed1E05A. This producer's complete function has not been executed in this step.",
            "Existing adaptation-reset routine clears FF984B,FF9849,FF984A at2DE46/2DE4C/2DE52. This static link does NOT establish a safe lambda-only reset selector; no diagnostic reset was issued.",
            "Shared coolant split used by DTC-context logic1E05A: compare byteFF8316 with ROM85E2; upper side is strictly greater, lower includes equality. This is not a target coolant calibration or an adaptation gain. See report for stock raw value and explicit limits."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/README.md; native-fault-context.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_MIXTURE_CONTEXT_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
