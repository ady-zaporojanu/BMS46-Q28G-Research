# Q28G startup factor and event counter

Follow-up: the [complete output correction chain](output-correction-chain.md) extends the consumer-prefix coverage below to all 206 instructions of 1C346. This report retains its original checkpoint scope.

This continues [startup-state analysis](start-state-lifecycle.md). Two gaps are
now narrowed: `FF84A4` is an **unsigned multiplier with denominator 256**, and
`FF8270` counts selected **CH1 handler events**. Neither finding supplies final
actuator time units or a constant counter-to-seconds conversion.

**70,042 bounded native/model cases pass.** Tests use unchanged canonical Q28G,
SHA-256 `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
No physical ECU access or firmware output is involved.

## FF84A4: exact consumer arithmetic

The explicit-reference inventory identifies `1BE92` as producer and `1C346`
as consumer. The beginning of `1C346` computes:

```text
b = (ROM[938C] * unsigned_word(FF8382)) >> 7
b = uint32(b * byte(FF84CE)) >> 7

if FF84A2 != 0:
    result = uint32(b * unsigned_word(FF84A4)) >> 8
else:
    result = uint32(b * byte(FF84B0)) >> 7
```

Canonical `ROM[938C] = 128`, so its first multiplication/shift preserves `FF8382`.
The startup path uses **256 = unity**; the alternative byte factor uses
**128 = unity**. `FF84A4` is zero-extended, not signed. It is therefore justified
to describe its *arithmetic* scale as `raw / 256`, while retaining the producer's
raw integer computations and rounding documented in the preceding report.

The long multiplication retains only its low 32 bits before shifting. Synthetic
extreme word factors can wrap; the test covers all 65,536 possible factor words
at an upstream input chosen to exercise that behavior. This does not establish
a sensible tuning range.

**Native scope ends before `1C390`.** All 21 instructions of the selected prefix
are reached, and its output register and non-stack RAM effects are checked. The
remaining `1C346` body applies additional factors, offsets, cut conditions,
limits, a conversion table and per-channel processing before calling `1A250`.
Those later paths were inspected statically, not newly proven by this prefix
test. No final injector pulse width, milliseconds, AFR target or physical output
calibration is claimed here. The provisional name of the full consumer is retained.

## FF8270: event source and reset

| Code | Observed behavior |
|---|---|
| `1149C` | Clear the 32-bit counter and four six-byte timer slots |
| `115A2` | Increment the counter once, with 32-bit wrap; update timer slots |
| `11602` | Return the counter longword |
| `10DBC`, at `10E24` | Call `115A2` for selected mode-0 capture-slot indices |
| `1BE92` | Store `min(255, counter >> 1)` in `FF84A6` |

The direct counter initializer and writer are now traced. Explicit references
are not an exhaustive proof against unknown aliases or other execution contexts.
In particular, this is not evidence that the counter resets on every engine
start, nor that its increments represent a fixed wall-clock duration.

The earlier descriptions using “elapsed” refer to count progression. They must
not be read as seconds or milliseconds.

## Complete CH1 handler behavior under supplied registers

Original `10DBC` reads a word at `FFFF14`. Treat its high byte as mode and its
low byte as phase for this code-level description:

- Mode 0 computes `next = old_low + 15`; if `next >= 120`, subtract 120 **once**.
  Store the resulting word back to `FFFF14`.
- Derive an index from the **original** low byte: repeatedly subtract 15 while
  the remaining value is **greater than 15**, counting subtractions `k`.
  The index is `(k + 7) & 7`.
- Copy capture word `FFFF10` to `FF8348 + 2*index`.
- Call `115A2` only when that index is odd.
- Mode 1 calls `1BD1C`; all other nonzero modes call `1B9C8`.

All 42 handler instructions are reached. Native checks cover all 256 low bytes
for modes 0, 1, 2 and 255, including a counter at `FFFFFFFF`. The two nonzero-mode
callbacks are returning stubs. Capture registers are supplied in emulator RAM;
TPU hardware operation, external events and actual event frequency are unmodeled.

The strict `> 15` loop matters: both low byte 0 and 15 yield index 7. In the
synthetic sequence that feeds the stored phase back without hardware changes:

| Initial phase | Calls | Counter increments | First counter=30/startup reason-bit-3 transition |
|---:|---:|---:|---:|
| 0 | 64 | 40 | Call 48 |
| 1 | 64 | 32 | Call 59 |

These are **test trajectories**, not two claimed operating modes of a real ECU.
They show why “every second handler call” is not a universally valid assumption
for all supplied phase values. No fixed number of engine revolutions or seconds
is inferred from these sequences.

## Four timer slots at FF8258

Original `115A2` processes four consecutive six-byte slots. Each contains a
descriptor pointer followed by a remaining-count word:

1. A zero remaining count is left alone.
2. Otherwise decrement it. If it stays nonzero, proceed to the next slot.
3. On expiry, pass the descriptor to queue helper `11300`.
4. If `descriptor+5.bit1` is set, reload the count from `descriptor+6`.
5. Otherwise clear the descriptor pointer.

This queues work; it does not directly execute the descriptor's target. A
repeating descriptor with reload value zero retains its pointer but has no
further expiry on the next tick. All 28 tick-routine instructions are reached,
with queue calls captured by an explicit stub; queue insertion and dispatched
job execution are outside this stage.

The initializer reaches all ten instructions and clears both slot fields and
the counter. The getter reaches both instructions. In the coupled tests the
real handler, real tick routine, real getter, real startup-state updater and
its original lookup functions execute in a controlled order. With speed zero
and initial state 1, the condition `min(255, counter >> 1) > 14` first qualifies
at **counter 30**, producing state `0A` hex. This gives an event-count threshold,
not a duration.

## Tests and cumulative Ghidra update

| Group | Cases |
|---|---:|
| All startup-factor words | 65,536 |
| Startup/normal factor selection | 150 |
| Random prefix arithmetic | 2,000 |
| Scheduler initialization | 4 |
| CH1 modes and phases | 2,048 |
| Four-slot expiry/reload combinations | 48 |
| Sequential handler calls | 128 |
| Sequential startup-consumer calls | 128 |
| **Total** | **70,042** |

All **103 selected instructions** are reached: 21 consumer-prefix instructions
and 82 across initializer, tick, getter and CH1 handler. This count must not be
reported as full coverage of `1C346`. Tests compare complete non-stack RAM for
the counter/handler routines and exact prefix arithmetic. Reachability is not
exhaustive state-space or physical-hardware verification.

- [Instruction and reference evidence](start-factor-counter-evidence.json)
- [Native results and both trajectories](native-start-factor-counter.json)
- [Selected instruction coverage](start-factor-counter-instruction-coverage.json)
- [Preservation and fresh-import verification](project-start-factor-counter-verification.json)
- [Cumulative Ghidra archive](../../materials/ghidra/Q28G_start_factor_counter_annotated.gzf)

The update adds 12 notes and two alias-preserving names:
`Scheduler_TickEventCounterAndSlots` at `115A2`, and
`Scheduler_ReadEventCounter` at `11602`. Existing startup, retention, thermostat,
SAP and mixture research is retained, with unchanged original firmware.

Reproduce with the native-test dependencies installed:

```powershell
python tools/extract_start_factor_counter.py --snapshot <start-state-private-snapshot> --output research/mixture/start-factor-counter-evidence.json
python tests/native_start_factor_counter.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/start-factor-counter-evidence.json --start-evidence research/mixture/start-state-evidence.json --output research/mixture/native-start-factor-counter.json
python tools/build_start_factor_counter_annotations.py
```

Apply `ApplyStartFactorCounterFindings.java` to the preceding startup-state
checkpoint, verify it with argument `verify`, save, export and fresh-import.
`tools/verify_start_factor_counter_project.py` checks preservation against the
before/after/reimport snapshots.

Next: complete the consumer after `1C390`, trace the downstream output conversion
and establish hardware event semantics before assigning physical timing units.
