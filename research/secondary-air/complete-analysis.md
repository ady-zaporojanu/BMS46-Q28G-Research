# Q28G SAP: controller, calibration, monitor and integration audit

Date: 2026-11-19. Firmware `01119700F000Q28G`, 262144 bytes, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Addresses below are hexadecimal unless stated otherwise. Counts/raw values are decimal.
"Stock" in test names means this exact canonical research BIN; its OEM originality
and whether an earlier owner changed calibrations are not independently established.

This is the consolidated **known software inventory**, not proof that every indirect
access, hardware state or firmware variant has been understood. Original firmware
bytes remain unchanged. No vehicle connection, physical actuation or ECU write occurred.

Follow-up: [readiness, OBD reporting, real TPU-wrapper tests and cross-file comparison](integration-analysis.md)
adds 10,935 native cases and 24 Ghidra comments. It traces several inputs left provisional
below and distinguishes software status from physical output feedback.

## Most important new findings

1. The older XDF's SAP monitor RPM/load minimum and maximum descriptions are reversed.
   Stock acceptance is **10 < RPM byte < 28**, **30 < load byte < 83**. These are valid
   windows, not evidence that these windows disable the monitor. Temperature gates are also
   lower bounds, not upper bounds. All 256 values of each byte were checked natively.
2. The normal controller starts the pump before opening the valve. With stock table
   value 20, the next 20 controller calls increment the delay; the following call opens
   the valve. State bit 6 is therefore **not a measurement of pump energization**.
3. The plausibility monitor measures the pre-cat lambda response: 20 eligible settling
   calls, then up to 200 evaluated samples; at least 100 qualifying lean samples pass.
   The electrical driver faults and the plausibility result are separate paths.
4. Reading a completed system-test result consumes it. Applications must retain the
   first terminal response rather than repeatedly polling until the result disappears.
5. Fuel correction, lambda control, reporting and monitor-cycle accounting also consume
   SAP state. Changing only a pump output does not neutralize those dependencies.
6. **Canonical `AA17 = 0` suppresses plausibility DTC `33` in the separate shared DTC
   layer.** The monitor can still run and report pass/fail. This was verified by 1,024
   executions of the real `set_DTC`, without the DTC-interception hook. It is not a
   pump disable and does not establish who configured it or why.

## Evidence and confidence

- [Static inventory](complete-inventory.json): 29 related functions, 5,433 instructions
  checked byte-for-byte against the original BIN, 296 direct SAP RAM references,
  nine curve descriptors with raw axes/values, 28 [scalar/flag calibration records](calibration-scalars.csv),
  and ten BMW PRG jobs.
- [RAM references CSV](sap-ram-references.csv): function, instruction, target and access.
- [New native tests](monitor-native-results.json): **4,631 passing cases/steps** on canonical
  instructions. Includes exhaustive byte gates, temporal monitor sessions, DTC call
  capture, consuming status reads, fuel arithmetic, start boundaries, valve delay,
  and real shared-DTC early returns.
- [Prior callbacks](native-results.json), [configuration counterexamples](configuration-native-results.json)
  and [separate emulator prototype](off-prototype-results.json) have different scopes.
  A test-case count is not a percentage of firmware understood.
- [Eight XDF metadata corrections](xdf-corrections.json) and the
  [corrected research XDF](../../materials/library/tunerpro/BMS46_Q28G_v1.09_SAP_RESEARCH_CORRECTED.xdf).
  Only titles/descriptions differ: addresses, shapes, conversion equations and all
  other definition fields are checked unchanged. The original XDF is preserved.

Native tests execute M68020-compatible instructions in Unicorn. Monitor/controller
tests substitute `190B6` with pump-command capture and `254CE` with DTC-argument capture.
A separate machine executes real `254CE` for the zero-enable gate tests. `FE60EF` is
passive mapped memory. This is not a CPU32 peripheral, pump, lambda sensor, engine,
transport, persistent DTC-memory or emissions/readiness simulator.

