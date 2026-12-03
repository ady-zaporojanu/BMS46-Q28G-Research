// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySapSystemTestFindings extends GhidraScript {
    final String MARK="[BMWLAB_SAP_SYSTEM_TEST_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x252da,0x2537c,0x2541e};
        String[] oldNames={"lookup_and_call_CallbackEntry5a","lookup_and_call_CallbackEntry5b","lookup_and_call_CallbackEntry5c"};
        String[] names={"SAP_DispatchSystemTestStart","SAP_DispatchSystemTestStop","SAP_DispatchSystemTestResult"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x252da,0x2537c,0x2541e,0x25068,0x250cc,0x2c118,0x2d936,0x25368,0x250ae};
        String[] notes={
            "Original dispatcher now runs real25068,2D936,2C118, eight table lookups and pump-off helper without call stubs. Selector02 record150D2. Unknown selector returns1 at response+3; eligibility failure returns4. Eligible calls refresh8858=30 before callback, including busy-state rejection. Response length89A0=1. Three unavailable start-return instructions excluded because canonical85D4.bit4 is set.",
            "Actual selector02 stop chain through250AE, record150D8. Response status at+3, length1. Stop clears8929/892A requests, sets88B0=5 and88B1=0, but does not call initializer or output helper. Native full-memory comparison preserves active pump parameters and valve shadow. Subsequent output shutdown requires controller execution, not proven by this request alone.",
            "Actual selector02 result chain through250CC, record150DE. Eligible response+3/+4 contain pre-read state/result; callback may then consume state6/7. Length2. Unknown selector returns1 and zero result; ineligible returns4 and zero result. All65536 state/result byte pairs tested, without claiming all states reachable in normal operation.",
            "With canonical feature gate,88B0==0 returns4 without initialization; any nonzero state runs monitor reset2D936 then off-state initialization2C118, finally requests892A=1,8929=1 and state88B0=0, returning0. This arms later controller work rather than directly starting pump output. Previous result88B1 is not cleared by this start path; state must qualify interpretation of that byte.",
            "Integrated read confirmation: state6 or7 returns old state/result then writes state5 and result0. A second read returns5/0.512 second-read checks cover both terminal states and every result byte. Other states preserve state/result. This is a state-changing acknowledgement, not a passive query.",
            "Initializer now executes real190B6 and actual byte/word interpolation in the start-request chain. Valve shadow bit0 set and portFE60EF written; pump-off parameter applied only if8290.bit15 clear.8926 retains onlybit7,8927.bit0 clears, factor8928=128 and8922/891C/8934 clear. Eight initializer/monitor descriptors verified independently by a numeric model; prior diagnostic override885A remains unchanged.",
            "Original monitor reset in integrated system-test start runs word descriptor99E2 then clears8953,8952,8954,8958,8959 and clears85EF.bit0. Canonical99E2 has four equal axis knots32768 and equal outputs4000; this is a degenerate constant table, not an ordered four-point curve. Start test varies coolant inputs; learned input8654 remains zero in this harness.",
            "Negative control starts at252DA with no modeled TPU acknowledgement: after2000 instructions execution waits at185CA, response status still pre-callCC,88B0 still5 and8929/892A both0. Initialization cleared request bytes before waiting; final start-request commit occurs only after initializer returns. This is not atomic rollback and does not establish physical timing.",
            "256 integrated sequences execute start attempt -> stop -> read. Stop returns0 and read gives5/0 for every initial state byte. No controller progression is inserted. A cleared request and stopped test-state do not establish physical pump-off completion."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-system-test-chain.md; q28g-system-test-native.json; q28g-system-test-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_SAP_SYSTEM_TEST_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
