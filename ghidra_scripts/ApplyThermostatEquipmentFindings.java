// Apply to a COPY after ApplyThermostatVmaxFindings. Optional "verify" is read-only.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyThermostatEquipmentFindings extends GhidraScript {
    private static final String MARK="[BMWLAB_THERMOSTAT_EQUIPMENT_SCHEDULER_V1]";
    private String hash() throws Exception {
        byte[] rom=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),rom);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(rom));
    }
    public void run() throws Exception {
        String expected="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
        if(!hash().equals(expected))throw new IllegalStateException("Canonical Q28G required");
        if(!currentProgram.getLanguageID().toString().equals("68000:BE:32:CPU32_STATUS_V2"))throw new IllegalStateException("CPU32_STATUS_V2 required");
        if(getFunctionAt(toAddr(0x1f0ca))==null)throw new IllegalStateException("Apply prior thermostat findings first");
        long[] addresses={0xff9805,0x33da4,0x23ed0,0x24db0,0x2de58,0x1ebb8,0x8226,0x8227,0x105d8,0x10600,0x117cc,0x154d8,0x825c,0x1eaea};
        String[] notes={
            "Learned equipment byte: bit0 = detected A/C. Native response[7].bit7 -> BMS46DS1 STATUS_DIGITAL STAT_OV_B_KLIMA / STAT_KLIMA_VORHANDEN. Not instantaneous compressor state. Other bits are unrelated equipment.",
            "ICL615 message byte0.bit7 -> FF85D1.bit0. Fan-demand tail latches this into FF9805.bit0 when FF8A40.bit0 permits.",
            "Equipment latch: FF8A40.bit0 && FF85D1.bit0 -> FF9805 |= 1; otherwise retains learned state. This flag selects thermostat target.",
            "FF9805.bit0 -> response byte7.bit7. PRG local block starts at response3: BITS table local byte4 mask80 names A/C detected/present.",
            "Request D3.bit0 clears WHOLE learned equipment byte FF9805. Native branch tested offline; no adaptation reset sent to ECU.",
            "Resolved selector meaning: FF9805.bit0 = detected A/C equipment. With cooling request, set selects ROM8226=177 (~84.75 C), clear selects ROM8227=197 (~99.75 C). High-coolant override has precedence.",
            "Resolved: target when A/C equipment detected, FF9805.bit0 SET. Legacy XDF Bit0 Clear caption is reversed.",
            "Resolved: target without detected A/C, FF9805.bit0 CLEAR. Legacy XDF Bit0 Set caption is reversed.",
            "Periodic output callback107FA -> thermostat1EAEA. Descriptor repeat+6=10 ticks, phase+8=5. First enqueue15 then25,...; no measured physical frequency.",
            "Periodic control callback10AEA -> thermostat1F0FA. Repeat+6=977 ticks, phase+8=8. First enqueue985 then1962,2939. Control operating-state gates still apply.",
            "Native scheduler loop decrements12 slots once per invocation; enqueues on zero and reloads descriptor+6 for periodic bit1. 3000 ticks tested with enqueue and interrupt-mask helper substituted, not full dispatch emulation.",
            "PITR=8, modulus8, PTP=0. Absolute tick period depends on clock/MODCLK configuration. Family manual5.4.6; 1.024ms is ONLY conditional on PLL-enabled 4MHz reference, not measured.",
            "12 qualifying control updates. Follow-up resolves schedule to977 PIT ticks per update, not10 output ticks. Seconds remain conditional on hardware clock and dispatch/sample phase.",
            "Follow-up: output callback scheduled every10 PIT ticks;100 phases nominally1000 ticks if serviced. Physical frequency and pin polarity remain unmeasured. This refines earlier scheduler-frequency uncertainty."
        };
        boolean verify=getScriptArgs().length==1 && getScriptArgs()[0].equals("verify");
        for(int i=0;i<addresses.length;i++){
            String old=getPlateComment(toAddr(addresses[i]));
            if(old==null)old="";
            if(verify){
                if(!old.contains(MARK)||!old.contains(notes[i]))throw new IllegalStateException("Missing verified note at "+Long.toHexString(addresses[i]));
            }else if(!old.contains(MARK)){
                setPlateComment(toAddr(addresses[i]),old+(old.isEmpty()?"":"\n\n")+MARK+"\n"+notes[i]+"\nEvidence: research/thermostat-vmax/equipment-scheduler.md; 6588 additional bounded native cases. ROM unchanged.");
            }
        }
        if(!hash().equals(expected))throw new IllegalStateException("ROM changed");
        if(currentProgram.getFunctionManager().getFunctionCount()!=757)throw new IllegalStateException("Unexpected function count");
        println("BMS46_THERMOSTAT_EQUIPMENT_"+(verify?"VERIFIED":"APPLIED")+" notes="+addresses.length+" ROM_UNCHANGED="+expected);
    }
}
