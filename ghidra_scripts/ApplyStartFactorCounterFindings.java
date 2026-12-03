// Cumulative Q28G annotations only; preserves old names as aliases.
// @category BMS46.Research
import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import java.security.MessageDigest;
import java.util.HexFormat;

public class ApplyStartFactorCounterFindings extends GhidraScript {
    final String MARK="[BMWLAB_START_FACTOR_COUNTER_20261119_V1]";
    final String SHA="d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d";
    String hash() throws Exception {
        byte[] b=new byte[262144];currentProgram.getMemory().getBytes(toAddr(0),b);
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
    public void run() throws Exception {
        if(!hash().equals(SHA)||currentProgram.getFunctionManager().getFunctionCount()!=758)
            throw new IllegalStateException("Exact cumulative Q28G required");
        boolean verify=getScriptArgs().length==1&&getScriptArgs()[0].equals("verify");
        long[] entries={0x115a2,0x11602};
        String[] oldNames={"UNKNOWN_FUN_0115A2","get_00ff8270"};
        String[] names={"Scheduler_TickEventCounterAndSlots","Scheduler_ReadEventCounter"};
        for(int i=0;i<entries.length;i++){
            var f=getFunctionAt(toAddr(entries[i]));
            if(verify){if(!f.getName().equals(names[i]))throw new IllegalStateException("Name mismatch");}
            else if(!f.getName().equals(names[i])){
                if(!f.getName().equals(oldNames[i]))throw new IllegalStateException("Unexpected old name");
                f.setName(names[i],SourceType.USER_DEFINED);
                createLabel(toAddr(entries[i]),oldNames[i],false,SourceType.USER_DEFINED);
            }
        }
        long[] addresses={0xff84a4,0x1c36a,0x1c384,0x115a2,0x115c8,0xff8270,0x10dbc,0x10df8,0x10e24,0x1149c,0x11602,0x1bece};
        String[] notes={
            "Consumer1C384 establishes unsigned startup multiplier with denominator256: active-state path uses low32(base*word84A4)>>8.256 is unity. Producer1BE92 described earlier. This clarifies arithmetic units, not final injection-time units; low32 multiplication may wrap for synthetic extreme inputs. Entire factor-word domain tested at a fixed high upstream input.",
            "State-dependent factor selection:84A2 nonzero uses word84A4 and>>8; zero uses byte84B0 and>>7. Both paths share prior scaling: ((ROM938C*8382)>>7), thenlow32(*84CE)>>7. Canonical938C=128. Native scope is21 instructions1C346..1C38E only, stopping before1C390; remainder of this large routine is NOT newly native-validated.",
            "Zero-extend84A4 intoD0 before unsigned long multiply and logical>>8. No signed interpretation. Native checks cover all65536 factor values, mode selection and random arithmetic. Startup256 preserves upstream quantity; normal-state128 does the same. Final physical actuator calibration remains open.",
            "Event tick and4 timer slots: increment32-bit8270 unconditionally with wrap; each6-byte slot at8258 has descriptorlong and remainingword. Decrement nonzero remaining; on expiry queue descriptor through11300. Descriptor+5.bit1 reloads remaining fromdescriptor+6, else clears slot pointer.28/28 instructions reached; queue callback stubbed explicitly.",
            "Expired slot queues the descriptor, NOT immediate execution of its target. Native fixture records11300 calls and returns; descriptor metadata remains in RAM. Repeating reload0 leaves pointer intact but remaining0, so no automatic expiry on next tick. Other queue behavior outside this stage.",
            "32-bit event counter reset by1149C and incremented by115A2. Getter11602 feeds1BE92. Direct caller115A2 is CH1 handler10DBC at10E24 in mode0 with odd derived slot index. No constant second/millisecond scale established. Earlier elapsed wording denotes count progression only, not wall-clock time.",
            "42/42 handler instructions reached with memory-supplied capture words. HighbyteFFFF14 mode0 advances low phase by15 with one subtraction120 when>=120, storesFFFF10 capture in8348+2*derivedindex, and ticks115A2 only for odd index. Mode1 calls1BD1C; other nonzero modes call1B9C8; those two callbacks are stubs in tests. No TPU timing emulated.",
            "Exact index: repeatedly subtract15 from ORIGINAL lowbyte while >15, count subtractions k, thenindex=(k+7)&7. Strict > matters: low0 andlow15 both yield7. Native tests cover all256 lowbytes. Synthetic initialphase0 gives40ticks/64 calls; initialphase1 gives32ticks/64. Neither sequence is asserted to be real hardware cadence.",
            "115A2 called only on odd derived capture-slot index in CH1 mode0. 8270 therefore counts selected handler events, not every task invocation. Channel-to-rotation/time mapping and hardware updates to capture fields remain unverified.",
            "Original initializer clears8270 and all4 six-byte timer slots8258..826F.10/10 instructions reached with nonzero slot contents and counter boundary values. No elapsed-time calibration follows from initialization.",
            "Two-instruction getter returns RAMlong8270. Alias get_00ff8270 retained. Original getter executed in coupled CH1->event-counter->startup tests. Physical tick period is not established.",
            "Follow-up resolves counter source: original11602 reads event count8270 produced throughCH1/115A2. min255,(count>>1)>14 first holds atcount30. Coupled mode0 sequences trigger elapsed-reason statebit3 at30increments (call48 for initialphase0,call59 forphase1); these are synthetic event sequences, not seconds."
        };
        for(int i=0;i<addresses.length;i++){
            var unit=currentProgram.getListing().getCodeUnitContaining(toAddr(addresses[i]));
            var anchor=unit==null?toAddr(addresses[i]):unit.getMinAddress();
            String old=getPlateComment(anchor);if(old==null)old="";
            String note=MARK+"\n"+notes[i]+"\nEvidence: research/mixture/start-factor-event-counter.md; native-start-factor-counter.json; start-factor-counter-evidence.json.";
            if(verify){if(!old.contains(note))throw new IllegalStateException("Missing note "+Long.toHexString(addresses[i]));}
            else if(!old.contains(MARK))setPlateComment(anchor,old+(old.isEmpty()?"":"\n\n")+note);
            else if(!old.contains(note))throw new IllegalStateException("Conflicting note");
        }
        if(!hash().equals(SHA))throw new IllegalStateException("ROM changed");
        println("BMS46_START_FACTOR_COUNTER_"+(verify?"VERIFIED":"APPLIED")+" notes="+notes.length+" ROM_UNCHANGED="+SHA);
    }
}
