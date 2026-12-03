# Read Full BMS46 Q28G — 2026-11-15

BMW Lab 0.7 adds a logical Full read through command 06 / mode 0 only.
The firmware, calibration and transport data are never edited. Voltage polling,
programming, erase, reset and diagnostic authentication remain absent.
The previous executable and sources are in `backups/v0.6_before_full`.

## Reproduced QuickFlash 1.06 plan

Two offline Read Full / Save executions produced identical 256 KiB files.
The complete second trace contains 2202 memory requests / 211136 bytes.
The application matches every request, including sector boundary chunks.
The fixture and independent audit are in `quickflash106_offline`.
These are explicitly **simulations**, not live ECU backups.

Read ranges, end exclusive: `[000000,004000)`, `[008000,01335E)`,
`[014000,037562)`, `[03F000,040000)`.
The other 51008 bytes are FF padding, not physically read data.
This is a logical Full compatible with the observed QuickFlash layout, not
a complete physical image of every chip region or every ECU memory.

## Validation in BMW Lab

- 808 offline checks passed, including the existing Partial tests.
- Unknown profiles, altered descriptor layout, VIN mismatch, bad CRC,
  incomplete frames and cancellation stop without a completed BIN.
- Boot, program and calibration CRCs use the firmware-derived CRC-16/ARC
  algorithm. The reviewed Q28G descriptor layout is checked before use.
- The program CRC covers a gap represented by FF; its validity does not
  independently verify the physical contents of that gap.
- Optional double read compares every acquired byte. Default is one pass.
- Full access is explicit at both exchange and FTDI wire level. Partial
  and Identify retain their previous request allowlist.
- All BIN saves are unique, checked on disk, and accompanied by coverage
  ranges, SHA-256, calibration SHA-256, CRCs, timing and retry count.
- UI smoke rendering checked: Full and optional double read are visible,
  no clipped operation buttons, no hardware access on startup.

## First real BMW Lab attempt

Executable SHA-256: `c39876853d2de09a19d146716100b7f6653d7679a9a18ad72e21923991de4e3d`.
Cable: FT232R EOBD2 / Galletto, serial `DEMO0002`.

`first_live_failure.json`: 679 complete blocks, then at `014AE0` only 84 of
98 response-body bytes. Two subsequent native reads returned zero bytes.
No retransmission, FT_Close status 0, no completed BIN. Sampled UART status
reported no errors; this does not rule out an earlier unsampled fault.
Comparison with the offline fixture suggests a missing 14-byte interior span.
The source of the loss is not established.

## Real QuickFlash control read and Save

The copied executable is byte-identical to the installed QuickFlash 1.06.
Its local proxy forwards to System32 D2XX and only permits IDENT, metadata,
VIN and the exact captured Full blocks. No 07, 90, flash or erase requests
are permitted. The proxy guard checks passed before connecting.

The UI reported `Full read complete`, elapsed **06:35**. At `01EC20`, however,
both the echo read and header read returned zero bytes. QuickFlash advanced
to `01EC80` without receiving the missing block. In the saved BIN it repeated
the preceding 96-byte block. The program CRC is invalid: stored 8294,
calculated 2B28. Boot 3B15 and calibration E868 still validate.

The saved file also differs from valid received data at five addresses:
`028E27`, `02905B`, `02965E`, `02968A`, `02968B`. This is an observed change
between RX and the saved image; the exact processing stage is not established.
BMW Lab does not reproduce those changes. Details in `save_changes.json`.

The rejected file is isolated as
`quickflash106_live/QuickFlash_full_READ_ERROR_DO_NOT_FLASH.bin`.
Evidence: `proxy.log`, `fault_audit.json`, `save_changes.json` in that directory.
The result confirms that the communication problem is not exclusive to BMW Lab.
It does not establish whether the cable, USB, driver, bench wiring or ECU
response timing caused the loss.

## Second real BMW Lab attempt

