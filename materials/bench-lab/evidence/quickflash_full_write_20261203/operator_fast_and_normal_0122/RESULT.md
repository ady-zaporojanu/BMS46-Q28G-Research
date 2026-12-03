# Operator full fast and full normal captures — 3 December 2026

## Result and scope

The operator performed both writes in the original QuickFlash 1.07. The assistant
only observed and recorded USB traffic; it did not press Flash or issue ECU jobs.
QuickFlash reported `Flash complete` and `Status: Normal operation` for both runs.
The checkbox `Patch EWS` was unchecked. The continuous capture started before the
first write and stopped after the second completed. Capture processes are stopped.

| Run | QuickFlash displayed time | Capture interval including preparation/final responses | Data blocks with matching positive ACK |
| --- | --- | --- | --- |
| Full fast | 01:39 | 101.471173 seconds | 892 / 892 |
| Full normal | 06:28 | 390.149412 seconds | 892 / 892 |

**No independent post-full ECU readback has been performed.** These are successful
QuickFlash UI results with complete decoded request/response evidence, not proof
that a native BMW Lab full writer works. No native full writer was implemented here.
Power cycling between the runs was not independently observed. The UI requested
ignition off for 10 seconds after completion; this capture does not establish that
a power cycle is optional or mandatory for every subsequent operation.

## Input and provenance

The operator selected `C:\Users\REDACTED\Documents\WBA00000000000001_BMS46_1430940_fullread.bin`.
Its exact 262144-byte copy is `operator-selected-full.bin`.

- Input SHA-256: `a8d31985d9cdfb0ad708f1a5f8cca68f5bdf478ce2204f7f20ddd17757f0ca57`.
- PCAP SHA-256: `3444e91ad6e7d4e362f27b82fde2c992894eac239047b6992e041145f2292638`.
- Input checksums: Boot 3B15, Program 54BC, Calibration E868; each matches the previously reviewed Q28G calculation ranges.
- This input differs by **234 bytes** in the program/data region from the earlier
  bench backup (SHA-256 `79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5`).
  These were not unchanged-firmware trials. See `source-comparison.json`.
- The prior E1 attempt in `../standard_trial01` used the other BIN and is separate
  evidence. Its root cause remains unproven.

## Offline validation

`audit_full_writes.py` re-decodes the original PCAP, checks the saved TX/RX streams,
and validates every request echo, data-frame length, response address/count and
the observed response status byte 01. It never opens a device.

- 1857 TX frames and 3710 RX frames including cable echoes.
- Zero captured USB completion errors and zero rejected or trailing DS2 bytes.
- All 1784 data-transfer frames have matching positive responses.
- Fast and normal send exactly the same ordered addresses, lengths and data bytes.
- Every BIN-addressed transmitted byte equals the selected input: zero mismatches.
- 210322 BIN-addressed bytes per run, plus a 2736-byte high-address transfer and
  a 96-byte FF prefill later superseded by calibration data.

There are four echo-only control requests: indices 13, 14, 942, 943. These explain
why the RX frame count is four short of twice TX; no data ACK is absent. Other
control replies include FF and A1. They are preserved in the audit and must not be
silently treated as A0 responses. Both runs show the same pattern.

## Observed transfer layout

Ranges below are start-inclusive, end-exclusive. They describe the captured wire
addresses, not a general-purpose memory map or a validated erase map.

| Range | Bytes | Blocks per run | Observation |
| --- | ---: | ---: | --- |
| 000000–004000 | 16384 | 67 | Matches input |
| 010000–01335E | 13150 | 54 | Matches input |
| 014000–0144B0 | 1200 | 5 | Matches input |
| 0144D0–037562 | 143506 | 585 | Matches input |
| 03F000–03FCFE | 3326 | 14 | Matches input |
| 03FFFC–040000 | 4 | 1 | Matches input |
| FF0000–FF0AB0 | 2736 | 31 | Identical in both runs; purpose still unverified |
| 008010–008070 | 96 | 1 | FF prefill |
| 008010–010000 | 32752 | 134 | Matches input; follows prefill |

Most ordinary blocks carry 246 data bytes. The high-address sequence uses thirty
91-byte blocks and one 6-byte block. Its payload is preserved separately for each
run; it has not been identified as executable code, a loader, or an algorithm.

Not every byte in the 256 KiB logical BIN is directly transmitted. Omitted ranges
are 004000–008010, 01335E–014000, 0144B0–0144D0, 037562–03F000,
and 03FCFE–03FFFC. The first four contain only FF in this input; the last contains
74 non-FF bytes. Their handling/preservation must be understood before implementing
a writer or deciding how to compare an ECU readback. Do not equate omission with
confirmed erasure or preservation.

## Fast versus normal

Fast has one additional ECU command 91 at TX index 17, followed by FTDI SET_BAUD
setup `40 03 18 00 00 00 00 00`. After its final exchange (index 928), the host sends
`40 03 38 41 00 00 00 00`. Normal has no command 91 in its write sequence. The
payload itself is unchanged between the modes. Exact timestamps, control requests,
and replies are in `full-write-audit.json` and the per-run sequence JSON files.

Each run ends with three command-0A requests: two A1 replies, then an A0 reply;
additional identification/control exchanges follow. These observations must be
modeled as state transitions with bounded waits, not replayed with guessed delays.

## Files and reproduction

- `quickflash-full-capture.pcap`: continuous raw evidence.
- `decoded/report.json`, `decoded/tx.bin`, `decoded/rx.bin`: decoded USB and DS2 data.
- `fast-sequence.json`, `normal-sequence.json`: exact timestamped request/echo/reply groups.
- `fast-blocks.json`, `normal-blocks.json`: addressed payloads and matching responses.
- `fast-high-address-payload.bin`, `normal-high-address-payload.bin`: isolated high-address data.
- `full-write-audit.json`: assertions' derived results, ranges, responses and limitations.
- `observations.txt`: timestamped UI observations.
- `selected-bin-hashes.json`, `normal-selected-bin-hash.json`: operator input provenance.
- `evidence-sha256.json`: hashes of evidence files after the audit.

Run offline with Python from this folder:

```powershell
python .\audit_full_writes.py
```

The audit imports the existing `../../usb_capture_tools_20261202/decode_usbpcap.py`.
Keep that decoder with the evidence when moving the directory. Raw captures and
firmware include vehicle identifiers; this directory has not been published.

## Remaining work

1. Perform independent full readback when QuickFlash is idle and the operator is
   finished; compare transmitted ranges, checksums and any preserved/regenerated regions.
2. Resolve high-address payload purpose, skipped ranges, erase boundaries and
   control-state semantics from evidence and firmware analysis.
3. Implement and test a native full-write state machine offline, including failures,
   timeouts and recovery behavior, before a separately planned hardware trial.

