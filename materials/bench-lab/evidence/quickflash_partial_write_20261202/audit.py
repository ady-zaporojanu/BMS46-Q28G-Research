"""Offline evidence audit only. No driver loading, serial ports or network."""
from pathlib import Path
import hashlib
import json
import re
from collections import Counter

ROOT = Path(__file__).resolve().parent
def digest(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

full = (ROOT / 'run01/quickflash_fake_rom.bin').read_bytes()
partial = (ROOT / 'run01/SIMULATION_INPUT_partial.bin').read_bytes()
assert len(full) == 262144 and len(partial) == 32768
assert full[0x8000:0x10000] == partial
inputs = json.loads((ROOT / 'inputs.json').read_text(encoding='utf-8-sig'))
workspace = ROOT.parent.parent
for name, expected in inputs.items():
    assert digest(workspace / name) == expected, name

runs = {}
for name in ['run01', 'run02_baseline', 'run03', 'run04']:
    directory = ROOT / name
    log = (directory / 'quickflash_d2xx_capture.log').read_text()
    runs[name] = {
        'executable': digest(directory / 'BMS46 Quickflash.exe'),
        'fake_driver': digest(directory / 'FTD2XX.dll'),
        'log': digest(directory / 'quickflash_d2xx_capture.log'),
        'tx_frames': len(re.findall(r'\bTX ', log)),
        'enumerations': len(re.findall(r'FT_CreateDeviceInfoList', log)),
        'opens': len(re.findall(r'FT_Open(?:Ex)? -> handle=', log)),
    }
    frames = [bytes.fromhex(x) for x in re.findall(r'\bTX ([0-9A-F ]+)', log)]
    for frame in frames:
        assert frame[0] == 0x12 and frame[1] == len(frame)
        xor = 0
        for byte in frame:
            xor ^= byte
        assert xor == 0
        assert frame[2] in (0x00, 0x0d, 0x06, 0x07)
        if frame[2] == 0x07:
            assert frame == bytes.fromhex('12 09 07 0F 00 00 00 00 13')
    runs[name]['command_counts'] = dict(Counter(f'{f[2]:02X}' for f in frames))
    if name in ('run01', 'run02_baseline'):
        assert not frames and runs[name]['opens'] == 0
    else:
        loaded = json.loads((directory / 'loaded-transport.json').read_text(encoding='utf-8-sig'))
        assert Path(loaded['FileName']).resolve() == (directory / 'FTD2XX.dll').resolve()
        assert (directory / 'quickflash_fake_rom.bin').read_bytes() == full
        assert (directory / 'SIMULATION_INPUT_partial.bin').read_bytes() == partial
    if name == 'run04':
        blocks = [f for f in frames if f[2] == 6 and 0x8000 <= int.from_bytes(f[3:7], 'big') < 0x10000]
        cursor = 0x8000
        gaps = []
        for block in blocks:
            address = int.from_bytes(block[3:7], 'big')
            if address != cursor:
                gaps.append([hex(cursor), hex(address)])
            cursor = address + block[7]
        assert cursor == 0x10000
        runs[name]['simulated_read_control'] = {'captured_blocks':len(blocks), 'captured_bytes':sum(b[7] for b in blocks), 'capture_gaps':gaps, 'saved_bin':False, 'complete_capture':not gaps}

source = (ROOT / 'fake_write.cpp').read_text()
for forbidden in ['LoadLibrary', 'GetProcAddress', 'DeviceIoControl', 'WinUsb', 'CreateFileW(', 'CreateFileA(']:
    assert forbidden not in source, forbidden

result = {
    'status': 'INCOMPLETE_E1_DURING_WRITE_PREPARATION',
    'partial_matches_full_range': '0x8000:0x10000',
    'inputs_unchanged': True,
    'quickflash_partial_write_observed': False,
    'live_write_performed': False,
    'runs': runs,
    'limitations': [
        'QuickFlash 1.06 displayed Update available with disabled controls.',
        'Updated 1.07 identifies simulated ECU and loads partial, but Flash Tune stops with E1.',
        'Both fast and standard write failed before programming commands in run03; prior FTDI profile also failed in run04.',
        'Read Tune in run04 proceeded after E1 and displayed 100% and Save. Save was not completed.',
        'Read-control trace has a gap 0x9bc0:0xa7c0. Log was inspected during transfer; logger silently drops lines if file cannot be opened. Cannot conclude whether this is acquisition or logging loss.',
        'No write sequence or write acknowledgement was captured.',
        'fake_write.cpp remains the read emulator with mutation commands blocked.',
        'No conclusion about live flash safety or successful simulated flash is supported.'
    ]
}
(ROOT / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
