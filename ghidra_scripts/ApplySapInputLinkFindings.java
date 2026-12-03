// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapInputLinkFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_INPUT_LINKS_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x17c92,0x17d42,0x2baa6,0x2c026,0x2d308,0x2d31e,0x2d24a,0x2d2be,0x1096e};
        String[] notes={
            "Both QADC source high bytes are copied to832A/832B. Integrated tests execute this whole producer then17D42 then SAP controller, with both channels, every high-byte input, low-byte endpoints, four prior filter words and three controller contexts. No DTC helper executes on these selected paths. Parent1096E also calls17CB4 before filtering; this complete parent is not executed here.",
            "SAP source832C is highbyte(filtered(max(832A,832B)<<8, old8310,48)), using original17F0E. It is history-dependent and not simply diagnostic battery byte832A. Only832A has the prior STATUS_UBATT scale0.0948V; applying that scale to the second source or combined ceiling is not a hardware calibration proof. All28 function instructions reached in the new integration tests.",
            "Exact instruction comparison is unsigned832C <=169 for continuation; values>=170 block normal start/re-entry or shut down an active normal session. Earlier prose saying ceiling170 was ambiguous:170 is the first disallowed byte. System-test dispatch branch bypasses these normal-operating checks; tested normal contexts must not be generalized to every mode.",
            "Normal start requires coarse RPM8334<145. Tested fallback producer1A5FE packs the same rounded byte as prior normal producer evidence: nominal40rpm per bin. Comparison145 first becomes true at diagnostic word36992 =5780rpm; active shutdown uses>145, first true at word37248 =5820rpm. Re-entry requires8334+5<145, with boundaryword35712 =5580rpm. These are software quantization boundaries, not measured engine intervention speeds.",
            "Coolant monitor condition8316>89 consumes the filtered/substituted CONTROL byte produced by1786E, not unfiltered diagnostic word8314. First eligible byte90 has nominal19.5degC. New native integrations run real sensor lookup/filter on selected valid sensor inputs, then original SAP monitor; fault/substitution paths remain supported by earlier separate evidence, not retested as integrated sessions.",
            "Intake monitor condition8322>51 consumes control byte from17BB0, not unfiltered diagnostic word8320. First eligible byte52 nominally -9degC; possible replacement132 nominal51degC belongs to prior producer analysis. New integrated valid-input tests use real15166 lookup and48-weight filter then monitor; physical sensor calibration and fault substitution are outside these selected sessions.",
            "Input851E is produced by front-lambda routine1D9CE: filter(low16(FFF2D8<<6), old851E,84), even with front-loop permission clear. New1024-register-value by7-history integrations run that real routine then monitor. Highbyte82..102 inclusive blocks sampling; outside this window samples can be accepted, and highbyte<80 qualifies. A filtered signal threshold, not an AFR target or proven voltage conversion.",
            "Load837C has prior directly serialized diagnostic scale3mg/AS/Zylinder. Monitor range is strictly>30 and<83, i.e. bytes31..82 / nominal93..246mg per intake stroke per cylinder. Producer1CFE8 may supply filtered or replacement load. Airflow word8372 has diagnostic scale0.2kg/h; constant reset threshold8956=4000 gives strict<800kg/h in that canonical state. These units are cross-reconciled from earlier evidence, not new physical measurements.",
            "Static call order places coolant1786E, intake17BB0, battery copy17C92, battery diagnosis17CB4 and filtered max17D42 before SAP controller2B9B6 at10A6A. New tests execute selected producer-consumer sequences, not this whole callback or intervening functions. Monitor2D142 belongs to separate callback10B60, so same-tick freshness/interrupt interleavings are not proved."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-input-links.md; q28g-input-links-native.json; q28g-input-links-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_INPUT_LINKS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
