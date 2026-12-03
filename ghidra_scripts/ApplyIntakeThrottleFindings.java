// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyIntakeThrottleFindings extends GhidraScript {
    final String MARK="[BMWLAB_INTAKE_THROTTLE_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x17bb0,0x182c8};
        String[] oldNames={"handler_Engine_IAT","get_Engine_Throttle_Pedal"};
        String[] names={"IntakeTemperature_UpdateFilteredControl","Throttle_UpdateNormalizedPositionAndState"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x17bb0,0x15166,0x17be2,0xff8320,0xff8322,0x9048,0x8fce,0x910e,0x182c8,0x18358,0xff848e,0x184f8,0xff848f,0xff8498,0xff849b,0x24890,0x24a58};
        String[] notes={
            "Complete intake-temperature producer,53/53 instructions reached against whole non-stack RAM model. Raw FFF3CE->831E; native15ABC curve15166->8320. Diagnostic254CE arguments checked with controlled return. Normal native17F0E filter weight48->830C, high byte->8322. Returned diagnostic low byte nonzero substitutes132 and0x8400, but leaves unfiltered8320. Sensor electrical behavior and diagnostic persistence not simulated.",
            "Canonical ten-point word curve converts831E to8320 in17BB0. Input points3648,8960,12800,18304,28544,41024,52416,56704,59840,62080; outputs57344..2731 descending. Real15ABC checked over full16-bit sensor range. BEST2 temperature conversion applies to unfiltered output; no input volts/resistance scale established.",
            "Intake plausibility compares raw sensor with1280/64512, strict below/above; in-range including endpoints may request clear when9621.bit5 set. Request254CE(0x15,reason,1), reason2 low,1 high,0 in-range. Substitution depends on returned low byte, not merely a request. See complete17BB0 evidence; no debounce/persistence model.",
            "Unfiltered converted intake-temperature word. Analog response selector3 bytes7/8, BEST2 STATUS_AN_LUFTTEMPERATUR literal word*0.0029297-48 Grad C. Separate filtered/substituted control byte8322. Fallback in17BB0 retains this sensor-derived word, so diagnostic/control values may differ.",
            "Intake control byte=highbyte(filtered830C), or replacement132. Nominal0.75*byte-48 C; replacement51 C. This follow-up supplies the previously unverified temperature representation for9048,8FCE,910E. Not necessarily instantaneous sensor temperature. Byte fraction is discarded after filtering.",
            "Follow-up to raw-only annotation:8322 is filtered/substituted intake control temperature, nominal0.75*x-48 C. Axis0,128,255=>-48,48,143.25 C. Y128 remains unity gain. This does not validate real sensor electrical calibration.",
            "Follow-up:8322 axis31,91,157 has nominal control temperatures-24.75,20.25,69.75 C. Second input8378 remains path-dependent filtered/reconstructed airflow packing, with previously documented retention/wrap. No universal physical scaling of second axis.",
            "Follow-up:8322 axis11,91,197=>nominal control temperatures-39.75,20.25,99.75 C. Output remains gain144,128,113 applied to coarse speed; corrected speed axis may wrap. No direct RPM label inferred for downstream gain-adjusted byte.",
            "Complete throttle-position processing,187/187 instructions reached. Normalization uses divisor=floor(141*FFF3D4/256); raw FFF3D6<<15 divided and saturated65535. Zero divisor clears8492 but retains raw word as input to filter. Native17F0E weight48->8496; subtract highbyte9802 from filtered highbyte, clamp0=>848E. State/history and replacement branches tested; physical angle and full adaptation sources remain open. Old pedal-based alias retained only for provenance.",
            "Zero-divisor path in182C8 must not be modeled as zero filter input:8492 is cleared while D2 retains raw sensor. The normal branch later filters D2. Exact reference range exhaustively swept with other inputs fixed; arbitrary joint states not exhaustive.",
            "Internal relative throttle-position byte from182C8, not diagnostic percentage or physical angle. Ordinary=max(0,highbyte8496-highbyte9802); fault branch255. Inputs to9058,912C,8FF0 retain internal units. Diagnostic byte is848F with separate rounded/clipped355/256 conversion. Earlier raw-source uncertainty is narrowed by complete native producer checks.",
            "Exact diagnostic conversion of relative D3.byte: x->5x;5x<<3+5x=45x;45x<<3-5x=355x. Add128,ASR8,cap254=>848F. The independent model initially used315; native comparison rejected it and corrected factor355 passes. No tuning change or ROM edit.",
            "Ordinary min(254,(355*848E+128)>>8); replacement255. Analog response selector3 offset0x30 uses this byte. BEST2 STATUS_DKP_WINKEL literal0,393701,offset0,unit%. BEST2 inspected, not VM-executed.255 is replacement context, not ordinary full throttle. At internal183 output254; higher ordinary inputs saturate.",
            "State from182C8: ordinary guard8594.bits5/6=>2; relative>=849A=>4; old bit1 plus relative<8499-1=>1; old bit0 plus relative>=8499=>2; old bit2 plus relative<849A-1=>2; otherwise retain. Threshold-minus-one is signed, not byte wrap. Replacement uses separate airflow/load/speed thresholds. State consumers and complete semantic names remain follow-up.",
            "Positive raw-sensor difference from182C8: clamp((rawFFF3D6-old849E) ASR7,0,255). Then849E=old849C,849C=raw. Replacement writes0 and retains both history words. No derivative per second without cadence evidence.",
            "Intake diagnostic serialization:8320 word copied into selector3 response bytes7/8, exhaustive65536 word values checked. BEST2 STATUS_AN_LUFTTEMPERATUR reads these offsets and converts word*0.0029297-48 Grad C. This is not the filtered/substituted8322 byte.",
            "Throttle diagnostic serialization:848F byte into selector3 response offset0x30, checked with all byte values in65536 response tests. STATUS_DKP_WINKEL applies literal0,393701 and percent unit. Does not serialize848E directly. Unrelated query1E8F6 substituted only for response-builder test."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/intake-throttle-signals.md; native-intake-throttle.json; intake-throttle-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_INTAKE_THROTTLE_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
