# Real QuickFlash 1.07 partial-write attempt — 2026-12-02

## Outcome

The operator accepted the application's legal certification after Flash Tune was selected. QuickFlash then displayed `Preparing ECU...`, `E1`, `Error preparing ECU`. Progress remained 0%, elapsed time 00:00, and the controls became available again. **No successful flash took place.**

This was a real connection to the bench BMS46, VIN WBA00000000000001, using the physical FTDI driver through a transparent recording wrapper. It was not the earlier simulated ECU or the read-only preflight guard. The original QuickFlash executable was not patched.

## Input and settings

- `UNCHANGED_0000001_partial.bin`: 32,768 bytes, identical to the partial read from this ECU earlier the same day.
- SHA-256: `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.
- Flash Tune; Fast write checked (application default); Patch EWS unchecked.
- This is an unchanged backup, not a claim that the ECU firmware is factory stock.

## Observed communication

At 22:31:22 local time (UTC+02:00), preparation transmitted the same three commands as initial identification:

1. `12 04 00 16`
2. `12 04 0D 1B`
3. `12 09 06 00 03 FD 60 0D 8E`

All six transmissions across identification and preparation completed with FTDI status 0 and full byte counts. Both groups received matching echoes and positive replies with valid frame XOR checksums. **No erase/program command or calibration payload was transmitted.**

At 22:31:22.620 local time, the exception observer recorded `System.ArgumentOutOfRangeException`, parameter `length`, at `System.String.Substring(Int32 startIndex, Int32 length)`. This reproduces the previously investigated preparation/parser failure on physical hardware. The trace does not establish a successful write sequence and does not justify bypassing preparation or inventing write commands.

## Evidence and reproduction

- `capture.log`: timestamped TX/RX records with sequence numbers.
- `managed-exceptions.log`: first-chance exception records.
- `loaded-transport.json`: loaded transport module paths.
- `audit.py` / `audit.json`: offline verification of frame checksums, ordering, byte counts, unchanged BIN and driver/executable hashes. Run `python audit.py` from this folder.
- `capture.cpp`, `forwarders.h`, `offline-test.json`: capture implementation and earlier offline transport test. Logging adds overhead; it is not proof of timing equivalence.

Preserve this directory before relaunching the captured application: its capture file is opened for overwrite at startup. No post-write readback was performed because the attempt never transmitted an erase or program command. Next useful step is to provide the reproducible E1 report to the QuickFlash author or test an author-supplied correction; repeatedly pressing Flash Tune is not evidence of progress.

## Identification after operator power cycle

At 22:33:50 local time the operator reported the bench restarted. Identify was run once, without starting another flash. QuickFlash again displayed BMS46, VIN WBA00000000000001, and its firmware-labelled value 1430940. Capture records 29–42 contain the same three identification/read commands and replies as before the restart; FTDI transfers succeeded. The same Substring exception recurred at 22:33:50.505. Communication is available, but power cycling did not remove the application's parser exception. This identification check is not a full firmware integrity check.

The original write-attempt capture (records 1–28) is preserved in `capture_before_bench_restart_check.log`; `audit.py` prefers this frozen snapshot. `capture.log` additionally includes the post-restart identification.
