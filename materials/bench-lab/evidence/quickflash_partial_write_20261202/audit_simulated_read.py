"""Validate complete captured partial acquisition, not the application's Save output."""
from pathlib import Path
from functools import reduce
import hashlib
import json
import re
import sys

root=Path(__file__).resolve().parent
run=root/(sys.argv[1] if len(sys.argv)>1 else 'run05')
lines=(run/'quickflash_d2xx_capture.log').read_text().splitlines()
seq=[int(re.search(r' seq=(\d+) ',line)[1]) for line in lines]
assert seq==list(range(1,len(seq)+1)), 'Dropped/repeated log lines'
rom=(run/'quickflash_fake_rom.bin').read_bytes()
position=0x8000
data=bytearray()
blocks=0
pending=None
for line in lines:
    tx=re.search(r' TX ([0-9A-F ]+)$',line)
    if tx:
        frame=bytes.fromhex(tx[1])
        assert frame[1]==len(frame) and reduce(int.__xor__,frame,0)==0
        if frame[2]==6:
            address=int.from_bytes(frame[3:7],'big')
            if 0x8000<=address<0x10000:
                assert pending is None and address==position
                pending=(address,frame[7])
    response=re.search(r' EMU_RESPONSE ([0-9A-F ]+)$',line)
    if response and pending:
        frame=bytes.fromhex(response[1]);address,count=pending
        assert frame[:3]==bytes([0x12,count+4,0xa0])
        assert len(frame)==count+4 and reduce(int.__xor__,frame,0)==0
        assert frame[3:-1]==rom[address:address+count]
        data.extend(frame[3:-1]);position+=count;blocks+=1;pending=None
assert pending is None and position==0x10000 and blocks==342 and len(data)==32768
assert data==(run/'SIMULATION_INPUT_partial.bin').read_bytes()
result={'status':'PASS_OFFLINE_ACQUISITION_ONLY','blocks':blocks,'bytes':len(data),
    'range':'0x8000:0x10000','sequential_log_lines':len(seq),
    'sha256':hashlib.sha256(data).hexdigest(),'matches_input_partial':True,
    'saved_by_quickflash':False,'write_test_success':False}
(run/'read-control-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
