# Q28G secondary lambda phase-bias state machine

Subsequent stage: [secondary status producers, initialization and scheduling](secondary-lambda-producers.md) validates the full `2AD0A` producer and `2ACE4` initializer, and distinguishes the 10-tick front group from the 98-tick secondary group. The results below remain the original stage snapshot.

The complete original routine at `0x2B2AE` has now been executed against an independent memory-state model. This closes the **caller-validation gap for curve `0x9882`** left in [the parameter-source stage](lambda-parameter-sources.md). It does not establish every upstream sensor/status producer or validate a tuning change on hardware.

Scope: canonical 262,144-byte Q28G ROM, SHA-256 `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`. No firmware changes or ECU communication. New function name: `Lambda_UpdateSecondaryBiasState`; the former `PROVISIONAL_CAL_CONSUMER_02B2AE` remains an alias.

## Result

The secondary path can select a separate **70-count contribution** to the front controller's phase calculation. This is independent of the all-zero `0x9828` multiplier that makes the other secondary contribution, `FF8612`, zero in canonical Q28G. The number 70 is an internal phase contribution, **not AFR, fuel percentage or degrees**.

There are three distinct events: setting the active flag, loading the bias byte, and selecting the front controller's phase. They need not happen in the same invocation. In particular, activation returns before the curve load; the front controller can therefore select a retained earlier bias. Deactivation does not erase the stored bias or immediately replace the already selected front phase.

## State and calibration

| Address | Observed role |
|---|---|
| RAM `FF8619` | State bits: 3 qualification started; 2 qualification reached; 1 waiting/ready marker; 0 active selection; 4 signal-stop marker; 5 weighted-expiry marker; 6 bypass/support input |
| RAM `FF8618` | Unsigned byte arming counter |
| RAM `FF8616` | Unsigned word weighted accumulator; addition wraps at 16 bits |
| RAM `FF8615` | Retained unsigned bias byte, loaded from `9882` on the active path |
| RAM `FF8374` | Increment weight and curve input; physical units not assigned here |
| ROM word `97B2` | Qualification boundary 281, strict `>` |
| ROM word `97B4` | Expiry boundary 10,000, strict `>` |
| ROM byte `97B6` | Arming boundary 3, strict `>` |
| ROM byte `97B7` | Signal boundary 123, shifted left 6: compare unsigned `FF8608 > 7872` |
| ROM descriptor `9882` | Input `FF8374`, output `FF8615`; X = 5, 6, 24, 31, 125; five values all 70 |

The word counter is weighted by `FF8374`, not proven to count milliseconds, seconds or invocations. A zero weight stalls its increment. Full-word wrap is preserved by the original instructions.

## Branch order

The following describes the priority of branches, not independent conditions evaluated simultaneously:

1. With trigger `FF84E5.bit7` or state bit 6, and bit 3 clear, increment the arming byte. If its current value is already greater than 3, or bit 6 bypasses the wait, set bit 3, clear bits 4/5 and clear the weighted word. Return.
2. With bit 3 set and bit 2 clear, set bit 2 only if the current weighted word is greater than 281; otherwise add `FF8374`. Return.
3. With bit 2 set and bit 0 clear, set bit 1 and zero the weighted word. If front permission `FF84F6.bit0` is set, activate bit 0 when `FF85FC.bits6/7` or state bit 6 supplies support; otherwise clear all low four state bits. Return. Without front permission the state waits here.
4. On the active path, an external trigger clears bits 0/1/2 and the weighted word, **but execution continues**. Loss of support, or blocker `FF85FE.bit1`, clears the low four bits and returns. Otherwise the real `15A42` lookup loads 70. Weighted expiry clears the low four bits, sets bit 5 and clears the arming byte; otherwise the word receives its increment. Signal stop then independently clears the low four bits, sets bit 4 and clears the arming byte.
5. The fallback clears the arming byte and low four state bits.

The mask `0xF0` preserves all upper bits. Both stop markers can consequently remain set after simultaneous expiry and signal stop. Front permission is checked at activation, not as a global check on every active invocation; the front controller also has its own permission handling. These are code-derived bit roles; upstream physical meaning is not inferred from their names.

## Interaction with the front controller

At a permitted refresh the front controller selects a low-16-bit phase from:

```
(byte FF84FB - 128) + word FF8612
    + (byte FF8615 if FF8619.bit0 is set, otherwise 0)
```

Its hold/transition logic then controls when that selected phase changes. Three synthetic sequences execute original `2B2AE`, then original `1D9CE`, at each step. This explicit order is a fixture, not a claim about the real scheduler. The initial bias 23 is deliberately synthetic, to reveal retention.

| Sequence | Observed transitions (zero-based step) |
|---|---|
| Weighted expiry | Active at 12 with bias still 23; load 70 at 13; selected phase 70 at 25; expiry marker at 214 while selected phase remains 70 through step 249 |
| Signal stop | Filtered signal causes stop at 82 while phase remains 70; a permitted front update selects phase 0 at 125 |
| Permission wait | Waiting flags at 12; permission at 30 activates and front selects retained bias 23; bias becomes 70 at 31; front phase becomes 70 only at 75; expiry at 232 |

Raw transitions are retained in [the native result](native-secondary-bias-gate.json). These sequences demonstrate possible ordering and retention in the code, not measured vehicle timing.

## Validation and reproduction

23,628 passing model/native comparisons: 8,192 flag/gate combinations; 2,048 arming cases; 864 weighted/signal boundaries; 1,024 curve-input/retained-bias combinations; 10,000 deterministic random states; and 1,500 calls across three coupled sequences. All **117/117 instructions** in `2B2AE` were reached. Every raw curve input 0–255 was tested against the canonical constant values.

The original lookup `15A42` executes without substitution. Whole non-stack RAM and preserved registers are checked. In coupled front-controller execution only the diagnostic persistence routine `254CE` is intercepted to record arguments and return zero; real DTC storage is not tested. The execution engine is the repository's Unicorn M68020-compatible subset fixture, not a complete CPU32 ECU simulation. Instruction reachability is not exhaustive path/state coverage.

With the repository's Unicorn dependency available on `PYTHONPATH`:

```powershell
python tests/native_secondary_bias_gate.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-secondary-bias-gate.json
python tools/catalog_lambda_parameters.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --native research/mixture/native-lambda-parameters.json --secondary research/mixture/native-secondary-bias-gate.json --output research/mixture/lambda-parameter-catalog.json
```

The catalog now has ten descriptors with native caller evidence; axis units remain raw. The cumulative Ghidra archive is `materials/ghidra/Q28G_secondary_bias_annotated.gzf`. Its preservation and fresh-import checks are recorded in `project-secondary-bias-verification.json` and `secondary-bias-instruction-coverage.json`.

## Remaining work

Trace producers and physical meanings of `FF84E5.bit7`, `FF85FC.bits6/7`, `FF85FE.bit1` and `FF8619.bit6`, including reset/initialization. Establish real scheduler ordering/period and the physical scaling/provenance of `FF8374` and secondary signal inputs. Diagnostic persistence and on-hardware behavior are separate validation tasks. No flash-ready mixture XDF or claim of complete mixture-system coverage follows from this result.
