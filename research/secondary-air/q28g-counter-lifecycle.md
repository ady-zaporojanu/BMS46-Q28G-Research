# Q28G SAP elapsed counter and engine-start state

Date: 2026-11-20. Canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Firmware unchanged; offline native-instruction tests, no ECU access.

This extends [ramp reachability](q28g-ramp-reachability.md) by executing real
writers of the state that freezes the counter. The earlier injected freeze does
not survive the real state update at the speed used in that witness. A different
low-speed sequence can generate a persistent freeze through original code, but
the original runtime reset destroys its SAP accumulation. Which path the complete
firmware dispatches, and when, remains unresolved.

## Writer inventory and counter resets

`FF84A2` is a multi-bit engine-start state, as established in the earlier
[state lifecycle study](../mixture/start-state-lifecycle.md), not a dedicated
SAP enable/disable switch. This stage connects those findings to the SAP counter.

| Original site | Action | New verification |
|---|---|---|
| `1BE88` | OR state bit0 during initialization | Actual startup prefix in all six sessions |
| `1A550` in `1A44A` | If state=0 and unsigned raw speed high byte<=1, set state `0x10` | Whole speed producer and actual timer getter; selected synthetic capture inputs |
| `1B92A` in `1B8D4` | If state=0, set `0x10`; retain other nonzero states | Whole reset with actual child routines, 240 cases |
| `1C048` in `1BE92` | Commit updated state, including qualified clear to0 | Real state update followed by elapsed slice, 4,096 cases |
| `108E8` | Increment elapsed `FF8254` if state=0 and counter<65535 | Original five-instruction slice, linked to state updates |
| `10550..1057C` | Boot clear of `FF8000..FF98FC`, inclusive | Four full-range fills with adjacent guards |

The first five sites are all matching **explicit write references in the current
export**, including recovered register references. The boot loop is an additional
range write and therefore does not appear as an explicit reference to8254.
This inventory does not prove absence of other computed aliases, bootloader,
debugger or arbitrary memory-write paths.

Boot clearing resets the elapsed counter, state and SAP accumulator together.
Runtime reset `1B8D4` instead **retains elapsed8254** while clearing the SAP
accumulator and flags. A restart-state transition must not be treated as an
elapsed-counter reset without checking the actual writer.

## Real state update removes the earlier injected freeze

For stock coolant bytes90 and100 used by the two ramp witnesses, curve `8C0C`
returns19. With coarse speed20, `1BE92` clears startup state1, allowing elapsed
counting to resume. In the extended sessions, repeated voltage-input cycling no
longer reaches the cap. The maximum accumulators are31968 and14985 respectively.

The integration grid covers every coolant byte, both state1 and state`0x10`,
event-counter inputs0/30, and speeds0/1/exact exit threshold/threshold+1. The
state is cleared at the strict exit boundary and the actual elapsed slice
increments only after that clear. Thresholds are quantized control values, not
exact continuous engine-speed switching points.

## Low-speed entry is produced by original code

`1A44A` compares the raw speed high byte with `ROM[8BC7]=1` **before** smoothing
and rounded coarse-speed packing. The new witness supplies synthetic capture
history selecting its overflow path and `FFFFFC=5000`. Original instructions
produce raw speed159, coarse speed1 and startup state`0x10`; `1BE92` then produces
state`0x12`, which remains nonzero at that speed. No direct write to84A2 is used
for these producer-driven low-speed sessions.

With only the selected routines running, the elapsed counter remains frozen and
the prior off/re-entry input sequence still reaches the cap. This narrows the
missing context: there is a real producer for the freeze, but a complete engine
sequence must also explain why reset/inhibit dispatch has not intervened.

## Runtime reset breaks the accumulation

All 55 instructions of `1B8D4` are reached across the new tests. Its original
children `1F2E8` and `190B6` execute, with TPU completion modeled at185C4.
The routine:

