# Q28G startup state, throttle-reference edge and shutdown-save dispatch

Follow-up: [startup multiplier and event counter](start-factor-event-counter.md)
identifies the factor denominator and CH1 event source. Earlier references to
elapsed counts do not imply seconds or milliseconds.

This follows [throttle-reference retention](throttle-retention.md). It identifies
the state producer behind `FF84A2` and connects a statically identified shutdown
path to the retained-state writer. **42,328 bounded native/model cases pass.**
The original firmware file remains unchanged; no ECU is accessed.

Target: canonical Q28G, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

## What FF84A2 represents in the traced paths

It is a **multi-bit startup state**, not a standalone throttle flag.

| Writer | Operation | Evidence in this stage |
|---|---|---|
| `1BE88`, called during initialization at `106D8` | OR bit 0; preserve all other bits | Original two-instruction body, all 256 input bytes |
| `1B8D4`, at `1B92A` | If state is zero, set `10` hex | Static body and reference trace; hardware-related children not executed here |
| `1A44A`, at `1A550` | If state is zero and computed coarse speed is at/below `ROM[8BC7]`, set `10` hex | Static link; speed producer covered in the earlier RPM study |
| `1BE92`, at `1C048` | Update state; qualified exit clears the entire byte | Complete original body checked, 125/125 instructions reached |

The writer inventory is based on explicit references, including recovered
register-indirect references. It is not proof that every possible alias or boot
context has been exhausted. Bits are named by observed behavior, not presumed
BMW symbolic names.

## State update at 1BE92

Inputs include coarse speed `FF8334`, control coolant byte `FF8316`, state
`FF84A2`, retained flags `FF9804`, and counter `FF8270`.

1. If `FF82BB` is nonzero and state bit 4 is clear, set `FF9804` bits 4 and 3.
2. Use the original getter `11602` and store
   `FF84A6 = min(255, FF8270 >> 1)`. Counter time units remain unverified.
3. When state bit 4 is clear, compare speed to curve `8BFE`. If speed is
   **strictly greater** and bit 1 is clear, set bits 2 and 1, clear bit 0.
4. In that same path, if `FF84A6 > 14` and bit 1 is still clear, set bits 3
   and 1, clear bit 0. Thus speed qualification takes precedence over the elapsed
   reason if both conditions qualify in one call.
5. When bit 4 is set and bit 1 was clear, copy coolant to `FF9806`, clear
   `FF9804` bits 2 and 1. The subsequent branch forces state bit 1.
6. Compute mapped word `FF84A4` as described below.
7. If speed is **strictly greater** than curve `8C0C` and state bit 1 is set,
   clear the whole state and perform the exit actions.

Exit actions are a real `11842` read of system ticks `FF822C` into `FF84AC`,
four curve refreshes (`8D3A`, `8D54`, `8D26`, `8C4A`), setting `FF847C.bit3`
and `FF9804.bit0`, and storing
`FF84BE = (unsigned_word(FF84C4) >> 7) + 256`.

`FF84A4` is computed **before** the state is cleared and is not recomputed on
that exit. Let `L(address)` be the original byte-curve lookup, which also writes
its descriptor's output byte:

```text
v = 256 * L(8BCC)
if FF9804.bit6 and FF84A6 <= 32:
    v = (v * L(8C22)) >> 8
if state.bit1 or state.bit4:
    state.bit1 = 1
    v = uint32(v * L(8BE2))
    v = uint32(v * L(8BF0))
v >>= 3
if state.bit1:
    v >>= 16
FF84A4 = low_word(v)
```

Its physical quantity and units are not established here. In particular, this
report does not relabel it as injection time or commanded throttle angle.

## Ten curve links

All axes and values are included in [the evidence file](start-state-evidence.json).
Lookup execution uses the original `15A42`, including its integer rounding and
output-byte side effects.

| Descriptor | Input | Output | Role in this routine |
|---|---|---|---|
| `8BCC` | coolant `FF8316` | `FF84A7` | Base mapped term; values 131 down to 11 |
| `8BE2` | coarse speed `FF8334` | `FF84A8` | Speed multiplier; values 255, 161 |
| `8BF0` | counter byte `FF84A6` | `FF84A9` | Counter multiplier; values 243, 92 |
| `8BFE` | coolant `FF8316` | scratch `FF8389` | First speed qualification, values 9..11 |
| `8C0C` | coolant `FF8316` | scratch `FF8389` | Exit qualification, values 18..23 |
| `8C22` | coolant `FF8316` | scratch `FF8389` | Optional multiplier, values 164..255 |
| `8D3A` | coolant `FF8316` | `FF847E` | Exit refresh |
| `8D54` | coolant `FF8316` | `FF847F` | Exit refresh |
| `8D26` | coolant `FF8316` | `FF847D` | Exit refresh |
| `8C4A` | coolant `FF8316` | `FF84AA` | Exit refresh |

The prior [coolant study](coolant-load-scaling.md) supports the nominal control
temperature scale `0.75*x - 48`; that signal may be filtered or substituted.
The [RPM study](rpm-signal-scaling.md) supports the nominal 40-rpm coarse step.
A strict comparison against a quantized speed byte must not be represented as
an exact continuous-rpm switching point. No physical counter period is inferred.

## Real task context and throttle-reference coupling

