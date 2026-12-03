// Q28G-only follow-up. Work on a copy; annotate original bytes; never patch ROM.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.Function;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplySecondaryAirQ28gLifecycle extends GhidraScript {
    private static final String MARK="[BMWLAB_SAP_Q28G_LIFECYCLE_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private static final String NAME="SAP_SharedMonitorSnapshot_UnreferencedCandidate";
    private String hash() throws Exception {
        byte[] data=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),data);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA))throw new IllegalStateException("Exact canonical Q28G required");
        if(!currentProgram.getLanguageID().toString().equals("68000:BE:32:CPU32_STATUS_V2"))throw new IllegalStateException("CPU32_STATUS_V2 required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        byte[] candidate=new byte[28];currentProgram.getMemory().getBytes(toAddr(0x2abcc),candidate);
        if(!HexFormat.of().formatHex(candidate).equals("423900ff891a13f900ff85eb00ff85ec13f900ff85ef00ff85f04e75"))throw new IllegalStateException("Candidate bytes differ");
        Function f=getFunctionAt(toAddr(0x2abcc));
        if(!verify&&f==null){
            if(!disassemble(toAddr(0x2abcc)))throw new IllegalStateException("Candidate disassembly failed");
            f=createFunction(toAddr(0x2abcc),NAME);
            if(f==null)throw new IllegalStateException("Candidate function creation failed");
            f.setBody(new AddressSet(toAddr(0x2abcc),toAddr(0x2abe7)));
        }
        if(f==null||!f.getName().equals(NAME)||f.getBody().getNumAddresses()!=28)throw new IllegalStateException("Candidate missing");
        long[] addresses={0x10550,0x10690,0x2f820,0x2e116,0x2eee8,0xff978e,0xff980e,0xff9820,
            0x282ba,0xff88b9,0x287a2,0xff88c2,0xff88c6,0x2c118,0x2c3fe,0x2abcc,
            0x1b8d4,0x2525c,0x287dc,0x214ea,0x21614,0x27d0c};
        String[] notes={
            "Native application-entry slice10550..1057C clears FF8000..FF98FC inclusive. This includes live SAP state, cached score and readiness before generic retained-record restoration. FF98FD..FF98FF not cleared by this slice. Isolated native boundary tests; not a complete reset/boot emulation.",
            "Startup order: get_checksums2E116 restores generic records before SAP_InitializeOffState2C118 and SAP_ResetMonitor2D936. SAP work RAM and retained diagnostic/history bytes therefore have different lifetimes.",
            "Generic retained block descriptors: FF95F0+1A, FF960C+196, FF97A4+A8, FF984C+18 (hex lengths). SAP scoreFF978E lies in second block; readinessFF980E and event countFF9820 in third. Live stateFF891C..FF8959 is outside all four.",
            "Native retained-record loader: real CRC1478A and copy loops tested with synthetic bank tables, including valid primary/secondary and invalid-primary fallback. SAP score/readiness restored indirectly via shared blocks. Bank discovery and unrelated identity decode substituted; real flash/power-cycle persistence not tested.",
            "Native writer source capture verifies diagnostic blockFF960C length196 and adaptation/history blockFF97A4 lengthA8 feed indirect programming callbackFF8A9A. Captured callback only; ROM unchanged. Record selection/setup substituted; headers, CRC and payload source selection native. Not physical flash validation.",
            "Persistence follow-up: score lies at offset182 in retained diagnostic blockFF960C..FF97A1. Native synthetic restore and writer-source capture confirmed. May report a previously retained test score; live completion is separately initialized.",
            "Persistence follow-up: readiness lies at offset6A in retained adaptation/history blockFF97A4..FF984B. Native synthetic restore and writer-source capture confirmed; invalid-record fallback can reset instead.",
            "Persistence follow-up: SAP event count lies at offset7C in retained adaptation/history blockFF97A4..FF984B. This establishes a software save/restore route, not guaranteed physical persistence or a count of real drive cycles.",
            "Electrical SAP decoder slice282BA..283C2: invert raw driver byteFF88B9. Valve field=(inverted>>4)&3; pump field=inverted&3. Field1 -> set_DTC type1, field2 -> type4, field3 -> type2; zero reports type0 only if matching change-history and prior status bit5 set. 4096 native combinations; DTC storage intercepted.",
            "Raw driver collection byte: SAP valve uses bits5:4 and pump bits1:0 after inversion in27CDC. This raw electrical report is distinct from software output status24830. Physical short/open labels require driver-format validation.",
            "Shared driver callback copies FF88C2 -> FF88C6, clearsFF88C2, copiesFF88C0 -> FF88C4 then setsFF88C0=000F; ORs FF8294 intoFF88C8 and clearsFF8294; advancesFF88CA by5 modulo256. All256 change-byte values tested.",
            "Output-change history, not a sensor. SAP valve uses bit0, pump bit1; initialize/stop/controller/override paths set these when changing output state. Callback287A2 consumes it intoFF88C6.",
            "Snapshot of output-change history from287A2. Electrical decoder uses bit0/bit1 with prior DTC statusbit5 to report type0 when the corresponding raw field is clear.",
            "Real table-helper tests cover all256 coolant-byte inputs with aligned word input. Neutral factor128, accumulator0, diagnostic handoffbit7 preserved. Canonical target <=143. Native ramp-up/down convergence tested separately with held eligible flags/windows.",
            "Cap branch previously observed in arbitrary synthetic state was NOT reached from any of256 tested canonical initializer profiles during isolated ramp-up/down. Factor reaches max(128,target), then stops rising; down phase returns128. This narrows reachability but is not proof across all interrupted/corrupt states.",
            "NEW UNREFERENCED CANDIDATE, not proven reachable:28 original bytes contain four valid instructions: clearFF891A; copyFF85EB->FF85EC; copyFF85EF->FF85F0; RTS.65536 input pairs execute these exact effects. No resolved caller or full32-bit pointer to this entry found in Q28G. Do not label it an active SAP reset entry point.",
            "Engine-speed/output reset also commands SAP off, retains only FF8926.bit7, restores factor128 and clearsFF8922/FF891C. Does not replace generic retained score/readiness handling. Prior RPM research/native tests remain applicable.",
            "Diagnostic timeout cleanup clears override wordFF885A (including SAP masks0400/0800) but has no direct call to SAP output190B6. Normal controller handoff follows on its later callback. Shared injector/other cleanup calls are not SAP-specific.",
            "Driver transaction native path confirmed: descriptorFF88DC uses settings151AA, transfer150E4, callback287A2. Idle queue launches immediately; busy queue has6 slots, full queue reportsFFFFFFFF and error flag. Real preparation/queue helpers tested; no peripheral hardware.",
            "For driver descriptor150E4, native setup sends8 source bytesABFF..AC06 as low-byte words into QSPI TX RAM, sets SPCR registersA020/8101/8700. This is generic SPI setup despite historical Rx name. Native test covers every receive byte value at each of8 slots.",
            "Driver completion path copies low bytes of8 QSPI receive words FFFD00..FFFD0F intoFF88B4..FF88BB, then invokes287A2 via descriptor callback. Tests invoke completion explicitly with synthetic register data; not a hardware IRQ or electrical-response validation.",
            "Predecoder native slice shifts collected status, includes carry fromFF88BA.bit15 intoFF88B6 dword, then adjusts each2-bit field: if priorFF88D8 field0 and current field1, set current to3. Saves adjusted dword as new history.256 field/old/new cases; electrical decoder sees this processed byte, not unchanged SPI data."
        };
        if(addresses.length!=notes.length)throw new IllegalStateException("Note count mismatch");
        for(int i=0;i<addresses.length;i++){
            // Ghidra attaches a PLATE comment to the containing data unit.
            // FF88B9 is inside the dword at FF88B6; read back that same anchor.
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            if(verify){if(!old.contains(MARK)||!old.contains(notes[i]))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+MARK+"\n"+notes[i]+"\nEvidence: research/secondary-air/q28g-lifecycle-analysis.md;77770 native cases/steps. Firmware unchanged.");
        }
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Unexpected program state");
        println("BMS46_SAP_Q28G_LIFECYCLE_"+(verify?"VERIFIED":"APPLIED")+" notes="+addresses.length+" functions=758 ROM_UNCHANGED="+SHA);
    }
}
