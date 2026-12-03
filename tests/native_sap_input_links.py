"""Original Q28G input producers followed by SAP consumers; synthetic input registers."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h
from native_coolant_signals import filtered, interpolate

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('rom', 'evidence', 'output'):
        ap.add_argument('--'+key, type=Path, required=True)
    a = ap.parse_args()
    rom = a.rom.read_bytes()
    ev = json.loads(a.evidence.read_text(encoding='utf-8'))
    assert hashlib.sha256(rom).hexdigest() == ev['firmware_sha256'] == SHA
    for r in ev['instructions']:
        ad = int(r['address'], 16)
        assert rom[ad:ad+r['length']].hex() == r['bytes']
    m = h.Machine(rom)
    m.u.mem_map(0xfe6000, 4096)
    seen, counts, outcomes, pump = set(), {}, {}, []

    def p(ad, value, width=1):
        m.put(ad, value.to_bytes(width, 'big'))

    def g(ad, width=1):
        return int.from_bytes(m.get(ad, width), 'big')

    def hook(u, pc, size, data):
        seen.add(pc)
        if pc == 0x254ce:
            raise AssertionError('Selected producer paths must not request a DTC')
        if pc == 0x190b6:
            pump.append(g(u.reg_read(h.mc.UC_M68K_REG_A7)+4, 4))
        if pc == 0x185c4:
            p(0xfffe18, g(0xfffe18,4) & ~u.reg_read(h.mc.UC_M68K_REG_D2), 4)

    m.u.hook_add(h.uc.UC_HOOK_CODE, hook)

    def run(entry):
        saved = {r:m.u.reg_read(r) for r in h.REGS[2:8]+h.REGS[10:]}
        m.run(entry)
        assert all(m.u.reg_read(r)==v for r,v in saved.items())

    def tick(group, eligible):
        counts[group] = counts.get(group,0)+1
        key = group+('_eligible' if eligible else '_blocked')
        outcomes[key] = outcomes.get(key,0)+1

    def base():
        m.reset()
        m.put(0xfe6000, bytes(4096))
        pump.clear()
        for ad, value, width in ((0xff891e,6000,2), (0xff8924,1000,2), (0xff8254,2000,2),
                                (0xff8920,20,2), (0xffffe6,1000,2), (0xffffe4,1000,2),
                                (0xff8334,20,1), (0xff837c,50,1), (0xff89a6,1,1),
                                (0xfe60ef,1,1), (0xff8316,100,1), (0xff8322,100,1),
                                (0xff8956,4000,2), (0xff8498,1,1), (0xff8654,0x6000,2),
                                (0xff88b0,5,1)):
            p(ad,value,width)

    # Both source channels, every high byte, low-byte endpoints, filter history,
    # and initial/active/re-entry controller contexts.
    for raw, side, old, low, mode in product(range(256), (0,1), (0,169<<8,170<<8,65535), (0,255), ('start','active','reentry')):
        base()
        left,right = (raw,0) if side==0 else (0,raw)
        p(0xfff3d2,(left<<8)|low,2)
        p(0xfff3c6,(right<<8)|(255-low),2)
        p(0xff8310,old,2)
        run(0x17c92)
        assert [g(0xff832a),g(0xff832b)] == [left,right]
        run(0x17d42)
        expected = filtered(raw<<8,old,48)
        assert g(0xff8310,2)==expected and g(0xff832c)==expected>>8
        if mode=='active':
            p(0xff8926,0x43);p(0xff89a6,0);p(0xfe60ef,0);p(0xffffe4,0,2)
        elif mode=='reentry':
            p(0xff8926,1);p(0xff8922,20,2)
        eligible = expected>>8 <=169
        run(0x2b9b6)
        wanted = ([255] if eligible else []) if mode!='active' else ([] if eligible else [0])
        assert pump==wanted,(raw,side,old,low,mode,expected,pump)
        assert g(0xffffe4,2)==(0 if eligible else 1000)
        tick('voltage_filtered_'+mode,eligible)
    for left,right,low in product((0,1,168,169,170,171,254,255),repeat=3):
        base();p(0xfff3d2,(left<<8)|low,2);p(0xfff3c6,(right<<8)|(255-low),2)
        run(0x17d98)
        assert g(0xff832c)==max(left,right) and g(0xff8310,2)==max(left,right)<<8
        run(0x2b9b6)
        eligible=max(left,right)<=169
        assert pump==([255] if eligible else [])
        tick('voltage_initialized_start',eligible)

    # Safe-range temperature inputs avoid all diagnostic helper paths.
    for entry, table_id, register, state, output, diagnostic, low, high, gain, threshold in (
        (0x1786e,'000150f2',0xfff3cc,0xff830a,0xff8316,0xff8314,1920,64960,5,89),
        (0x17bb0,'00015166',0xfff3ce,0xff830c,0xff8322,0xff8320,1280,64512,48,51)):
        table=ev['tables'][table_id]
        sensors=sorted(set(range(low,high+1,256)) | {low,high} | {x for x in table['axis'] if low<=x<=high})
        for sensor,old in product(sensors,(0,51<<8,52<<8,89<<8,90<<8,65535)):
            base();p(register,sensor,2);p(state,old,2)
            run(entry)
            converted=interpolate(table,sensor)
            expected=filtered(converted,old,gain)
            assert g(diagnostic,2)==converted and g(state,2)==expected and g(output)==expected>>8
            p(0xff8926,0x40);p(0xff8929,1);p(0xff892a,1)
            run(0x2d142)
            eligible=expected>>8 > threshold
            assert g(0xff8952)==int(eligible) and g(0xff8953)==0
            assert g(0xff8959)==(21 if eligible else 16 if entry==0x1786e else 17)
            assert pump==[]
            tick('coolant_to_monitor' if entry==0x1786e else 'intake_to_monitor',eligible)

    # Filtering still executes with front-loop permission clear; no DTC path.
    for sensor,old in product(range(1024),(0,79<<8,80<<8,82<<8,102<<8,103<<8,65535)):
        base();p(0xfff2d8,sensor,2);p(0xff851e,old,2)
        run(0x1d9ce)
        expected=filtered(sensor<<6,old,84)
        assert g(0xff851e,2)==expected
        p(0xff8926,0x40);p(0xff8929,1);p(0xff892a,1);p(0xff8952,20)
        run(0x2d142)
        high=expected>>8;eligible=high<82 or high>102
        assert g(0xff8953)==int(eligible) and g(0xff8954)==int(eligible and high<80)
        assert g(0xff8952)==(21 if eligible else 0)
        assert pump==[]
        tick('filtered_lambda_to_monitor',eligible)

    # All non-wrapped capture inputs of fallback producer; wrapping independently
    # belongs to the earlier exhaustive RPM producer test.
    for counter in range(8192):
        base();p(0xff8276,32,2);p(0xfffffc,counter,2)
        run(0x1a5fe)
        speed=65535 if counter*8<=97 else 0x619000//(counter*8)
        coarse=(speed+128)>>8 if speed<65408 else speed>>8
        assert g(0xff8338,2)==speed and g(0xff8334)==coarse
        run(0x2b9b6)
        assert pump==([255] if coarse<145 else [])
        tick('fallback_rpm_to_start',coarse<145)

    # Exact diagnostic-word boundaries of the coarse speed representation.
    bins={}
    for speed in range(65536):
        coarse=(speed+128)>>8 if speed<65408 else speed>>8
        bins.setdefault(coarse,[]).append(speed)
    boundaries={str(b):dict(first_word=min(bins[b]),last_word=max(bins[b]),
                 first_diagnostic_rpm=min(bins[b])*0.15625,last_diagnostic_rpm=max(bins[b])*0.15625)
                for b in (10,11,27,28,139,140,144,145,146)}
    coverage=[]
    for entry in (0x17c92,0x17d42,0x17d98,0x1786e,0x17bb0,0x1d9ce,0x1a5fe,0x2b9b6,0x2d142):
        subset=[r for r in ev['instructions'] if int(r['function'],16)==entry]
        missing=[r['address'] for r in subset if int(r['address'],16) not in seen]
        coverage.append(dict(function=f'{entry:08x}',instructions=len(subset),executed=len(subset)-len(missing),missing=missing))
    assert m.get(0,len(rom))==rom and a.rom.read_bytes()==rom
    out=dict(status='PASS',firmware_sha256=SHA,evidence_sha256=hashlib.sha256(a.evidence.read_bytes()).hexdigest(),
             total_cases=sum(counts.values()),counts=counts,outcomes=outcomes,coverage=coverage,
             rpm_bin_boundaries=boundaries,call_stubs=[],executed_addresses=[f'{x:08x}' for x in sorted(seen)],
             limits=['Selected sequential producers/consumers; synthetic inputs, no full scheduler or physical sensors.',
                     'Temperature producer inputs restricted to safe diagnostic-free paths; no substitution claim.',
                     'Lambda producer permission clear; this stage tests filtering into monitor, not active-loop dynamics.',
                     'Fallback RPM capture subset0..8191; normal RPM producer covered only by prior evidence.',
                     'TPU completion modeled at185C4; passive valve port. No physical timing/voltage calibration.'])
    a.output.write_bytes((json.dumps(out,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({k:out[k] for k in ('status','total_cases','counts','outcomes')},indent=2))


if __name__ == '__main__':
    main()
