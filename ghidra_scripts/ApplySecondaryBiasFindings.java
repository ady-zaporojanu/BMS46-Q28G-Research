// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySecondaryBiasFindings extends GhidraScript {
    final String MARK="[BMWLAB_SECONDARY_BIAS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x2b2ae};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_02B2AE"};
        String[] names={"Lambda_UpdateSecondaryBiasState"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x2b2ae,0xff8619,0xff8618,0xff8616,0x97b2,0x97b4,0x97b6,0x9882,0xff8615,0x2b3e6,0xff850c};
        String[] notes={
            "Complete original secondary phase-bias state routine: 23628 bounded native/model cases, all117 instructions reached. Real15A42 lookup; no helper substitution in this routine. Bit0 ofFF8619 enables the separate phase contribution. Activation, curve loading and front-phase selection occur on distinct calls; this is not an instantaneous correction switch. Upstream flag meanings and actual scheduler timing remain unproven.",
            "Secondary bias flags: bit3 qualification started; bit2 weighted qualification reached; bit1 set while awaiting front permission; bit0 active bias selection; bit4 signal-stop marker; bit5 weighted-expiry marker; bit6 bypass/support input. These are code-derived roles, not physical operating-mode labels. AND F0 clears all low4 bits and retains upper markers.",
            "Unsigned byte arming count. Trigger84E5.bit7 or flag8619.bit6 enters initial branch when bit3 is clear. Count strictly greater than ROM97B6=3 starts qualification; bit6 bypasses this wait. Arming sets bit3, clears bits4/5 and zeroes8616. Other branches can clear this count.",
            "Unsigned word weighted accumulator, incremented bybyteFF8374 with16-bit wrap. Qualification uses strict >281; active expiry strict >10000. Zero weight stalls progress. These are weighted counts, not proven milliseconds, seconds or fixed invocation counts.",
            "Canonical unsignedword281: strict > comparison during qualification. At equality, adds currentFF8374 and returns; cannot activate on the same call.",
            "Canonical unsignedword10000: strict > comparison in active branch after loading70. Expiry clears low4 flags, setsbit5 and clears8618. Signal-stop processing still follows, allowing both upper markers.",
            "Canonical byte3: arming requires current8618 >3 unless8619.bit6 bypasses. Adjacent byte97B7=123 supplies signal-stop threshold123<<6=7872; comparison is unsigned strict >.",
            "FOLLOW-UP: complete original caller2B2AE and real15A42 now executed. All256 input bytes checked; five canonical values remain70. Earlier static-only note is historical. Active flag can be set before this curve is loaded. See secondary-bias-state.md for sequence evidence.",
            "Retained unsigned byte bias. Active path loads70 from9882; activation branch returns before writing it. Stops do not clear it. Front1D9CE uses it only when8619.bit0 at its permitted phase refresh, then retains the selected phase through hold logic.",
            "Real curve9882 lookup executed here in complete caller tests. Trigger in active branch clears bits0/1/2 and zeroes counter but flow continues: lookup may still occur in that same call. A fresh70 in8615 alone therefore does not establish that bias selection is active.",
            "Front selected phase remains latched through controller hold/refresh. Coupled synthetic2B2AE then1D9CE sequences show active flag can select a retained oldbias23 before70 loads; clearing active flag may leave selectedphase70 until a later permitted refresh. No real scheduler period inferred."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/secondary-bias-state.md; native-secondary-bias-gate.json; lambda-parameter-catalog.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SECONDARY_BIAS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