- Zeroes the speed outputs and sets `FF8276.bit6`.
- Keeps nonzero84A2, or assigns`0x10` if it was zero.
- Commands the SAP pump/valve off through the original output logic.
- Clears SAP flags8926 bits0..6 and the phase counter8922.
- Sets factor8928=128 and accumulator891C=0.
- Leaves elapsed8254 unchanged.

The 240 cases vary prior startup state, accumulator, factor and elapsed counter.
The complete reset is followed by the actual ramp, which cannot grow the cleared
accumulator. In two longer low-speed sessions, inserting this reset also prevents
growth under continued synthetic voltage cycling: peak A remains0 and F remains128.

Static calls are `193A6` in `1929C` and `1BD10` in `1BC48`. This stage does not
execute these complete parents or establish when their prerequisites arise.
In particular task `10C26` executes `1B7D6` and `1A5FE` before the guarded state
update, and may execute `1A0D6` between two guarded updates. Those intervening
effects cannot be omitted from a future claim about a complete engine sequence.

## Six integrated sessions

Each session starts from real SAP initialization, real initial-state setup/update,
and a progressing-counter prefix up to the increase window. Values below are
raw firmware values.

| Initial temperature word | Added context | Final elapsed | Peak A | Cap hits | Final A / F |
|---|---|---:|---:|---:|---|
| 23209 | State updater clears injected freeze | 4154 | 31968 | 0 | 29574 /244 |
| 25600 | State updater clears injected freeze | 5524 | 14985 | 0 | 0 /128 |
| 23209 | Original low-speed producer, reset omitted | 3098 | 33760 | 1 | 0 /133 |
| 25600 | Original low-speed producer, reset omitted | 3100 | 36345 | 1 | 0 /143 |
| 23209 | Low-speed producer then runtime reset | 3098 | 0 | 0 | 0 /128 |
| 25600 | Low-speed producer then runtime reset | 3100 | 0 | 0 | 0 /128 |

Peak A is sampled after calls, so the final transient cap comparison is not its
peak entry: the cap resets A before that observation. See the prior report for
the comparison values33792/36360. These sessions contain artificial input cycling
and selected call ordering; they are not physical drivability or safety tests.

## Validation, artifacts and remaining boundary

**4,356 cases PASS; 98,674 original-function/slice invocations.** Case breakdown:
4,096 state-to-counter checks,240 reset-to-ramp checks,four boot-clear patterns,
ten capture-input cases and six sessions. No call stubs. Both ROM file and mapped
ROM remain unchanged. The harness is M68020 software execution, not a complete
CPU32/TPU ECU; valve-port memory is passive and request completion is modeled.

Coverage is partial and reported by address: reset1B8D4 **55/55**, state1BE92
**108/125**, speed1A44A **108/131**, helper1F2E8 **22/30**, controller2B9B6
**317/478**, ramp2C336 **69/70**. Startup10400 only **10/76** and elapsed108C2
only **5/35** are deliberate slices. Parent10C26 is static evidence, **0/51**.

Artifacts: [writer/instruction evidence](q28g-counter-lifecycle-evidence.json),
[test results](q28g-counter-lifecycle-native.json),
[coverage](q28g-counter-lifecycle-coverage.json),
[preservation and reimport verification](q28g-counter-lifecycle-project-verification.json),
[cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_counter_lifecycle_annotated.gzf).
Seven comments are appended; no renames or instruction changes.

Reproduce from the repository root with Unicorn installed:

```powershell
python -X utf8 tests/native_sap_counter_lifecycle.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <previous-private-export-directory> --output research/secondary-air/q28g-counter-lifecycle-native.json
python -X utf8 tools/build_sap_counter_annotations.py
```

Next: trace and execute the relevant `1BC48` reset-dispatch conditions and
preceding `10C26` calls, then reconcile the synthetic voltage source with its
actual producer. Neither the old nor the new bounded witness proves physical
reachability; neither the reset test proves that every low-speed state necessarily
dispatches reset before the cap.
