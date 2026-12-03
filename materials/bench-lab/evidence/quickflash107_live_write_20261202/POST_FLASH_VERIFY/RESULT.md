# Post-flash partial readback

After the user reported the requested power cycle, the original QuickFlash 1.07 instance identified BMS46 with VIN WBA00000000000001 and firmware-labelled value 1430940. Read Tune completed in 01:02. The result was saved to this separate folder; no existing input was overwritten.

The saved readback is 32,768 bytes. Compared with the input used for the successful-reported flash:

- Offsets 0x0000–0x0003: `FF FF FF FF` became `AA 55 AA 55`.
- All remaining 32,764 bytes match exactly.
- This is **not a byte-for-byte identical readback**. Do not mask the four bytes to claim an exact match.
- The pattern resembles a programming/validity marker, but its precise meaning and provenance have not been independently established in this check.

CRC uses the current project implementation in `D:/BMW Lab/src/Partial.cs`, for a partial based at logical 0x8000: CRC-16/ARC over offsets 0x0040–0x7FF9, stored big-endian at 0x7FFA. The older historical helper with base 0x8010 does not apply to this QuickFlash read format. The changed first four bytes are outside the CRC-covered range.

Run `python verify.py` for byte differences, hashes and CRC results in `verification.json`. This verifies the partial region only, not the complete firmware or engine operation. No further flash was performed during verification.
