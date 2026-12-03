"""Append SAP counter/start-state lifecycle evidence to cumulative Q28G analysis."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_COUNTER_LIFECYCLE_20261120_V1]'
NOTES={
 0x10576:'Boot clear10550..1057C coversFF8000..FF98FC inclusive, clearing elapsed8254, startup-state84A2 and SAP accumulator891C together. Four filled-range native checks verify every cleared byte and adjacent guards. This is distinct from runtime reset1B8D4, which retains8254. Explicit-reference inventory is not a proof over all bootloader/debugger or computed aliases.',
 0x108da:'Counter freeze is coupled to multi-bit engine-start state84A2, not an independent SAP switch. New4096 original1BE92-to-counter checks span all temperature bytes, two startup states, event-count boundaries and speed boundaries. The original five-instruction elapsed slice is run with callerA3 supplied; full108C2 is not executed.',
 0x1a550:'Writer enters startup-state10hex only when prior84A2==0 and unsigned raw speedD4>>8 <=ROM8BC7(1). The comparison precedes speed smoothing/rounding. Real1A44A with synthetic overflow captureFFFFFC=5000 produces raw159, coarse8334=1 and state10; original1BE92 then producesstate12hex. No direct state injection is needed for these selected low-speed witnesses, but real capture timing remains unproved.',
 0x1c048:'For stock temperature bytes90 and100, exit curve8C0C is19. At coarse speed20, real1BE92 clears injected state1, permits8254 progression, and prevents the prior frozen-counter cap witness. At synthetic coarse speed1, low-speed-produced state10 becomes12hex and remains nonzero. Six integrated sessions distinguish producer-cleared freeze, low-speed freeze and subsequent runtime reset; not complete callback scheduling.',
 0x1b8d4:'Complete original55-instruction reset body now runs with real1F2E8 and190B6 helpers, with only TPU completion modeled. Across240 seeded state/accumulator/factor/counter cases it zeroes speed, sets8276.bit6, keeps nonzero84A2 or sets10hex, switches SAP outputs off, clears8926 bits0..6, setsF128 and clears891C. Elapsed8254 is retained. Static calls occur at193A6 in1929C and1BD10 in1BC48; their full dispatch timing is not tested here.',
 0x1b9b4:'This accumulator clear invalidates an assumption of merely freezing time while preserving a running SAP ramp. In two producer-driven low-speed sessions, inserting real1B8D4 blocks subsequent growth and cap even with continuing synthetic832C off/re-entry requests. Without this reset, two selected low-speed sessions still reach cap. Whether and when real upstream dispatch takes this reset remains open.',
 0x10c68:'Actual task context calls1B7D6 and fallback speed1A5FE before guarded1BE92; it may call1A0D6 and then guarded1BE92 again. New integration calls selected state/speed/reset routines, not these complete parents. Therefore a reachable sequence in the bounded harness is not yet a physically reachable engine sequence; next reconcile1BC48 dispatch and preceding task side effects.'
}


def main():
    n=json.loads((ROOT/'research/secondary-air/q28g-counter-lifecycle-native.json').read_bytes())
    assert n['status']=='PASS' and n['total_cases']==4356 and n['total_calls']==98674 and n['call_stubs']==[]
    src=(ROOT/'ghidra_scripts/ApplySapRampReachabilityFindings.java').read_text(encoding='utf-8')
    src=src.replace('ApplySapRampReachabilityFindings','ApplySapCounterLifecycleFindings').replace('[BMWLAB_SAP_RAMP_REACHABILITY_20261120_V1]',MARK)
    a,b=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:a]+'        long[] addresses={'+','.join(hex(ad) for ad in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(n) for n in NOTES.values())+'\n        };\n'+src[b:]
    src=src.replace('q28g-ramp-reachability','q28g-counter-lifecycle').replace('BMS46_SAP_RAMP_REACHABILITY_','BMS46_SAP_COUNTER_LIFECYCLE_')
    (ROOT/'ghidra_scripts/ApplySapCounterLifecycleFindings.java').write_bytes(src.encode('utf-8'))
    print('Generated',len(NOTES),'cumulative comments')


if __name__=='__main__':main()
