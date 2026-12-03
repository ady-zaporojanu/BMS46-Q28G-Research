// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyMixtureAdaptationFindings extends GhidraScript {
    final String MARK="[BMWLAB_MIXTURE_ADAPTATION_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1dd7c,0x1dd9e,0x1df34,0x31a48};
        String[] oldNames={"UNKNOWN_FUN_01DD7C","handler_Emission_System","PROVISIONAL_CAL_CONSUMER_01DF34","UNKNOWN_FUN_031A48"};
        String[] names={"Mixture_InitLearnedFactorsUnity","Mixture_UpdateLearnedCorrections","Mixture_EvaluateLearningEligibility","Mixture_IntegrateFeedbackStep"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1dd7c,0x1dd9e,0x1df34,0x31a48,0x31a24,0x1ded6,0x1dd0c,0x1dd50,
            0x1c404,0x1c46e,0xff8502,0xff97f0,0xff8514,0xff8516,0x24830};
        String[] notes={
            "Original initializer writes Q15 unity8000 to FF97F0/F2/F4/F6. Executed independently,7/7 instructions reached. Caller1DD9E ROM85C5.bit7 branch is disabled in stock Q28G; no ROM patch was made to activate it.",
            "Confirmed learned-correction producer,4800 native cases with real helpers31A48/31A24 and unchanged ROM;93/105 instructions reached. FF8516.bit0 enables learning,bit2 updates multiplicative FF97F4->FF97F0 with gain92B3,bit1 updates additive-source FF97F6->FF97F2 with gain92B4. FeedbackFF852E. Each clamp uses ROM low/high bytes<<8. Auxiliary FF854D-gated FF854A path also tested; external purpose not assigned. Caller1096E.",
            "Confirmed learning eligibility producer:15232 native cases,72/72 instructions. Overall gates: intakeFF8322<ROM92BE,coolantFF8316>ROM92BF,FF84F6.bit0,!FF8534.bit0,!FF885A.bit4,!masked fault longsFF96A4/8,ROM85D4.bit2,FF837C<FF8520. When permitted,bit1 selects low wordFF8372/speed-byteFF8334 region;bit2 selects high wordFF8372/FF837C region. When blocked bit0 clears but bits1/2 RETAIN; high nibble setF for fault masks/hardwarebit4,otherwise cleared. Permitted path retains high nibble. See report for exact comparisons and stock thresholds.",
            "Real helper tested through1DD9E: args(old,feedback,gain). delta=(abs(unsigned16(feedback)-32768)*unsigned8(gain)+4096)>>13. Candidate old +/-delta by feedback sign; out-of-uint16 candidate REJECTED, old value retained, not saturated.43/43 instructions reached. No claim about call frequency/time constant.",
            "Unsigned word clamp: arg1=value,arg2=upper byte,arg3=lower byte; boundaries shifted8. In1DD9E stock lower102/upper154 =>26112..39424 (Q15 .796875..1.203125).15/15 instructions reached with actual helper. These are learning bounds, not recommended tuning settings.",
            "Stock85D4.bit2 path: FF8514=low16((trunc_toward_zero(signed16(FF97F2-32768)*ROM92C2/byteFF8334)) arithmetic>>6). ROM92C2=25. Zero divisor byte retains prior FF8514; output calculation occurs even if learning is disabled. Alternate calibration path not executed. Divisor physical scale not newly proven.",
            "Bounded original fragment1DD0C..1DD16 tested for all65536 words: FF8502=unsigned16(FF8500)>>8 with A2=FF84F6. Diagnostic byte is a coarse representation of the word integrator, not a second independent adaptation. Complete parent1D9CE dynamics not executed in this step.",
            "Static feedback link: helper17F0E receives wordFF8500,previousFF852E,gain ROM92B2=32; result stored FF852E at1DD70, consumed by learned-correction producer1DD9E. Full lambda switching/filter dynamics remain to be tested.",
            "Original fragment through1C41E tested48 cases. With ROM85C5.bit0, D2=((D2*unsigned16(FF97F0)) modulo2^32)>>15. Establishes multiplicative correction application, not complete fuel/TPU scheduling.",
            "Original fragment through1C492 tested77 cases. With ROM85C5.bit1 add signed16(FF8514) to D2 only when unsigned D2 > unsigned32(signextend16(word_abs(FF8514))). Equality leaves D2 unchanged; word8000 retains two's-complement abs edge case. Not an unconditional additive application.",
            "Diagnostic lambda integrator byte. Selector03 response offset11. BMS46DS1 STATUS_LAMBDA_INTEGRATOR_1 multiplies unsignedbyte by literal0.0078152,unit[1]. Neutral128 displays1.0003456; do not silently substitute exact1/128. Producer fragment verified for every word input.",
            "Learned multiplicative Q15 factor, unity32768. Updated by1DD9E, applied at1C410. Selector03 response offsets1D..1E, unsigned BE. BMS46DS1 STATUS_LAMBDA_MUL_1 literal multiplier0.00003052,unit[1], unity display1.00007936. Other service/reset writers exist; persistence not tested here.",
            "Signed additive fuel correction produced by1DD9E, applied conditionally at1C478..1C492. Selector03 offsets1F..20. BMS46DS1 STATUS_LAMBDA_ADD_1 signextends word then uses literal0.012755,unit mgASZylinder, NOT percent. Zero-divisor producer path retains prior value.",
            "Learning status produced by1DF34. bit0 overall permission;bits1/2 region flags for additive-source/multiplicative updates. Bits1/2 may remain set while bit0clear! High nibble behavior is path-dependent and may retain prior information. Interpret flags together, not independently.",
            "Selector03 analog-response packing executed256 cases with real1E8F6 callee, no stubs. Copies FF8502->offset11,wordFF97F0->1D..1E,wordFF8514->1F..20. Response length byteFF89A0=46hex. Offsets relative to response buffer, not arbitrary serial framing. Other selectors not covered by this test."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/diagnostic-adaptation-chain.md; native-adaptation.json; diagnostic-channels.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_MIXTURE_ADAPTATION_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
