// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapRampReachabilityFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_RAMP_REACHABILITY_20261120_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x108da,0x2c1cc,0x2c3bc,0x2bd16,0x2bee4,0x2c3fe,0x2c408};
        String[] notes={
            "Elapsed8254 increments only when84A2==0, saturating at65535. Native tests execute this exact108DA..108EA slice with caller A3=FF8254, then original ramp2C336. Full108C2 and scheduler are not executed. A nonzero84A2 can leave the ramp counter frozen in this bounded model; physical feasibility and all84A2 writers remain unproved.",
            "Initializer clears ramp accumulator891C and sets factor8928=128 using original tables. New sampled native checks use1025 coherent temperature words, while arithmetic bounds enumerate all65536 words with8316=830A>>8. No calibration or RAM ramp-state injection is used in subsequent constructive witnesses.",
            "Normal ramp gate F<T usually stops growth long before the separate target-cap compare. With coherent stock initialization, only temperature highbytes90..108 have T>128. Under at most one ramp call per advancing elapsed value and no time reset, even allowing F=128 resets every tick bounds A at32000 forbyte90 or15000 forbytes91..108. Cap requires at least33792 or36352 respectively. This is a bounded argument, not global unreachability.",
            "This normal elapsed/electrical shutdown writes factor8928=128 without clearing accumulator891C. Distinguish from system-test cleanup and initialization, which clear the accumulator. New constructive witness uses the runtime-limit shutdown at2BEE4 instead; arbitrary electrical-fault trajectories are not claimed tested here.",
            "Normal runtime-limit shutdown resets factor8928=128 but retains891C. Synthetic832C cycling170 then0 runs the original controller off/re-entry bodies. With84A2=1 after a normal start, these transitions retain the accumulated ramp value while permitting renewed increases. Input producer timing and physical feasibility of this cycling remain unproved.",
            "Target-cap branch reached from real2C118 initialization in two synthetic sessions: word23209 givesT133/step32 and caps after1056 cycles atA33792; word25600 givesT143/step15 and caps after2424 cycles atA36360. Each cycle runs real controller inhibit/re-entry then frozen elapsed slice and ramp. No direct A/F/target/flags writes after init. Frozen-counter controls without cycling do not reach cap. This disproves a blanket dead-code claim, not proof of an on-car event.",
            "Here F has just been assigned T, so (T-F)<<8 writes zero to891C. Native cap witnesses confirm A=0 and F=T, followed by an unchanged next ramp call. Original ROM bytes remain unchanged; this annotation documents behavior and does not repair or recommend modifying it."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-ramp-reachability.md; q28g-ramp-reachability-native.json; q28g-ramp-reachability-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_RAMP_REACHABILITY_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
