# Q28G complete output correction and channel-submission chain

Follow-up: [bounded submission and signed slew](output-driver-and-slew.md) executes the real 1A250 and 1A05E routines, including integrated caller cases. This report retains its original downstream-stub scope.

This extends the [startup-factor consumer prefix](start-factor-event-counter.md)
to the **complete 206-instruction body of `1C346`**. It establishes integer
correction order, fault gating, cut/gain branches, saturation, conversion and
four output-call arguments. **76,239 bounded native/model cases pass.**

The original word lookup executes. Event helpers and downstream output routines
are explicit returning stubs, so this is not a validation of electrical outputs,
TPU timing, callback side effects or a final physical pulse-width scale.

Canonical firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
No ECU access and no modified firmware file.

## Ordered common calculation

Let `U32(x)` retain the low 32 bits. Every multiplication below uses that result
before its logical right shift, except where explicitly stated. Reordering
factors would change rounding and potentially overflow behavior.

| Order | Operation | Condition |
|---:|---|---|
| 1 | `ROM[938C] * word FF8382 >> 7` | Canonical byte `938C = 128`, therefore unity |
| 2 | Multiply by byte `FF84CE`, shift 7 | Always |
| 3 | Multiply by word `FF84A4`, shift 8 | Startup state `FF84A2 != 0` |
| 3 alternative | Multiply by byte `FF84B0`, shift 7 | State zero |
| 4 | Multiply by word `FF847A`, shift 8 | `FF847C.bit0` |
| 5 | Multiply by byte `FF8928`, shift 7 | `FF8926.bit0` **or** bit 5 |
| 6 | Multiply by word `FF84BE`, shift 8 | `FF9804.bit0` |
| 7 | Multiply by word `FF8500`, shift 15 | Canonical `85C4 != 0` |
| 8 | Multiply by word `FF97F0`, shift 15 | Canonical `85C5.bit0` |
| 9 | Multiply by word `FF884A`, shift 8 | Canonical `85CC != 0` |
| 10 | Multiply by word `FF853E`, shift 15 | Fault gate below permits it |

Canonical `85CF = 1`: the `FF853E` factor is skipped when either
`FF96A4 & 001A20FF` or `FF96A8 & 1F81E003` is nonzero. Skipping leaves the prior
intermediate unchanged; it does not automatically zero it. Every individual bit
of both fault words is tested. The prior diagnostic/adaptation research gives
additional context for some factors; this stage verifies their application order.

Next, canonical `85C5.bit1` enables signed-word correction `FF8514`. The correction
is added only when the current unsigned intermediate is **strictly greater**
than the computed magnitude; equality does not apply it.

The code negates a negative magnitude as a **word**, then sign-extends it for
comparison. The extreme input `8000` remains `8000` after word negation, producing
unsigned comparison operand `FFFF8000`. The tested bounded intermediates skip
the correction in that case. This is an observed integer edge, not a recommended
calibration value or a claim about typical vehicle operation.

## Cut, gain and channel selection

| Input | Arithmetic behavior | Recorded callback request |
|---|---|---|
| `FF84E5.bit2` set | Zero common intermediate | `19992(2)` |
| That bit clear | Preserve intermediate | `19A1C(2)` |
| `FF84EF != 0` | Multiply by byte / 128 | `19A1C(4)` |
| `FF84EF == 0` | Skip this common multiplier | Later zero logical channels 1 and 2 |
| `FF84E8 == 0` | Zero common intermediate | `19992(1)` |
| `FF84E8 != 0` | Multiply by byte / 64 | `19A1C(1)` |

The `FF84E8` branch is enabled by canonical `85C9 = 1`. A zero `FF84EF` alone
does **not** cancel all four channels: it skips a common factor, then requests
`199B0(4, index)` and uses zero only for logical indices 1 and 2 in the later loop.
The meanings of these callback requests and their hardware effects are not
inferred from their arguments alone.

After common arithmetic, unsigned values above 65535 are capped. The resulting
word is written to **`FF84CC`**, then copied to **`FF84DA`**.

## Piecewise conversion into FF84CA

Descriptor `9422` reads word `FF84DA` and writes word `FF84CA`:

| Input axis | 0 | 138 | 300 | 531 | 762 | 991 | 1220 | 1450 | 1757 | 3214 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Output | 0 | 230 | 480 | 855 | 1230 | 1605 | 1980 | 2355 | 2855 | 5230 |