## Function map

```mermaid
flowchart TD
    A[Calibrations and operating state] --> B[Automatic SAP controller]
    B --> C[TPU14 pump command]
    B --> D[Delayed valve command]
    B --> E[SAP state and fuel multiplier]
    E --> F[Fuel calculation and lambda-control gates]
    E --> G[Lambda-response monitor]
    G --> H[System-test result and monitor history]
    G --> I[Shared DTC handler]
    I --> J{DTC entry enabled?}
    J -->|Canonical plausibility entry is zero| K[Return without storing this DTC]
    L[Diagnostic overrides] --> C
    L --> D
```

| Entry | Resolved role | Evidence |
| --- | --- | --- |
| `190B6` | Pump TPU channel 14 command | Called with 0/255 by reset, controller, initializer and pump diagnostic callback |
| `2B9B6` | Automatic pump **and** valve controller | Scheduler `1096E`; normal/test/override/fault paths |
| `2C118` | Initialize off state and load calibrations | Pump off, valve shadow off, factor neutral, seven lookups |
| `2C21A` | Diagnostic valve command | Actuator selector `74`, BMW SLV jobs |
| `2C29E` | Diagnostic pump command | Actuator selector `58`, BMW SLP jobs; old valve name incorrect |
| `2C336` | Fuel correction ramp update | Scheduler `108C2`, accumulator/factor arithmetic |
| `2D142` | Lambda-response plausibility monitor | Scheduler `10B60`, monitor counters and DTC callback |
| `2D936` | Reset monitor and load airflow bound | Boot, service-start and shared reset callers |
| `25068` | Start system test | Reset, request flags; shared feature gate |
| `250AE` | Stop system-test request | Clears requests; controller subsequently handles output shutdown |
| `250CC` | Read **and consume** system-test result | Response bytes 3/4, terminal-state acknowledgement |

The [Ghidra annotation script](../../ghidra_scripts/ApplySecondaryAirFindings.java)
renames these 11 functions and adds 48 evidence notes on a copy of the previously
annotated original program. Old names are retained in comments. It does not apply
the separate off prototype or change any machine code/calibration bytes.

The [packed annotated Ghidra program](../../materials/ghidra/Q28G_SAP_complete_annotated.gzf)
contains the disassembly, original BIN and existing analysis, plus these names/comments.
The [roundtrip verification](project-verification.json) checks a fresh import, all
757 function bodies, instruction bytes, existing comments, memory blocks and types.
The custom CPU32 language bundled with this repository is still required.

## Calibration and scheduling

| Descriptor | Output | Meaning established here |
| --- | --- | --- |
| `98DA` | `FF891E` word | Maximum elapsed-engine counter bound, coolant-dependent |
| `9904` | `FF8924` word | Delay before normal start; not minimum pump-on duration |
| `992E` | `FF8920` word | Valve-phase delay bound; all four stock values 20 |
| `9950` | `FF892C` word | Earliest fuel ramp-up time |
| `996A` | `FF892E` word | Fuel ramp-down time |
| `9984` | `FF8930` byte | Fuel multiplier target |
| `9996` | `FF8931` byte | Accumulator increment per fuel-ramp update |
| `99A8` | `FF8932` byte | Accumulator decrement per fuel-ramp update, **byte not word** |
| `99E2` | `FF8956` word | Monitor upper airflow bound, not pump enable |

The raw table inventory includes input RAM, output RAM, element width, descriptor
bytes and exact axes/values. `99E2` has four equal stock axis words `8000` and four
values 4000; no novel physical input scaling is claimed.

There are three different time bases:

| Callback | Period | Relevant counter/work |
| --- | --- | --- |
| `108C2` | 20 PIT ticks | `FF8254` elapsed word increments while `FF84A2 == 0`, saturating at 65535; fuel ramp |
| `10B60` | 49 PIT ticks | Monitor qualification, settling and samples |
| `1096E` | 98 PIT ticks | Automatic controller, valve-phase counter and system-test counter |

