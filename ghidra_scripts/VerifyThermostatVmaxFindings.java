// Verify a saved/reimported follow-up project without changing analysis metadata.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.HexFormat;

public class VerifyThermostatVmaxFindings extends GhidraScript {
    public void run() throws Exception {
        byte[] rom=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),rom);
        String sha=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(rom));
        if(!sha.equals("d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d"))throw new IllegalStateException("ROM mismatch");
        long[] addresses={0x1f0ca,0x1ee0e,0x1ebb8,0x1e934,0x1eaea,0x1f0fa};
        String[] names={"thermostat_diagnostic_command_to_duty","thermostat_update_activation_requests","thermostat_select_coolant_target","thermostat_calculate_heater_duty","thermostat_write_software_pwm","thermostat_control_task"};
        for(int i=0;i<addresses.length;i++){
            var f=getFunctionAt(toAddr(addresses[i]));
            if(f==null||!f.getName().equals(names[i]))throw new IllegalStateException("Function mismatch");
            String comment=getPlateComment(toAddr(addresses[i]));
            if(comment==null||!comment.contains("[BMWLAB_THERMOSTAT_VMAX_20261118]"))throw new IllegalStateException("Missing comment");
        }
        if(!getFunctionAt(toAddr(0x1f0ca)).getBody().getMaxAddress().equals(toAddr(0x1f0f9)))throw new IllegalStateException("Callback boundary mismatch");
        if(getInstructionAt(toAddr(0x1f0e0))==null)throw new IllegalStateException("Missing native division instruction");
        int count=currentProgram.getFunctionManager().getFunctionCount();
        if(count!=757)throw new IllegalStateException("Unexpected function count for this follow-up snapshot");
        if(getScriptArgs().length==1){
            Path out=Paths.get(getScriptArgs()[0]);
            if(Files.exists(out))throw new IllegalStateException("Refuse report overwrite");
            Files.writeString(out,"{\n  \"status\": \"PASS\",\n  \"method\": \"Import saved packed follow-up into a fresh project and verify without mutation\",\n  \"rom_sha256\": \""+sha+"\",\n  \"function_count\": "+count+",\n  \"renamed_function_comments_checked\": 6,\n  \"callback_boundaries_verified\": true\n}\n");
        }
        println("BMS46_THERMOSTAT_VMAX_SAVED_PROJECT_VERIFIED");
    }
}
