# Successful QuickFlash partial-write captures, 2026-12-02

## Observed outcome

The user closed QuickFlash and reopened the same executable manually from Explorer. Its window title changed from a suffix `fad8H` to `fad8`; this is an observation, not an explanation of E1. The executable and source BIN hashes remained identical. The system FTD2XX.DLL was loaded. The causal difference between application launches is still unresolved.

The user then performed two partial writes. The assistant observed without clicking during these operations. Patch EWS was unchecked in both.

| Capture | Fast write | UI elapsed | Final UI |
|---|---|---|---|
| `read_write5.pcap` | checked | 00:23 | Flash complete; Status: Normal operation |
| `read_write6.pcap` | unchecked | 01:07 | Flash complete; Status: Normal operation |

Capture 5 also contains preceding failed attempts and the application restart. Capture 6 covers the following standard attempt. Do not equate aggregate command counts with a single preparation sequence.

Input: `../quickflash107_live_write_20261202/WBA00000000000001_BMS46_1430940_partial.bin`, 32768 bytes, SHA-256 `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.

## Packet-level checks completed

- Both PCAP files parsed without truncation. All DS2 frames have valid length and XOR, no rejected/trailing bytes.
- Every transmitted request has its exact cable echo and one complete response in each trace: 174 requests in capture 5, 163 in capture 6.
- USB endpoint descriptors from the validated reading establish bus 2, device 2, IN 0x81, OUT 0x02, 64-byte packets.
- Both programming traces contain an initial 96-byte FF transfer at 0x8010, followed by 134 contiguous data transfers: 133 of 246 bytes and one of 34 bytes.
- Those 32752 data bytes cover 0x8010 through 0xFFFF and match the source BIN starting at offset 0x10 exactly. All observed 07/02 replies echo the subcommand/address/length and end with status byte 01.
- The first 16 input bytes are not sent as data in these 07/02 transfers. This does not independently establish how the ECU creates or updates the header/validity marker.
- Capture 5 has 16 USB completion statuses 0xC0010000, all before the programming payload, around application close/reopen. They are preserved in the report rather than removed. No DS2 request/response is missing. Capture 6 has zero nonzero USB completion statuses.
- Payload transfer span: 12.606188 s fast, 57.184270 s standard. Median gap between full-sized payload requests: approximately 94.34 ms fast and 425.27 ms standard. These are measurements, not safe universal timeout values.

`audit_program_payload.py` is offline only. See `payload_write5/summary.json`, `payload_write6/summary.json`, and the complete `decoded_write5/report.json` / `decoded_write6/report.json` for packet data and timing.

## Differences requiring interpretation

The fast run has additional command 0x91 exchanges before payload and after finalization. The standard run does not. Preparation also contains varying 0x90 parameters; these must be understood from the firmware/protocol, not hardcoded from one captured session. Some requests receive FF or A1 before subsequent progress; therefore treating every non-A0 reply as either universally fatal or universally ignorable would be incorrect.

## Remaining work

1. **Completed:** post-reset readback after the latest standard write. The user saved `WBA00000000000001_BMS46_1430940_partial_last.bin` at 23:41:38 local; QuickFlash showed Partial read complete, elapsed 01:02. It matches the earlier readback exactly (SHA-256 `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`), CRC E868 is valid, and bytes from input offset 0x10 match both captured programming payloads. Compared with the input BIN, only offsets 0–3 differ: FF FF FF FF becomes AA 55 AA 55, as in previous readbacks. This difference is reported explicitly, not normalized. See `../quickflash107_live_write_20261202/POST_USB_STANDARD_WRITE_VERIFY/verification.json` and the archived `verified_readback.bin`.
2. Correlate each preparation, erase, transfer, status and finalization step with BMS46 Q28G handlers. Keep observed facts separate from inferred semantics.
3. Implement an offline protocol model and fault scenarios, especially partial/late responses and loss of power/connection. Do not automatically replay erase/program requests after a timeout.
4. Only then validate a narrowly scoped original partial writer on the authorized bench with exact ECU/firmware/file checks and documented recovery limits.

The application reported success and the transmitted payloads are complete. **Our own hardware writer is not yet implemented or validated.** These files are evidence, not an executable write/replay procedure.

## Capture hashes

- `read_write5.pcap`: `b768af33378a46d0454c6edaad57de84847d7cf12814db5fcee884c4ede45e58`
- `read_write6.pcap`: `9a27207e91fd2f437423a1d925932925914d4f57329791bda4646ccb526057d7`
