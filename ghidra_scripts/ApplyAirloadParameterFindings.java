// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyAirloadParameterFindings extends GhidraScript {
    final String MARK="[BMWLAB_AIRLOAD_PARAMETERS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1d388,0x1d3e8,0x1cf5c};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01D388","handler_HFM2","handle_Lambda2"};
        String[] names={"AirLoad_RefreshCalibrationParameters","Airflow_CheckStoppedSensorPlausibility","AirLoad_UpdateMappedEstimate"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1d388,0x1d3e8,0x1cf5c,0x17e66,0x9048,0x8fce,0x910e,0x8f94,0x8f62,0x912c,0x9036,0x8fb8,0xff8378,0xff848e,0x10cf8,0x1d418};
        String[] notes={
            "Refreshes eight calibration outputs unconditionally, in order9048,8FCE,910E,8F94,8F62,912C,9036,8FB8. All21 instructions and all real lookups tested. Direct call10CF8 in task10C26. This is a refresh body, not proof of all startup initialization or real task period. Produces gains8391/92/93, filter weights838C/E, replacement loads8394/95 and cap8396.",
            "Stopped-sensor plausibility check,34/34 instructions tested: only speed8338==0, !83A0.bit2 and !8276.word.bit12. Raw836E<2240=>254CE(0x14,2,1), >63680=>(0x14,1,1), inclusive valid range plus9620.bit5=>(0x14,0,1). Sets/clears guard bit2 around check.254CE persistence substituted; arguments/temporary guard checked. Direct call10A88. Raw thresholds differ from averaged running thresholds10/3300.",
            "Former handle_Lambda2 name refined by native body evidence. Runs8FF0(8334,848E)->8379; ordinary path8379*8391 gain/128 with rounding and saturation->8385, then byte filter17E66 with ROM8FB6 weight10->8386. If96A4.bit19 or96A8.bit1, copy837C to both8385/8386, bypass filter. No direct lambda sensor input or lambda integrator here.38/38 instructions reached, no substituted calls. Direct call10856.",
            "Byte filter: weight0 holds. Otherwise step=signed16(low16((target-old)*weight+128)) ASR8; if step0 and unequal inputs take unit step toward target; byte(old+step). All65536 target/old pairs checked at canonical load-estimate weight10, plus zero hold.36/36 instructions reached, including both unit-step directions. Other weights are not newly validated.",
            "Byte curve8322->8391, raw X0,128,255; all Y128. Canonical gain is unity when1CF5C uses(estimate*gain+64)>>7. Does not establish physical scale of8322. Refreshed by1D388 with native15A42.",
            "3x4 gain table: inputs8322 and previous filtered/reconstructed airflow byte8378, output8392. Values126..132 used with divisor128 in1CFE8. Establishes feedback across calls, not instantaneous algebraic iteration.8378 can wrap or be retained; do not assign a globally monotonic kg/h axis.8322 units remain unverified. Real1557E tested on every byte pair.",
            "Byte curve8322->8393, raw X11,91,197 and Y144,128,113. Gain on coarse speed8334 before9058 lookup: byte((8334*gain+64)>>7); range113/128..144/128. Does not establish8322 physical units or a direct RPM axis after gain/wrap.",
            "Word curve8336->838C: raw X50,90,170,220,300,480; Y344,365,350,374,377,441.8336 nominal10 rpm/unit at prior tested speed-producer outputs, giving500..4800 rpm endpoints. Default1CFE8 filter coefficient with divisor4096. Every16-bit input tested using real15ABC. No millisecond time constant without task timing.",
            "Word curve8336->838E: raw X40,48,60,72,96,128,160,188,220,260; Y543,430,331,331,331,351,336,287,233,164. Nominal RPM axis400,480,600,720,960,1280,1600,1880,2200,2600. Alternative filter selected by8498.bit0, denominator4096. All16-bit inputs checked; flag source/meaning not fully decoded here.",
            "6x8 replacement-load table8334,848E->8394.8334 raw20,30,50,80,110,150 has conditional nominal RPM800,1200,2000,3200,4400,6000.848E raw3,13,41,51,64,92,194,253 remains without a verified angle/percentage scale.1CFE8 uses this byte when fault replacement selected and8498.bit0 clear. Every byte pair checked.",
            "Control-temperature curve8316->8395. X25,38,74,114 => nominal -29.25,-19.5,7.5,37.5 C using prior filtered/substituted temperature evidence. Y118,106,75,56 used as load byte when84A2!=0; diagnostic load factor3 gives354,318,225,168 mg/AS/Zylinder. Branch selector operating meaning remains separate.",
            "Speed curve8334->8396: X12,15,18,20,30,33; every Y255. After refresh, normal load-word cap8396<<4 is4080, packed max255 (diagnostic765 mg/AS/Zylinder). This canonical curve does not lower the cap with speed. Not an AFR or fuel-mass target.",
            "Upstream linkage established: used as second input of gain table8FCE to refresh8392. It is previous filtered/reconstructed flow packing from1CFE8; may be retained on replacement paths or wrap to byte. Feedback timing depends on tasks; no global instantaneous flow invariant.",
            "Direct writer18524 belongs to182C8 (inherited throttle-related name). Used as second raw axis in replacement912C and mapped estimate8FF0 as well as measured correction9058. Complete182C8 producer and physical scale remain follow-up; do not infer pedal percent or angle from inherited function name.",
            "Direct call to AirLoad_RefreshCalibrationParameters in task10C26; task previously calls speed producer1A5FE. This edge is static evidence only in this stage: no full task timing, scheduling or concurrent-state proof.",
            "Guard83A0.bit2 is set before stopped raw-sensor diagnosis and cleared at1D45E after optional254CE request. Native call recorder asserts bit2 is set when called. Persistence/debounce side effects remain stub boundary; skipped checks preserve original guard state."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/airload-parameter-sources.md; native-airload-parameters.json; native-load-estimate.json; airload-parameters-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_AIRLOAD_PARAMETERS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
