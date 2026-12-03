"""Execute original Q28G adaptation producer and analog response, without ECU access."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path
import native_machine as h

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'


def step(old, feedback, gain):
    delta = (abs(feedback - 32768) * gain + 4096) // 8192
    candidate = old + (delta if feedback > 32768 else -delta)
    return candidate if 0 <= candidate <= 65535 else old


def trunc_div(n, d):
    return (abs(n) // d) * (-1 if n < 0 else 1)


def signed16(n):
    n &= 65535
    return n - 65536 if n >= 32768 else n


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    m = h.Machine(rom); seen = set(); counts = {}
    def hook(u, pc, size, data):
        if 0x1DD7C <= pc < 0x1E05A or 0x31A24 <= pc < 0x31AC4:
            seen.add(pc)
    m.u.hook_add(h.uc.UC_HOOK_CODE, hook)
    def put(ad, v, size=2): m.put(ad, (v & ((1 << (size*8))-1)).to_bytes(size, 'big'))
    def get(ad, size=2): return int.from_bytes(m.get(ad, size), 'big')
    def count(name): counts[name] = counts.get(name, 0) + 1
    def case(flags=0, feedback=32768, old=32768, rpm=50, aux=0):
        m.reset()
        put(0xFF8516, flags, 1); put(0xFF852E, feedback); put(0xFF8334, rpm, 1)
        for ad in (0xFF97F4, 0xFF97F6): put(ad, old)
        put(0xFF97F0, 0x8123); put(0xFF97F2, 0x8234)
        put(0xFF8514, 0x1234); put(0xFF854D, aux, 1); put(0xFF854A, old)
        before = bytearray(m.get(0xFF0000, 65536))
        want = {0xFF97F0:0x8123, 0xFF97F2:0x8234, 0xFF97F4:old, 0xFF97F6:old,
                0xFF8514:0x1234, 0xFF854A:old}
        if aux:
            want[0xFF854A] = min(step(old, feedback, rom[0x9326]), rom[0x9332] << 8)
        for bit, result, state, gain, low, high in (
            (4,0xFF97F0,0xFF97F4,0x92B3,0x92B5,0x92B6),
            (2,0xFF97F2,0xFF97F6,0x92B4,0x92B7,0x92B8)):
            if flags & 1 and flags & bit:
                value = max(rom[low] << 8, min(rom[high] << 8, step(old, feedback, rom[gain])))
                want[result] = want[state] = value
        if rpm:
            deviation = signed16(want[0xFF97F2] - 32768)
            want[0xFF8514] = (trunc_div(deviation * rom[0x92C2], rpm) >> 6) & 65535
        m.run(0x1DD9E)
        for ad, value in want.items():
            assert get(ad) == value, (hex(ad),flags,feedback,old,rpm,aux,get(ad),value)
            before[ad & 65535:(ad & 65535)+2] = value.to_bytes(2,'big')
        after = bytearray(m.get(0xFF0000,65536))
        before[0x9B00:0x9C04] = after[0x9B00:0x9C04]
        assert before == after, 'Unexpected RAM writes'
        for reg in h.REGS[2:8]+h.REGS[10:14]:
            assert m.u.reg_read(reg) == h.REG_VALUES[h.REGS.index(reg)]
        count('original_adaptation_producer')
    for flags, feedback, old, rpm, aux in product(
        range(8), (0,1,32767,32768,32769,65534,65535),
        (0,1,26111,26112,32768,39424,39425,65534,65535), (0,1,50,255), (0,1)):
        case(flags,feedback,old,rpm,aux)
    for rpm in range(256):
        for old in (26112,32768,39424): case(3,32768,old,rpm)
    def gate(old=0, intake=211, coolant=165, enabled=1, inhibit=0, hw=0,
             faults1=0, faults2=0, load=50, speed=24, throttle=37, limit=40):
        m.reset()
        for ad,value,size in ((0xFF8516,old,1),(0xFF8322,intake,1),(0xFF8316,coolant,1),
            (0xFF84F6,enabled,1),(0xFF8534,inhibit,1),(0xFF885A,hw,2),
            (0xFF96A4,faults1,4),(0xFF96A8,faults2,4),(0xFF8372,load,2),
            (0xFF8334,speed,1),(0xFF837C,throttle,1),(0xFF8520,limit,1)):
            put(ad,value,size)
        fault=bool(faults1&0x37620FF or faults2&0x1F060001 or hw&16)
        allow=(intake<rom[0x92BE] and coolant>rom[0x92BF] and enabled&1
               and not inhibit&1 and not fault and throttle<limit)
        want=old
        if allow:
            want|=1
            add=(load<int.from_bytes(rom[0x92BA:0x92BC],'big') and speed<rom[0x92C0])
            mul=(load>int.from_bytes(rom[0x92BC:0x92BE],'big') and throttle>rom[0x92C1])
            want=(want|2) if add else (want&~2)
            want=(want|4) if mul else (want&~4)
        else:
            want&=~1
            want=(want|0xF0) if fault else (want&0xF)
        before=bytearray(m.get(0xFF0000,65536))
        m.run(0x1DF34)
        assert get(0xFF8516,1)==want,(old,intake,coolant,enabled,inhibit,hw,faults1,faults2,load,speed,throttle,limit,want)
        before[0x8516]=want
        after=bytearray(m.get(0xFF0000,65536)); before[0x9B00:0x9C04]=after[0x9B00:0x9C04]
        assert before==after
        count('original_learning_eligibility')
    for old,intake,coolant,enabled,inhibit,hw,throttle,limit in product(
        (0,6,0xF0,0xFF),(211,212,213),(163,164,165),(0,1),(0,1),(0,16),(37,40),(40,41)):
        gate(old,intake,coolant,enabled,inhibit,hw,throttle=throttle,limit=limit)
    for old,load,speed,throttle in product(range(256),(99,100,101,119,120,121),(24,25,26),(37,38,39)):
        gate(old=old,load=load,speed=speed,throttle=throttle)
    for bit,old in product(range(32),(0,6,0xF0,0xFF)):
        gate(old=old,faults1=1<<bit); gate(old=old,faults2=1<<bit)
    # Isolated original fragments, deliberately not the complete lambda/main-fuel functions.
    for word in range(65536):
        m.reset(); m.u.reg_write(h.mc.UC_M68K_REG_A2,0xFF84F6); put(0xFF8500,word)
        m.run(0x1DD0C,0x1DD18)
        assert get(0xFF8502,1) == word >> 8
        count('integrator_word_to_diagnostic_byte_fragment')
    for base, factor in product((0,1,100,32767,32768,65535,0x100000,0xFFFFFFFF),
                                (0,1,26112,32768,39424,65535)):
        m.reset(); m.u.reg_write(h.mc.UC_M68K_REG_D2,base); put(0xFF97F0,factor)
        m.run(0x1C404,0x1C420)
        assert m.u.reg_read(h.mc.UC_M68K_REG_D2) == ((base*factor)&0xFFFFFFFF) >> 15
        count('main_fuel_multiplicative_fragment')
    for base, raw in product((0,1,10,32767,32768,65535,0xFFFFFFFF),
                             (0,1,9,10,11,32767,32768,32769,65525,65526,65535)):
        m.reset(); m.u.reg_write(h.mc.UC_M68K_REG_D2,base); put(0xFF8514,raw)
        m.run(0x1C46E,0x1C494)
        magnitude = signed16(abs(signed16(raw))) & 0xFFFFFFFF
        expected = ((base+signed16(raw))&0xFFFFFFFF) if base > magnitude else base
        assert m.u.reg_read(h.mc.UC_M68K_REG_D2) == expected
        count('main_fuel_additive_fragment')
    # Explicit initializer: four Q15 unity factors. No other non-stack RAM changes.
    m.reset(); m.run(0x1DD7C)
    assert [get(ad) for ad in (0xFF97F0,0xFF97F2,0xFF97F4,0xFF97F6)] == [32768]*4
    count('unity_initializer')
    # Real selector03 response, including its real 1E8F6 callee; no stubs.
    samples = []
    for value in range(256):
        m.reset(); put(0xFF8998,0xFF9000,4); put(0xFF899C,0xFF9100,4); put(0xFF9003,3,1)
        mul=value*257; add=(value*257)^0x8000
        put(0xFF8502,value,1); put(0xFF97F0,mul); put(0xFF8514,add)
        m.run(0x24830)
        assert get(0xFF9111,1)==value and get(0xFF911D)==mul and get(0xFF911F)==add
        assert get(0xFF89A0,1)==0x46
        count('original_analog_response_selector03')
        if value in (0,127,128,255):
            samples.append(dict(integrator_raw=value,multiplicative_raw=mul,additive_raw=signed16(add),
                integrator=value*0.0078152,multiplicative=mul*0.00003052,
                additive_mgASZylinder=signed16(add)*0.012755))
    result = dict(status='PASS',firmware_sha256=SHA,total_cases=sum(counts.values()),counts=counts,
        executed_addresses=[f'{pc:08X}' for pc in sorted(seen)],native_stubs=[],
        ediabas_conversion_examples=samples,
        limits=['Original ROM constants only; no claims about disabled calibration branches.',
                'Integrator formatting and main-fuel application checks execute bounded fragments, not their complete parent routines.',
                'Synthetic RAM inputs; actual sensor acquisition, upstream status production and persistence are not tested.',
                'M68020-compatible execution fixture is not a full CPU32/TPU hardware emulator.',
                'Diagnostic conversion examples use separately extracted BEST/2 literal coefficients; this test does not execute EDIABAS.',
                'No firmware changes, serial connection or ECU writes.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=result['status'],total_cases=result['total_cases'],counts=counts)))


if __name__ == '__main__': main()
