// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyThrottleLearningFindings extends GhidraScript {
    final String MARK="[BMWLAB_THROTTLE_LEARNING_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x18172,0x18156,0x1813a};
        String[] oldNames={"get_TPS","calculate_required_Throttle_Angle","init_Throttle"};
        String[] names={"Throttle_CheckSignalsAndLearnReference","Throttle_RefreshStateThresholds","Throttle_InitializeThresholdsAndState"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x18172,0x18156,0x1813a,0x18006,0x858a,0x859a,0xff9802,0x1829c,0x182b8,0x2dd86,0x249c6,0x24b90,0x18220,0x1098c,0x10c8c,0xff84a0};
        String[] notes={
            "Complete canonical throttle reference updater:97/102 instructions reached; five ROM-disabled instructions excluded because85CB=1. Checks highbytes8494 range139..244 and8492 range9..251 through254CE indices0x21/0x13. Then fault gates96A4.bit19/96A8.bit1 hold9802; state8498.bit0 learns toward8496 with real18006 weight3 and clamps9<<8..50<<8. Otherwise flag84A0 nonzero to84A2 zero increments3<<8 with word wrap. Always84A0=84A2. Diagnostic side effects stubbed, so same-call real fault propagation is not proven.",
            "Refreshes state thresholds, not a commanded throttle angle: real15A42(858A) writes8499 from8334, then real15A42(859A) writes849A. All6 instructions reached for all256 speed bytes. Canonical8499=2 for0..32,3 for33..69,4 for70..255;849A always160. Called10C8C and1813A. Task cadence remains unknown.",
            "Initializer: call18156,call182C8,then overwrite filter8496 with normalized8492 and force state8498=1. All5 instructions plus real children checked, including fault paths.848E/848F are not recomputed after these final overwrites; immediate state can differ from an ordinary processing call. Does not reset9802. Called10690 context.",
            "Original unsigned-word reference smoother tested at caller weight3: step=floor(((target-old)*weight+2048)/4096); zero step and unequal inputs takes signed unit step; word(old+step). Weight0 holds in generic code. All37 instructions reached at canonical learning weight3, both unit-step directions included. Clamp belongs to18172, not this helper. No time constant in milliseconds established.",
            "Byte curve8334->8499. X25,40,100, Y2,3,4. Conditional nominal RPM1000,1600,4000 using previously established coarse40-rpm step. Output is a threshold in internal relative848E units, not degrees or percent. Original rounding verified across every speed byte; interpolation switches at33 and70.",
            "Byte curve8334->849A. X25,48,63,75,103,130; all six Y160, so refreshed threshold is160 at every speed byte. Output is internal848E units. Integer lookup exercised; no physical full-throttle angle claim.",
            "Learned throttle reference word used by182C8 as highbyte subtraction.18172 learns/clamps only on permitted bit0 branch; flag-edge branch adds768 without clamp; reset-group bit5 at2DD96 writes12800. Analog response exposes highbyte at0x23. BEST2 STATUS_DK_ADAPTION uses literal0.3922 and unit[1], not physical angle or percent. Nonvolatile persistence not traced here.",
            "Non-bit0 branch: if previous84A0!=0 and current84A2==0, addROM85B1<<8=768 to9802. No clamp here; word0xFD00 wraps to0. Fault gates earlier skip increment but final history update still consumes edge. Synthetic boundary verified; not proof healthy hardware reaches extreme word.",
            "Unconditional84A0=84A2 after learning, holding, disabled branch or increment. Fault-gated falling edge is consumed rather than deferred. Native full non-stack RAM check covers fault/history priorities.",
            "Selected reset-group bit5 of first argument sets9802 toROM85B0<<8=12800.48 native cases check bit5/no supported group plus ignored bit31 with second mask0; other reset groups not newly validated. No ECU command executed, no claim all service reset entry paths are mapped.",
            "Response selector3 serializes highbyte9802 at offset0x23, discarding low byte.768 native cases span every high byte and lowbytes0/127/255. BEST2 STATUS_DK_ADAPTION literal0.3922 and unit[1]; default highbyte50 maps numerically to19.61. Do not label this as percent/degrees.",
            "Digital selector4 maps8498.bits0/1/2 to response byte3 masks04/08/10. All256 state bytes checked. BEST2 BITS table calls theseSTAT_LL/TL/VL; exportsSTAT_LL_EIN/TL_EIN/VL_EIN. LL metadataLeerlauf,TLTeillast; VL comment conflicts by saying acceleration enrichment, so retain exactVL label without unique physical interpretation.",
            "Canonical ROM85CB=1 enables adaptation. Branch at18228..18230 would reset9802 to50<<8 if byte0. Those five instructions are static-only in this stage; canonical ROM is never patched to force them. All97 other updater instructions reached.",
            "Direct task1096E call to Throttle_CheckSignalsAndLearnReference, before coolant/intake handlers. Static call edge verified; no task period or relation to the separate182C8 task is inferred. Coupled tests use an explicit synthetic order.",
            "Direct task10C26 call to Throttle_RefreshStateThresholds. Native threshold body and all coarse-speed inputs tested; surrounding task scheduling and interrupts are outside this stage.",
            "Previous84A2 flag byte owned by18172 history copy. Used only in selected non-bit0 branch here to detect nonzero-to-zero edge and add768 to9802; updated even while fault gates block adaptation. Full84A2 producer/lifecycle remains follow-up."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/throttle-reference-learning.md; native-throttle-adaptation.json; throttle-adaptation-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_THROTTLE_LEARNING_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
