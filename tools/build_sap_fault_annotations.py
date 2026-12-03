"""Cumulative Q28G fault publication/recovery notes, including a prior uncertainty correction."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_FAULT_RECOVERY_20261120_V1]'
NOTES={
 0x25996:'96A4/96A8/96AC are published fault-mask words, copied from committed96B0/96B4/96B8 at259AE because canonical85CF=1. Internal index23 maps96A8.bit3,24 mapsbit4,31/32 mapbits17/18. Tested99 copy patterns and2048 index24 assertion boundaries. With weight1,23/24 assert after5 qualifying evaluations and release after78/180 good evaluations in the selected state. These are evaluation counts, not time or external P-codes.',
 0x1a924:'Actual set_DTC(0x24,2,1) can synchronously commit and publish96A8.bit4 before this CH0 invocation reaches1A95E. Five original calls from pending0, or one frompending4, suffice under stock threshold5/increment1 and tested gates. Real set_DTC storage children execute. No IRQ, injected mask update or substituted callee is needed for the demonstrated later recovery path.',
 0x1a976:'CORRECTION to WATCHDOG_RELOAD note: second entry IS dynamically reachable without an asynchronous event. Its own earlier child1A924 can change96A8 from0 to10.432 CH0 gate cases and five sequences verify synchronous DTC commitment ->this entry ->full1BC48/1B8D4 ->8360=120. Existing bit3 or missing980C.bit7 can still prevent recovery. Earlier statement requiring an intervening IRQ/state event is superseded for this path.',
 0x1abfc:'Normal CH0 initializes the phase/reference marker980C.bit7 with980A=5F00 and9808=2300 after original1ACC6/1B3B8 reports coarse phase92..100 inclusive and qualifying flags.1920 cases vary phase0..119, faultbit3,833A.bit5, prior marker and8276.bit1. Synthetic stable capture registers, actual phase calculation; no mechanical-angle claim. This marker participates in recovery qualification.',
 0x2de02:'Complete2DD0C adaptation dispatcher clears980C only when first argument group mask hasbit6; restores9808=2300/980A=5F00 and other group state.512 first/second-mask combinations execute real child20648 where selected. Offline test only; not an instruction to reset vehicle adaptations. Full78-instruction dispatcher covered.',
 0x26e8a:'Complete DTC_clear_all26D3E tested offline with actual children; all154 instructions reached. Clears both published96A4/A8/AC and committed96B0/B4/B8 triples. Fault-mask release by ordinary set_DTC qualification is a different operation and can retain status/history bits. No ECU access or live DTC clear occurred.',
 0x2bd56:'Real set_DTC indices31/32 commit published96A8 bits17/18 after10 weight1 evaluations (threshold20,increment2). In tested normal SAP flags13, elapsed3100, temperatureword25600, first post-fault controller call reportsreason7 and commands pump0 then255, leaving parameter0/valve-shadowbit0 clear. Next call commands0 and leavesparameter1000/valvebit0 set. Preserve this software transient; do not claim immediate monotonic physical shutdown. Two integrated sessions; modeled TPU completion, no actuator measurement.'
}


def main():
    n=json.loads((ROOT/'research/secondary-air/q28g-fault-recovery-native.json').read_bytes())
    assert n['status']=='PASS' and n['total_cases']==5024 and n['total_calls']==5328 and n['call_stubs']==[]
    src=(ROOT/'ghidra_scripts/ApplySapWatchdogReloadFindings.java').read_text(encoding='utf-8')
    src=src.replace('ApplySapWatchdogReloadFindings','ApplySapFaultRecoveryFindings').replace('[BMWLAB_SAP_WATCHDOG_RELOAD_20261120_V1]',MARK)
    a,b=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:a]+'        long[] addresses={'+','.join(hex(ad) for ad in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(n) for n in NOTES.values())+'\n        };\n'+src[b:]
    src=src.replace('q28g-watchdog-reload','q28g-fault-recovery').replace('BMS46_SAP_WATCHDOG_RELOAD_','BMS46_SAP_FAULT_RECOVERY_')
    (ROOT/'ghidra_scripts/ApplySapFaultRecoveryFindings.java').write_bytes(src.encode('utf-8'))
    print('Generated',len(NOTES),'cumulative notes')


if __name__=='__main__':main()
