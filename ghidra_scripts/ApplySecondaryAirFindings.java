// Apply to a COPY of the thermostat/equipment annotated original Q28G.
// Annotations only: never modifies instructions or calibration. "verify" is read-only.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySecondaryAirFindings extends GhidraScript {
    private static final String MARK="[BMWLAB_SAP_RESEARCH_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private String hash() throws Exception {
        byte[] rom=new byte[262144];
        currentProgram.getMemory().getBytes(toAddr(0),rom);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(rom));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA))throw new IllegalStateException("Canonical Q28G required");
        if(!currentProgram.getLanguageID().toString().equals("68000:BE:32:CPU32_STATUS_V2"))throw new IllegalStateException("CPU32_STATUS_V2 required");
        if(getFunctionAt(toAddr(0x1f0ca))==null)throw new IllegalStateException("Prior annotated project required");
        boolean verify=getScriptArgs().length==1 && getScriptArgs()[0].equals("verify");
        long[] entries={0x190b6,0x25068,0x250ae,0x250cc,0x2b9b6,0x2c118,0x2c21a,0x2c29e,0x2c336,0x2d142,0x2d936};
        String[] names={"SAP_Pump_TPU14_Command","SAP_SystemTest_Start","SAP_SystemTest_Stop","SAP_SystemTest_ReadAndConsumeResult","SAP_AutomaticController","SAP_InitializeOffState","SAP_DiagnosticValveCommand","SAP_DiagnosticPumpCommand","SAP_UpdateFuelRamp","SAP_MonitorLambdaResponse","SAP_ResetMonitor"};
        for(int i=0;i<entries.length;i++){
            Function f=getFunctionAt(toAddr(entries[i]));
            if(f==null)throw new IllegalStateException("Missing function");
            if(verify){
                if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch "+names[i]);
            }else if(!f.getName().equals(names[i])){
                String old=getPlateComment(toAddr(entries[i]));
                setPlateComment(toAddr(entries[i]),(old==null?"":old+"\n\n")+"SAP research previous function name: "+f.getName()+". Renamed from native/PRG evidence; original bytes unchanged.");
                f.setName(names[i],SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x190b6,0x25068,0x250ae,0x250cc,0x2b9b6,0x2c118,0x2c21a,0x2c29e,0x2c336,0x2d142,0x2d936,
            0x85d4,0x85d7,0x98da,0x9904,0x992e,0x99da,0x99db,0x99dc,0x99dd,0x99df,0x99e0,0x99e2,
            0xff8254,0xff891c,0xff8926,0xff8928,0xff8931,0xff8932,0xff8934,0xff8936,0xff8952,0xff8953,0xff8954,0xff8958,0xff8959,
            0xff88b0,0xff88b1,0xff85ef,0x1c346,0x16452,0x2aa36,0x27cdc,0xaa15,0xaa16,0x313d8,0x2c400,0xaa17};
        String[] notes={
            "Pump output wrapper, NOT valve. TPU channel14; command0/255. May be blocked by FF8290.bit15. Hardware TPU behavior is not emulated in SAP tests.",
            "Start system test: shared ROM85D4.bit4 required (else1); FF88B0 must be nonzero (else4). Calls monitor reset and off initializer, sets FF8929=FF892A=1, FF88B0=0, returns0. PRG START_SYSTEMCHECK_SEK_LUFT.",
            "Stop system test clears FF8929/FF892A, sets FF88B0=5 and FF88B1=0. Does not immediately command physical outputs; controller observes cleared requests on its next serviced call.",
            "Copies FF88B0 -> response[3], FF88B1 -> response[4]. AFTER copying, terminal states6/7 become state5 with result0. Read is consuming, not idempotent. All256 state bytes tested.",
            "SAP pump AND valve state machine; normal start, valve delay, hysteresis, diagnostic handoff, test1200-call timeout, fault one-shot restart. Scheduled every98 PIT ticks. Flag bit6 is NOT an immediate pump-output measurement: pump command255 precedes delayed valve/bit6 activation.",
            "Off/state initializer, NOT activation: pump0, valve shadow bit0 set, flags bits0..6 clear, Q7 factor128, counters reset; loads seven calibration curves.",
            "Valve diagnostic callback: PRG STEUERN_SLV/START_SLV/STOP_SLV, selector74. 255 clears FF89A6.bit0 (on command),0 sets it. Writes FE60EF. Software polarity, not measured connector polarity.",
            "Pump diagnostic callback: PRG STEUERN_SLP/START_SEK_LUFT/STOP_SEK_LUFT, selector58. Calls190B6 with0/255. Previous valve name was incorrect. Both callbacks need AA15/AA16 nonzero; invalid byte args return2 after setting FF8926.bit7.",
            "Fuel ramp every20 PIT ticks. Requires FF8926 bits6 and3, excludes bit5. Step FF8932 is BYTE, despite older inferred word type. Neutral factor128. Bounded arithmetic tests; not engine fueling validation.",
            "Lambda-response SAP monitor every49 PIT ticks. Strict raw RPM10<r<28 and load30<l<83; coolant>89, IAT>51. 20 eligible settling calls, then up to200 samples;100 samples with lambda high byte<80 pass. Failure calls set_DTC(33hex,8,1); pass optionally(33hex,0,1). No persistent-DTC or hardware validation.",
            "Loads descriptor99E2 into FF8956 airflow threshold; clears settling/sample/lean counters FF8952/53/54, completion FF85EF.bit0, monitor state/reason FF8958/59.",
            "Bit4 shared by SAP controller/test/electrical diagnostics AND rear-lambda heater callback2A1D4/monitor28484. NOT a SAP-exclusive enable switch.",
            "SAP response-monitor gate. Zero does not disable pump command paths. Existing configuration-native-results provides counterexample.",
            "Coolant word -> FF891E maximum elapsed-engine-counter bound. Axis98E4, values98F4 (8 words). Counter FF8254 advances on eligible20-PIT-tick callback, not on each SAP98-tick callback.",
            "Coolant word -> FF8924 start delay. Start requires elapsed FF8254 strictly greater. Legacy Min RunTime caption is misleading; not minimum time ON.",
            "Coolant word -> FF8920 valve delay bound; stock all four values20. Native trajectory: pump on first,20 subsequent controller calls count delay; valve on at subsequent call21.",
            "CORRECTION: minimum RPM gate, exclusive (>10 raw). BHI2D29A. Prior XDF Max RPM description reversed; monitor is not impossible.",
            "CORRECTION: maximum RPM gate, exclusive (<28 raw). BCS2D2B4. Prior XDF Min RPM description reversed.",
            "CORRECTION: minimum load gate, exclusive (>30 raw). BHI2D2CE. Physical scaling not revalidated.",
            "CORRECTION: maximum load gate, exclusive (<83 raw). BCS2D2E8. Physical scaling not revalidated.",
            "CORRECTION: minimum IAT gate, exclusive (>51 raw). BHI2D32A, not maximum.",
            "CORRECTION: minimum coolant gate, exclusive (>89 raw). BHI2D314, not maximum.",
            "Monitor maximum airflow curve: FF8654 -> FF8956; stock four equal axis words8000 and four values4000. Monitor requires FF8372<FF8956. Do not present as standalone pump enable switch.",
            "Elapsed engine counter word; saturating increment108E8 in callback108C2 every20 PIT ticks when FF84A2==0. Physical seconds require verified clock.",
            "SAP fuel ramp accumulator WORD. Ramp step variables FF8931/FF8932 are BYTES. Conversion factor=((acc+128)>>8)+128 modulo256.",
            "SAP state byte, code roles: bit0 normal session/fuel multiplier gate; bit1 controller phase; bit2 downstream lambda/reporting state; bit3 fuel-ramp allowed; bit4 prestart latch; bit5 system-test; bit6 valve/monitor-active phase; bit7 diagnostic handoff. Not physical output feedback.",
            "SAP fuel multiplier byte, neutral0x80; consumer1C346 multiplies by this byte then shifts7 when state bit0 or5. Test mode sets0x9A. Pump-only changes can retain fuel effects.",
            "SAP fuel-ramp INCREASE BYTE from9996, not 16-bit quantity.",
            "SAP fuel-ramp DECREASE BYTE from99A8, confirmed move.b2C37E/2C38A; adjacent FF8933 does not affect decrement in tests.",
            "System-test call counter word: increments per98-PIT-tick SAP task;1200 successful on-calls then off on next call. Not milliseconds.",
            "Automatic controller reason byte1..14. Evaluated before state transitions; can describe previous state, and retained on some branches. Not fault code.",
            "Monitor settling counter byte, saturates255; sampling begins only when >ROM99DE=20. Invalid sensor-window conditions can reset this counter.",
            "Monitor sample count byte. Normal monitor requires <ROM99D9=200 on entry; increments after settling.",
            "Monitor qualifying lean-sample count byte. Increments when lambda word high byte<ROM99D0=80. >=ROM99D8=100 passes; not required to be consecutive.",
            "Monitor state bits: bit0 sampling; bit1 passed; bit2 failed. Completion clears bit0. Exported response offset28hex by313D8; consumed by check_Tests_Monitor2AA36.",
            "Monitor reason byte. Not DTC. Verified strict sensor windows; report complete-analysis.md lists reasons and earlier-priority/shadowed branches. Exported response offset29hex by313D8.",
            "System-test status byte:0 running/requested,5 stopped/not started,6 completed,7 timeout path. Read callback250CC consumes6/7 after returning them.",
            "System-test result byte,0 fail/not available,1 pass. Interpret only with status6; result is cleared when terminal result is consumed.",
            "Shared monitor completion byte. SAP uses bit0; other bits belong to other tests. Not sufficient by itself to claim all OBD readiness complete.",
            "SAP coupling: if FF8926.bit0 or bit5, fuel intermediate = intermediate*FF8928 >>7. Native instruction inventory verified; no engine/physical fueling test.",
            "SAP coupling: FF8926.bit6 selects extra ROM89F7<<4 term. Broader routine semantics and physical scaling not established by this SAP audit.",
            "Monitor-cycle coupling: FF85EF.bit0, prior FF85F0.bit0, FF8958.bit2 and FF9820 affect FF980E.bit3. This audit does not establish full OBD readiness/MIL drive-cycle behavior.",
            "Shared electrical-fault routine: gated by85D4.bit4, SAP valve internalDTC31hex and pump relay32hex. PRG external codes95hex/96hex via internal+64hex mapping. Separate from plausibility monitor internal33hex/external97hex.",
            "Also A9E4 + internal DTC31hex (valve). Callback gate checks nonzero. Not a clean SAP master switch.",
            "Also A9E4 + internal DTC32hex (pump relay). Callback gate checks nonzero. Not a clean SAP master switch.",
            "Response buffer atFF899C: offset28hex receives SAP monitor flags FF8958; offset29hex reason FF8959. This is not STATUS_DIGITAL response layout.",
            "Surprising stock cap branch verified: copies targetFF8930 to factorFF8928, subtracts now-equal target/factor bytes, shifts8, stores zero accumulator. Reachability from valid stock trajectories not proven; do not silently repair it.",
            "Canonical BIN value0. Shared DTC-enable entry A9E4+33hex: REAL set_DTC returns without changing application RAM for tested DTC33 types/prior states (1024 cases). Thus monitor can complete while plausibility DTC storage is suppressed. Does not disable pump or monitor. OEM originality/intent is not established."
        };
        if(addresses.length!=notes.length)throw new IllegalStateException("Note count mismatch");
        for(int i=0;i<addresses.length;i++){
            String old=getPlateComment(toAddr(addresses[i]));
            if(old==null)old="";
            if(verify){
                if(!old.contains(MARK)||!old.contains(notes[i]))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));
            }else{
                if(old.contains(MARK))old=old.substring(0,old.indexOf(MARK)).stripTrailing();
                setPlateComment(toAddr(addresses[i]),old+(old.isEmpty()?"":"\n\n")+MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/complete-analysis.md;4631 new bounded canonical-ROM native cases. ROM unchanged. Not flash-ready validation.");
            }
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        if(currentProgram.getFunctionManager().getFunctionCount()!=757)throw new IllegalStateException("Unexpected function count");
        println("BMS46_SAP_"+(verify?"VERIFIED":"APPLIED")+" names="+entries.length+" notes="+addresses.length+" ROM_UNCHANGED="+SHA);
    }
}
