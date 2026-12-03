"""Append evidence for complete SAP-related reset dispatch, preserving earlier work."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='[BMWLAB_SAP_RESET_DISPATCH_20261120_V1]'
NOTES={
 0x18674:'Original reader returns the selected channel two-bit priority field fromFFFE1C. Dispatcher1B7D6 tests zero versus nonzero. This is configuration/priority evidence, not a physical sensor-status or request-completion measurement. Whole18-instruction reader runs with both dispatcher channel arguments0/1.',
 0x1b7d6:'Complete63-instruction dispatcher now executes with real selected children in3072 cases. For8682.bit7 set, local setup occurs only when8A40.bit0 is set and channel priority is0. For8682.bit7 clear and priority nonzero,980D.bit7 selects complete recovery1BC48 versus local setup. CheckCH1 first, thenCH0 using state after the first child; do not assume independent entry-state decisions.',
 0x1b874:'Final dispatcher path requires8276.bit5 and833B.bit7 clear. FFFF13==0 clears8276 bits6/2 then calls actual1B8B2; nonzeroFFFF13 sets bits6/2 without the resume call. Inputs here are observed after prior setup/recovery effects; synthetic entry flags may have changed. All final-branch instructions reached in the new dispatcher grid.',
 0x1b636:'Complete38-instruction watchdog tested with real full1BC48 recovery. If833B.bit7 is set, decrement8360 when nonzero; reset only on a subsequent zero-entry call, first clearing833B. Otherwise require8276.bit5 set and bit6 clear, then decrement82D8 or reset on zero. This branch order gives833B.bit7 precedence. Call-count duration is not physical time.',
 0x1b698:'Fallback-counter expiry runs complete1BC48, then increments82CE and9847 with saturation255, and sets82D9=255. This bookkeeping is absent from the833B.bit7 expiry branch. Boundary tests include prior counters0/254/255. Ten countdown sessions prove reset occurs at invocationN+1 when the selected counter startsN and no external reload occurs.',
 0x1bc48:'Complete60-instruction recovery now runs, replacing the older1BC7A..1BCDC-only evidence for this stage. Actual channel loops, setups1B6C8/1A7EE, busy delay1552A and final1B8D4 execute; no call stubs. Function selections0/11/14 are covered. Request completion is modeled only at185C4. The final SAP reset clears accumulation/factor/flags but retains elapsed8254.',
 0x1bd10:'Final call1B8D4 is reached only if preceding channel reconfiguration completes. Negative control with completion modeling disabled stalls in185C4/185CA/185CC before this call, retaining SAP accumulator33760 and factor143 within3000 instructions. Do not claim cleanup is instantaneous or guaranteed merely because1BC48 was entered. Other callers, IRQ timing and physical hardware remain unverified.'
}


def main():
    n=json.loads((ROOT/'research/secondary-air/q28g-reset-dispatch-native.json').read_bytes())
    assert n['status']=='PASS' and n['total_cases']==3406 and n['total_calls']==4008 and n['call_stubs']==[]
    src=(ROOT/'ghidra_scripts/ApplySapCounterLifecycleFindings.java').read_text(encoding='utf-8')
    src=src.replace('ApplySapCounterLifecycleFindings','ApplySapResetDispatchFindings').replace('[BMWLAB_SAP_COUNTER_LIFECYCLE_20261120_V1]',MARK)
    a,b=src.index('        long[] addresses='),src.index('        for(int i=0;i<addresses.length')
    src=src[:a]+'        long[] addresses={'+','.join(hex(ad) for ad in NOTES)+'};\n        String[] notes={\n'+',\n'.join('            '+json.dumps(n) for n in NOTES.values())+'\n        };\n'+src[b:]
    src=src.replace('q28g-counter-lifecycle','q28g-reset-dispatch').replace('BMS46_SAP_COUNTER_LIFECYCLE_','BMS46_SAP_RESET_DISPATCH_')
    (ROOT/'ghidra_scripts/ApplySapResetDispatchFindings.java').write_bytes(src.encode('utf-8'))
    print('Generated',len(NOTES),'cumulative notes')


if __name__=='__main__':main()