Descriptor periods are at `105E2`, `105EC`, `105F6`; scheduler `117CC` reloads the
period after enqueue. Timing means scheduled calls; delay, skipped execution and
operating-state gates matter. Physical seconds require clock/MODCLK verification.
Do not label any of these raw counts as milliseconds. The system-test cap is 1200
on-calls; the next controller call takes the off branch.

Normal start needs elapsed time **greater than** `FF8924` and **not greater than**
`FF891E`, plus operating-state and override gates. Raw start ceilings are RPM < 145
(`994A`), load < 196 (`994C`), and `FF8374` < 50 (`994E`); values at the start limit
are rejected. Runtime shutdown uses strictly-above limits for those three values,
and re-entry adds raw hysteresis values 5/26/5 from `994B/994D/994F` before the strict
comparison. The voltage-related byte comparison accepts values <=169;170 is the
first blocked value. The [input-link follow-up](q28g-input-links.md) verifies the
combined filtered source and its normal-mode gates; physical calibration remains open.

`9948` extends an internal post-timeout state interval; output is already commanded
off in that branch. It is not an additional pump-on duration. Error bits 17/18 in
`FF96A8` can cause a one-shot off-then-on command sequence, latched by `FF8927.bit0`.
These correspond to internal electrical DTC indices `31/32` in the shared bitset.

## Monitor acceptance window and outcome

Normal monitoring requires ROM `85D7 != 0`, no SAP completion latch, active phase
`FF8926.bit6`, clear blocking fault masks, and the following raw windows:

| Quantity | Acceptance |
| --- | --- |
| `FF8654` | > `99D2` word = 23298; physical semantics remain provisional |
| `FF8254` | > `99D4` = 1450 and < `99D6` = 2550 |
| Sample count `FF8953` | < `99D9` = 200 on entry |
| Lambda word high byte `FF851E >> 8` | Outside inclusive interval 82..102 (`8BC5..8BC4`) |
| RPM byte `FF8334` | > 10 (`99DA`) and < 28 (`99DB`) |
| Load byte `FF837C` | > 30 (`99DC`) and < 83 (`99DD`) |
| Airflow word `FF8372` | < `FF8956` |
| Coolant byte `FF8316` | > 89 (`99E0`) |
| IAT byte `FF8322` | > 51 (`99DF`) |

Additional inhibit bits include `FF8734.bit7` and `FF84E5.bit4`. Fault masks are
`FF96A4 & 015020FF` and `FF96A8 & 5F060001`. Individual set bits in both masks were
tested. The later `FF96A4 & F0` check is redundant with an earlier mask in a stable
RAM snapshot; do not infer a separately reachable reason from every static branch.

System-test request `FF8929/FF892A` bypasses elapsed/input-state/sample-count limits
and RPM/load gates in the qualifying path, but still requires `FF8498.bit0` and
the remaining lambda/airflow/temperature/inhibit conditions. It is not an unconditional
successful test or proof of the pump's physical condition.

Settling counter `FF8952` must exceed stock `99DE = 20`. After settling, total sample
count `FF8953` increments, and qualifying count `FF8954` increments if lambda high
byte is below stock `99D0 = 80`. Counts saturate at 255. At least `99D8 = 100`
qualifying samples passes. Reaching `99D9 = 200` total samples with fewer than 100
qualifying samples fails. Qualifying samples need not be consecutive; eligibility
can pause and sensor-window loss can reset settling, so no fixed wall time is implied.

Tested steady synthetic cases:

- Lambda high byte 0 or 79: completion after 120 calls (20 settling + 100 samples).
- Lambda high byte 103: failure after 220 calls (20 + 200).
- The final allowed sample can reach the pass threshold; it then passes, not fails.

