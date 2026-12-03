// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOutputChainFindings extends GhidraScript {
    final String MARK="[BMWLAB_OUTPUT_CHAIN_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1c346};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01C346"};
        String[] names={"Output_ApplyCorrectionsAndSubmitChannels"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1c346,0xff84cc,0xff84ca,0x1c438,0x1c46e,0x1c494,0x1c4b8,0x1c4dc,0x1c542,0x1c582,0x1c604,0x9422};
        String[] notes={
            "Full206-instruction body now checked against independent integer model in76239 cases, extending earlier21-instruction prefix. Real15ABC lookup;19992/19A1C/199B0/1A250/1A05E are explicit returning stubs. Applies factor chain, signed offset, cut/gain gates,16-bit cap, piecewise conversion and4 channel words. Physical output timing and callback side effects remain outside scope.",
            "Common corrected word produced by1C346 after factor chain, selected signed offset and gate/gain branches. Unsigned32-bit intermediate then clamp65535; copied to84DA. Not yet a physical duration. All65536 base words exercised at unity factors; synthetic overflow inputs are not tuning limits.",
            "Converted common output:84DA<3214 invokes real word curve9422; at3214 andabove uses lowword(asr32(unsigned84DA*53290,15)). Exactly3213->5228,3214->5226,3215->5228 with canonical calibration. Upper-range word truncation exists:65535->41042. Do not smooth these native behaviors in a matching model or infer milliseconds.",
            "Canonical85CF=1: skip853E/32768 factor if96A4 intersects001A20FF or96A8 intersects1F81E003. Otherwise applylow32(product)>>15. Every single bit in both32-bit fault words checked; callback side effects are not modeled.",
            "Canonical85C5.bit1 enables signedword8514 additive correction only if current unsignedD2 is strictly greater than signextended magnitude. Equality skips. Word-NEG edge8000 remains8000; signextension givesFFFF8000 comparison value, so bounded tested inputs skip this correction. Native signed-boundary tests include8000.",
            "84E5.bit2 zeros common intermediate and requests19992(2); otherwise19A1C(2). The callback is stubbed; verified behavior is request selection and arithmetic, not actual event/output state.",
            "84EF nonzero requests19A1C(4) and multiplies common intermediate bybyte84EF/128.84EF zero skips this common multiplier, but later zeros only logical channels1 and2 and requests199B0(4,index). Zero here does not independently zero all4 channels.",
            "Canonical85C9=1:84E8 zero zeros common intermediate and requests19992(1); nonzero requests19A1C(1) and multiplies by84E8/64. Final common cap happens after this. Source/physical meaning of this gate is not newly established here.",
            "Select conversion by comparing84DA to last axis word of9422, canonical3214. Strictly lower uses lookup15ABC; equality takes linear53290/32768 path. Hence lookup upper-clamp instructions15AEA/15AEE cannot execute from this canonical caller. Last table Y5230 is used by interpolation below endpoint, not directly at endpoint.",
            "Loop logical indices3,2,1,0. Converted84CA multiplied bybyte83C4[index]/128 then canonical85CA-enabled word85B0[index]/16384, low32 products. Clamp each result65535, store84D2+2*index, call1A250(value,ROM14B7E[index]+6). Canonical physical argument bytes9,8,7,6; no cylinder-order assignment.",
            "Native output call boundary: four1A250 calls are intercepted and value plus low channel byte verified. Callee reads low channel byte; upper argument bits are not assumed clean. Final1A05E callback also intercepted. No TPU register programming or electrical pulse generation tested here.",
            "Unsignedword curve84DA->84CA. X0,138,300,531,762,991,1220,1450,1757,3214;Y0,230,480,855,1230,1605,1980,2355,2855,5230. Real lookup tested for every lower-than3214 input. Strict axes exclude15B06 equal-axis fallback; increasingY excludes15B1C/15B1E/15B30 decrease path.39/45 helper instructions reached; all6 exclusions documented."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/output-correction-chain.md; native-output-chain.json; output-chain-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OUTPUT_CHAIN_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
