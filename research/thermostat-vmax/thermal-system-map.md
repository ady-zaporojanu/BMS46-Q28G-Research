# Q28G thermal-system map: inputs, fan coupling, electrical feedback and retention

Exact firmware `01119700F000Q28G`; original SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Offline follow-up, 2026-11-19. Builds on [controller transitions](controller-transitions.md)
and the existing [fan-demand research](../../docs/FINDINGS.md).

## Evidence coverage

The new [static audit](thermal-system-audit.json) contains **53 selected functions,
6,161 byte-verified instructions and 383 direct references**. Selection starts at
thermal state, then includes input writers and named shared infrastructure. It is
an auditable boundary, not a claim that arbitrary computed references or every
function in the engine firmware have been exhaustively proved.

New native evidence adds **88,722 cases/steps**:

- [Input/fan/diagnostic tests](inputs-native-results.json):13,966.
- [Electrical feedback and retained equipment](feedback-native-results.json):74,756.

The lookup, filtering, control and output routines run original instructions.
Specific substitutions are documented in each test: injected ADC/MMIO values,
captured DTC calls and simulated low-level flash programming. No physical device
or cooling-system plant is emulated.

## 1. Sensor value, controller input and diagnostic temperature are different stages

| Input | ADC register | Producer | Lookup | Diagnostic word | Filtered word | Controller byte | Filter gain |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Engine coolant | `FFF3CC` | `1786E` | `150F2` | `FF8314` | `FF830A` | `FF8316` | 5/256 |
| Intake air | `FFF3CE` | `17BB0` | `15166` | `FF8320` | `FF830C` | `FF8322` | 48/256 |
| Coolant outlet | `FFF3D0` | `17AE2` | `15130` | `FF8326` | `FF830E` | `FF8328` | 3/256 |

The filter `17F0E` advances a 16-bit state toward the lookup word using signed
arithmetic shift by8, with a minimum one-count step for a nonzero difference that
would otherwise truncate to zero. The controller receives the high byte afterward.
The three gains do not imply measured time constants without scheduling and hardware
validation. 9,216 tests execute actual lookup and filtering for1024 aligned ADC words
and three previous filter states per sensor.

Fault substitution also differs:

- **IAT:** a nonzero DTC-helper result selects raw132 (approximately51 C) and
  the corresponding filtered word. This is below the60 C high-IAT threshold and
  above the cold-inhibit release boundary.
- **Coolant:** a nonzero helper result selects the high byte of estimate `FF831C`
  if it is below139; otherwise it substitutes raw207 (approximately107.25 C).
  Status byte `FF8319` becomes255. Initial estimate construction is separately in
  `17A10`, with coolant/IAT/default fallback paths.
- **Outlet:** `17AE2` calls the DTC helper when applicable but continues lookup and
  filtering regardless of its return value. A separate fault-state request participates
  in fan demand; it is not the same thing as replacing this temperature byte.

These DTC-return tests control the helper result explicitly. They do not establish
that every single bad ADC sample immediately produces a stored fault or fallback.

## 2. Diagnostic temperatures need not equal the controller's substituted values

The original analog response builder `24830`, selector03, copies:

| Complete-response offset | Value |
| --- | --- |
| 5..6 | Unfiltered lookup word `FF8314`, engine coolant |
| 7..8 | Unfiltered lookup word `FF8320`, intake air |
| 44..45 | Unfiltered lookup word `FF8326`, coolant outlet |
| 46 | Staged fan command `FF8818` |
| 47 | Thermostat reported duty `FF8574` |

256 native response tests deliberately give the lookup words and controller bytes
different values and confirm the selected source. Therefore a logged diagnostic
temperature alone cannot prove what filtered/substituted byte the regulator used
at the same instant. These particular responses must not be generalized to every
diagnostic job or every application display.

Relevant names verified in the local `BMS46DS1` metadata are
`STATUS_MOTORTEMPERATUR`, `STATUS_KUEHLW_AUSL_TEMPERATUR`,
`STATUS_AN_LUFTTEMPERATUR`, `STATUS_GESCHWINDIGKEIT`, `STATUS_KFK_TV`,
`STATUS_E_LUEFTER_TV` and `STATUS_DIGITAL`. The audit lists their result names.
The equipment-state interpretation still follows the previously verified
`STAT_OV_B_KLIMA` / `STAT_KLIMA_VORHANDEN` chain. No diagnostic job was sent to a car.

## 3. Vehicle speed influences the fan separately from the thermostat request

The real fan lookup at `81D4` uses `FF832D`:

| Speed-axis raw/km/h | 0 | 20 | 160 | 170 |
| --- | ---: | ---: | ---: | ---: |
| Multiplier raw | 205 | 255 | 255 | 0 |

Fan routine `23BD2` takes the maximum of its received-request, outlet-temperature
and optional fault-request demands, **then multiplies by this speed factor** and
applies history, filtering and voltage normalization. The extra fault request is
upstream of speed multiplication; it does not bypass that multiplication in this path.

Coupled tests run original fan demand, thermostat control and both output routines
for320 calls with identical injected temperatures, maximum received fan level and
a continuing external thermostat request:

| Vehicle speed | Thermostat target raw | Heater demand | Speed factor | Final fan command raw |
| --- | ---: | ---: | ---: | ---: |
| 70 | 177 (~84.75 C) | 100% | 255 | 227 |
| 160 | 177 | 100% | 255 | 227 |
| 165 | 177 | 100% | 127 | 74 |
| 169 | 177 | 100% | 25 | 0 |
| 170 | 177 | 100% | 0 | 0 |
| 186 | 177 | 100% | 0 | 0 |