Failure sets `FF85EF.bit0`, state `FF8958.bit2`, and calls `set_DTC(0x33, 8, 1)`.
Pass sets the same completion bit and `FF8958.bit1`; if prior fault-status
`FF963F.bit5` is set, calls `set_DTC(0x33, 0, 1)`. Completion clears requests and
sets `FF88B0 = 6`, `FF88B1 = 0/1`. DTC persistence/clearing is managed elsewhere;
capturing this call does not mean a stored fault has actually been deleted.
In this particular BIN, `A9E4 + 33 = AA17` contains zero, so the real shared routine
rejects this index before storing it. The zero-gate tests cover every type byte and
four prior status bytes, with no application RAM changes. The monitor's own
completion/failed state and service result are still updated. This distinction
corrects any inference that a captured `set_DTC` call necessarily creates a fault.

### Monitor reason byte `FF8959`

| Decimal reason | Code condition/role |
| --- | --- |
| 1 | Monitor configuration gate disabled |
| 2 | Completion/failure-related branch; also explicitly assigned on failed completion |
| 3 | Active-phase bit 6 clear |
| 4 | Blocking fault mask |
| 5 | System test lacks `FF8498.bit0` readiness |
| 6 | `FF8654` at/below lower word threshold |
| 7 / 8 | Elapsed count at/below lower or at/above upper threshold |
| 9 | Sample count at/above limit |
| 10 | Lambda high byte inside excluded interval |
| 11 / 12 | RPM too low / too high, inclusive boundaries |
| 13 / 14 | Load too low / too high, inclusive boundaries |
| 15 | Airflow at/above bound |
| 16 / 17 | Coolant / IAT at/below lower bound |
| 18 | Later `FF96A4 & F0` branch, shadowed by earlier fault mask for stable inputs |
| 19 | `FF8734.bit7` inhibit |
| 21 | Qualification satisfied before settling/sample processing |
| 22 | `FF84E5.bit4` inhibit |
| 23 | Passed completion or prior pass-related branch |

No assignment of reason 20 was identified in this function. Reason assignment has
priority and some branches retain the previous value; reason alone is not a DTC,
an outcome, or a live hardware measurement. Automatic-controller reason `FF8936`
is a different byte, evaluated before its output-state transitions.

## BMW diagnostics and fault identities

| Service family | PRG jobs | Native role |
| --- | --- | --- |
| Pump | `STEUERN_SLP`, `START_SEK_LUFT`, `STOP_SEK_LUFT` | Actuator selector `58`, callback `2C29E` |
| Valve | `STEUERN_SLV`, `START_SLV`, `STOP_SLV` | Actuator selector `74`, callback `2C21A` |
| System check | `START_SYSTEMCHECK_SEK_LUFT`, `STOP_SYSTEMCHECK_SEK_LUFT`, `LESEN_SYSTEMCHECK_SEK_LUFT` | Start / stop / consuming result |
| Digital status | `STATUS_DIGITAL` | SLV, SLP and SLS-test fields; software-reported status |

PRG system-check request prefixes are `12 05 22 02`, `12 05 23 02`, `12 05 2B 02`
respectively. They are decoded request data, not a complete transport implementation
or an instruction to transmit. The actuator and system-check command families differ.

System-test read callback copies status into response byte 3 and result into byte 4.
States 6 (completed) and 7 (timeout path) then become state 5, result 0. **A read has
a state-changing acknowledgement side effect.** Stop clears requests but does not
directly call the output wrapper; output shutdown depends on the controller running.

For `STATUS_DIGITAL`, PRG copies response bytes 3..7 into a five-byte local block.
`STAT_SLV` is local byte 3 mask `10`, `STAT_SLP` local byte 3 mask `20`, SLS-test is
local byte 4 mask `02`. Some result comments are copied/misleading, and `ECU_CONFIG`
returns literal 1 for `SLP_VORHANDEN`; neither proves fitted hardware.
The extended response builder `313D8` separately exports monitor state/reason at
response offsets `28/29`; those offsets must not be mixed with STATUS_DIGITAL.

