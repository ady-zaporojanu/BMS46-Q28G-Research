# QuickFlash Partial write — offline investigation, 2026-12-02

## Current result: E1 parser failure diagnosed; simulated write still incomplete

Updated after run05–run11 on 2026-12-02. **No real write was performed.**

Later update: after the user requested proceeding toward a real rewrite, an identity-only physical preflight reproduced the same Substring exception. See `../quickflash107_live_preflight_20261202/RESULT.md` and its audit. Three identification requests succeeded, no request was blocked, and no erase/program command or Flash Tune action was performed. The statements below about no new hardware attempt describe the earlier offline phase.

QuickFlash 1.07 throws `System.ArgumentOutOfRangeException` (`0x80131502`, parameter `length`) during identification. In the failing path, decimal `1749` is formatted using `X`, producing the three-character string `6D5`. The subsequent `Substring(1, 3)` requires four characters and throws. The observed caller then would concatenate the prefix `0`; that step is not reached. This is a string-range failure in the application, not an ECU negative response.

Evidence:

- `run07/managed-exceptions.log`: the exception occurs both on Identify and on the Flash Tune preparation attempt; the UI reports E1 / Error preparing ECU for the latter.
- `run11/quickflash_d2xx_capture.log`: read-only first-chance exception observation and unwound caller registers; the parsed integer is `0x6D5` (=1749).
- `run11/parser-string-operands.json`: bounded reads of the corresponding parser operands capture `X`, `0`, and `6D5`.
- `run11/identified-parser-code.asm`: the observed caller at method token `06000043`, native return offset `0x244`, passes start `1` and length `3` to the failing substring call.
- `ReproduceE1.cs` / `e1-reproduction.txt`: an independent .NET reproduction produces the same exception, HRESULT and parameter name without loading QuickFlash or any driver.
- `audit_e1.py` / `e1-audit.json`: check captured operands, relevant instructions, original file hashes, isolated driver paths, contiguous logs and absence of programming commands in run05–run11.

The simulated identity response is byte-for-byte identical to the earlier real identity captured in `../quickflash106/live/proxy.log`, including the trailing ASCII `1749`. Thus using that real identity with the same parser is expected to encounter the same bug. **A new real ECU attempt was not made**, so this is not a new hardware test. The meaning and correct intended formatting of this identifier field have not been independently established; do not assume padding or changing the response is a valid firmware compatibility fix.

All copied QuickFlash executables retain SHA-256 `c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb`. Only the isolated fake transport and diagnostic configuration/observer were changed. No licensing, ECU security, compatibility branch or application code was patched. Runtime diagnostic snapshots are private working evidence, not redistribution materials.

## Read capture verification completed

The logger now holds a shared persistent file handle, numbers every line, checks flush failures and refuses simulated transport operations when logging fails. `test_fake_transport.py` / `logger-tests.json` verify a complete 342-block transfer while another thread reads the log, plus failure to open the fake device when its log cannot be opened.

Both run05 and run06 captured **342 contiguous blocks / 32,768 bytes** covering `[0x8000,0x10000)`. Their received data matches the input partial exactly, SHA-256 `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`. See each run's `read-control-audit.json` and `audit_simulated_read.py`. QuickFlash reached its Save dialog, but saving through that dialog was not completed; these are validated acquisition traces, not newly saved QuickFlash BINs.

The ETW session attempt was denied by Windows (administrator rights required); no ETW capture is claimed. Subsequent exception evidence came from local observers in the isolated process. All test application processes were stopped after collection.

## Next required step

Obtain or verify a QuickFlash version that handles this identity correctly, then repeat **offline** preparation and capture the erase/write/verification sequence. The current emulator still blocks mutations. A real flashing trial remains separate: the user has reported a bench ECU and stable supply, but no concrete BIN/write operation has received final confirmation and no real flash has started.

The following sections preserve the earlier investigation and its limitations; their initially unknown E1 cause is superseded by the diagnosis above.

## Earlier result: incomplete, no successful simulated write

User authorization was explicitly **simulation only**. All QuickFlash instances used a local fake D2XX library; the production app, Windows FTDI driver, ECU firmware and source read backups were not modified. No live ECU write was performed.