These are software commands, not measured fan RPM. A transition from an already
running fan retains filter history; zero speed factor does not prove an instantaneous
physical stop. Diagnostic override also has a separate path.

This is relevant to comparing70 and186 km/h: they do not represent identical
cooling-system conditions even if a thermostat target is identical. It does **not**
establish why the community vehicle reached99 rather than87 C; airflow and actual
cooling capacity remain physical variables.

## 4. Thermostat electrical fault `0x73` has its own feedback path

The collector in `107B0`, slice `107E4..107F4`, computes:

```text
FF88CC = FF88CC & (FF88CD | MMIO[FFFA19])
FF88CD = MMIO[FFFA19]
```

For a given bit, two adjacent low samples can clear the accumulated bit. It then
stays clear until the decoder resets the accumulator. The sample-pair tests cover
all65,536 previous/current byte pairs plus1024 accumulator-boundary cases.

`28484` processes this accumulator when `FF8A40.bit0` is set. It tests a **16-bit
calibration word at `85D0`**, stock `0068`; its bit6 enables the collected-input path.
Reading only the first byte would incorrectly suggest this path is disabled.

For the thermostat:

- Collected bit7 low → internal DTC index`0F`, type8, argument1; latch `FF96BE.bit3`.
- `BMS46DS1` maps external BMW byte`73` to mapped-cooling actuation.
- A clear report additionally depends on output-activity stamp `FF88CE.bit3`,
  cache bit3 and stored status `FF961B.bit5`.
- The output routine stamps `FF88CE.bit3` on an asserted software PWM phase.
- The decoder consumes the stamps and resets `FF88CC` to`FF` for a new collection window.

8,192 native decoder cases test samples, activity history, cached status, gate and
acknowledgement behavior. The DTC API is captured, not executed. Type8 here is a
software fault type; this research does not establish a physical short/open label
or the identity of the external driver chip.

This fault path is distinct from failure to reach a coolant-temperature target.

## 5. Detected A/C equipment can survive save/restore

`FF9805` lies at offset`61` in retained adaptation block `FF97A4..FF984B`.
Four original writer → original discovery/CRC/restore → target-selection tests
preserve the full byte, including unrelated equipment bits:

| Written/restored byte | Resulting requested target raw |
| --- | ---: |
| `00` | 197 (~99.75 C) |
| `01` | 177 (~84.75 C) |
| `AA` | 197 |
| `AB` | 177 |

Only the electrical flash-programming entry is simulated. This proves the software
retention route, not guaranteed persistence on damaged hardware. Generic block
fallback can restore an earlier equipment state. Existing adaptation-reset research
also shows that the relevant reset branch clears the whole equipment byte, not just
a thermostat-only flag. No reset was performed here.

## 6. Scheduler and gate boundaries

Existing descriptor analysis places the temperature handlers, fan-demand routine
and electrical decoder in callback `1096E` (98 periodic ticks). Fan output is called
by `108C2` (20 ticks); thermostat output by `107FA` (10 ticks); thermostat control
by `10AEA` (977 ticks). The input collector is called from the periodic service itself.
These relative schedules differ: do not equate a sensor update, controller update,
PWM phase and diagnostic poll.

`FF8A40.bit0` is controlled by the previously mapped QADC11 capture/ignition-gate
path, with state-dependent thresholds and shutdown handling. `FF84A2` is a shared
engine operating-state byte: starter handling sets bit0, low-RPM/output-reset paths
can set`10` hex, and engine-state logic updates it. Thermal code tests the **whole
byte for zero**, so it must not be described simply as an A/C flag or one isolated
temperature condition. The static audit records these writers; this follow-up does
not revalidate the complete engine-start/shutdown state machine.

## What remains unproven

The software map now joins sensor acquisition/conversion, filtering/fallback,
requests, target selection, response phases, heater output, fan control, electrical
diagnosis, equipment retention and diagnostic reporting. Individual coverage limits
remain explicit:

- Physical sensor transfer curves, wiring, heater polarity/current, fan RPM and thermal response.
- Real oscillator/timebase and all interrupt interleavings.
- Full DTC debounce/storage behavior for every electrical/sensor failure.
- Arbitrary computed references and every possible corrupted RAM state.
- Exact correspondence to revision7510883 and the reported vehicle experiment.

There is no defensible claim of100% completion of the physical system from these
offline tests. No additional ECU access or calibration change is implied by this report.

## Artifacts and reproduction

[Cumulative annotated Ghidra program](../../materials/ghidra/Q28G_thermal_system_annotated.gzf)
and [fresh-import preservation report](thermal-system-project-verification.json).
All prior SAP and thermostat comments remain; original firmware bytes are unchanged.

```text
python tests/native_thermal_inputs.py --rom CANONICAL.bin --output inputs.json
python tests/native_thermal_feedback.py --rom CANONICAL.bin --output feedback.json
python tools/audit_thermal_system.py --rom CANONICAL.bin --evidence RAW_EXPORT --best2 BMS46DS1.best2.json --output audit.json
```

Apply `ApplyThermalSystemFindings.java` to a copy of the transition-annotated project;
use its `verify` mode to check comments without changing the program.