| Internal index | External BMW byte | PRG fault description |
| --- | --- | --- |
| `31` | `95` (149 decimal) | Secondary-air valve control |
| `32` | `96` (150 decimal) | Secondary-air pump relay control |
| `33` | `97` (151 decimal) | Secondary-air system plausibility |

Shared DTC code uses internal index + `64` for the external identity. `27CDC` handles
electrical-driver reports; `2D142` handles plausibility. `AA15/AA16` are also
`A9E4 + 31/32` entries in the shared DTC enable table, as well as nonzero gates used
by the actuator callbacks. Treating these as independent master SAP switches is wrong.

## Fuel correction and other dependencies

`FF8928` is a Q7 multiplier: 128 is neutral; consumer `1C346` applies
`intermediate * multiplier >> 7` when controller bit 0 or system-test bit 5 is set.
System-test mode sets 154 (154/128), independent of the normal coolant curve.

`2C336` requires state bits 6 and 3, and excludes bit 5. It updates word accumulator
`FF891C` with byte steps `FF8931/FF8932`; a historical inferred word type for the
decrement is incorrect. Ramp-down saturates at zero. Native factor conversion is
`(((accumulator + 128) >> 8) + 128) & 255`. Arbitrary invalid states can wrap it;
that is not evidence such states occur on a stock engine.

The surprising target-cap branch at `2C400` really copies target to factor and then
subtracts those equal bytes, zeroing the accumulator. A synthetic branch test confirms
this is not merely a decompiler error. Whether that branch is reachable along valid
stock trajectories remains unresolved; no code was changed to "fix" it.

Other direct consumers are recorded rather than assumed independent:

- `16452`: state bit 6 selects an extra term from ROM `89F7 << 4`; physical role is provisional.
- `1D552`: state bit 2 participates in lambda-control gating.
- `24830`, `25CE8`, `3605E`: current-data/fuel-state/freeze-frame reporting paths.
- `2C470`: SAP bit 0 inhibits branches of another monitor; old routine name alone is not proof of its full semantics.
- `2AA36`: SAP completion/pass/fail feeds monitor-cycle history `FF9820`, `FF85F0`, `FF980E.bit3`.
- `251CE` and `313D8`: test/report consumers. Shared reset code also clears state.

ROM `85D4.bit4` additionally gates the rear lambda heater and its diagnostics.
ROM `85D7` gates SAP plausibility monitoring, not pump operation. The
[configuration audit](configuration-audit.md) documents native counterexamples to
simple calibration-only disable assumptions. The existing off prototype remains
**emulator-only**, with no checksum, ECU flash, full boot or physical validation.

## Reproduce and continue

Run with the repository's documented Unicorn dependency:

```sh
python tests/native_secondary_air_monitor.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/sap-monitor-results.json
python tools/inventory_secondary_air.py --evidence PATH_TO_GHIDRA_RAW_EXPORT --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --best2 PATH_TO_BMS46DS1.best2.json --xdf materials/library/tunerpro/2d99ceefecbd_BMS46_Q28G_v1.09_STABLE_LAMBDA2_DTC76.xdf --output local-work/sap-inventory
```

`BMS46DS1.instructions.jsonl` must be beside the BEST2 metadata input. Ghidra raw
export format is produced by `ExportPrivateEvidence.java`. For annotations use
`ApplySecondaryAirFindings.java` on a new copy of the thermostat/equipment project;
run it with argument `verify` after saving/reimporting the packed program.

Remaining open work is explicit: actual clock and electrical output measurements;
full TPU behavior; identification/scaling of inherited raw input labels; complete
MIL/readiness and multi-drive-cycle persistence; interrupts and indirect accesses;
real sensor trajectories; other firmware versions and calibration variants. Those
cannot be turned into verified facts merely by continuing static searches.