QuickFlash 1.07 successfully detects the simulated FTDI device, identifies BMS46 and loads the 32 KiB partial. Both Fast write and standard Flash Tune stop at **E1 / Error preparing ECU**. The error appears after identification, before any programming command is captured. Its root cause is not yet established. Do not equate this with a negative response from a real ECU or claim the write protocol is validated.

## Attempts

| Folder | Application | Fake transport | Observed outcome |
|---|---|---|---|
| run01 | 1.06 | Rebuilt read emulator, SIMQ28G identity | Update available; controls disabled; zero TX |
| run02_baseline | 1.06 | Unmodified fake used for prior Full read | Same update message; zero TX |
| run03 | 1.07, newly downloaded by user | Rebuilt fake | Identify and Load BIN work; Fast write and standard Flash Tune both E1 |
| run04 | 1.07 | Prior Full-read fake | Fast Flash Tune also E1; Read Tune proceeds after E1 to 100% and Save dialog |

1.07 executable SHA-256: `c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb`.
Source archive: user's Downloads/BMS46-Quickflash-uz3ise.zip. No license patch, application patch, EWS patch or software update bypass was applied.

The reflection-based OfflineLauncher preloaded the fake but did not expose a usable UI; it was stopped. Direct execution of the copied QuickFlash worked. `isolation.txt` belongs to the failed launcher attempt, not the subsequent direct launches. Loaded process modules were checked independently; run03/run04 contain `loaded-transport.json` with the exact local fake DLL path.

## Captured write preparation

Every attempted Flash Tune produced the same identification sequence in the captured trace:

1. `12 04 00 16` — identity.
2. `12 04 0D 1B` — metadata/address table.
3. `12 09 06 00 03 FD 60 0D 8E` — 13 bytes at logical ROM 0x3FD60 (VIN encoding).
4. UI reports E1 and Error preparing ECU.

No erase, data programming, reset or post-flash verification sequence was captured. The emulator's mutation branches are still blocked. `fake_write.cpp` is a provisional filename, **not an implemented flash emulator**.

The fake exports were compared with the installed D2XX export list; no installed FT_* export was missing. Comparing the simulated device identity with the prior emulator did not resolve E1. These checks do not prove ABI/behavioral compatibility of every function.

## Read control and capture limitation

Read Tune in run04 displayed E1, then continued to Reading partial, 100% and the Save dialog. Saving was not completed; the isolated process was stopped after the dialog did not respond reliably to the UI helper.

The trace records **310 partial blocks / 29,696 bytes**, with a gap `[0x9BC0,0xA7C0)` (3,072 bytes). Therefore this run is NOT an audited complete 342-block capture. An earlier progress message that the read worked refers only to the UI outcome, not byte-level validation.

The log was inspected concurrently during this fast simulated read. The old fake logger opens/closes its log for each line and silently returns when opening fails. Logging loss is a candidate explanation, not established proof of the gap's cause. Future captures must keep a persistent shared log handle and count failed writes, or avoid opening the log until the transfer is finished. Do not infer changed 1.07 acquisition ranges from this incomplete trace.

## Inputs and verification

- Simulated ROM is today's 262,144-byte logical Full read, not a physical complete flash dump.
- Partial is today's unmodified 32,768-byte read.
- Partial equals Full `[0x8000,0x10000)` byte for byte.
- `inputs.json` preserves original SHA-256 values; `audit.py` rechecks them.
- `audit.json` records per-run command counts, DLL/executable/log hashes, local DLL paths and the capture gap.
- No source input or simulated ROM was changed by these attempts.

Run the evidence audit with `python audit.py`. Passing it means the reported evidence and limitations are consistent, **not that flashing succeeded**.

## Earlier investigation plan (see current findings above)

1. Diagnose E1 in QuickFlash's preparation path before extending erase/write emulation. Compare the preparation boundary with prior 1.06 live read evidence; it reached an A2 probe and diagnostic preparation, unlike these runs.
2. Fix loss detection in fake transport logging and repeat a complete offline read control without concurrent log readers.
3. Once preparation reaches actual write commands, implement only the observed subcommands and responses, cross-checking Q28G command07.asm and the input BIN.
4. Capture complete erase / block transfer / completion / verification phases, including failure handling and Fast write differences. Compare simulated memory and headers/checksums with intended input.
5. Real ECU flashing remains outside this authorization and is not validated by these attempts.

Private licensed executables and vehicle-identifying captures in this folder are local working materials, not a prepared public redistribution package.
