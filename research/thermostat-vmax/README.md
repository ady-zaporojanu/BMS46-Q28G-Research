# Q28G map-cooling thermostat and VMAX — code-backed findings

Firmware: **01119700F000Q28G**, 262,144 bytes, base `0x00000000`.
SHA-256: `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All ROM addresses below are **full-image offsets**. Do not apply them directly to
a partial file or a different revision. Research date: 2026-11-18.

This investigation follows the community question about thermostat activation,
vehicle speed, WOT and VMAX. It extends the existing local analysis and inherited
[BMS46-Wiki research](https://github.com/Bartek0x00/BMS46-Wiki), not a claim that
the community had never identified these mechanisms before.

**Previous follow-up:** [controller phases, ICL615 fallback and cold-entry counter](controller-transitions.md).
Adds 68,858 bounded cases/steps using the complete original thermostat task,
including the hot-entry100% demand phase, response-dependent transitions, release
delays and a reproduced zero-counter wrap under synthetic cold-entry conditions.
The [new Ghidra snapshot](../../materials/ghidra/Q28G_thermal_transitions_annotated.gzf)
also preserves the previous SAP analysis and its annotations.

**Latest system map:** [sensors, fan coupling, electrical feedback and retention](thermal-system-map.md).
Adds 88,722 bounded cases/steps, 53 selected functions and 6,161 byte-verified
instructions. The [cumulative Ghidra program](../../materials/ghidra/Q28G_thermal_system_annotated.gzf)
preserves all preceding annotations and adds 15 thermal-system notes.

## Findings and confidence

1. The thermostat chain is now tied to a named diagnostic result by exact byte
   transport, and its request, target and output paths were executed offline.
2. VMAX's three existing calibration addresses are corroborated by native code,
   including the **strict inequalities at the hysteresis boundaries**.
3. A callback at `0x1F0CA..0x1F0F9` was absent from the published Ghidra baseline's
   function/instruction inventory. It is now disassembled in a separate project.
   The native actuator dispatcher reaches it for selector `0x4C`.
4. Two historical XDF target-mode captions are reversed relative to machine code.

The [native test suite](../../tests/native_thermostat_vmax.py) passed
**40,128 cases** against the unchanged firmware, using Unicorn 2.1.4's M68020
common instruction subset. This is bounded software evidence, not a physical
thermostat, ECU pin, electrical polarity, sensor or scheduler-frequency test.

## Thermostat identity and control chain

`BMS46DS1` job `STATUS_KFK_TV` sends the read-data request `12 05 0B 03` and
extracts complete-response byte **47**, with identity scaling to percent.
Instruction `0x24A4E` copies RAM **`0xFF8574`** to that response byte.
The routine at **`0x1EAEA`** writes this RAM value and uses it for an output duty
decision. This establishes the thermostat association independently of inherited
provisional function names.

```mermaid
flowchart TD
    A[1F0FA: thermostat task] --> B[1EE0E: activation requests]
    B --> C[1EBB8: select coolant target]
    C --> D[1ECB8: adaptive controller state]
    D --> E[1E934: calculate duty demand FF855E]
    E --> F[1EAEA: output duty FF8574]
    G[DS2 selector 4C: callback 1F0CA] --> H[Override FF855F and flag FF885A bit7]
    H --> F
    F --> I[FF89A6 bit1 to FE60EF]
    F --> J[STATUS_KFK_TV diagnostic result]
