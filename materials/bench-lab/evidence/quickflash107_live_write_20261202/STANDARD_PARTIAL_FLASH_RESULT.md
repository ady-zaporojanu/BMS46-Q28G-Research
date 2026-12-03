# Second original-instance partial flash: Fast write OFF

Date: 2026-12-02, local timezone UTC+02:00.

The user explicitly requested another partial flash without Fast write. The assistant unchecked Fast write and visually verified that both Fast write and Patch EWS were unchecked. The previously loaded input path was confirmed in the Flash log, and its on-disk SHA-256 was checked again:

`WBA00000000000001_BMS46_1430940_partial.bin`

32,768 bytes; SHA-256 `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.

The assistant pressed Flash Tune. The user personally accepted Legal Certification Required and replied `gata`. Monitoring then observed a new appended sequence below the earlier successful flash:

```
Preparing ECU...
Flashing partial...
Finalizing flash...
Flash complete. Turn off ignition for 10 seconds to reset ECU
Status: Normal operation
```

Final displayed elapsed time: **01:07**. The Flash Tune / Identify / Load BIN buttons were visually enabled again. Fast write remained visibly unchecked. The UI Automation tree was stale during polling; the above outcome was confirmed from the actual rendered screenshots.

This operation ran in the original Downloads QuickFlash 1.07 instance using its physical driver, not the capture-wrapper instance. No protocol trace was captured for this write. Completion is the application's reported result. A new power cycle and readback after this second flash have not yet been verified. The existing POST_FLASH_VERIFY results refer to the preceding flash only and must not be presented as validation of this second flash.

Follow-up completed: the user subsequently reported the power cycle, and a fresh Read Tune completed in 01:02. See `POST_STANDARD_FLASH_VERIFY/RESULT.md` and `verification.json`. The new partial matches the previous readback exactly, has valid CRC E868, and retains the same four-byte header difference from the written input.
