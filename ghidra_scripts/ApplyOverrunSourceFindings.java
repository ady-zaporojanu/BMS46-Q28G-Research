// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOverrunSourceFindings extends GhidraScript {
    final String MARK="[BMWLAB_OVERRUN_SOURCES_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1cd5e,0x1cdcc,0x1cdf0};
        String[] oldNames={"PROVISIONAL_CAL_CONSUMER_01CD5E","set_RPM_Limiter","set_Engine_Limiter"};
        String[] names={"Fuel_LoadOverrunAndSpeedThresholds","Fuel_InitializeOverrunState","Fuel_SelectRpmLimitAndMonitorVehicleSpeed"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1cd5e,0x1cdcc,0x1cdf0,0xa40e,0xa420,0xa432,0xa444,0xa456,0xa47a,0xa468,0x33634,0x20e54,0xff8594,0x33760,0x337fc,0xff84ea};
        String[] notes={
            "Complete original seven-curve loader,30instructions; real15A42. All65536 selectedrawinput pairs plus3000randomstates checked. LoadsA40E,A420,A432,A444,A456,A47A,A468; computes84F2=max(0,8422-84E2). No helper substitutes. Inputs/units raw; these are thresholds/delays, not AFRmaps. Calledat10CC8; period not assigned.",
            "Selective initializer5instructions:84E8=64,84EA=ROMA3AD(157),clear84ED.bit5,84F5=150. Doesnot itself clearwholeblock or84E5.bit7. FivewholeRAMfillpatterns preserveallother nonstackbytes. Callerinit_Vehicle1070E; surroundingstartup effects separate.",
            "Complete59instruction selector/monitor. Qualifiedraw8334>113,!84E5.bit2,837C>95: speed832D<10 increments84F3 to70 andrequests254CE(1F,8,1); opposite branch increments84F4 andconditionallyrequests(1F,0,1). Final84EA priority:96A8.bit3 AND8276.bit0=>100; else96A4.bit31=>ROMA3B0(140); elseA3AD(157). DTCstorage substituted. Rawthresholds, no newRPMconversion.",
            "Nativeverified curve8334->84DE. X25,63,100,125;values11,13,17,18. Overrun loadentrythreshold; releaseuses min(255,value+15). Physicalinputscale not establishedhere. Real15A42 via1CD5E.",
            "Nativeverified curve8316->84DC. X24,80,104,171;values100,45,40,28. Base loweroverrun threshold; conditional84DD addition and255clamp occur in1C80A. Rawaxis/values only.",
            "Nativeverified curve8358->84DD. X10,16,32,56;values0,3,7,15. Added to84DC onlywhen8359==FF in1C80A; not unconditional. Physical8358/8359 interpretation remainsfollowup.",
            "Nativeverified curve8316->84DF. X64,78,98,171;values9,8,6,5. Copiedto84E6 onoverrunentry. Counts updatedconditionally; no direct milliseconds conversion established.",
            "Nativeverified curve8334->84E2. X30,50,75,125;values9,24,27,16.1CD5E writes84F2=max(0,8422-84E2); subtractionzero-clamped, notwrapped.",
            "Nativeverified curve8374->84E4. X26,102;bothvalues98 in canonicalROM.1C80A selects84E4 orzero for84EF in itsVMAXstate logic. Not a fuelquantitymap.",
            "Nativeverified curve8334->84E3. X25,100,133,156;values176,176,142,125. Rawloadqualification threshold inintermediate VMAXband. Originalcurve lookup verified.",
            "Full145instruction ASCreceivehandler validated withpacket32ED2 anddiagnostic259EE/254CE boundaries. All262144 mode/byte3/byte4 combinations checked. Convertedvaluesfloor(130*(byte+1)/256). Acceptedmode10 sets8594.bit5; modes00/01 clearit. Invalidmode requests1B,8,1 andretainsprior inhibit/values; some earlierstatewrites alreadyoccur. No CANhardwarevalidation.",
            "Full76instruction intervention routine, no helperstubs.96A4.bits26/27 set85C8.bit6; clear8594.bit5 ONLYif85C7==0, otherwise retain. Valuebounds from859B/85C6/88EA, then85C7floor ifbit5active, output8598. Activationtests ROM000085CA(1), NOT RAMFF85CA. Sourceflags mayretainotherbits onearlyreturns.",
            "BIT5 producerchain now nativelychecked: acceptedASCpayloadbyte0.bit1->85C8.bit1->8594.bit5. Receiver rejects mode/valuecombination withoutclearingoldbit;96A4.bit26 canbypassupdates. Missingmessage clearingdepends ondiagnosticreturn;20E54 faultpathclears onlywhen85C7zero.1C80A usesbit5 toblockentry/forceexit. Softwarestate, not tractionhardwaremeasurement.",
            "RejectedASCpayload sets85C8.bit4,requests254CE(1B,8,1),returnsbefore8594.bit5/859B/85C7updates. Comparisonuses scaledvalues, notrawpayloadbytes. Priorinhibit/valuesretained; packetstatebits0/1 and8734.bit7 mayalreadyhavechanged.",
            "Missing-message branch after254CE(1A,4or8,1): zeroD0b returnswithoutclearinginhibit; nonzero fallsinto clear8594.bit5/8734.bit7,set85C8.bit5,clearbit0. Othermissing paths clearwithoutthisquery. Bothstubreturnvalues tested; realpersistence/returnmeaning remainsoutsidefixture.",
            "Initialization157 fromA3AD; runtime1CDF0 selects100,140,157 with explicitpriority. Consumer1C80A comparesraw8334 anduses2-count releasehysteresis. Rawvalues are not independently proven physicalRPMhere."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/overrun-calibration-asc.md; native-overrun-sources.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OVERRUN_SOURCES_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
