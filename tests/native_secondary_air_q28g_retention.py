"""Execute Q28G record discovery/CRC/writer/restore; simulate ONLY flash programming.

No modified firmware file is produced. This is not flash hardware/power-loss validation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import native_machine as h

SHA = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
FIELDS = (0xff978e, 0xff980e, 0xff9820)

def read(m, address, size=4):
    return int.from_bytes(m.get(address, size), 'big')

def run(m, address):
    m.u.reg_write(h.mc.UC_M68K_REG_A7, h.SP)
    m.put(h.SP, h.STOP.to_bytes(4, 'big'))
    m.u.emu_start(address, h.STOP, count=1000000)
    assert m.u.reg_read(h.mc.UC_M68K_REG_PC) == h.STOP
    assert m.u.reg_read(h.mc.UC_M68K_REG_A7) == h.SP + 4

def restored(m):
    m.reset()
    run(m, 0x2e116)
    return {'sap': [read(m, a, 1) for a in FIELDS],
            'primary': f'{read(m,0xff8a76):08X}',
            'secondary': f'{read(m,0xff8a7a):08X}'}

def machine(rom, nvm=None):
    m = h.Machine(rom)
    m.u.mem_protect(0x4000, 0x4000, h.uc.UC_PROT_ALL)
    m.put(0x4000, nvm if nvm is not None else b'\xff' * 0x4000)
    return m

def write(m, values, interrupt_after=None):
    for a, v in zip(FIELDS, values): m.put(a, v)
    calls = []
    def flash(u, pc, size, data):
        if pc != 0xff8000: return
        sp = u.reg_read(h.mc.UC_M68K_REG_A7)
        op, dst, src, length, status = [read(m, sp + k) for k in (4,8,12,16,20)]
        assert op == 2, f'Unmodeled flash operation {op}'
        assert 0x4000 <= dst and dst + length <= 0x8000
        payload = m.get(src, length)
        m.put(dst, bytes(a & b for a,b in zip(m.get(dst,length),payload)))
        m.put(status, bytes(4))
        calls.append({'destination': f'{dst:08X}', 'length': length})
        u.reg_write(h.mc.UC_M68K_REG_PC, read(m, sp))
        u.reg_write(h.mc.UC_M68K_REG_A7, sp + 4)
        u.reg_write(h.mc.UC_M68K_REG_D0, 0)
        if len(calls) == interrupt_after: u.emu_stop()
    hook = m.u.hook_add(h.uc.UC_HOOK_CODE, flash)
    try:
        if interrupt_after is None: run(m, 0x2eee8)
        else:
            m.u.reg_write(h.mc.UC_M68K_REG_A7, h.SP)
            m.put(h.SP, h.STOP.to_bytes(4,'big'))
            m.u.emu_start(0x2eee8, h.STOP, count=1000000)
            assert len(calls) == interrupt_after
    finally: m.u.hook_del(hook)
    return calls

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    rom = a.rom.read_bytes()
    assert hashlib.sha256(rom).hexdigest() == SHA
    stock = h.Machine(rom)
    canonical = restored(stock)
    assert canonical == {'sap':[0,105,0], 'primary':'00004D5C', 'secondary':'00004AB0'}
    assert stock.get(0xff960c,0x196) == rom[0x4d9e:0x4d9e+0x196]
    assert stock.get(0xff97a4,0xa8) == rom[0x4f3c:0x4f3c+0xa8]
    m = machine(rom)
    cycles = []
    for values in ([123,97,2],[34,105,1],[222,97,0]):
        calls = write(m,values)
        result = restored(m)
        assert result['sap'] == values
        cycles.append({'input':values,'program_calls':calls,'restore':result})
    # A known completed predecessor, then every boundary between program calls.
    seed = machine(rom)
    write(seed,[123,97,2])
    saved = seed.get(0x4000,0x4000)
    probe = machine(rom,saved)
    restored(probe)
    next_calls = write(probe,[34,105,1])
    interruptions = []
    for cut in range(1,len(next_calls)+1):
        sample = machine(rom,saved)
        restored(sample)
        write(sample,[34,105,1],cut)
        result = restored(sample)
        assert result['sap'] in ([123,97,2],[34,105,1]), result
        interruptions.append({'after_program_call':cut, **result})
    # Damage payload bytes of newest record; keep actual discovery and CRC native.
    corruption = []
    for offset, expected in ((0x42ac+0x42,[123,105,1]), (0x42ac+0x1e0,[34,97,2])):
        sample = machine(rom,probe.get(0x4000,0x4000))
        sample.put(offset, bytes([sample.get(offset)[0] ^ 0x80]))
        result = restored(sample)
        assert result['sap'] == expected
        corruption.append({'corrupt_address':f'{offset:08X}', **result})
    assert hashlib.sha256(a.rom.read_bytes()).hexdigest() == SHA
    assert m.get(0,0x4000) == rom[:0x4000] and m.get(0x8000,0x38000) == rom[0x8000:]
    result = {'canonical_sha256':SHA,'canonical_restore':canonical,'successive_cycles':cycles,
              'interrupted_program_boundaries':interruptions,'corruption_probes':corruption,
              'limits':['Only relocated flash entry FF8000 is substituted; discovery, headers, CRC, relocation and copy routines execute original instructions.',
                        'Only in-memory NVM 4000..7FFF changes. Code/calibration and input file unchanged.',
                        'Flash model supports program operation 2 using bitwise AND, status=success; no erase, electrical timing or partially programmed words.',
                        'Interruptions occur between complete program calls, not at arbitrary instructions or individual flash bits.'],
              'firmware_file_unchanged':True}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))

if __name__ == '__main__': main()
