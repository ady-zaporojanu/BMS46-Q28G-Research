# Q28G secondary lambda: status producers, initialization and scheduling

Subsequent stage: [the overrun trigger and diagnostic identity](overrun-trigger.md) resolves `FF84E5.bit7` as the reported overrun fuel-cut state, validates the `1C80A` body under explicit hardware-helper boundaries, and adds its 20-tick task descriptor. The prior-stage limits below remain a historical snapshot.

This stage follows [the secondary phase-bias state machine](secondary-bias-state.md). It traces its support flags, diagnostic blocker and bypass handshake into the complete original producer `0x2AD0A`, checks the initializer `0x2ACE4`, and establishes the two periodic task descriptors. Scope is unchanged canonical Q28G, SHA-256 `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

The evidence is native instruction execution with synthetic RAM and an independent model, plus static call/reference checks. No ECU was connected, no ROM bytes changed, and no calibration recommendation is made.

## What the producer establishes

`FF85FC.bits6/7` are phases of a signal-observation state machine, not simply an externally supplied "sensor ready" input. `FF8619.bit6` participates in a request/acknowledgment sequence. `FF85FE.bit1` can be set by the low-signal diagnostic branch and is then consumed as a blocker by the bias routine. Physical voltage conversion and the meanings of all upstream diagnostic bitfields remain outside this result.

New research names, with old names retained as aliases:

| Entry | Name | Previous name |
|---|---|---|
| `2AD0A` | `Lambda_UpdateSecondaryReadinessAndDiagnostics` | `handler_Lambda2` |
| `2ACE4` | `Lambda_InitializeSecondaryState` | `init_Lambda2` |

## Signal, operating window and reason flags

The producer first calls real `15A42` twice:

| Descriptor | Input | Output | Raw X axis | Raw values |
|---|---|---|---|---|
| `97CA` | byte `FF8334` | byte `FF8603` | 35, 50, 75, 100 | 30, 33, 37, 40 |
| `97DC` | byte `FF8334` | byte `FF8604` | 35, 50, 75, 100 | 138, 145, 155, 135 |

The raw operating byte `FF837C` must fall within these **inclusive** limits. A second raw window accepts `30 <= FF8334 <= 101` from `97AC/97AD`. These axes have not been assigned physical units here.

The filtered word at `FF8608` becomes an unsigned signal byte: 255 for values `>= 0x3FF0`, otherwise `word >> 6`. It updates maximum `FF863B` first; only if it does not exceed that maximum can it update minimum `FF863A`.

Reason byte `FF85FD` uses a priority chain. The first failing condition **ORs a bit into the previous byte**, preserving older reasons. All conditions passing clears the entire byte. The branches are: bit7 operating-window failure; bit6 second window failure; bit5 external `FF96A4.bit20` or `FF96A8.bit0`; bit4 `FF96AC.bit5` or `FF96A4.bit18`; bit3 `FF96AC.bit6` or `FF96A8.bit21`; bit1 further masks (`FF96A4 & FF`, `FF96A8 & 1FA7E000`, `FF96AC & C0`). These are raw source/mask identities, not newly decoded fault descriptions.

## Four upper-nibble phases

The routine dispatches on **the entire upper nibble** of `FF85FC`, using values 1, 2, 4 and 8. Arbitrary combinations such as `0xC0` do not enter either individual phase branch.

| Upper state | Transition |
|---|---|
| `0x10` | Signal outside inclusive `[66,120]` clears bit4, sets bit5, clears byte `FF85FF` and both handshake bits6/7 in `FF8619` |
| `0x20` | Current `FF85FF >= 10` changes to `0x40`; the byte increments on every call in this phase, with byte wrap |
| `0x40` | Signal strictly inside `(66,120)` changes to `0x80` and clears word `FF8600` |
| `0x80` | Outside inclusive `[66,120]` returns to `0x40`; otherwise current `FF8600 >= 156 << 4` (2496) returns to `0x10`, then increments the word with wrap |

Bounds come from `97A3`, `97A4`, `97A6`, `97A7`. The switch uses the phase at entry, so one invocation does not cascade through several phase branches.

Lower state bits are recomputed or retained separately:

- Bit3: clear and zero weighted word `FF860A` when `FF84A2 != 0` or bias-active `FF8619.bit0`; otherwise set when the current word is strictly greater than 113 (`97AE`), or increment by byte `FF8374` with word wrap.
- Bit2: set only when word `FF87F2 > 28672` (`97B0`). The physical quantity is not assigned here.
- Bit1: with front permission `FF84F6.bit0`, set when byte `FF860C >= 50`; otherwise increment that byte. Loss of permission clears bit1 and the byte.
- Bit0: enabled only with zero reason byte, clear external masks (`400FF`, `1FA7E080`, `E0` on the three status words), and state matching `(state & 4E) == 4E` or `(state & 8E) == 8E`.

The bias routine uses bits6/7 as support, while `2B212` uses bit0. These consumers therefore do **not** have identical eligibility tests.

## Bias handshake and diagnostic blocker

In upper phase `0x10`, the producer checks the **previous** `FF85FE.bit3` before the later monitoring code updates that flag:

1. If bit3 is set, OR bit2 into `FF85FE`.
2. If neither handshake bit6 nor bit7 is set in `FF8619`, set bit6. This is the bypass/support input used by `2B2AE`.
3. If bit6 and active bit0 are set, set bit7 to record that activation was observed.
4. If bit6 and bit7 are set but active bit0 is clear, clear bit6 and request diagnostic arguments `(0x27, 4, 1)`.
5. Bit7 set without bit6 also requests `(0x27, 4, 1)` while this branch remains eligible. The routine ORs bit3 into `FF85EB`.

A later out-of-window transition from this phase clears both handshake bits. This is a multi-call handshake, not an unconditional alternate activation switch.

Monitoring qualification is separate. It requires `FF85E4.bit6` and clear specified external masks. Word `FF8606` must first reach `126 << 3` (1008); subsequently byte `FF8630` must be strictly greater than 10 to set `FF85FE.bit3`. Failure clears that bit and both counters. Earlier reason/state checks can also reset `FF8630` and the shared diagnostic count `FF8602` before these checks.

With state bit6 (`0x40`) and monitor bit3 set:

| Raw signal | Result after current shared count `FF8602 >= 40` |
|---|---|
| `> 241` | Set `FF85FE.bit0`; request `(0x27, 1, 1)` |
| `< 5` | Set **`FF85FE.bit1`**; request `(0x27, 2, 1)` |
| Inclusive `[5,241]` | Clear low three bits in `FF85FE`, zero the count; request `(0x27, 0, 1)` only if `FF9633.bit5` is set |

Before the count reaches 40, an extreme branch increments it. It is a **shared** count; the code shown does not reset it merely because the signal changes from one extreme to the other. The high/low fault branches set their bit without clearing the opposite bit. If monitoring is ineligible the low fault bits are not globally cleared by this function. Thus the blocker can persist until an eligible normal-signal branch clears it, or another writer changes it.

Requests to `254CE` were recorded by a stub; neither real fault-memory persistence nor successful clearing is claimed. The raw identifier `0x27` is not asserted to be a standardized P-code.

## Initializer is selective

`2ACE4` writes only these values:

| RAM | Value |
|---|---|
| `FF85FC` | `0x10` |
| `FF85FD` | `0xF8` |
| word `FF8610` | `0x8000` |
| `FF863A`, `FF863B` | ROM byte `9189` |

It does **not itself** clear `FF85FE`, `FF8619`, the bias byte or all counters. Calls exist at `10784` in `init_Vehicle` and `26FB8` in the currently named `DTC_clear_all`. This does not prove the surrounding callers leave those bytes unchanged: startup may clear RAM elsewhere, and the fault-clear routine has other work. Native tests used five different whole-RAM fill values and verified every non-stack byte outside the listed writes stayed intact.

## Scheduling: real registration and queue, bounded task set

| ROM descriptor | Callback | Relevant work | Repeat | Initial extra phase | First dispatch |
|---|---|---|---:|---:|---:|
| `105D8` | `107FA` | Front `1D9CE` at call site `10818` | 10 ticks | 5 | 15 |
| `105F6` | `1096E` | `2AD0A`, then `2B212`, then `2B2AE` at `10A58/5E/64` | 98 ticks | 1 | 99 |

The three secondary calls are consecutive direct calls, checked against the ROM instruction bytes. Front control belongs to another callback. The earlier synthetic test ordering "secondary bias, then front controller every step" was useful for state retention, but was **not the actual periodic schedule**.

The new scheduler fixture executes original `116C8` registration, `117CC` periodic countdown, `11300` enqueue and `1138C` dispatch for 2,000 ticks. It observes 199 front callbacks at 15,25,...,1995 and 20 secondary callbacks at 99,197,...,1961. Only the two task descriptors are registered; both callback bodies and hardware helper `107B0` are replaced by recording/return hooks. Dispatch runs immediately after every tick. Other jobs, backlog, interrupt interleaving and real clock frequency are not simulated. Accordingly, these are internal tick intervals, not measured elapsed time.

## Trigger `FF84E5.bit7`: writer located, physical meaning still qualified

Static references locate its set at `1CB3A` and clear at `1CBA0` inside the existing `activate_RPM_limiter` function (`1C80A`). The set branch uses several raw comparisons, notably registers D6/D4 against `FF84DE/FF84EB`, `FF8498.bit0`, `FF8594.bit5` and a local status bit5. Clearing has separate lower-threshold/hysteresis conditions. The full surrounding routine was not natively validated in this stage; its historical name alone is insufficient to label bit7 as an RPM-limit flag. The extracted code and references are saved in `secondary-lambda-producer-links.json` for the next analysis.

## Validation artifacts and limits

- `tests/native_secondary_lambda_state.py`: full original producer and initializer compared with an independent state model. Real curve lookup, complete non-stack RAM comparison and preserved-register checks. Only diagnostic storage `254CE` is substituted.
- `native-secondary-lambda-state.json`: 209,262 passing cases; 353 reached instructions across the 345-instruction producer and 8-instruction initializer. Includes all 65,536 raw operating pairs and all 131,072 state/bias-flag/monitor combinations in that test grid, targeted boundaries, status bits and deterministic random states.
- `tests/native_lambda_schedule.py` and `native-lambda-schedule.json`: 2,000 periodic ticks plus registration and original queue/dispatch checks.
- `tools/inventory_secondary_lambda_producers.py` and `secondary-lambda-producer-links.json`: 56 scoped references and the static trigger excerpt. These analyzed references are not a proof against every possible indirect writer.
- `project-secondary-producers-verification.json` and `secondary-producers-instruction-coverage.json`: cumulative Ghidra preservation and fresh archive import checks.

The fixture uses a M68020-compatible instruction subset, not a complete CPU32 ECU. Reaching every instruction is not exhaustive branch/path or timing coverage. Remaining work includes full trigger-producer validation, physical signal scales, earlier status-word producers, surrounding reset behavior and real task interleaving. The two new operating-window descriptors are documented above, separately from the earlier ten-entry parameter catalog; they have not been converted into flash-ready XDF entries.

Reproduce with the repository's Unicorn dependency on `PYTHONPATH`:

```powershell
python tests/native_secondary_lambda_state.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-secondary-lambda-state.json
python tests/native_lambda_schedule.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-lambda-schedule.json
```
