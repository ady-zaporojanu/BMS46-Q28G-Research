"""Offline audit of the failed standard Flash Tune preparation."""
import json
import hashlib
from pathlib import Path
from decode_usbpcap import decode

root = Path(__file__).resolve().parent
blob = (root/'read_write4.pcap').read_bytes()
report, streams = decode(blob, 2, 2, 0x81, 2, 64)
for parsed in report['ds2'].values():
    assert not parsed['rejected_byte_offsets'] and not parsed['trailing_bytes']
assert not report['usb_errors']
tx = [bytes.fromhex(f['hex']) for f in report['ds2']['TX']['frames']]
rx = [bytes.fromhex(f['hex']) for f in report['ds2']['RX']['frames']]
expected = [bytes.fromhex(x) for x in ('12 04 00 16', '12 04 0D 1B', '12 09 06 00 03 FD 60 0D 8E')]
assert tx == expected * 2
assert rx[::2] == tx and len(rx) == 12
assert all(r[2] == 0xA0 for r in rx[1::2])
assert rx[1:6:2] == rx[7:12:2]
original = root.parent/'quickflash107_live_write_20261202/UNCHANGED_0000001_partial.bin'
assert hashlib.sha256(original.read_bytes()).hexdigest() == '9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'
summary = dict(status='STOPPED_BEFORE_ERASE_OR_PROGRAM',
    observed_ui='Preparing ECU... E1 Error preparing ECU; Time 00:00; controls enabled',
    fast_write=False, patch_ews=False, transport='Original QuickFlash + Windows FTD2XX.DLL; separate USBPcap recorder',
    pcap_sha256=hashlib.sha256(blob).hexdigest(), usb_errors=0,
    identification_commands=3, preparation_commands=3,
    positive_responses=6, responses_identical_before_and_during_attempt=True,
    erase_or_program_commands_observed=False,
    preparation_requests=[x.hex(' ').upper() for x in expected],
    input_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
    exception_observed_in_this_run=False,
    interpretation='Same preparation boundary as earlier E1 traces. Earlier offline observer found a Substring length exception; USB capture cannot itself prove the managed exception in this run. No successful write protocol captured.')
(root/'decoded_write4/audit.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
