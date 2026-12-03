# SAP integration: readiness, diagnostic reporting, physical-command boundaries and variants

Date: 2026-11-19. This follows the [controller/monitor audit](complete-analysis.md).
All addresses are hexadecimal unless explicitly described as decimal.
The canonical research image is `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Its identity is verified; its being an untouched OEM production file is not established.

## What this adds

- **10,935 passing native cases** run canonical machine instructions using synthetic RAM/MMIO.
- **23 functions / 2,019 byte-verified instructions / 76 references** in the integration evidence.
- A comparison of **41 full-size files**, with **37 exact matches of all 12 selected function bodies**.
- **24 additional Ghidra comments**, preserving the existing SAP names and annotations.
- No connection to a vehicle, ECU writes, modified firmware export or hardware validation.

Evidence: [native results](integration-native-results.json), [instruction and PRG evidence](integration-evidence.json),
[variant JSON](variant-comparison.json), [variant CSV](variant-comparison.csv).

## 1. Readiness means completed, not necessarily passed

`2AA36` updates monitor bookkeeping only while the incomplete-mask byte `FF980E` is nonzero.
SAP uses incomplete bit 3, completion `FF85EF.bit0`, prior completion `FF85F0.bit0`,
failed-result `FF8958.bit2`, and completed-event counter `FF9820`.

When completion is set, a rising edge increments the counter up to 2. The routine clears
the SAP incomplete bit if the failed-result bit is clear **or the counter equals 2**.
Consequently, two failed completion events can clear the incomplete bit. Repeated calls
with completion held high do not count twice. This is an event-counting result, **not proof
that two physical drive cycles were completed**. The test does not model power-cycle persistence.

The complete `FF85EF` byte is copied into `FF85F0` at the end of the active routine.
When `FF980E` is zero, this snapshot is not refreshed. Other users of this shared byte
must be distinguished: `2A856` and `2A868` manipulate bit 3, rather than the SAP bit 0.

The native failed-result sequence tested was:

| Completion input | Counter after call | Incomplete mask after call |
| --- | --- | --- |
| 1 | 1 | `69` |
| 1 | 1 | `69` |
| 0 | 1 | `69` |
| 1 | 2 | `61` |

Mode 01 PID 01 in `3605E` reports `FF980E` directly. Its payload at response offsets 3–8
is `41 01 <DTC count> 07 69 <FF980E>`. The hardcoded support byte `69` is not equipment
detection. The BMW `24830` selector `A3` also exposes `FF980E` at response offset 6;
that branch is statically traced, while the exhaustive response test covers the OBD path.

### Adaptation reset is not the same as clearing the SAP monitor

`2DD0C`, argument 1 bit 6 set, initializes readiness to `69` and zeroes counters including
`FF9820`. In the tested full-function path it preserves SAP live completion, previous
completion, result flags and cached score (`FF85EF`, `FF85F0`, `FF8958`, `FF978E`).
A prior passed completion can therefore clear the SAP incomplete bit at the next bookkeeping call.
This is a broad adaptation reset, with changes to unrelated adaptations, not a dedicated SAP command.

The statically inspected clear-all routine `26D3E` additionally resets the monitor and score
and clears completion. It also touches unrelated state and peripherals. Neither reset was
performed on hardware in this investigation.

## 2. Mode 06 retains a numeric sample score

`251CE` copies `FF8954` (qualifying-sample count) into `FF978E` when `FF85EF.bit0` is set.
Without completion it retains the previous cached score. It is a byte-valued score, not a Boolean.

Mode 06 test `03` in `36950` emits response offsets 3–9:

```text
46 03 81 00 <FF978E> 00 <ROM 99D8>
```

`99D8` is decimal 100, the lower-limit value. All 256 possible cached scores were exercised
through the native response builder, intercepting only final transport. Freshness after
power loss, and persistent storage behavior, remain unverified.

## 3. Diagnostic status is not physical pump or valve feedback

The full BMW `24830` selector `04` response was tested against all state bytes, both valve
shadow values and equal/unequal TPU parameter values:

| Report | Native source | Interpretation |
| --- | --- | --- |
| Valve, response[6].bit4 | inverse of `FF89A6.bit0` | Software output shadow |
| Pump, response[6].bit5 | words `FFFFE6 != FFFFE4` | Comparison of TPU command parameters |
| PRG `STATUS_SLS_TEST`, response[7].bit1 | `FF8926.bit0` | Normal-session flag; not dedicated system-test bit 5 |
| Mode 01 PID 12 data byte | 1 if `FF8926.bit0`, otherwise 4 | Reported secondary-air state from the same session flag |

A pump shown as ON by these software fields is not evidence that its motor runs or air flows.
With a zero TPU period, both compared words remain zero even after the ON wrapper executes.
The converse discrepancy is therefore also possible in synthetic state.

## 4. The real TPU14 wrapper and its wait loop

Earlier callback tests intercepted `190B6`. This follow-up executes `190B6` and its real
helpers, with a deliberately modeled TPU service acknowledgement:

1. `FF8290.bit15` blocks the operation if set.
2. A zero byte command selects OFF; every nonzero byte selects full ON.
3. Channel 14 priority becomes 1.
4. `18C22` updates the channel parameter relative to its existing period.
5. Service request 2 is issued; the helper waits for its field to clear.
6. Channel 14 priority becomes 0; unrelated priority and request fields are preserved.

For channel 14, period is `FFFFE6` and the updated parameter is `FFFFE4`:

```text
command == 255: parameter = 0
otherwise:      parameter = period - ((command * period) >> 8)
```

The wrapper supplies only 0 or 255. Tests cover all 256 input command bytes, four periods
(0, 1, 1000, 65535), and both gate states: 2,048 combinations.

The fixture clears the selected HSRR field at the native poll instruction `185C4` to
represent completion. Without that injected completion, execution was still in the
`185A8` poll loop after 2,000 instructions. The helper has no local timeout. This confirms
the software wait, **not an electrical defect or the timing of real TPU completion**.
The M68020 emulator fixture does not emulate the CPU32 TPU microengine.

## 5. Inputs: raw voltage maximum and a learned correction word

### Voltage input `FF832C`

`17D98` takes the high bytes of QADC words `FFF3D2` and `FFF3C6`, stores them at
`FF832A`/`FF832B`, and initializes `FF832C` to their maximum and `FF8310` to that maximum
shifted left by 8. Boundary tests confirm that the low ADC byte is ignored in this path.

`17D42` subsequently filters toward the maximum using a helper and the step at ROM `8586`;
the high byte of the filtered word supplies `FF832C`. The normal SAP comparison accepts
values through169 inclusive;170 is the first blocked byte. This is a comparison
against the combined filtered input; see the [integrated follow-up](q28g-input-links.md).

PRG `STATUS_UBATT` uses `FF832A` and conversion `raw * 0.0948` volts. That does not prove
the second input's physical scale, divider circuitry, or the exact physical threshold of
the combined value. Historical labels are retained as clues, not hardware measurements.

### Monitor input `FF8654`

The native slice `2CF1E..2CF64` clamps `FF981A` between `ROM 85EB << 8` and `ROM 85EA << 8`.
Canonical bounds are decimal 23,040 and 36,096. The SAP monitor requires a value above
23,298 and also uses it as an axis input for `99E2`.

`FF981A` comes from the high word of learned accumulator `FF865A`; related code uses it
as a correction factor. **It is not an elapsed-time counter.** A precise physical BARO,
pressure or altitude interpretation remains provisional. The 264 native clamp cases
exercise the slice with explicit incoming state, not the whole learning trajectory.

The static evidence also includes producer `1CFE8` for byte `FF8374`. Its normal path
rounds/scales/saturates the word at `FF8372`; fallback paths differ. This input producer
has not received the same exhaustive native coverage as the voltage and clamp slices.

## 6. Comparison with the collected firmware library

The comparison requires byte-for-byte equality of the eleven named SAP function bodies
and shared DTC function `254CE`, all at the same addresses, before interpreting Q28G
calibration locations. It does not establish equivalence of all surrounding callers or
the complete ECU firmware.

| Library group | Result |
| --- | --- |
| Full-size candidates, 262,144 bytes | 41 files; 37 match all 12 bodies |
| Partial-size candidates, 32,768 bytes | 62 files; 3 match an exact `8000..FFFF` slice of compatible full images |
| Other sizes | 82 files excluded from address-based decoding |

These are **file counts, not distinct production versions**. The library includes tuned,
test, simulated and read-error-labelled material. Hash and exact byte match do not validate
provenance, full read integrity or hardware compatibility.

Examples, all values below hexadecimal:

| File prefix / identification | 12 bodies match | `85D4` | `85D7` | `AA15 / AA16` | Nine SAP curves |
| --- | --- | --- | --- | --- | --- |
| `d3c3abb52362` canonical Q28G | yes | `1D` | `01` | `14 / 14` | reference |
| `67b44e4ad200` Q22I | yes | `0D` | `00` | `00 / 00` | identical |
| `9f3d88ca2297` tuned Q22I | yes | `1D` | `01` | `00 / 00` | identical |
| `a7b193f322a4` Q2AG | yes | `1D` | `01` | `14 / 14` | identical |
| `8d30695c887a` EF00 Q20G | no | not decoded | not decoded | not decoded | not decoded |

Q22I differences show that the shared feature bit, monitor enable, and diagnostic actuator
availability can vary independently even where the core routine bodies match. An ID string
alone cannot determine them. This is comparative evidence, not a prescription to copy
calibration bytes or cross-flash files. `85D4.bit4` also affects rear-lambda-heater behavior,
as established in the [configuration audit](configuration-audit.md).

## Reproduction and annotated project

- [Native tests](../../tests/native_secondary_air_integration.py)
- [Byte-evidence exporter](../../tools/export_secondary_air_integration.py)
- [Variant comparison tool](../../tools/compare_secondary_air_variants.py)
- [Ghidra annotation script](../../ghidra_scripts/ApplySecondaryAirIntegrationFindings.java)
- [Packed Ghidra program](../../materials/ghidra/Q28G_SAP_integration_annotated.gzf)
- [Packed-project verification](integration-project-verification.json)

Run from the repository with the pinned Unicorn environment used by the existing tests:

```sh
python tests/native_secondary_air_integration.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/sap-integration-results.json
python tools/compare_secondary_air_variants.py --firmware-dir materials/library/firmware --inventory research/secondary-air/complete-inventory.json --output local-work/sap-variants
```

The packed project is an annotated original, not an OFF firmware. The previous 757 functions,
11 SAP names, 48 SAP comments and prior analysis are preserved; 24 integration comments are
added. The fresh-import verification compares instruction bytes, function bodies, memory
layout, data types and existing comments against the baseline.

## Remaining boundaries

This substantially expands the software map, but does not justify claiming everything is
known. Open work includes real pin/relay/valve polarity, physical input scaling, ECU clock
and time-base validation, TPU microcode/electrical behavior, persistent state over real power
cycles, reachability of synthetic state combinations, and differences in non-matching firmware.
The existing emulator-only OFF prototype is not promoted to a verified permanent-disable
configuration by these findings. No checksum-corrected or flash-ready derivative is supplied.
