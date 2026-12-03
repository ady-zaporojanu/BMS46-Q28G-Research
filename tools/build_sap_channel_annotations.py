"""Add cumulative Q28G channel-event recovery notes after native verification."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_CHANNEL_EVENTS_20261120_V1]'
NOTES={
 0x1b9e2:'Captures FFFF14 once in D4; subsequent dispatch/history use that snapshot high byte. If first18792(channel1) pending test is clear, clears live high byte; if second test becomes set, writes snapshot OR8100. Explicit modeled arrival at1BA04 with snapshot025A produces live835A but still dispatches02, not83. Static pending states and all256 input status bytes tested. Physical IRQ arrival not emulated.',
 0x1ba82:'Raw channel event84 chooses local repair only when835E.bit4 clear andbit7 set, independently of startup84A2. Local path preserves parameter high bytes, setsFFFF18.low=59 andFFFF1A.low=59 if oldlow<=60 else119, submits channel1 request1. Other flag combinations call complete1BC48 ->1B8D4 SAP reset. Event counter82CD saturates; speed8334>20/startup0 additionally increments9845 unless already255 and then sets82D9=255.',
 0x1bb40:'Raw event83 checks phase only when84A2!=0. Remainder r=FFFF18.low modulo30; q=FFFF54.high for canonical ROM14B36=3, selecting channel5. Accept inclusive q-2<=r<=q+3 in long arithmetic; outside calls complete1BC48 then set_DTC(24,8,1).2048 phase/reference cases verify modulo and both margins. No circular reference wrapping or physical angle inferred.82CC saturates;8276.bit4 set.',
 0x1bbd8:'Raw event82 skips complete recovery only for startup84A2!=0 AND835E.bit4 clear ANDbit7 set. Otherwise calls1BC48/1B8D4 then actual set_DTC(24,8,1). Event81 always calls complete recovery. Event counters82CB/82CA saturate. Five82 events through complete10DBC commit published96A8.bit4 on fifth evaluation in tested state; actual DTC children, no call stubs.',
 0x19668:'Complete CH2..5 handler1964E tested for channels2..5. Per-channel word8274+2*channel: low15 nonzero/highbitclear calls187AE; only8000 set calls1884C with829A period; bit0020 calls18766 to disable selected IRQ bit. Helpers execute original bodies.320 state/tick/gate combinations, selected word/period/IRQ effects checked separately from nested full-recovery changes.',
 0x196f0:'Recovery condition is equal sampled systemticks: actual11842 reads822C and compares against829C+4*(channel-2). If equal AND833B.bit7 clear, calls complete1BC48 ->1B8D4, clearing SAP accumulator/factor/phase while retaining8254. Stores sampledticks after recovery. Four two-event sequences demonstrate initial changedtick then duplicate-triggeredreset. This is not evidence of a long inactivity timeout or calibrated time duration.',
 0x10e42:'Whole10DBC nonzero/non-one event path now executed with real1B9C8 and recovery/DTC children. Selected paths of all six statically resolved1BC48 callers have cumulative executable evidence:1964E,1A820,1B3E6,1B636,1B7D6,1B9C8. This closes the remaining two direct caller links only; normal10DBC scheduling, complete10C26/10D8A IRQ progression, arbitrary interleavings and physical SAP behavior remain open.'
}


def main():
    n=json.loads((ROOT/'research/secondary-air/q28g-channel-events-native.json').read_bytes())
    assert n['status']=='PASS' and n['total_cases']==3826 and n['total_calls']==3834 and n['call_stubs']==[]
    for address in ('0001b9c8','0001964e'):
        row=next(r for r in n['coverage'] if r['function']==address)
        assert not row['missing']
    src=(ROOT/'ghidra_scripts/ApplySapFaultRecoveryFindings.java').read_text(encoding='utf-8')
    src=src.replace('ApplySapFaultRecoveryFindings','ApplySapChannelEventFindings').replace('[BMWLAB_SAP_FAULT_RECOVERY_20261120_V1]',MARK)
    a,b=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:a]+'        long[] addresses={'+','.join(hex(ad) for ad in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(n) for n in NOTES.values())+'\n        };\n'+src[b:]
    src=src.replace('q28g-fault-recovery','q28g-channel-events').replace('BMS46_SAP_FAULT_RECOVERY_','BMS46_SAP_CHANNEL_EVENTS_')
    (ROOT/'ghidra_scripts/ApplySapChannelEventFindings.java').write_bytes(src.encode('utf-8'))
    print('Generated',len(NOTES),'cumulative notes')


if __name__=='__main__':main()
