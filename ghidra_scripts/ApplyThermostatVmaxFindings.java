// Apply bounded offline findings to a COPY of the canonical annotated Q28G program.
// Firmware bytes are checked before and after; only analysis metadata is changed.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.RefType;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.nio.file.*;

public class ApplyThermostatVmaxFindings extends GhidraScript {
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private static final String MARK="[BMWLAB_THERMOSTAT_VMAX_20261118]";
    private String romHash() throws Exception {
        byte[] rom=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),rom);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(rom));
    }
    private void note(long address,String text) throws Exception {
        String old=getPlateComment(toAddr(address));
        if(old==null)old="";
        if(!old.contains(MARK))setPlateComment(toAddr(address),old+(old.isEmpty()?"":"\n\n")+MARK+"\n"+text+
            "\nEvidence: research/thermostat-vmax; canonical Q28G hash; 40,128 bounded native M68020 cases. No physical actuator or timing validation.");
    }
    private void function(long address,String name,String text) throws Exception {
        Function f=getFunctionAt(toAddr(address));
        if(f==null)throw new IllegalStateException("Expected function at "+Long.toHexString(address));
        String prior=f.getName();
        if(!prior.equals(name))f.setName(name,SourceType.USER_DEFINED);
        note(address,"Code-derived role: "+text+"\nPrior baseline name: "+prior+". This is not an OEM symbol.");
    }
    private void label(long address,String name,String text) throws Exception {
        createLabel(toAddr(address),name,false);
        note(address,text);
    }
    public void run() throws Exception {
        if(!romHash().equals(SHA))throw new IllegalStateException("Exact canonical Q28G required");
        if(!currentProgram.getLanguageID().toString().equals("68000:BE:32:CPU32_STATUS_V2"))
            throw new IllegalStateException("Use the supplied CPU32_STATUS_V2 language");
        byte[] missing=new byte[48];currentProgram.getMemory().getBytes(toAddr(0x1f0ca),missing);
        if(!HexFormat.of().formatHex(missing).equals("7000102f000702800000ffff2200eb89d081e58890814c7c0800000000ff13c000ff855f0079008000ff885a70004e75"))
            throw new IllegalStateException("Actuator callback byte mismatch");
        if(getFunctionAt(toAddr(0x1f0ca))==null){
            if(!disassemble(toAddr(0x1f0ca)))throw new IllegalStateException("Could not disassemble callback");
            if(createFunction(toAddr(0x1f0ca),"thermostat_diagnostic_command_to_duty")==null)
                throw new IllegalStateException("Could not create callback function");
        }
        function(0x1f0ca,"thermostat_diagnostic_command_to_duty","DS2 actuator 0x4C callback. FF855F=floor(u8_command*100/255), FF885A|=0x0080, return 0. All 256 values and native dispatcher tested offline; PRG UI documents 0 or 255.");
        function(0x1ee0e,"thermostat_update_activation_requests","Speed request, IAT/outlet/high-coolant hysteresis, RPM-dependent throttle qualification, ambient inhibit and release counters. Speed >=186 sets bit1; speed <183 clears it. WOT-like pending/qualified bits5/6, 12 qualifying calls from zero.");
        function(0x1ebb8,"thermostat_select_coolant_target","If active, high-coolant bit chooses ROM8225. Otherwise any request bit chooses ROM8226 when FF9805.bit0=1 and ROM8227 when it is 0. Legacy XDF captions for these two flags are reversed.");
        function(0x1e934,"thermostat_calculate_heater_duty","Signed/clamped controller terms based on target-current coolant. Result FF855E is a software duty demand. Full controller arithmetic is not exhaustively modeled by the new suite.");
        function(0x1eaea,"thermostat_write_software_pwm","Select normal/diagnostic duty into FF8574. Increment FF855D through 1..100; set output shadow FF89A6.bit1 when phase <= duty and write FE60EF. Physical output polarity and scheduler frequency not established.");
        function(0x1f0fa,"thermostat_control_task","Calls activation requests, target selection, adaptive state, and duty calculation in order, then saves previous request state. Gated by FF8A40.bit0 and FF84A2==0.");
        note(0x1c80a,"Existing activate_RPM_limiter also contains the speed limiter at 1C838..1C936. A3B7=205; A3B8=A3B9=3. Strict boundaries matter: full intervention sets above 208 (raw209), clears below202 (raw201). At equality, state can be retained.");
        label(0x150a8,"thermostat_actuator_4c_record","Six-byte actuator table record: 4C 00 00 01 F0 CA; index10 from 1506C. Actual dispatcher 25106 reaches callback for ID4C.");
        currentProgram.getReferenceManager().addMemoryReference(toAddr(0x150aa),toAddr(0x1f0ca),RefType.DATA,SourceType.USER_DEFINED,0);
        label(0xff8574,"thermostat_reported_duty_percent","Read at 24A4E into response[47], consumed by BMS46DS1 STATUS_KFK_TV with identity percent scaling. May retain prior value when feature disabled even though output bit is cleared.");
        label(0xff855f,"thermostat_diagnostic_duty_percent","Diagnostic callback duty floor(command*100/255); normal output path clears this override value.");
        label(0xff8554,"thermostat_activation_flags","bit0 active, bit1 speed, bit2 IAT, bit3 outlet-temperature request, bit4 external ICL615 request, bit5 throttle pending, bit6 throttle qualified, bit7 delayed release.");
        label(0xff855c,"thermostat_coolant_target_raw","Selected target in the coolant byte domain. Normal conversion approximately raw*0.75-48 degC; no independent sensor calibration performed.");
        label(0x81f2,"thermostat_speed_request_threshold","Stock186, identity km/h domain. Set FF8554.bit1 for speed >=186; lower release <186-ROM81F3.");
        label(0x81f3,"thermostat_speed_request_hysteresis","Stock3: release below183, not at183. Shared request logic at1EE0E.");
        label(0x825c,"thermostat_throttle_qualification_calls","Stock12 qualifying calls, not proven seconds; pending bit can persist inside throttle hysteresis band.");
        label(0x8226,"thermostat_target_when_mode_bit_set","Stock177, about84.75 degC. Selected at1EC04 when FF9805.bit0=1. Baseline XDF says Bit0 Clear incorrectly.");
        label(0x8227,"thermostat_target_when_mode_bit_clear","Stock197, about99.75 degC. Selected at1EC0C when FF9805.bit0=0. Baseline XDF says Bit0 Set incorrectly.");
        label(0xa3b7,"vmax_speed_threshold_kmh","Stock205. This threshold is distinct from thermostat speed request186 at81F2.");
        label(0xa3b8,"vmax_upper_hysteresis_kmh","Stock3; hard intervention sets only when speed>208 under canonical thresholds.");
        label(0xa3b9,"vmax_lower_hysteresis_kmh","Stock3; clears both speed flags only when speed<202 under canonical thresholds.");
        if(!romHash().equals(SHA))throw new IllegalStateException("ROM unexpectedly changed");
        Function callback=getFunctionAt(toAddr(0x1f0ca));
        if(!callback.getBody().getMaxAddress().equals(toAddr(0x1f0f9)))throw new IllegalStateException("Callback body mismatch");
        println("BMS46_THERMOSTAT_VMAX_APPLIED functions="+currentProgram.getFunctionManager().getFunctionCount()+" ROM_UNCHANGED="+SHA);
        if(getScriptArgs().length==1){
            Path out=Paths.get(getScriptArgs()[0]);
            if(Files.exists(out))throw new IllegalStateException("Refuse report overwrite");
            Files.createDirectories(out.getParent());
            Files.writeString(out,"{\n  \"status\": \"PASS\",\n  \"rom_sha256\": \""+SHA+"\",\n  \"function_count\": "+currentProgram.getFunctionManager().getFunctionCount()+",\n  \"new_callback\": \"0001f0ca\",\n  \"callback_end\": \"0001f0f9\"\n}\n");
        }
    }
}