The same executable stopped at `0208A0` after 1185 complete blocks, again
84/98 body bytes followed by two empty native reads. No retry or saved BIN.
See `second_live_failure.json`. This was a different address, so the first
incident was not a reproducible unreadable memory boundary.

## Cross-capture analysis, not a saved backup

The valid frames from QuickFlash cover 211040 bytes; the second BMW Lab attempt
also received the missing 96-byte block. All overlapping bytes agree. Combining
only these valid responses **in memory for analysis** gives the three correct
CRCs: boot 3B15, program 8294, calibration E868. No combined BIN was written.
This is not substituted for a complete, independently validated read session.
See `cross_capture_crc_analysis.json` and its reproducible script.

The actual ECU program CRC is 8294, different from the offline stock fixture
54BC. The app checks calculated versus stored CRC, not a hardcoded stock value.
It preserves the live data and does not normalize the five QuickFlash changes.

## Diagnostic isolation trial

A subsequent build suppresses modem-status polling between successful Full
response segments, while retaining opening, error and closing diagnostics.
Partial and Identify keep their existing diagnostics. Request plan, timeouts,
speed, framing checks and CRC validation are unchanged. 808 checks passed again.
This tests an instrumentation/timing hypothesis, not an established root cause.

Trial executable SHA-256:
`73a3021d43545df098bca680150e229147cf6f8b5827eff5568eca689b44b624`.
The prior executable and relevant sources are in `before_reduced_diagnostics`.
This trial also failed: at `0015C0`, 84/98 bytes, after 58 complete blocks.
See `reduced_diagnostics_failure.json`. Removing successful-segment status
polling alone did not prevent the fault.

## Pacing isolation trial

The next build retains the exact 96-byte request plan but waits 40 ms before
each block. This is a conservative pacing trial, not a proven repair.
Partial remains at gap 0. Full reports its selected gap in JSON and the log.
811 offline checks passed, including cancellation with pacing enabled.
Executable SHA-256:
`5b9ea8f990462b12f3c3c3d1c9936c654341fe92121beab3ae8209445769a786`.
The first paced attempt completed in **495.461 s** (8 min 15.5 s), with
2202 valid blocks, zero retries, zero incomplete native segments, and FT_Close 0.
Independent reconstruction from its RX log exactly matches the saved file.
CRCs: boot 3B15, program 8294, calibration E868, all valid.
SHA-256: `79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5`.
BIN: `reads/WBA00000000000001_BMS46_20261115_133549_355_c5ce2439_full_logical.bin`
(relative to the project root). Audit: `paced_audit.json`.

`live_capture_comparison.json` confirms all **211040 valid bytes** captured
from QuickFlash match this Full. The missing 96-byte QuickFlash block is
explicitly excluded. Saved BINs differ at 89 bytes: 84 differences in the
repeated/missing block plus the five changes QuickFlash made to valid RX data.
The BMW Lab calibration SHA matches the prior good live Partial reference.

A repeat with the same build and pacing completed in **494.671 s**, with
zero retries and zero incomplete native segments. Its entire saved 256 KiB
file is byte-identical to the preceding completed Full, including the areas
outside the firmware CRC ranges. See `paced_repeat_audit.json`.
Second BIN: `reads/WBA00000000000001_BMS46_20261115_134500_342_951d1518_full_logical.bin`.
The two operations closed and reopened the cable normally; the assistant did
not change ECU power or cable configuration between them.

These two successes support the current conservative pacing profile. They
do not establish the cause of earlier faults or guarantee future communication.
Full remains marked as in testing. No ECU programming operation was performed.

## Final Partial regression check

After the two completed Full reads, Partial completed in **61.737 s**, with
zero retries, CRC E868, and zero byte differences from the prior good live
QuickFlash Partial. The independent audit also verifies its request allowlist
and saved bytes. See `partial_regression_audit.json`.

Final FTDI enumeration shows the EOBD2 interface available (Flags 0). All
read sessions closed; no QuickFlash, Ronin or BMW Lab read process remains.
No repeated verification beyond these scoped tests was performed after they passed.
