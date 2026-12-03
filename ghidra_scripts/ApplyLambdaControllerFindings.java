// Complete Q28G front-loop execution findings; annotations only.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyLambdaControllerFindings extends GhidraScript {
    final String MARK="[BMWLAB_LAMBDA_CONTROLLER_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        String name="Lambda_UpdateFrontClosedLoopController";
        var f=getFunctionAt(toAddr(0x1d9ce));
        if(verify){if(!f.getName().equals(name))throw new IllegalStateException("Name mismatch");}
        else if(!f.getName().equals(name)){
            if(!f.getName().equals("get_Lambda"))throw new IllegalStateException("Unexpected old name");
            f.setName(name,SourceType.USER_DEFINED);
            createLabel(toAddr(0x1d9ce),"get_Lambda",false,SourceType.USER_DEFINED);
        }
        long[] addresses={0x1d9ce,0x1d9e6,0x1da6a,0x1daa0,0x1db00,0x1db42,0x1dc46,0x1dc70,
            0x1dd1a,0x1dd50,0xff84fe,0xff8500,0xff8512,0xff8524,0x1d998,0x9189};
        String[] notes={
            "Complete original body executed in34223 native cases, all262 instructions reached. Real17F0E filters; only254CE DTC helper stubbed with captured arguments and return0. Includes16000 sequential synthetic calls across switching, sustained high/low and disable/re-enable scenarios. Exact non-stack RAM and saved registers checked. This is front-loop dynamics, not a complete engine or hardware model. Old get_Lambda alias preserved.",
            "Inputs always filtered even when loop disabled: low16(wordFFF2D8<<6)->FF851E and wordFFF3E2->FF8608, both via17F0E gain ROM918C=84. Native10-bit input sweep plus word-wrap cases. No physical voltage scaling or sample period established.",
            "Decision allowed only when saturating byteFF8510 > byteFF8517. Highbyte(filteredFF851E)>=ROM9189=93 selects directionFF8519=-1; otherwise+1. Previous direction copied intoFF8518 first. A qualifying transition clears FF8507/FF8510. Signed direction tests matter; equality belongs to negative side.",
            "At qualifying positive-to-negative transition and countFF8522!=0: FF8523=low8(floor(64*FF8521/FF8522)); clear both count bytes. Denominator0 retains previous ratio/counts. QualityFF8524.bit7 iff ROM92C5<ratio<ROM92C6 (39<ratio<89). Counts and ratio can wrap/truncate at8bits; not an AFR target.",
            "Transition refresh only when holdFF84F8==0: integral stepFF851C=byteFF84F9; proportional magnitudeFF851A=byteFF84FA<<3; signed phaseFF850C=low16(byteFF84FB-128+wordFF8612+(byteFF8615 if FF8619.bit0 else0)). Secondary block generation remains separate follow-up; these inputs are not arbitrary editable constants.",
            "Signed phase hold: nonnegative phase may hold positive proportional term on positive-to-negative transition while signedFF850E increments; negative phase holds negative term on opposite transition while counter decrements. Existing holdFF84F8 also enters delay logic. Integral increment0 during pending hold; completion clears hold/counter. Boundary and random-state execution checked.",
            "Word candidate=low16(32768+signed proportionalFF84FC+accumulatorFF84FE+integral increment). Unsigned bounds ROM918B<<8=26112 and ROM918A<<8=39424 inclusive. In-range accepts integral increment, output and clears limit counter/flags; out-of-range clamps output and freezes accumulator update. CPU word wrap preserved in model. Anti-windup observation, not safe tuning limits.",
            "Low limit request254CE(0x29,2,1); high limit at1DCCE requests(0x29,1,1). CounterFF8512 must already be>=ROM917C<<8=6400; lower/upper flags FF8504.bit7/6 set. Requests suppressed by FF96A4&00122000 or FF96A8&00060001, but flags may still set. Opposite limit flag not cleared here. DTC storage/helper side effects untested; this connects to1E05A context latch.",
            "Disabled path (FF84F6.bit0clear or ROM85D4.bit2clear): clears proportional/integral terms, sets outputFF8500=8000 and byteFF8502=80, clears phase counter/hold/qualitybit. Loads selected integral fromFF84F9 and proportional fromFF84FA<<4. NOT a full reset: input filters, decision timer and final feedback still operate; limit flags/counter and other state retain prior values.",
            "Now verified as part of complete1D9CE: actual17F0E smooths outputFF8500 intoFF852E with gain ROM92B2=32 on both enabled and disabled paths. This is the feedback consumed by1DD9E learned-correction producer. Earlier static-only note is superseded for this link; complete upstream permission/parameter generation still untested.",
            "Front-loop integral accumulator word; signed interpretation with actual16-bit wrap. Adds signed integral step only for inclusive in-range output candidate in1D9CE; frozen on saturation; cleared on disabled path. Distinct from learned additive correctionFF8514 and learned multiplierFF97F0.",
            "Front-loop total correction, Q15 unsigned word. Original controller1D9CE now executed end-to-end. Unity8000 on disabled path; stock clamp6600..9A00. Highbyte->FF8502 diagnostic. Smoothed intoFF852E and consumed directly by main fuel1C3F4 when calibration permits. Not identical to accumulated integral stateFF84FE.",
            "Front-loop consecutive saturation counter. Out-of-range candidate increments until6400; request path only when pre-call count>=6400. Any inclusive in-range candidate clears it. Disabled path retains it. Count is routine calls, NOT seconds; no scheduler period measured. Sustained synthetic input reaches requests after initial filter/integrator transient.",
            "bit7 quality state controlled by direction-count ratio and quiet counterFF8507. When pre-call FF8507>=200 bit7 clears; otherwise counter increments. Cleared on disabled path. Separate from permissionFF84F6.bit0; does not alone prove physical sensor health.",
            "STATIC ONLY upstream enable link:1D552 sets/clears D2.bit0 according to inhibition byteD4, D2.bit1 readiness, D2.bit3 inhibit, then writesFF84F6 at1D9C2; mirrors status inFF852C.bit8. Complete1D552 thermal/state/fault logic not executed by this controller test.",
            "Original front-loop switch threshold: compare unsigned high byteFF851E with ROM9189=93. >=93 selects negative correction direction; <93 positive. Raw controller threshold, no sensor-voltage or AFR conversion established here. No tuning recommendation."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/front-lambda-controller.md; native-lambda-integrator.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_LAMBDA_CONTROLLER_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
