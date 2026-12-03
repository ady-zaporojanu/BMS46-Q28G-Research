"""Audit the failed first full preparation. Offline; never opens the ECU."""
import hashlib
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'usb_capture_tools_20261202'))
from decode_usbpcap import decode

capture = here / 'standard_trial01/quickflash-full-capture.pcap'
report, _ = decode(capture.read_bytes(), 2, 2, 0x81, 2)
tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
rx = [bytes.fromhex(f['hex']) for f in report['ds2']['RX']['frames']]
for stream in report['ds2'].values():
    assert not stream['rejected_byte_offsets'] and not stream['trailing_bytes']
assert tx == [bytes.fromhex(s) for s in ('12040016','12040d1b','1209060003fd600d8e')]
assert len(rx) == 6 and rx[::2] == tx
assert [len(f) for f in rx[1::2]] == [46,76,17]
assert all(f[2] == 0xA0 for f in rx[1::2])
assert not report['usb_errors']
source = here / 'UNCHANGED_0000001_full_logical.bin'
assert len(source.read_bytes()) == 262144
assert hashlib.sha256(source.read_bytes()).hexdigest() == '79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5'
out = dict(
    audit='PASS', outcome='QuickFlash UI: E1 / Error preparing ECU. Try restarting.',
    pcap_sha256=report['pcap_sha256'], requests=3, positive_responses=3,
    complete_echo_response_pairs=True, usb_errors=0,
    erase_or_program_commands_observed=False, flash_data_bytes_transmitted=0,
    full_write_completed=False, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    limitation='No full-write protocol captured. Similarity to older E1 failures does not prove the same internal exception. No automatic retry or compatibility bypass.')
(here / 'preparation-audit.json').write_text(json.dumps(out, indent=2)+'\n')
print(json.dumps(out, indent=2))
