# Readback after the second flash (Fast write unchecked)

On 2026-12-02, after the operator reported completing the requested power cycle, Read Tune was run in the uninstrumented QuickFlash 1.07 instance from Downloads. The operation identified VIN WBA00000000000001, displayed `Partial read complete`, reached 100%, and finished in 01:02. Its 32,768-byte BIN was saved in this folder without overwriting either prior input or prior readback.

Offline comparison (`python verify.py`, output `verification.json`):

- Exactly identical to the earlier POST_FLASH_VERIFY readback: 0 differing bytes.
- SHA-256: `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`.
- Calibration CRC-16/ARC: stored E868, calculated E868, valid.
- Compared with the written input: only offsets 0x0000–0x0003 differ, from `FF FF FF FF` to `AA 55 AA 55`; the remaining 32,764 bytes match.
- The four-byte difference is outside the calibration CRC range and has not been normalized away. Its precise firmware semantics were not established in this verification.

The second flash therefore produced the same observed partial content as the first flash. This is post-power-cycle partial readback evidence, not verification of the full firmware or capture of the write protocol. No additional write was performed during this check.
