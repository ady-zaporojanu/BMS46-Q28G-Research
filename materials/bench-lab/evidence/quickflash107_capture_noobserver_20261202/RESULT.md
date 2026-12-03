# Capture without .NET observer — read probe only

The same unmodified QuickFlash 1.07 executable/runtime and the same transparent FTDI wrapper/physical backend were copied into a fresh directory, without AppDomainManager configuration or ExceptionObserver.dll. The wrapper's offline test passed again. Loaded transport paths were recorded in `loaded-transport.json`.

Read Tune identified the physical BMS46, showed E1, issued 256 polls `12 09 07 0F 00 00 00 00 13` with A2 replies, and then performed 342 read blocks spanning 0x8000–0xFFFF. The operation completed in 02:08. The Save dialog was cancelled so no prior readback could be overwritten; the full readback was reconstructed independently from the recorded replies instead.

`audit_read.py` verified sequential log counters, successful FTDI byte counts, echo matching, frame XORs and address/count continuity. `CAPTURE_RECONSTRUCTED_READBACK.bin` equals the post-standard-flash reference exactly: SHA-256 `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`.

No Flash Tune was executed in this probe. Removing the .NET observer alone did not remove E1. The underlying cause is not established, and the wrapper is not accepted as a faithful write-capture environment. The application was closed normally after the read completed. The next prepared approach is external USBPcap recording; see `../usb_capture_tools_20261202/README.md`.
