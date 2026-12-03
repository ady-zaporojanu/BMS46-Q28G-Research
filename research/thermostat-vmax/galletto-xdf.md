# Thermostat / VMAX XDF for the Q28G Galletto partial

For QuickFlash partial (base `0x8000`) and Full (`0x40000` bytes), see the
[v1.1 multiformat definitions and validation](multiformat-xdf.md).
This v1.0 Galletto definition remains unchanged and uses base `0x8010`.

[Download the XDF](../../materials/library/tunerpro/BMS46_Q28G_GALLETTO32_Thermostat_VMAX_v1.0.xdf).

**Firmware: 01119700F000Q28G ONLY. Revision 7510883 is NOT verified.**
The other researcher's reported firmware is 7510883. This package can be shared
as a Q28G reference, but must not be presented as a validated definition for his BIN.
Obtain his original, unmodified partial read before adapting this definition.

## Required file layout

- Exactly 32,768 bytes, corresponding to full-image range `0x8010..0x1000F`.
- Verified original partial SHA-256:
  `709a4c3e15ea865d6d597a507e894a8d337c5efa0e47ee065dbaf168dbdfbe4b`.
- Full-image offset minus `0x8010` equals the address in this XDF.
- The alternative partial starting at `0x8000` is **not interchangeable**.
- Matching size or a few matching stock bytes alone does not prove compatibility.
- Loading an XDF in TunerPro does not automatically verify firmware identity.

## Included definitions

18 constants and one six-point table, grouped into requests, targets, advanced
controller state and VMAX. All titles and explanations are in English.

| Definition | Full offset | Partial offset | Stock displayed |
| --- | --- | --- | --- |
| Thermostat speed request | `81F2` | `01E2` | 186 km/h |
| High IAT request | `81F4` | `01E4` | 60 C |
| High outlet temperature request | `81F6` | `01E6` | 142.5 C |
| High coolant threshold / target | `8225` | `0215` | 114 C |
| Target with detected A/C equipment | `8226` | `0216` | 84.75 C |
| Target without detected A/C equipment | `8227` | `0217` | 99.75 C |
| Throttle threshold RPM axis | `826A` | `025A` | 720..5120 RPM |
| Throttle threshold values | `8270` | `0260` | RAW, not degrees |
| VMAX main threshold | `A3B7` | `23A7` | 205 km/h |
| VMAX upper margin | `A3B8` | `23A8` | 3 km/h |
| VMAX lower margin | `A3B9` | `23A9` | 3 km/h |

Also includes request hysteresis, cold-IAT inhibition and release margin,
initial hot-phase threshold, release delays and throttle qualification count.
The 300-call speed-release delay is a **16-bit big-endian** value. Counts are
task calls, not proven seconds. Temperature margins use `X * 0.75`; absolute
temperature values use `X * 0.75 - 48`. The historical reversed target-mode
captions have been corrected using the machine-code branch.

No fan, SAP, DTC-disable or unrelated maps are included. No modified values are
recommended or pre-applied. Changing a target does not guarantee the physical
temperature; controller state, inputs and cooling capacity also matter.

## Use and validation

1. Preserve an untouched backup of the original partial BIN.
2. Confirm the firmware/layout above. For the other researcher's 7510883 BIN,
   stop at reference inspection until its compatibility has been investigated.
3. In TunerPro: **File > Open Bin**, then **XDF > Select XDF**.
4. Check the displayed stock values against the table and the verification JSON.

The package includes no BIN, checksum plug-in, corrected checksum or flashing
procedure. An edited file is not thereby validated for writing to an ECU.
**The actual TunerPro save test did NOT correct the BMS46 checksum.** The original
calibration checksum is valid; after the six deliberate test edits, the stored
checksum stayed `E868` while the computed value became `C23A`. Do not assume that
saving the BIN or using a particular cable automatically handles this.

[Verification report](galletto-xdf-verification.json): the local partial is exactly
the corresponding full-ROM slice, all defined stock values match, all addresses
fit inside the partial, and XML parses successfully.

[TunerPro save/reload verification](tunerpro-roundtrip-verification.json) now adds
six actual UI edits on a disposable copy: unsigned speed, absolute temperature,
temperature difference, 16-bit big-endian duration, RPM axis and raw table cell.
Exactly the expected seven bytes changed. The saved table/axis and 16-bit value
were reopened and displayed correctly. All 18 scalar definitions and the table
were checked for addresses, widths and equations, with 70,400 numerical
forward/inverse checks. This is not exhaustive UI testing of every value or a
physical calibration validation. The original BIN was reopened afterward.

Rebuild with `python tools/build_thermal_galletto_xdf.py` from the repository.
See [code-backed findings](README.md) and [thermal-system map](thermal-system-map.md).
Schema/axis layout derives from the project's preserved v1.09 Galletto definition;
the corrected descriptions follow the cumulative Q28G analysis. Community research,
including Bartek0x00/BMS46-Wiki, is acknowledged in the repository NOTICE.md.
