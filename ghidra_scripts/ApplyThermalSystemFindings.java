// Annotate an existing Q28G SAP-links project; preserve firmware and prior analysis.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyThermalSystemFindings extends GhidraScript {
    private static final String MARK="[BMWLAB_THERMAL_SYSTEM_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Exact annotated Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] addresses={0x1786e,0x17ae2,0x17bb0,0x17f0e,0x17a10,0x24830,0x23bd2,0x81d4,0x107e4,0x28484,0x85d0,0x1eaea,0xff9805,0x1096e,0xff84a2};
        String[] notes={
            "Coolant input: ADC FFF3CC -> lookup150F2 -> diagnostic wordFF8314 -> filter17F0E gain5/256 -> filtered wordFF830A and controller byteFF8316. Nonzero DTC-helper return selects FF831C high byte if below139, otherwise ROM8553=207 (~107.25C). Helper return was explicitly stubbed in fault tests; not proof of instantaneous fault detection.",
            "Radiator outlet input: ADC FFF3D0 -> lookup15130 -> diagnostic wordFF8326 -> filter gain3/256 -> FF830E and control byteFF8328. This path continues lookup/filter even when the DTC helper returns nonzero; a separate fault flag influences fan request upstream of speed weighting.",
            "IAT input: ADC FFF3CE -> lookup15166 -> diagnostic wordFF8320 -> filter gain48/256 -> FF830C and control byteFF8322. Nonzero DTC-helper return substitutes ROM857A=132 (~51C) into filtered/control value. Diagnostic word and control value can differ.",
            "Native filter verified: arithmetic signed ((target-previous)*gain)>>8; if target differs and step truncates to zero, use +1/-1 toward target. Gain0 retains previous. Controller byte is high8 of filtered word. These gains do not establish seconds without scheduler/clock validation.",
            "Static coolant estimate initialization: valid own coolant uses bounded value below139; otherwise valid IAT or ROM8556=65. This initializer was inspected statically, not included as a complete native initialization test. Keep separate from tested runtime fault substitution.",
            "Native selector03 response builder: bytes5..6=FF8314,7..8=FF8320,44..45=FF8326,46=FF8818,47=FF8574. 256 cases used diagnostic words distinct from filtered/controller bytes. Reported sensor temperatures therefore do not necessarily equal controller inputs. Metadata: BMS46DS1 STATUS_KFK_TV and temperature/fan jobs; no jobs sent to hardware.",
            "Fan demand is speed-weighted after max of received level, outlet-temperature curve and optional fault request. Table81D4 uses FF832D: axes0,20,160,170; values205,255,255,0. FF96A4.bit23 fault request does not bypass this factor. Coupled unchanged thermal tasks tested at seven speeds with and without fault request; passive MMIO only.",
            "Speed influence on fan request: [0,20,160,170] -> [205,255,255,0]. Under identical held inputs, after320 coupled task calls speed70 gave command227;165 gave74;169/170/186 gave0. Thermostat target177 and heater demand100 stayed unchanged. Not physical RPM, airflow, instantaneous stop, or revision7510883 proof.",
            "Electrical feedback sample slice107E4..107F4: FF88CC &= (FF88CD | byte[FFFA19]); FF88CD=byte[FFFA19]. Adjacent low samples clear a sticky accumulator bit. Verified all65536 adjacent pairs and1024 previous-accumulator combinations. Pin/chip identity and external electrical polarity remain unverified.",
            "Electrical decoder gated by FF8A40.bit0. WORD ROM85D0=0068 enables collected-input processing through bit6. Inverted accumulator bit7 causes set_DTC(0F,8,1) and FF96BE.bit3 cache; external BMW fault73 means map-cooling actuation. Clears are activity-stamp/history/DTC-ack dependent. 8192 bounded combinations executed with DTC helper stubbed, not fault storage emulation.",
            "Read width matters: decoder28484 reads WORD85D0=0x0068, not just byte85D0=0. Word bit6 enables feedback sampling; word bit2 is clear in stock ROM. Avoid inferring feature-disabled from leading zero byte.",
            "Asserted thermostat PWM phase stamps FF88CE.bit3. Decoder28484 consumes this activity stamp in the healthy-clear path for DTC index0F/BMW73, alongside FF96BE.bit3 and FF961B.bit5. This electrical feedback path is distinct from thermal response adaptation.",
            "Detected A/C equipment byte is retained at offset0x61 in adaptation block FF97A4..FF984B. Native writer/CRC/discovery/restore tests preserve00,01,AA,AB; restored bit0 chooses thermal target197/177. Flash electrical operations stubbed. Other bits not thermal; adaptation reset clears whole byte.",
            "Scheduler bucket98 ticks calls coolant/IAT/outlet producers, fan demand23BD2 and electrical decoder28484. Separate buckets:108C2 fan output20;107FA thermostat output10;10AEA thermostat controller977. Tick counts are not independently verified milliseconds.",
            "Thermostat normal control tests entire engine-state byte for zero. Static writers include1BE88 starter OR bit0;1A44A low-RPM and1B8D4 output-reset paths can set0x10 when previous byte waszero;1BE92 also updates state. Do not simplify all writes to ignition on/off or claim complete engine-state hardware testing."
        };
        if(addresses.length!=notes.length)throw new IllegalStateException("Note count");
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/thermostat-vmax/thermal-system-map.md;88722 bounded cases/steps. Original ROM unchanged.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing thermal-system note at "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting thermal-system note");
        }
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Program changed");
        println("BMS46_THERMAL_SYSTEM_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
