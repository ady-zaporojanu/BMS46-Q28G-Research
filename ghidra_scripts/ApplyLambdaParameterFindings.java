// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyLambdaParameterFindings extends GhidraScript {
    final String MARK="[BMWLAB_LAMBDA_PARAMETERS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1d50a,0x2b212,0x2ac5c};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01D50A","PROVISIONAL_CAL_CONSUMER_02B212","UNKNOWN_FUN_02AC5C"};
        String[] names={"Lambda_LoadFrontControlParameters","Lambda_UpdateSecondaryPhaseContribution","Lambda_StepSecondaryAccumulator"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1d50a,0x2b212,0x2ac5c,0x91a4,0x92da,0x91fe,0x9258,0x918e,0x92c8,0x9828,0x9802,0x97ee,0x9882,0xff8612,0x2b3e6};
        String[] notes={
            "Original full parameter loader executed for all65536 raw byteFF8334/FF837C pairs, all17 instructions reached. Calls real1557E for91A4,92DA,91FE,9258 and real15A42 for918E,92C8. Independent integer interpolation model and full non-stack RAM agree. Generic descriptor-output pointers explain missing direct write xrefs. Old provisional alias retained.",
            "Complete original secondary phase routine executed75776 cases, all42 instructions. Always loads9828->FF860F. If85FC.bit0: loads9802 threshold860E,97EE step8614; compares unsignedword8608>>6 to threshold (>= selects -1); updates unsignedword8610 through real2AC5C. Always computes signed phase8612. All helpers real, no stubs. Stock9828 allzero makes resulting8612 zero; does NOT disable all secondary influence.",
            "Original helper tested300 standalone cases and through2B212; all26 instructions reached. Args(old unsignedword,mode word,step byte): mode<=8000 decrements bystep; >8000 increments. Under/overflow rejects update and retains old value, NOT saturation. Caller uses3333/FEFE. Old alias retained.",
            "Verified front proportional source descriptor: X byteFF8334,Y byteFF837C,outputFF84FA,10x6,valuesstart91C2. Raw stored range10..51. Front transition refresh selects source<<3; disabled controller path selects source<<4. Raw axes/values in catalog; physical axis conversions not newly proven.",
            "Verified front switch-delay descriptor: X8334,Y837C,outputFF8517,6x6,valuesstart92F4,stored range7..12. Controller decision requires saturatingFF8510 strictly greater than this byte. Counts, not seconds.",
            "Verified integral-step source descriptor: X8334,Y837C,outputFF84F9,10x6,valuesstart921C,stored range4..86. Selected intoFF851C by front controller refresh. Not a base fuel quantity or AFR target map.",
            "Verified front phase-source descriptor: X8334,Y837C,outputFF84FB,10x6,valuesstart9276,raw130..148. Controller subtracts128 then addswordFF8612 and conditionalbyteFF8615. Base contribution2..20 counts; no physical time conversion established.",
            "Verified one-input curve: byteFF8334->FF8503,6 points,valuesstart919E. Raw axis89,113,125,131,148,153;values190,171,150,137,115,0. Permission routine1D552 compares837C against this threshold. Generic lookup1557E/15A42 rounding validated via complete raw grid.",
            "Verified one-input curve: byteFF8334->FF8520,4 points,valuesstart92D6. Axis33,60,105,150;values100,107,113,100. Learning eligibility1DF34 requires837C<8520. Raw comparison, not a verified percent limit.",
            "Secondary phase multiplier descriptor: X8334,Y837C,outputFF860F,10x6,valuesstart9846. ALL60 canonical Q28G cells are0. Real lookup writes0 on every tested input; every2B212 call consequently writesFF8612=0. No nonzero patched calibration tested. SeparateFF8615 path remains.",
            "Secondary threshold descriptor: X8334,Y837C,outputFF860E,4x4,valuesstart9818,raw range43..155. Loaded only when85FC.bit0 in2B212; compared to unsignedwordFF8608>>6. Threshold equality selects decrement branch. Physical signal/axis scale not established here.",
            "ROM descriptor97EE (not RAM FF97EE): byteFF8374->FF8614,5 points,valuesstart97FD. Axis100,170,180,190,199;values50,60,70,80,90. Enabled2B212 uses output as accumulator step. Real curve and caller tested; do not conflate ROM descriptor address with similarly numbered RAM state.",
            "STATIC FOLLOW-UP ONLY: one-input curve byteFF8374->FF8615,5 points,valuesstart9891. Axis5,6,24,31,125;allvalues70. Called at2B3E6 in2B2AE, whose complete gates were not executed here. Front controller uses byte only whenFF8619.bit0. Catalog explicitly separates this from9 natively checked descriptors.",
            "Secondary signed phase contribution: low16(arithmetic>>15(signed16(low16(FF8610-32768))*unsignedbyteFF860F)). Complete2B212 now tested. Since its freshly loaded stock9828 multiplier is0, routine writes0 on every call, even disabled. This is a per-path result, not evidence all rear-lambda effects are absent.",
            "Static call-site link to curve9882 writingFF8615=70 in canonical ROM. Another influence on front phase underFF8619.bit0, independent of zero multiplier9828. Complete2B2AE state history and activation remain follow-up; no automatic claim this bias is currently active."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/lambda-parameter-sources.md; native-lambda-parameters.json; lambda-parameter-catalog.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_LAMBDA_PARAMETERS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
