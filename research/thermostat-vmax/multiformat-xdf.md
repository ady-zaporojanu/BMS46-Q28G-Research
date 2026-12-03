# Q28G Thermostat / VMAX — Galletto and QuickFlash, v1.1

18 constants + one six-point table, retaining the reviewed v1.0 formulas,
unsigned widths and big-endian 16-bit duration. **Firmware 01119700F000Q28G only.**
Revision 7510883 has not been verified. These definitions do not change a BIN
until you edit/save it in TunerPro; they do not correct checksums or approve flashing.

## Alegerea XDF-ului / Which XDF to select

| BIN layout | Exact size | XDF filename contains | Full address minus |
|---|---:|---|---:|
| Galletto partial, identifier at file 0x0000 | 32,768 bytes | `GALLETTO32` | `0x8010` |
| QuickFlash partial, identifier at file 0x0010 | 32,768 bytes | `QUICKFLASH_PARTIAL32` | `0x8000` |
| QuickFlash Full address layout, identifier at file 0x8010 | 262,144 bytes | `QUICKFLASH_FULL256` | `0` |

Identifier: the exact 16 ASCII bytes `01119700F000Q28G`.
File size and identifier are necessary checks, but alone do not prove compatibility.
Both partials are 32KB and are **not interchangeable**. A single fixed-address XDF
cannot use all three layouts without changing its addressing configuration.
Use the separate definition, without manual base-offset changes or byte swapping.

În TunerPro deschizi BIN-ul prin **File > Open Bin**, apoi XDF-ul corespunzător
prin **XDF > Select XDF**. Păstrează originalul și salvează editările în alt fișier.
XDF-ul nu convertește un parțial în Full și nu schimbă metoda de scriere a interfeței.

## Address cross-check

| Item | Galletto partial | QuickFlash partial | Full |
|---|---:|---:|---:|
| Thermostat speed request | 01E2 | 01F2 | 81F2 |
| High IAT request | 01E4 | 01F4 | 81F4 |
| High outlet temperature request | 01E6 | 01F6 | 81F6 |
| High coolant threshold / target | 0215 | 0225 | 8225 |
| Target WITH detected A/C equipment | 0216 | 0226 | 8226 |
| Target WITHOUT detected A/C equipment | 0217 | 0227 | 8227 |
| Speed-request release delay, 16-bit BE | 024A | 025A | 825A |
| RPM axis, six bytes | 025A | 026A | 826A |
| RAW throttle thresholds, six bytes | 0260 | 0270 | 8270 |
| VMAX main threshold | 23A7 | 23B7 | A3B7 |

Formulas: speed `X`; absolute temperature `X * 0.75 - 48`; temperature margin
`X * 0.75`; RPM axis `X * 40`; throttle thresholds **RAW**, not degrees.
Delays remain task calls, not proven seconds. All eighteen addresses are in
`verification.json`. Stock RPM: 720, 2000, 3600, 4680, 4880, 5120;
stock RAW thresholds: 75, 103, 109, 118, 51, 39.

## Read-only compatibility check (Python 3)

Run from the extracted package directory:

```powershell
python .\check_thermal_bin.py "C:\path\original.bin"
```

The checker identifies the layout and compares bytes outside the defined
editable ranges to the known references in `layouts.json`. It reports the matching
XDF, hash and calibration checksum (plus boot/program checksums for Full).
It never writes or repairs a BIN. `MATCHED_REFERENCE`/`MATCHED_LAYOUT_EDITED`
describe a definition/layout match, **not approval to flash**. `UNVERIFIED_CONTENT`
means further analysis is needed; the script does not select an XDF for it.
Unrelated modifications can legitimately cause this conservative rejection.
After edits, `CHECKSUM_MISMATCH` is expected until a separately verified checksum
procedure is applied. TunerPro save alone did not correct it in the prior test.

## Evidence and limits

- Existing reviewed Galletto XDF v1.0 is left unchanged.
- The actual QuickFlash 1.06 partial was compared byte-for-byte to the calibration
  slice of the independently read BMW Lab logical Full.
- Every defined scalar, RPM-axis and table-value byte agrees across those
  references and the canonical Q28G at the rebased addresses.
- XML structure, widths, byte order, formulas, bounds, overlapping regions,
  numerical inverse conversions and in-memory edit locations are checked.
- The Full layout is validated against canonical and BMW Lab logical Full data.
  A logical Full can contain unread regions filled by the reader; layout support
  does not certify a complete physical flash dump.
- The archived QuickFlash Full named `READ_ERROR_DO_NOT_FLASH` has a known missing
  read block and an invalid program checksum. It is explicitly rejected, even
  though its thermostat/VMAX bytes look plausible. Do not use that file for writing.
- No new vehicle reads, ECU writes or physical calibration tests were performed.
- The v1.0 Galletto definition had six separate TunerPro UI save/reload tests.
  The v1.1 generator verifies relocation offline; it does not claim those older
  UI tests were repeated on every v1.1 definition.
- No recommended modified values, checksum plugin, BINs or unrelated maps included.

Reproduce from the research repository with
`python tools/build_thermal_multiformat_xdf.py --workspace "D:\BMW Lab"`.
Sources: the project's reviewed Galletto generator, canonical Q28G, captured
QuickFlash partial and BMW Lab logical Full. See `galletto-xdf.md` and the
thermostat research documentation for machine-code evidence and attribution.