Static task `10C26` checks `FF84A2 != 0` at `10C68` before calling `1BE92`
at `10C6C`, and checks again at `10C82` before another call at `10C86`.
Consequently, a first-call exit can suppress the second call; intervening code
would have to change the state to alter that conclusion. The entire task,
interrupts and wall-clock cadence are not executed in these tests.

The synthetic coupled test explicitly runs `1BE92` then `18172`. Across control
coolant values 0/88/117/255 and increasing coarse speeds 0/10/15/24/30, it confirms:

- When the previous state `FF84A0` was nonzero and the updated state is zero,
  the separate throttle-reference branch adds **768**, if `FF8498.bit0` is clear
  and the established diagnostic fault gates are absent.
- History becomes zero, so continued zero state does not repeat the increment.
- The fault gate blocks the increment but still consumes the history edge.
- Starting from `FD00`, adding `0300` wraps the word to zero. This synthetic
  boundary is not evidence that healthy hardware normally reaches `FD00`.

These coupled tests may directly call `1BE92` with zero state; those are explicit
test invocations, not a claim the real guarded task does so. The real diagnostic
callback `254CE` is substituted here, so same-call diagnostic side effects remain
outside the coupled proof.

## Shutdown dispatch and retained save

Original gate `1C6A8` reads raw input word `FFF3C6`, flags `FF8A40`, countdown
`FF8A41`, and coarse speed `FF8334`:

- At/above `3F40`, set flag bit 0.
- At/below `2A40`, clear bit 0, set bit 2 and reload the countdown with **250**.
- In the middle band, preserve bit 0.
- If the countdown is nonzero, decrement it; otherwise clear bit 2. Reloading
  therefore produces **249 in the same invocation**. A countdown arriving at
  zero through decrement retains bit 2 until the next zero-entry invocation.

After those operations, dispatch follows this table:

| Bit 0 | Bit 1 | Other condition | Action |
|---:|---:|---|---|
| 0 | 1 | Any speed | Call `199DA(8)`, clear bit 1, return |
| 0 | 0 | Speed = 0 | Call shutdown `13126` |
| 0 | 0 | Speed nonzero | Return |
| 1 | 0 | Speed = 0 | Call shutdown `13126` |
| 1 | 0 | Speed nonzero | Call `19A1C(8)`, set bit 1, return |
| 1 | 1 | Bit 2 set and speed = 0 | Call shutdown `13126` |
| 1 | 1 | Otherwise | Return |

All 46 gate instructions are reached in **9,216 cases**, covering every initial
flag byte and selected speed/input/countdown boundaries. The three called routines
are explicit returning stubs; the gate is tested, not physical shutdown.

Static call `13194` inside shutdown `13126` invokes retained-state writer
`2EEE8`, after several preparation functions. This establishes a **shutdown
save path** to the writer tested in the previous stage. It does not establish
the electrical meaning of the raw input, duration of the countdown, successful
execution of all preparation functions, power availability during the write,
or all possible indirect callers. No claim of a fixed delay after key-off follows.

## Verification and artifacts

| Test group | Cases |
|---|---:|
| Initial bit 0, all incoming bytes | 256 |
| Coolant/speed/state grid | 22,528 |
| All state bytes and counter boundaries | 7,168 |
| Seeded random state combinations | 3,000 |
| Coupled state updater calls | 80 |
| Coupled throttle-reference updater calls | 80 |
| Shutdown gate boundaries | 9,216 |
| **Total** | **42,328** |

Tests compare all non-stack RAM against an independent Python model, including
scratch bytes written by lookups. Native reachability is 125/125 updater,
2/2 initial setter, 46/46 shutdown gate, and 2/2 for each timer getter. Lookup
coverage is 44/45: `15A86`, the equal-axis fallback, is excluded by strictly
increasing canonical axes. Reachability is not an exhaustive branch/state proof.

- [Original instruction/curve evidence](start-state-evidence.json)
- [Native results and coupled trajectories](native-start-state.json)
- [Instruction coverage](start-state-instruction-coverage.json)
- [Cumulative Ghidra preservation/reimport verification](project-start-state-verification.json)
- [Updated Ghidra archive](../../materials/ghidra/Q28G_start_state_annotated.gzf)

The cumulative update adds 14 notes and three names with historical aliases:
`EngineStart_UpdateStateAndMappedWord`, `EngineStart_SetInitialStateBit`,
`Shutdown_EvaluateInputAndSpeedGate`. Earlier comments are retained as historical
checkpoints. The 758-function cumulative program and original ROM are preserved.

Reproduce from the repository root with native-test dependencies installed:

```powershell
python tools/extract_start_state.py --snapshot <throttle-retention-private-snapshot> --output research/mixture/start-state-evidence.json
python tests/native_start_state.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/start-state-evidence.json --learning-evidence research/mixture/throttle-adaptation-evidence.json --intake-evidence research/mixture/intake-throttle-evidence.json --output research/mixture/native-start-state.json
python tools/build_start_state_annotations.py
```

Apply `ApplyStartStateFindings.java` to the previous retention checkpoint and run
it with `verify`. Save before exporting; fresh-import the archive and run
`tools/verify_start_state_project.py` against before/after/reimport snapshots.

Next work: identify the consumers and units of `FF84A4`, fully trace counter
`FF8270`, and validate the surrounding task/event and hardware preparation paths.
Those gaps prevent a claim that the complete startup/shutdown lifecycle is solved.
