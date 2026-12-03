// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyRpmSignalFindings extends GhidraScript {
    final String MARK="[BMWLAB_RPM_SIGNALS_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x1a44a,0x1a5fe};
        String[] oldNames={"handle_Engine_RPM","calculate_Engine_RPM"};
        String[] names={"EngineSpeed_UpdateFilteredAndDelta","EngineSpeed_UpdateFromFallbackCapture"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0x1a44a,0x1a5fe,0x11842,0xff8334,0xff8336,0xff8338,0xff8358,0xff8359,0x1a5b2,0xa40e,0xa456,0xa468,0xa432,0xff84ea,0x24864,0x1b8f8};
        String[] notes={
            "Full 131-instruction producer checked against independent whole-RAM model. Real helper 11842 reads timestamp FF822C; capture hardware is supplied RAM. Uses two capture-ring words, alternate period paths on overflow, reciprocal, then two-sample average with previous unfiltered FF835A. Produces filtered FF8338/FF835C, packed FF8336/FF8334 and signed change FF8358/FF8359. Direct callers 10B84 and 1B5C4; no sample period assigned.",
            "Full 56-instruction fallback producer checked without helper substitutions, including all 65536 capture-counter inputs. FF8276.bit5 gates updates; bit2 selects zero. Otherwise use word(FFFFFC*8), with 16-bit wrap; <=97 yields 65535, else integer 0x619000/period. Writes FF835A/FF8338 and packed outputs; resets eight ring words to FFFF. Does NOT refresh FF8358/FF8359/FF835C. Callers 10C62 and 1AB2E.",
            "Original helper executed in RPM producer tests: returns long FF822C. Supplied timestamp RAM, not a modeled hardware clock or proof of tick duration.",
            "RPM coarse byte at tested producer outputs. If speed word w<65408, byte=(w+128)>>8; otherwise byte=w>>8 to avoid wrap. Diagnostic FF8338 scale is 0.15625 rpm/word unit, therefore nominal coarse factor40 rpm. Rounding means byte*40 is not exactly diagnostic RPM. Other overlapping writers exist; no global every-instruction invariant claimed.",
            "Packed speed word at outputs of 1A44A/1A5FE: (w+32)>>6 when w<65408, else w>>6. Nominal 10 rpm/unit follows from diagnostic word factor0.15625; preserve rounding and upper guard.",
            "Diagnostic engine speed word: 24864 serializes big-endian response bytes3/4 for selector3. Local BMS46DS1 STATUS_MOTORDREHZAHL multiplies unsigned word by0.15625, offset0, unit1/min. Original analog builder verified for all65536 values; unrelated1E8F6 query stubbed. BEST/2 mapping inspected, not VM-executed. Interrupt/overlapping writers are separate scope.",
            "Signed speed-change magnitude from 1A44A. d=clamp((new_filtered>>2)-(previous_FF835C>>2),-254,255). Nonnegative: magnitude=d, sign FF8359=1. Negative: magnitude=-d-1, sign=255. Thus -1 gives magnitude0, -254 gives253. Not rpm/s; sample interval unverified. Fallback1A5FE retains this value.",
            "Sign tag paired with FF8358: 1 for nonnegative quarter-word difference, 255 for negative. 1C80A only applies A432/FF84DD when tag255. Fallback1A5FE leaves tag untouched; do not assume it describes the current fallback speed sample.",
            "Negative change uses low-byte ADDQ1 followed by NEG: magnitude=-d-1, not abs(d). Lower clamp is -254; encoded maximum negative magnitude253. Native boundary tests include -1, zero and saturation.",
            "Input FF8334 now linked to diagnostic RPM via tested producers. Raw X25,63,100,125 gives nominal RPM1000,2520,4000,5000. This establishes input-axis scale only; output load thresholds remain raw. Preserve coarse rounding.",
            "Input FF8334 raw X30,50,75,125 gives nominal RPM1200,2000,3000,5000. Output values9,24,27,16 remain raw; the loader subtracts them from FF8422 with zero clamp. No output physical unit established.",
            "Input FF8334 raw X25,100,133,156 gives nominal RPM1000,4000,5320,6240. Output load-qualification values remain raw. Scale follows diagnostic word0.15625 and packed coarse byte, not guessed axis spacing.",
            "Input FF8358 is magnitude of signed filtered-speed change, with separate sign FF8359. In the negative branch selected by1C80A, X10,16,32,56 corresponds to quarter-word differences -11,-17,-33,-57. Each quarter-word bin is nominal0.625 rpm, but truncation precedes subtraction. No established rpm/s time base.",
            "Update to earlier raw-only note: thresholds100,140,157 have nominal RPM4000,5600,6280. Because FF8334 rounds, comparison byte>=threshold first holds at speed words25472,35712,40064, diagnostic RPM3980,5580,6260, at the tested producer outputs. These are software boundaries, not measured intervention speeds.",
            "Original diagnostic response builder copies unsigned FF8338 into bytes3/4. Full selector3 builder checked over65536 words; response length field46 hex. BEST/2 request12050B03 decodes word with multiplier0.15625 and unit1/min.",
            "Static reset-block evidence: clears FF8336, FF8334, FF8338, FF8358, FF835A, FF835C at1B8F8..1B916. These instructions do not clear FF8359. Whole containing reset routine not natively validated in this stage."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/rpm-signal-scaling.md; native-rpm-signals.json; rpm-signal-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_RPM_SIGNALS_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
