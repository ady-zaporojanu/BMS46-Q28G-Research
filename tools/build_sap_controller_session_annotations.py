"""Generate cumulative comments for bounded SAP controller/monitor sessions."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = '[BMWLAB_SAP_CONTROLLER_SESSIONS_20261120_V1]'
NOTES = {
    0x2b9b6: 'Integrated request/controller/monitor/result sessions execute original callees including190B6 and254CE. Synthetic inputs and selected call orders only, not full scheduler/engine simulation. Pump request completion is modeled at185C4; FE60EF is passive output memory. See coverage report for unexecuted paths; these sessions do not establish whole-controller coverage.',
    0x2bb32: 'System-test count8934 below1200 increments before pump-on call. On return the controller clears valve-shadow bit0, sets8926 bits5/1/6/2 and factor154. A no-completion control waits in185C4..185CC with count already1 and bit5 set, while valve shadow remains off. This order is not an atomic hardware transaction.',
    0x2bc02: 'After monitor completion or explicit stop clears requests8929/892A, existing test flagbit5 causes pump-off/valve-off cleanup, but execution then FALLS THROUGH to normal control at2BC8E in the same call. Tested elapsed2000 with eligible inputs invokes pump helper0 then255, leaves valve-off shadow for normal phase delay, and factor128. Elapsed0 stays off; elapsed7000 calls off twice. Test completion is not a persistent output-off latch.',
    0x2bb78: 'At count1200 the controller drives off and resets active flags/factor, but leaves requests8929/892A set and count1200 unchanged. Selected timeout sessions show repeated controller calls stay in this off branch until explicit stop clears requests. Result consumption alone does not clear those request bytes.',
    0x2d540: 'With system-test state0, count8934>=1200 produces state7/result0 before scoring. In tested blocked-lambda sessions the1200th controller call still drives on; following monitor reports7 while outputs retain that state. Next controller call performs off. Reading7 returns7/0 then consumes state to5 without clearing requests or directly touching outputs. Calls are counts, not calibrated seconds.',
    0x2d7cc: 'Integrated monitor failure after20 settling plus200 accepted samples clears both requests and publishes6/0; success after20+100 qualifying samples publishes6/1. Original254CE executes (33,8,1) on failure and(33,0,1) on success only if prior963F.bit5 set; canonicalAA17=0 returns without changing seeded963F. Monitor completion itself leaves pump parameter/valve shadow active until controller executes.',
    0x250ae: 'Stop-under-active-test sessions confirm this callback alone preserves output state. With885A masks0400/0800/0C00 introduced before stop, subsequent controller is diverted by earlier override gates and preserves active shadow/parameter. Clearing that override in the harness allows cleanup. Existing8926.bit5 yields reason8936=1 ahead of override reason5; reason byte is not a full inventory of inhibiting conditions.',
    0x250cc: 'Result-read/controller integration: after monitor terminal6, first read returns6/result then consumes to5/0 without output changes; following controller cleans up test mode and may start normal SAP in the same invocation. Timeout7 read also consumes result, but requests stay1/1 and next controller takes timeout-off branch. Do not treat state5 alone as proof outputs are physically off.'
}


def main():
    native = json.loads((ROOT/'research/secondary-air/q28g-controller-sessions-native.json').read_text())
    assert native['status'] == 'PASS' and native['session_count'] == 90 and not native['call_stubs']
    src = (ROOT/'ghidra_scripts/ApplySapSystemTestFindings.java').read_text()
    src = src.replace('ApplySapSystemTestFindings', 'ApplySapControllerSessionFindings')
    src = src.replace('[BMWLAB_SAP_SYSTEM_TEST_20261119_V1]', MARK)
    start, end = src.index('        long[] entries='), src.index('        long[] addresses=')
    src = src[:start] + src[end:]
    start, end = src.index('        long[] addresses='), src.index('        for(int i=0;i<addresses.length')
    src = src[:start] + '        long[] addresses={' + ','.join(hex(x) for x in NOTES) + '};\n        String[] notes={\n' + ',\n'.join('            '+json.dumps(s) for s in NOTES.values()) + '\n        };\n' + src[end:]
    src = src.replace('q28g-system-test-chain.md; q28g-system-test-native.json; q28g-system-test-evidence.json.', 'q28g-controller-sessions.md; q28g-controller-sessions-native.json; q28g-controller-sessions-coverage.json.')
    src = src.replace('BMS46_SAP_SYSTEM_TEST_', 'BMS46_SAP_CONTROLLER_SESSIONS_')
    (ROOT/'ghidra_scripts/ApplySapControllerSessionFindings.java').write_text(src, encoding='utf-8')
    print('Generated', len(NOTES), 'cumulative comments; no renames or firmware changes')


if __name__ == '__main__':
    main()
