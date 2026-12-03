# Operator EWS Patch full fast and full normal — 3 December 2026

## Observed outcome

Both operator-run QuickFlash 1.07 writes displayed `Flash complete` and
`Status: Normal operation`. Patch EWS was checked in both. Fast write was checked
for the first run and unchecked for the second. The assistant observed the UI
and passively recorded USB traffic; it sent no ECU commands and used no UI inputs.

| Run | QuickFlash time | Data blocks | Matching positive data responses |
| --- | --- | ---: | ---: |
| Full / EWS Patch / Fast | 01:39 | 892 | 892 |
| Full / EWS Patch / Normal | 06:28 | 892 | 892 |

Capture began before the first write, remained active between runs, and was stopped
only after the second completion. The recorder and its supervisor were then closed.

**No independent post-write readback or functional EWS/engine test was performed.**
The capture establishes transmitted bytes and replies, not the functional effect
of the checkbox or the correctness of a future native BMW Lab full writer.
Power cycling between the runs was not independently observed. QuickFlash requested
ignition off for 10 seconds after completion; this capture does not establish
whether that step can be omitted for other operations.

## Evidence and comparison

- Raw capture: `quickflash-full-capture.pcap`.
- PCAP SHA-256: `82a5ba7dd8ad7a564188f4c729c8f3964a6f63070904616c394198a448428d9c`.
- Selected input: `C:\Users\REDACTED\Documents\WBA00000000000001_BMS46_1430940_fullread.bin`.
- Preserved copy: `operator-selected-full.bin`, 262144 bytes.
- Input SHA-256: `a8d31985d9cdfb0ad708f1a5f8cca68f5bdf478ce2204f7f20ddd17757f0ca57`.
- Same input bytes as the preceding trials without Patch EWS in
  `../operator_fast_and_normal_0122`.
- 1857 TX frames and 3710 RX frames including cable echoes.
- Zero USB completion errors and zero rejected or trailing DS2 bytes.
- Each data reply echoes the expected operation, address and length, with observed
  status byte 01; all 1784 data-transfer responses pass those checks.
- Fast and normal send identical data blocks in identical address order.
- Each run differs from its non-patch baseline by **7 transmitted payload bytes**.
  This count alone does not distinguish functional changes from checksum updates.
- Block addresses and lengths are unchanged from the non-patch baseline: 892 blocks
  including the high-address sequence and FF prefill documented in that report.
- Four control requests have only cable echoes (indices 13, 14, 942, 943). Other
  control replies include FF and A1. This is the same pattern as the non-patch
  trials; the audit preserves these responses rather than calling every command
  successful. No data-transfer response is missing.
- Command 91 is present in the fast transfer interval and absent in the normal one.

The logical BIN is not transmitted byte-for-byte across its entire size. The skipped
regions and unexplained high-address data remain limitations documented in the
preceding non-patch report; no conclusions about their final ECU contents are drawn.

## Reproducible offline audit

```powershell
python .\audit_capture.py
```

The script imports `../../usb_capture_tools_20261202/decode_usbpcap.py`, re-decodes
the closed PCAP, checks request echoes and positive data responses, and compares
the block layout and payloads against `../operator_fast_and_normal_0122`.
It has no device I/O, patch-generation or writing functions.

Generated outputs:

- `decoded/report.json`, `decoded/tx.bin`, `decoded/rx.bin` — full decoded evidence.
- `capture-audit.json` — validation results and baseline difference counts.
- `fast-sequence.json`, `normal-sequence.json` — timestamped exchanges from the
  initial full-erase request through finalization; earlier identification and
  preparation exchanges are retained in the complete decoded report.
- `fast-blocks.json`, `normal-blocks.json` — transferred payload blocks and replies.
- `observations.txt` — timestamped UI observations and checkbox states.
- `selected-bin-hashes.json`, `normal-selected-bin-hash.json`, `post-run-input-hash.json`
  — provenance of the user-selected file.
- `evidence-sha256.json` — file manifest after the audit.

The capture intervals in the JSON exclude initial identification/preparation; they
are intentionally distinguished from QuickFlash's displayed timer. All evidence
is local, contains vehicle identifiers, and has not been published.

## Outstanding verification

An independent readback is still required to establish the stored ECU contents.
Protocol understanding, recovery behavior and a native full writer remain separate
work. This recording task did not modify the source BIN or implement a patch.
