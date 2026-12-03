// Exact Q28G annotations only. Arguments: q28g-resolved-links.json [verify]
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import com.google.gson.JsonObject;
import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.Map;

public class ApplySecondaryAirQ28gLinks extends GhidraScript {
    private static final String MARK="[BMWLAB_SAP_Q28G_LINKS_20261119_V1]";
    private static final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    private String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    private void add(Map<Long,String> notes,long address,String text){
        notes.merge(address,text,(old,next)->old+"\n"+next);
    }
    public void run() throws Exception {
        String[] args=getScriptArgs();
        if(args.length<1||args.length>2)throw new IllegalArgumentException("q28g-resolved-links.json [verify]");
        boolean verify=args.length==2&&args[1].equals("verify");
        if(args.length==2&&!verify)throw new IllegalArgumentException("Unknown mode");
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Expected lifecycle-annotated canonical Q28G");
        JsonObject root=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject();
        if(!root.get("canonical_sha256").getAsString().equals(SHA))throw new IllegalStateException("Evidence ROM mismatch");
        Map<Long,String> notes=new LinkedHashMap<>();
        for(JsonElement e:root.getAsJsonArray("indirect_links")){
            JsonObject r=e.getAsJsonObject();
            long site=Long.parseLong(r.get("site").getAsString(),16);
            byte[] expected=HexFormat.of().parseHex(r.get("instruction_bytes").getAsString());
            byte[] actual=new byte[expected.length];currentProgram.getMemory().getBytes(toAddr(site),actual);
            if(!java.util.Arrays.equals(expected,actual))throw new IllegalStateException("Call bytes differ");
            add(notes,site,"Context-qualified indirect target "+r.get("target").getAsString()+
                "; evidence at "+r.get("evidence_address").getAsString()+": "+r.get("evidence_instruction").getAsString()+
                ". "+r.get("qualification").getAsString());
        }
        for(JsonElement e:root.getAsJsonArray("additional_context_edges")){
            JsonObject r=e.getAsJsonObject();
            add(notes,Long.parseLong(r.get("site").getAsString(),16),
                "Additional descriptor route "+r.get("descriptor").getAsString()+" -> "+r.get("target").getAsString()+
                ". "+r.get("qualification").getAsString());
        }
        add(notes,0x2e116,"FOLLOW-UP supersedes discovery-substitution limitation above: original canonical record discovery+CRC+restore executes with no hooks. Primary4D5C/secondary4AB0; SAP score/readiness/events=0/105/0. Complete diagnostic/adaptation payloads match. Synthetic NVM writer/restore cycles and recovery also run original selection/CRC/copy routines.");
        add(notes,0x2eee8,"FOLLOW-UP: three native writer/restore cycles with ONLY relocated electrical flash entryFF8000 substituted. In-memory NVM4000..7FFF changes; original file/code/calibrations unchanged. Program operation2 modeled as bitwise AND.17 interruption boundaries on second write preserve old state until commit. No erase/torn-word/hardware timing coverage.");
        add(notes,0x2e8c0,"Native discovery now exercised directly. Partial payload corruption allows per-block fallback: older diagnostic score can coexist with newer adaptation readiness/events, or vice versa. Do not assume all retained SAP bytes always come from the same generation.");
        add(notes,0x2f94c,"Relocates2EC bytes fromROM147BC toRAMFF8000 and stores destination inFF8A9A. This binds the18 indirect writer sites. Native tests execute relocation but intercept the electrical flash entry.");
        add(notes,0x2abcc,"Expanded Q28G audit: no full entry-pointer literal, no Ghidra reference into body, no matching aligned raw branch/DBcc/absolute-long-call/PC-relative-call-or-LEA/PEA encoding. Still no proof of dead code or active caller; arbitrary computed addresses remain outside scope.");
        add(notes,0x10d1c,"Application vector40 at10100 points here. Calls117CC then, at outermost interrupt exit,1138C dispatches queued callbacks. Static IRQ chain; CPU32 exception entry/RTE not covered by native scheduler test.");
        add(notes,0x117cc,"Native countdown->11300 enqueue->1138C dispatch tested for1000 service calls. Descriptors105E2/105EC/105F6/10600 yield periods20/49/98/977 ticks and callbacks108C2/10B60/1096E/10AEA.107B0 hardware housekeeping and callback bodies intercepted. Ticks not established milliseconds.");
        add(notes,0x1138c,"Priority queue dispatch loads descriptor callback via(A2)->A1 then(A1)->A1 before11418 JSR(A1). Four SAP-relevant periodic descriptors are context-qualified at the call site. Scheduler is shared, not exclusively SAP.");
        add(notes,0x215ee,"Application vector43 at1010C points here; SPI completion invokes21614. For transactionFF88DC its callback is287A2, linking collected driver bytes to later27CDC electrical-status processing. Physical driver identity and timing remain unverified.");
        add(notes,0xff978e,"Record-recovery nuance: diagnostic score can be restored from older diagnostic block while readiness/events come from newer adaptation block. Native corruption probes prove independent block fallback in tested paths.");
        add(notes,0xff980e,"Record-recovery nuance: readiness and event count share adaptation block; its fallback is independent of diagnostic score block. Native CRC/discovery/copy paths tested, physical flash not validated.");
        add(notes,0xff88b6,"Clarification of prior raw-byte wording: FF88B9 is part of this dword.27D0C preprocesses collected status by shifting and applying two-bit history adjustments before27CDC decodes it. Thus the decoder sees processed electrical status, not unchanged SPI receive bytes.");
        for(Map.Entry<Long,String> e:notes.entrySet()){
            String text=MARK+"\n"+e.getValue()+"\nEvidence: research/secondary-air/q28g-links-and-recovery.md. Exact Q28G; annotations only.";
            String old=getPlateComment(toAddr(e.getKey()));if(old==null)old="";
            if(verify){if(!old.contains(text))throw new IllegalStateException("Missing links note at "+Long.toHexString(e.getKey()));}
            else if(!old.contains(MARK))setPlateComment(toAddr(e.getKey()),old+(old.isEmpty()?"":"\n\n")+text);
            else if(!old.contains(text))throw new IllegalStateException("Existing links note differs");
        }
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)throw new IllegalStateException("Unexpected program mutation");
        println("BMS46_SAP_Q28G_LINKS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.size()+" ROM_UNCHANGED="+SHA);
    }
}