```

The periodic task `0x1F0FA` requires `FF8A40.bit0=1` and `FF84A2=0`. These are
software gates; their complete vehicle-state interpretation is not newly established.
The actuator routine is separately called from the scheduler at `0x107FA`.

### Speed and throttle requests

**Speed:** `0x1EEC8..0x1EEFE` updates `FF8554.bit1`:

| Calibration | Stock | Meaning proven in this path |
| --- | ---: | --- |
| `0x81F2` | 186 | Set speed request when `speed >= 186` |
| `0x81F3` | 3 | Clear speed request when `speed < 183` |

Between 183 and 185 inclusive the prior speed-request state is retained.
RAM `FF832D` is also sent by `0x248BC` to response byte 11 and interpreted by
`STATUS_GESCHWINDIGKEIT` with identity `km/h` scaling. Thus these thresholds are
**186 km/h on and below 183 km/h off** for this exact ROM.
This is a request to the thermal controller, not an unconditional full-duty command.

**Throttle/WOT-like request:** `0x1EF6A..0x1F014` uses table descriptor **`0x8260`**,
whose input is the RPM byte `FF8334` and output is threshold byte `FF8572`.
The actual throttle byte is `FF848E`.

| RPM axis raw | 18 | 50 | 90 | 117 | 122 | 128 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Throttle threshold raw | 75 | 103 | 109 | 118 | 51 | 39 |

The existing RPM scaling is 40 RPM/count. Throttle thresholds above are deliberately
left as raw values; the new tests do not independently calibrate throttle degrees.
The native interpolation helper is executed, not substituted by a test stub.

- At or above the interpolated threshold: set the pending bit `FF8554.bit5`.
- Pending qualification reaches **12 calls** (`ROM 0x825C`) from an initial zero
  counter, then sets qualified bit6 and clears pending bit5.
- Below `floor(threshold * 115 / 128)`: clear pending/qualified bits and decrement
  the nonzero counter. The factor is approximately 89.84% of the entry threshold.
- Inside the hysteresis band, pending/qualified state can remain. Consequently
  qualification is not necessarily twelve consecutive samples above the upper threshold.
- If `FF96A4.bit19` or `FF96A8.bit1` is set, this path instead uses the existing
  `FF8498.bit2` WOT-state flag. The complete origin of those two selection flags
  is not newly proved here.

The unit is **task calls, not seconds**. The follow-up establishes 977 PIT ticks
between scheduled control updates; conversion to seconds remains conditional on
the board clock. See [equipment and scheduler follow-up](equipment-scheduler.md).
The original bounded request-function tests alone do not establish a period.
This supports the community observation about speed and WOT, but
does not prove that their phrase “2x” refers to the same two tables or revision.

### Additional conditions: it is not only speed and WOT

Native code also considers:

- High IAT request: `0x81F4=144`, hysteresis `0x81F5=7`; set at raw 144 or above,
  clear below 137, using `FF8322` and request bit2.
- Outlet-temperature request: `0x81F6=254`, hysteresis `0x81F7=1`; set at 254 or above,
  clear below 253, using `FF8328` and bit3. This high stock value is not proof that
  the condition occurs in normal driving.
- High-coolant state: `0x8225=216`; set at 216 or above, clear below 214.
- Low-IAT inhibit: `0x825D=71`, release margin `0x825E=20`; set at or below 71,
  clear only above 91. While inhibited, the main speed/throttle request evaluation
  is skipped; high-coolant behavior has its own precedence.
- External request bit4, populated by the already-investigated ICL615 receive path.
- Previous request state and delayed release. `0x8258=60` is an eight-bit delay;
  **`0x825A=0x012C=300` is a sixteen-bit delay** used for speed-request release.
  The delay counts are not established wall-clock seconds.

With the existing normal-temperature domain `raw * 0.75 - 48`, the high-coolant
threshold is approximately 114°C. This domain is supported by diagnostic word
scaling and the firmware's word-to-byte shifts. It is not a new physical sensor
calibration, and fallback/sensor-error values need separate interpretation.

### Target selection and the XDF caption error

Routine **`0x1EBB8`** writes target `FF855C` only when activation bit0 is set:

| Condition | Source | Stock raw | Approximate normal-domain temperature |
| --- | --- | ---: | ---: |
| High-coolant state `FF8555.bit6` | `0x8225` | 216 | 114°C |
| Request present, **`FF9805.bit0 = 1`** | **`0x8226`** | **177** | **84.75°C** |
| Request present, **`FF9805.bit0 = 0`** | **`0x8227`** | **197** | **99.75°C** |

The target is retained if the active/request conditions are not met. The two
mode values are **not two independent speed/WOT thresholds**. The follow-up maps
`FF9805.bit0` to **detected air-conditioning equipment**, using the native diagnostic
response and BMS46DS1 `STAT_OV_B_KLIMA` / `STAT_KLIMA_VORHANDEN` definitions.
It is latched equipment detection, not the instantaneous A/C compressor command.
See [the complete source chain and scheduler results](equipment-scheduler.md).

The v1.09 full XDF labels `0x8226` as **“Internal Mode Setpoint Bit0 Clear”** and
`0x8227` as **“Internal Mode Setpoint Bit0 Set”**. Native instructions `0x1EBFA..0x1EC12`
prove the opposite. Exhaustive target-selection cases confirm it. The historical
XDF files are preserved unchanged; the correction is recorded here and in the
new Ghidra labels. No unreviewed replacement definition was silently published.

### Heater duty and output

`0x1E934` calculates signed/clamped control terms from target/current coolant and
controller state, storing demand in `FF855E`. It uses lookup descriptors `0x81FE`
and, via adaptive state, `0x823C`. These were previously labeled as a generic
thermal model; the diagnostic/output chain establishes their thermostat context.
Their complete PID/adaptation behavior has not been exhaustively modeled here.

`0x1EAEA` chooses:

1. Diagnostic duty `FF855F` if `FF885A.bit7` is set.
2. Otherwise zero if the normal path is suppressed by `FF84A2`.
3. Otherwise nonzero ROM `0x81FB` as a fixed duty, or normal demand `FF855E`.

The stock `0x81FB` is zero. A phase counter `FF855D` advances through 1..100;
the output shadow bit `FF89A6.bit1` is asserted when `phase <= duty`, then written
to MMIO `FE60EF`. For every duty 0..100, testing 100 calls produced exactly that
many asserted ticks. This does not establish electrical output polarity or Hz.
When the feature gate is disabled, the output bit clears but reported `FF8574`
may retain its old value: diagnostic telemetry alone need not prove an energized heater.

## Newly delimited diagnostic callback

The PRG job `STEUERN_KF_THERMOSTAT` constructs DS2 actuator request selector **`0x4C`**.
The firmware dispatcher at **`0x25106`** searches six-byte records from `0x1506C`.
Record 10 at **`0x150A8`** contains **`4C 00 00 01 F0 CA`**.

The 48-byte callback at **`0x1F0CA..0x1F0F9`** does:

```c
diagnostic_duty = (unsigned_byte_command * 100) / 255;  // integer truncation
diagnostic_override_flags |= 0x0080;
return 0;
```

All 256 command values were executed against the real instructions, with two
initial override-word patterns, and all 256 were also dispatched through the real
`0x25106` routine. The PRG UI documents 0 or 255; the wider internal conversion
test does not mean intermediate actuator commands are recommended for a vehicle.

The baseline exported instruction/function inventory had a gap here. The new
copy contains **757 functions**, compared with 756 in the published v0.2.0 baseline.
See [Ghidra application result](ghidra-application.json) and the
[idempotent annotation script](../../ghidra_scripts/ApplyThermostatVmaxFindings.java).

## VMAX: exact state transitions

The existing function named `activate_RPM_limiter` at **`0x1C80A`** also contains
the vehicle-speed limiter. The tested slice is **`0x1C838..0x1C936`**.

| Calibration | Stock | Purpose |
| --- | ---: | --- |
| `0xA3B7` | 205 | Main speed threshold, identity km/h domain |
| `0xA3B8` | 3 | Upper hysteresis magnitude |
| `0xA3B9` | 3 | Lower hysteresis magnitude |

- **Speed <202:** clear speed-intervention bits2/3 of `FF84ED` and the speed status
  bit3 of `FF84F7`.
- **202 <= speed <205:** clear the hard-intervention bit3; soft bit2 can remain.
- **Speed >208:** set both bits2/3, independently of the load threshold in this slice.
- **205 < speed <=208**, with load `FF837C > FF84E3`: set soft bit2.
- At equality with205 or208, existing state matters. A fresh hard intervention
  begins at raw209, not raw208. Full clearing occurs at raw201 or less, not raw202.

Result `FF84EF` is 128 with no soft intervention, the TPS-derived factor `FF84E4`
with soft intervention only, and 0 with hard intervention. The previously mapped
RPM/load-threshold and TPS/fuel-factor lookups are consumed in this limiter path.
The native test stops before the rest of the combined RPM/DFCO routine and does
not establish vehicle acceleration, cut behavior under every state or safe changes.

The thermostat's **186 km/h request** is separate from **VMAX 205 km/h**.
No limiter or thermostat calibration was changed in this investigation.

## Reproduce and inspect

- [Machine-code evidence](native-evidence.json):943 instructions, calibration bytes,
  actuator-table record and function identities, all matched against the exact ROM.
- [Diagnostic evidence](diagnostic-evidence.json): six BEST2 jobs from BMS46DS1,
  with the source PRG SHA-256.
- [Native test results](native-test-results.json): case counts, WOT timelines and limits.
- [Baseline preservation](baseline-preservation.json): all 756 old functions' bodies,
  variables/signature sources and 45,151 old instruction records retained ; 13 new
  instructions delimit the missing callback. Old comments retained or appended.
- [Saved-project reimport check](packed-roundtrip.json): six renamed functions and
  their comments, callback boundaries, 757-function count and unchanged ROM verified.
- [Evidence verifier](../../tools/verify_thermostat_evidence.py).

```sh
python tools/verify_thermostat_evidence.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin
python -m pip install -r requirements-native.txt
python tests/native_thermostat_vmax.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/thermostat-vmax-results.json
```

To apply the Ghidra findings, import the baseline `.gzf` into a **new project**,
install CPU32_STATUS_V2, and run `ApplyThermostatVmaxFindings.java` in Ghidra 12.1.2.
The script checks the ROM before and after, adds the missing function, and annotates
the relevant routines. Labels are research names, not recovered OEM symbols.
The public v0.2.0 archive and baseline `.gzf` are deliberately unchanged by this follow-up.

## Suggested reply to the other researcher

> I traced this on the exact Q28G revision 01119700F000Q28G. The map-cooling request
> routine is at 0x1EE0E: speed threshold 0x81F2 is 186 km/h with 3 km/h hysteresis,
> and an RPM-dependent throttle threshold table is at 0x8260, with 12 qualifying calls
> from zero. There are additional IAT, coolant/outlet-temperature and external-request
> conditions, so I would not describe the whole strategy as only two conditions.
> VMAX is at 0xA3B7, stock 205, with hysteresis bytes0xA3B8/0xA3B9 both 3. The hard
> speed branch is strictly above 208 and full clearing strictly below 202.
> I also resolved the thermostat diagnostic callback at 0x1F0CA and found the two
> target-mode XDF captions at 0x8226/0x8227 reversed compared with code. The findings
> have bounded offline native tests, not vehicle validation. Which firmware revision
> and addresses are your speed/WOT changes based on?

This draft has not been sent to Discord.

**Focused TunerPro definition:** [Q28G Galletto 32KB thermostat / VMAX XDF](galletto-xdf.md), with corrected target captions and explicit firmware/layout limits.
