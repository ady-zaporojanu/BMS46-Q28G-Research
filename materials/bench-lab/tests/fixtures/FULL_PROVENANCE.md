# Q28G Full fixture provenance

`q28g_full_logical.bin` is **offline simulated data**, not a new ECU backup.
It was saved through the unmodified QuickFlash 1.06 Read Full / Save UI on
2026-11-15 using the fake D2XX transport from `fake_actual_profile.cpp`.
The fake library cannot open a real device. Installed QuickFlash was not modified.

Executable SHA-256: `a675257fa47712f3eab191da13f061c44fe9d709dfbbe65a6934482ab5c0ede9`.
Fixture SHA-256: `5e6e97e70e0baf92a7caae86f45363d1ec0f21881dbe0db07caa1bd42cb8f144`.

`q28g_full_plan.txt` contains address / decimal length for all 2202 requests
of the second controlled execution. The first execution's log missed records
while another process read that log; its saved BIN is nevertheless identical
to the second saved BIN. Only the complete second trace supplies the test plan.

Evidence: `evidence/full_read/quickflash106_offline/` from the project root.
`second_trace_audit.json` independently reconstructs the saved file from RX
frames and checks the boot/program/calibration CRCs (3B15 / 54BC / E868).

211136 bytes are transferred. The 256 KiB output has 51008 additional bytes
filled with FF. Read and filled ranges are recorded separately by the app.
Matching this fixture proves reconstruction compatibility for these simulated
inputs; live reliability and a same-ECU QuickFlash comparison require separate tests.
