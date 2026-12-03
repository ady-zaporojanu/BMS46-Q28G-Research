"""Add bounded SAP ramp reachability evidence to the cumulative Q28G program."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_RAMP_REACHABILITY_20261120_V1]'
NOTES={
    0x108da:'Elapsed8254 increments only when84A2==0, saturating at65535. Native tests execute this exact108DA..108EA slice with caller A3=FF8254, then original ramp2C336. Full108C2 and scheduler are not executed. A nonzero84A2 can leave the ramp counter frozen in this bounded model; physical feasibility and all84A2 writers remain unproved.',
    0x2c1cc:'Initializer clears ramp accumulator891C and sets factor8928=128 using original tables. New sampled native checks use1025 coherent temperature words, while arithmetic bounds enumerate all65536 words with8316=830A>>8. No calibration or RAM ramp-state injection is used in subsequent constructive witnesses.',
    0x2c3bc:'Normal ramp gate F<T usually stops growth long before the separate target-cap compare. With coherent stock initialization, only temperature highbytes90..108 have T>128. Under at most one ramp call per advancing elapsed value and no time reset, even allowing F=128 resets every tick bounds A at32000 forbyte90 or15000 forbytes91..108. Cap requires at least33792 or36352 respectively. This is a bounded argument, not global unreachability.',
    0x2bd16:'This normal elapsed/electrical shutdown writes factor8928=128 without clearing accumulator891C. Distinguish from system-test cleanup and initialization, which clear the accumulator. New constructive witness uses the runtime-limit shutdown at2BEE4 instead; arbitrary electrical-fault trajectories are not claimed tested here.',
    0x2bee4:'Normal runtime-limit shutdown resets factor8928=128 but retains891C. Synthetic832C cycling170 then0 runs the original controller off/re-entry bodies. With84A2=1 after a normal start, these transitions retain the accumulated ramp value while permitting renewed increases. Input producer timing and physical feasibility of this cycling remain unproved.',
    0x2c3fe:'Target-cap branch reached from real2C118 initialization in two synthetic sessions: word23209 givesT133/step32 and caps after1056 cycles atA33792; word25600 givesT143/step15 and caps after2424 cycles atA36360. Each cycle runs real controller inhibit/re-entry then frozen elapsed slice and ramp. No direct A/F/target/flags writes after init. Frozen-counter controls without cycling do not reach cap. This disproves a blanket dead-code claim, not proof of an on-car event.',
    0x2c408:'Here F has just been assigned T, so (T-F)<<8 writes zero to891C. Native cap witnesses confirm A=0 and F=T, followed by an unchanged next ramp call. Original ROM bytes remain unchanged; this annotation documents behavior and does not repair or recommend modifying it.'
}


def main():
    n=json.loads((ROOT/'research/secondary-air/q28g-ramp-reachability-native.json').read_bytes())
    assert n['status']=='PASS' and n['cap_hits']==2 and len(n['sessions'])==16
    assert n['arithmetic_words_checked']==65536 and n['call_stubs']==[]
    src=(ROOT/'ghidra_scripts/ApplySapInputLinkFindings.java').read_text(encoding='utf-8')
    src=src.replace('ApplySapInputLinkFindings','ApplySapRampReachabilityFindings').replace('[BMWLAB_SAP_INPUT_LINKS_20261120_V1]',MARK)
    a,b=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:a]+'        long[] addresses={'+','.join(hex(ad) for ad in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(n) for n in NOTES.values())+'\n        };\n'+src[b:]
    src=src.replace('q28g-input-links.md; q28g-input-links-native.json; q28g-input-links-evidence.json.','q28g-ramp-reachability.md; q28g-ramp-reachability-native.json; q28g-ramp-reachability-evidence.json.')
    src=src.replace('BMS46_SAP_INPUT_LINKS_','BMS46_SAP_RAMP_REACHABILITY_')
    (ROOT/'ghidra_scripts/ApplySapRampReachabilityFindings.java').write_bytes(src.encode('utf-8'))
    print('Generated',len(NOTES),'cumulative comments')


if __name__=='__main__':main()
