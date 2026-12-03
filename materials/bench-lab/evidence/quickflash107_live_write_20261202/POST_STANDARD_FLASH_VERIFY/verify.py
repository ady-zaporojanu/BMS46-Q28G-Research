"""Read-only comparison of the second, standard-mode flash readback."""
from pathlib import Path
import json, hashlib

root = Path(__file__).resolve().parent
name = 'WBA00000000000001_BMS46_1430940_partial.bin'
paths = {'readback_standard':root/name,
         'written_input':root.parent/name,
         'previous_readback':root.parent/'POST_FLASH_VERIFY'/name}
data = {k:p.read_bytes() for k,p in paths.items()}

def crc16(buf):
    crc = 0
    for v in buf:
        crc ^= v
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc

assert crc16(b'123456789') == 0xBB3D
files = {}
for k,v in data.items():
    assert len(v) == 32768
    assert v[0x7FF6:0x7FFA] == bytes.fromhex('00 00 FF FA')
    stored = int.from_bytes(v[0x7FFA:0x7FFC], 'big')
    calculated = crc16(v[0x40:0x7FFA])
    files[k] = {'path':str(paths[k]), 'bytes':len(v),
                'sha256':hashlib.sha256(v).hexdigest(),
                'crc_stored':f'{stored:04X}', 'crc_calculated':f'{calculated:04X}',
                'crc_valid':stored == calculated}
a,b,c = data['readback_standard'],data['written_input'],data['previous_readback']
diff = [i for i in range(len(a)) if a[i] != b[i]]
out = {'input_comparison':'MATCH' if a == b else 'MISMATCH',
       'different_bytes_vs_input':len(diff),
       'differences':[{'offset':f'0x{i:04X}', 'written':f'{b[i]:02X}', 'readback':f'{a[i]:02X}'} for i in diff[:64]],
       'matches_previous_readback':a == c,
       'different_bytes_vs_previous_readback':sum(x != y for x,y in zip(a,c)),
       'files':files,
       'scope':'32 KiB partial recited after user-reported power cycle following Flash Tune with Fast write unchecked. Does not verify full firmware or capture the write protocol.'}
(root/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
