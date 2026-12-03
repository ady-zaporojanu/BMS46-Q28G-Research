"""Compare saved ECU readback after power cycle with the written partial."""
from pathlib import Path
import hashlib, json
root = Path(__file__).resolve().parent
name = 'WBA00000000000001_BMS46_1430940_partial.bin'
paths = {'readback': root/name, 'written_input': root.parent/name,
         'original_backup': root.parent/'UNCHANGED_0000001_partial.bin'}
data = {k:p.read_bytes() for k,p in paths.items()}
a, b = data['readback'], data['written_input']
different = [i for i in range(min(len(a),len(b))) if a[i] != b[i]]
def crc16(buf):
    crc = 0
    for value in buf:
        crc ^= value
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc

crc_results = {}
for key, value in data.items():
    assert len(value) == 32768
    assert value[0x7FF6:0x7FFA] == bytes.fromhex('00 00 FF FA')
    stored = int.from_bytes(value[0x7FFA:0x7FFC], 'big')
    calculated = crc16(value[0x40:0x7FFA])
    crc_results[key] = {'stored':f'{stored:04X}', 'calculated':f'{calculated:04X}',
                        'valid':stored == calculated}
out = {'result': 'MATCH' if a == b else 'MISMATCH',
       'different_bytes': len(different)+abs(len(a)-len(b)),
       'first_difference_offsets': different[:32],
       'matches_original_backup': a == data['original_backup'],
       'differences': [{'offset':f'0x{i:04X}', 'written':f'{b[i]:02X}', 'readback':f'{a[i]:02X}'} for i in different[:32]],
       'identical_after_first_four_bytes': a[4:] == b[4:],
       'calibration_crc': crc_results,
       'files': {k:{'path':str(paths[k]),'bytes':len(v),
                    'sha256':hashlib.sha256(v).hexdigest()} for k,v in data.items()},
       'scope': '32 KiB partial calibration readback after operator-reported power cycle; not full flash verification or a captured write protocol.'}
(root/'verification.json').write_text(json.dumps(out, indent=2)+'\n')
print(json.dumps(out, indent=2))
# A difference must stay a MISMATCH, even if the calibration CRC is valid.
# No normalization, masking, BIN repair, or hardware write occurs here.
assert crc16(b'123456789') == 0xBB3D
assert len(a) == 32768
