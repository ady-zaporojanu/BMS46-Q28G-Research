# Subsequent original-instance flash — observed 2026-12-02

After the user requested monitoring again, the instrumented QuickFlash process was no longer listed. A different QuickFlash 1.07 process was running from:

`C:\Users\REDACTED\Downloads\BMS46-Quickflash-uz3ise\BMS46 Quickflash\BMS46 Quickflash.exe`

Its visible window showed the following completed sequence:

```
Preparing ECU...
Flashing partial...
Finalizing flash...
Flash complete. Turn off ignition for 10 seconds to reset ECU
Status: Normal operation
Time: 00:23
```

The loaded BIN displayed was `D:\BMW Lab\evidence\quickflash107_live_write_20261202\WBA00000000000001_BMS46_1430940_partial.bin`. Fast write was checked; Patch EWS was unchecked. The screenshot showed controls available again. UI Automation text was stale (still Preparing ECU / disabled controls), so this result is based on the visible screenshot, observed twice.

Read-only inspection of loaded modules found `C:\Windows\SYSTEM32\FTD2XX.DLL`; the recording wrapper and exception observer were not listed. The earlier capture file ended at 20:37:48 UTC. Consequently, this successful-looking operation was **not captured at protocol level by our wrapper**. The previously audited E1 attempt remains a separate failed attempt; do not describe its log as the successful write trace.

This changes the diagnosis: a successful completion in the uninstrumented instance means the earlier Substring exceptions alone do not prove an unavoidable QuickFlash defect. Instrumentation/environment differences and actual input differences require investigation. Do not patch the application's parser on the basis of the earlier failure alone.

At this point completion is reported by QuickFlash only. The requested ignition reset and an independent readback comparison have not yet been verified. No additional flash was launched by the assistant during this monitoring check.

The displayed input file was checked on disk: 32,768 bytes, SHA-256 `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`, matching the unchanged original partial used in the earlier attempt. The input file bytes therefore do not explain the different result.
