"""Offline audit of the actual ECU identification preflight. No hardware I/O."""
from pathlib import Path
import json,re,hashlib,functools,operator
root=Path(__file__).resolve().parent
log=(root/'proxy.log').read_text()
frames=[bytes.fromhex(x) for x in re.findall(r'\bTX ([0-9A-F ]+)',log)]
expected=[bytes.fromhex(x) for x in ['12 04 00 16','12 04 0D 1B','12 09 06 00 03 FD 60 0D 8E']]
assert frames==expected,frames
assert 'BLOCKED' not in log
rx=b''.join(bytes.fromhex(x) for x in re.findall(r'\bRX ([0-9A-F ]+)',log))
parsed=[]
while rx:
    n=rx[1];f,rx=rx[:n],rx[n:]
    assert len(f)==n and f[0]==0x12 and functools.reduce(operator.xor,f)==0
    parsed.append(f)
assert len(parsed)==6 and parsed[::2]==expected
assert all(f[2]==0xA0 for f in parsed[1::2])
previous=(root.parent/'quickflash_partial_write_20261202/run11/quickflash_d2xx_capture.log').read_text()
assert 'EMU_RESPONSE '+parsed[1].hex(' ').upper() in previous
exception=(root/'managed-exceptions.log').read_text(encoding='utf-8-sig')
assert 'System.ArgumentOutOfRangeException' in exception and 'System.String.Substring(Int32 startIndex, Int32 length)' in exception
mods=json.loads((root/'loaded-transport.json').read_text(encoding='utf-8-sig'))
assert {Path(m['FileName']).resolve() for m in mods}=={(root/'FTD2XX.dll').resolve(),Path('C:/Windows/System32/ftd2xx.dll').resolve()}
assert hashlib.sha256((root/'BMS46 Quickflash.exe').read_bytes()).hexdigest()=='c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb'
inputs=json.loads((root.parent/'quickflash_partial_write_20261202/inputs.json').read_text(encoding='utf-8-sig'))
for path,m in inputs.items():
    data=(root.parent.parent/path).read_bytes()
    assert len(data)==m['bytes'] and hashlib.sha256(data).hexdigest()==m['sha256']
out={'status':'LIVE_IDENTIFICATION_PARSER_EXCEPTION','actual_windows_ftdi_backend':True,'transmitted_commands':[f.hex(' ').upper() for f in frames],'received_valid_frames':len(parsed),'blocked_commands':0,'identity_matches_simulation':True,'argument_out_of_range_at_substring':True,'flash_button_pressed':False,'erase_or_program_commands_sent':False,'backup_files_unchanged':True,'log_sha256':hashlib.sha256((root/'proxy.log').read_bytes()).hexdigest()}
(root/'audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