The caller uses this curve **only when input < 3214**. Original `15ABC` performs
integer interpolation with its own rounding. For input at/above 3214, the caller
instead calculates:

```text
FF84CA = low_word(arithmetic_shift_right_32(unsigned_input * 53290, 15))
```

The product is initially an unsigned word multiplication. Its 32-bit bit pattern
is then shifted arithmetically and truncated to a word. There is no new clamp
before that word store.

The exhaustive common-base sweep verifies the boundary behavior:

| Input | Converted output |
|---:|---:|
| 3212 | 5227 |
| 3213 | 5228 |
| 3214 | 5226 |
| 3215 | 5228 |
| 65535 | 41042 |

Thus the transition is not strictly monotonic. The table's last value 5230
participates in interpolation below the endpoint, but the endpoint itself uses
the linear path. High-range word truncation is also observable. These are exact
canonical behaviors; no firmware correction or judgment about calibration intent
is made. The numerical output is not assigned milliseconds here.

## Four channel words and call boundary

The loop visits logical indices **3, 2, 1, 0**. For each:

1. Start from converted word `FF84CA`, subject to the `FF84EF == 0` index-1/2
   cancellation described above.
2. Multiply by byte `FF83C4[index]`, shift 7.
3. Multiply by word `FF85B0[index]`, shift 14; canonical `85CA = 1` enables it.
4. Cap the result to 65535 and write `FF84D2 + 2*index`.
5. Call `1A250(value, ROM[14B7E + index] + 6)`.

Canonical mapping bytes are `0,1,2,3`, so calls occur with low channel bytes
**9,8,7,6**. This is not a cylinder-order assignment. All four calls are checked,
including zero values. The callee consumes the low channel byte; tests do not
assume unused upper bits of its long argument are clean. A final call to `1A05E`
is also intercepted and recorded.

Static inspection shows downstream `1A250` contains additional clamping and
memory-mapped register writes. Neither that complete routine nor `1A05E` is
native-validated here. Their bodies are included in the evidence for the next
stage; original code at those addresses is unchanged.

## Tests, coverage and preservation

| Group | Cases |
|---|---:|
| Every 16-bit common base, remaining factors at unity | 65,536 |
| Signed-offset boundaries | 63 |
| Gate/factor combinations | 576 |
| Individual fault-mask bits | 64 |
| Seeded random complete-chain states | 10,000 |
| **Total** | **76,239** |

All non-stack RAM is compared with an independent integer model, including
lookup outputs and per-channel words; callback sequence/arguments and preserved
registers are checked. All **206/206 consumer instructions** are reached.
The real word lookup reaches **39/45** instructions; six exclusions are explained:

- `15AEA`, `15AEE`: upper-clamp path excluded by the caller's strict `< 3214` test.
- `15B06`: equal-axis fallback excluded by strictly increasing canonical axes.
- `15B1C`, `15B1E`, `15B30`: decreasing-output interpolation excluded by the
  increasing canonical table values.

Canonical feature switches remain unchanged. Callback side effects are not
simulated, and reaching instructions is not an exhaustive proof of all states,
real task timing or hardware behavior. Synthetic extreme inputs are not tuning
recommendations.

- [Original evidence](output-chain-evidence.json)
- [Native results](native-output-chain.json)
- [Coverage](output-chain-instruction-coverage.json)
- [Preservation/reimport verification](project-output-chain-verification.json)
- [Cumulative Ghidra archive](../../materials/ghidra/Q28G_output_chain_annotated.gzf)

Ghidra receives 12 notes and the name `Output_ApplyCorrectionsAndSubmitChannels`
at `1C346`, retaining `PROVISIONAL_CAL_CONSUMER_01C346` as an alias. Earlier
comments remain historical checkpoints; this report supersedes their prefix-only
scope for the caller, under the explicit callback boundaries above.

Reproduce from the repository root with native dependencies installed:

```powershell
python tools/extract_output_chain.py --snapshot <start-factor-counter-private-snapshot> --output research/mixture/output-chain-evidence.json
python tests/native_output_chain.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-chain-evidence.json --output research/mixture/native-output-chain.json
python tools/build_output_chain_annotations.py
```

Apply `ApplyOutputChainFindings.java`, verify with argument `verify`, save, export,
fresh-import and compare with `tools/verify_output_chain_project.py`.

Next: execute and model `1A250`, trace its register/channel semantics and timing
scale, then validate the final `1A05E` update and real event-helper effects.
