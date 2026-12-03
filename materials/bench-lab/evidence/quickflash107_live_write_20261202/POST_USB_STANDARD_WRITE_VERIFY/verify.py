"""Offline comparison of the user-saved post-reset partial readback."""
import hashlib
import json
from pathlib import Path
from datetime import datetime

root = Path(__file__).resolve().parent
base = root.parent
name = 'WBA00000000000001_BMS46_1430940_partial.bin'
paths = {
    'post_reset_readback': base/'WBA00000000000001_BMS46_1430940_partial_last.bin',
    'written_input': base/name,
    'prior_readback': base/'USB_CAPTURE_VALIDATION_READ'/name,
    'captured_fast_payload': base.parent/'usb_capture_tools_20261202/payload_write5/observed_calibration_8010_ffff.bin',
    'captured_standard_payload': base.parent/'usb_capture_tools_20261202/payload_write6/observed_calibration_8010_ffff.bin',
}
data = {k:p.read_bytes() for k,p in paths.items()}

def crc16(buf):
    crc=0
    for v in buf:
        crc ^= v
        for _ in range(8):
            crc=(crc>>1) ^ (0xA001 if crc&1 else 0)
    return crc

assert crc16(b'123456789') == 0xBB3D
files={}
for k,v in data.items():
    files[k] = dict(path=str(paths[k]),bytes=len(v),sha256=hashlib.sha256(v).hexdigest(),
                    modified_local=datetime.fromtimestamp(paths[k].stat().st_mtime).astimezone().isoformat())
    if 'payload' not in k:
        assert len(v)==32768
        assert v[0x7FF6:0x7FFA] == bytes.fromhex('00 00 FF FA')
        stored=int.from_bytes(v[0x7FFA:0x7FFC],'big')
        calculated=crc16(v[0x40:0x7FFA])
        files[k].update(crc_stored=f'{stored:04X}',crc_calculated=f'{calculated:04X}',crc_valid=stored==calculated,
                        flash_id=v[16:32].decode('ascii'))
        assert stored==calculated

a,b,c=data['post_reset_readback'],data['written_input'],data['prior_readback']
diff=[i for i in range(len(a)) if a[i]!=b[i]]
out=dict(
    status='READBACK_MATCHES_CAPTURED_CALIBRATION_AND_PREVIOUS_READBACK',
    provenance='User reported reset complete; existing QuickFlash window shows Partial read complete, elapsed 01:02. User-saved _last.bin timestamp is after both captured writes. No new read or write was initiated in this verification turn.',
    input_comparison='MATCH' if a==b else 'MISMATCH',
    different_bytes_vs_input=len(diff),
    differences=[dict(offset=f'0x{i:04X}',input=f'{b[i]:02X}',readback=f'{a[i]:02X}') for i in diff],
    matches_prior_readback=a==c,
    matches_captured_fast_payload=a[16:]==data['captured_fast_payload'],
    matches_captured_standard_payload=a[16:]==data['captured_standard_payload'],
    files=files,
    scope='Latest 32 KiB partial only, after user-reported reset following standard QuickFlash write. The first 4 bytes differ from input; this is reported, not normalized. Does not verify full firmware, engine operation, or an independently implemented writer.')
assert a==c
assert out['matches_captured_fast_payload'] and out['matches_captured_standard_payload']
assert diff==[0,1,2,3] and a[:4]==bytes.fromhex('AA 55 AA 55') and b[:4]==b'\xff'*4
archive=root/'verified_readback.bin'
if archive.exists():
    assert archive.read_bytes()==a
else:
    archive.write_bytes(a)
(root/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
