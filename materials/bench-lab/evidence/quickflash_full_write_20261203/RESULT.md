# QuickFlash Full preparation — 3 December 2026

## Later operator-run full captures

After the preparation-only attempt documented below, the operator selected a
different BIN and completed full fast (01:39) and full normal (06:28) in QuickFlash.
Both were captured continuously and audited offline: 892 matching data ACKs per
run, identical fast/normal payloads, and zero differences from the selected BIN
within the transmitted BIN-addressed ranges. Independent post-full readback remains
pending. See the full capture report (`operator_fast_and_normal_0122/RESULT.md`).
The earlier E1 result below remains valid for that separate attempt.

The operator then completed two further full writes with Patch EWS checked: fast
(01:39) and normal (06:28). Both were captured passively and audited, with 892
matching positive data responses per run and identical payloads between modes.
There are seven payload-byte differences against the same-input non-patch trials.
No independent readback or functional EWS verification was performed. See the
EWS Patch capture report (`operator_ews_fast_and_normal_014204/RESULT.md`).

## Outcome

**Full writing did not start.** QuickFlash 1.07 displayed `Preparing ECU...`,
`E1`, `Error preparing ECU. Try restarting.`, time 00:00 and zero progress.
The independent USB capture contains three identification/read commands with
positive replies and correct echoes. No erase, programming command, or firmware
payload was transmitted. No automatic retry was made.

The original QuickFlash executable was used from the user's Downloads directory,
without a recording DLL or exception observer. The Disclaimer dialog was observed;
it disappeared before another assistant UI action. The next observed state was E1.

## Input and settings

- ECU BMS46 Q28G, VIN WBA00000000000001, FT232R DEMO0001.
- Original file: `reads/WBA00000000000001_BMS46_20261202_192807_514_29a15b9e_full_logical.bin`.
- Local copied input: `UNCHANGED_0000001_full_logical.bin`, 262144 bytes.
- SHA-256: `79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5`.
- Independent original read-log audit passed: 2202 requests, zero retries,
  Boot CRC 3B15, Program CRC 8294, Calibration CRC E868.
- Byte-identical to the independently read Full from 15 November.
- 211136 bytes acquired; 51008 bytes are logical FF padding, not a physical chip dump.
- QuickFlash loaded this file and enabled Flash Full. This is file acceptance,
  not validation of the unobserved full erase/write protocol.
- Fast write unchecked; Patch EWS unchecked. No modifications requested or applied.

## Captures

`quickflash-full-capture.pcap` at this directory level records preparation,
including the tail of BMW Lab's post-reset verification and both QuickFlash
identification operations. Capture began partway through an existing read, so this
is not a complete readback capture. Sixteen USB nonzero completion statuses are
preserved in `preparation-decode/report.json`; both QuickFlash identification
sequences have complete positive responses. No programming occurred in this file.

`standard_trial01/quickflash-full-capture.pcap` records the isolated full-write
attempt. It is the authoritative capture for the E1 outcome: three requests,
three positive replies, no rejected/trailing DS2 bytes, zero USB errors.
`audit_preparation.py` regenerates `preparation-audit.json` independently.
Capture processes were stopped after the attempt and files closed before decoding.

## Fast post-reset verification completed before this attempt

The operator confirmed restarting the bench. BMW Lab then performed two reads:
123.345 s, zero retries, both identical to the pre-fast-write backup, CRC E868 valid.
Evidence: `../bench_writer_native/20261202_225023_004_cff1b7a9/verification_20261202_231459_822_de3d18cd/`.
This verifies the prior partial fast write after the user-confirmed power cycle.

## Remaining work

Investigate this original-instance full preparation failure. Earlier E1 investigations
identified a Substring exception, but this attempt has no managed exception trace,
so its exact internal cause is not established. Do not treat repeated attempts,
an enabled Flash Full button, or partial-write success as full-write validation.
No native BMW Lab full writer has been implemented or qualified by this capture.
