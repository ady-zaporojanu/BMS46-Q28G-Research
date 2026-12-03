// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyOverrunTriggerFindings extends GhidraScript {
    final String MARK="[BMWLAB_OVERRUN_TRIGGER_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1c80a};
        String[] oldNames={"activate_RPM_limiter"};
        String[] names={"Fuel_UpdateSpeedRpmAndOverrunState"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1c80a,0x1cb08,0x1cb72,0xff84e5,0xff84e9,0xff84eb,0x1c8de,0x1c936,0x1863a,0x24bba,0x105e2,0x2b2c0};
        String[] notes={
            "Complete original body checked against independent model in92232 cases;280/286 instructions reached. Six excluded by unchanged calibration constants.1910E hardware helper is return-only boundary in full-domain tests;752 cases run its real quiescent path.1863A executes register writes in emulated RAM. Multiple roles: vehicle-speed limiting, engine-speed state and overrun-cut transitions. Oldactivate_RPM_limiter alias preserved.",
            "Overrun set predicate after threshold/state preparation: (raw837C<byte84DE OR8498.bit0) AND raw8334>computed84EB AND NOT8594.bit5 AND84ED.bit5. Onnewentry set84E5.bits7/1,clearbit5,load84E6=84DF,set8414.bit0/clear4,clear84ED.bits0/1,clear84EC. Existingactive state skipsrepeatentry actions. Verified under stated1910E boundary.",
            "Overrun clear predicate, evaluated only if set predicate false: raw8334<computed84E9 OR (NOT8498.bit0 AND raw837C>min(255,84DE+15)) OR8594.bit5. Otherwise retainbit7. Activeexit clears84E5.bits7/4 and84E7; may setreturnbit6 andextra threshold. Strict boundaries and branchpriority modeled.",
            "BIT7 IDENTIFIED: diagnostic software status Schubabschaltung (overrun fuel cut). Native24830 at24BBA maps it toresponsebyte3.bit5; BMS46DS1 BITS STAT_SCHUB mapslocalS4[0]&20, resultSTAT_SCHUBAB_EIN.1024 fullresponsecases. Not measured injectorcurrent. Distinctfrombit2 engine-speed limit state andbits6/4 transitionflags.",
            "Raw lower overrun threshold=min(255,byte84DC+(byte84DD if8359==FF else0)). Storedat1CA6C. Clearpredicate uses8334 strictlybelowthis. Calibration loader/physicalscale remainfollowup; not a new RPMcalibration recommendation.",
            "Raw activation threshold=min(255,computed84E9+ROMA3B1(8)+byte84EC). Storedbefore laterentry/exit extra-byte resets; changes to84EC later in call do not retroactively change84EB. Activationrequires8334 strictlygreater. Exitextra8 and laterextra12 from canonicalA3B2/A3B3 differences.",
            "Common VMAX bit2 branch can processdelay84F1 again after intermediate-speed branch processed it. Do not assume one decrement percall. StockA3B6=0 makes incrementblocks1C8D4/D6 and1C920/922 unreachable. Other unreachableclrs1CAAE/1CBFC require falseconstantrelations20<=8/16<=8. No ROMpatched toforcecoverage.",
            "Validation boundary:1910E high-speed/peripheral effects not validated by thisstage. Full-domain1C80A tests recordandreturn here;752 additionalcases runreal1910E quiescentpath8334<=187 and8276.bit13clear. Model includes caller RAMstate with thisexplicitboundary. Do not treat completecallerbodycoverage as fullECUvalidation.",
            "For1C80A channel13 arguments0/1, original helper changesFFFE1C bits26/27 withmask3<<26. Native execution andargcheck performed inemulatedRAM; physical TPU/injector behavior not modeled. Earlier notes remain stage-specific.",
            "Verified diagnostic identity: test84E5.bit7,OR20 intoresponsebyte3 at24BC4. Full24830 tested1024 cases. PRGSTATUS_DIGITAL extractsresponse3..7; BITS STAT_SCHUB byte0 mask/value20; storesS0[A] thenexportsSTAT_SCHUBAB_EIN (Schubabschaltung). PRGmapping staticchecked, not VMexecuted.",
            "Third lambda-related task: callback108C2,repeat20,initialphase3,firsttick23; directcall1C80Aat10902. Native3descriptor registration/queue/dispatch over2000ticks yields99trigger,199front,20secondary callbacks. Callbackbodies and107B0 substituted; no wall-clock/IRQ/backlogproof.",
            "Input84E5.bit7 now traced to software overrun fuel-cut status via fullproducerbody tests and diagnostic mapping. Previouslygenerictrigger wording is historical. Bias qualification uses thisstate; it is not proof of a physical injector signal. Distinct20-tick producer and98-tick secondarycallbacks."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/overrun-trigger.md; native-lambda-trigger.json; native-overrun-diagnostic.json; native-lambda-trigger-schedule.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_OVERRUN_TRIGGER_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
