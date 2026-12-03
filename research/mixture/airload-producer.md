# Q28G airflow accumulation and complete load producer

This stage follows [coolant/load diagnostic scaling](coolant-load-scaling.md).
It executes the original `1CECC` accumulator and `1CFE8` load producer, including
the real `1557E` two-axis lookup and `17FB2` word filter. It establishes the
conditions under which measured, filtered and replacement values are written.
It does not establish AFR targets, injector duration or a complete fuel model.

Firmware: **01119700F000Q28G**, 262,144-byte canonical image, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All addresses below are full-image code/data addresses or explicit RAM addresses.
The ROM remains unmodified. Tests run offline; no ECU is accessed.

## Evidence boundary

- `airload-evidence.json` contains ROM-checked instructions, selected references,
  constants, the 513-entry signed sensor table, and the 12×12 correction table.
- `tests/native_airload.py` compares the original machine code against a separate
  arithmetic/state model, checking all non-stack RAM, preserved registers and
  diagnostic-request arguments. Standalone filter tests check its returned word.
- Diagnostic persistence function `254CE` is replaced with a call recorder and
  controlled return. Its internal changes to fault flags, timing and storage
  are not simulated. The caller does not use its return value.
- `FFF3CA` is supplied as synthetic RAM. This is not an analog sensor or CPU32
  peripheral simulation. Sequential producer/consumer tests do not establish
  interrupt timing, atomicity, real sampling frequency or scheduler guarantees.

## Sensor accumulation: `1CECC`

Direct caller: `107DE`. The routine copies `FFF3CA` to `FF836E`, then uses:

```text
index = (unsigned_sensor_word + 64) >> 7       # 0..512
sample = signed16(ROM[14BC2 + 2*index])
```

The canonical table ranges from -370 to 3722. Negative entries are intentional
signed arithmetic in this routine; no voltage or sensor transfer calibration is
inferred from those numbers.

| RAM | Role established by this producer/consumer pair |
|---|---|
| `FF8398` (long) | Sum, wrapping at 32 bits |
| `FF83A2` (word) | Sample count, wrapping at 16 bits |
| `FF839C` (long) | Single deferred sample, sign-extended to 32 bits |
| `FF83A0.bit0` | Consumer snapshot flag checked by producer |
| `FF83A0.bit1` | Producer access flag checked by consumer |

When bit0 is set, the producer only replaces the deferred slot. Otherwise it
adds the current sample and increments the count; if the deferred slot is
nonzero it adds that value, increments the count again and clears the slot.
This is **one slot, not a queue**. Repeated deferred writes overwrite earlier
ones. Zero is the empty sentinel, so a deferred sample equal to zero does not
add a count when subsequently drained. This behavior is documented rather than
assuming lossless arbitrary interrupt interleavings.

The producer sets/clears bit1 around its sum/count accesses. These operations
alone do not prove the complete hardware concurrency protocol.

## Measured conversion: `1CFE8`

Direct caller: `10B8A`. The current speed word is `FF8338`, previously tied to
the diagnostic scale 0.15625 rpm/unit. A counter at `FF83A1` clears below raw
speed 1280 (200 rpm), otherwise increments with saturation at 255.

If bit1 of `FF83A0` is set, the routine skips the measurement snapshot and
conversion, but still runs load selection below using retained values.
Otherwise it sets bit0, takes and clears the sum/count, then clears bit0.

```text
average = signed32(sum) > 0 ? unsigned_sum / count : 0
FF8370 = min(65535, average)
flow1 = ((average * FF8392 + 64) modulo 2^32) >> 7
FF8388 = byte((FF8334 * FF8393 + 64) >> 7)
correction = lookup_1557E(9058, FF8388, FF848E)
FF8390 = correction
flow = min(65535, ((flow1 * correction + 64) modulo 2^32) >> 7)
raw_load = speed != 0 ? min(65535, 56889 * flow / speed) : 65535
FF837E = raw_load
FF8380 = min(255, (raw_load + 8) >> 4)
FF8372 = flow
FF8374 = min(255, (flow + 8) >> 4)
```

Division is integer floor for nonnegative operands. The gain calculation uses
the **unclamped average**, even when `FF8370` has saturated. Intermediate
32-bit wrap and the byte truncation of `FF8388` matter in synthetic extreme
states. `FF8334` has an established coarse RPM interpretation; its gain-adjusted
form and `FF848E` are kept raw here rather than assigning an unsupported axis unit.

Correction table `9058` is 12×12, with input bytes `FF8388`, `FF848E` and output
byte `FF8390`. Its raw axes are:

```text
X: 23,25,30,34,37,43,50,81,110,119,133,150
Y: 8,15,26,38,51,64,79,92,107,128,153,179
```

### Diagnostic requests

Tests check calls to `254CE` with `(0x14, reason, 1)`; these are internal request
arguments, not an unverified mapping to an externally displayed DTC number.
Requests are skipped when `FF83A0.bit2` or word `FF8276.bit12` is set.

| Condition after snapshot | Reason |
|---|---:|
| `FF8370 < 10`, speed strictly `>2560`, incremented counter `>=18` | 2 |
| `FF8370 > 3300` | 1 |
| `10 <= FF8370 <= 3300` and `FF9620.bit5` | 0 |

Bit2 is set temporarily around this diagnostic section. Counter 18 is a number
of qualifying invocations here; no duration in milliseconds is established.

## Load selection, in priority order

1. **`FF84A2 != 0`**: use byte `FF8395` as `FF837C`, with `FF837A = byte << 4`.
   Measurement-derived flow may already have updated earlier in the same call.
   This selection itself does not refresh raw-load `FF837E/80` or filtered-flow
   `FF8376/78`.
2. **`FF96A4.bit20` or `FF96A8.bit0`**: choose a replacement load.
   If `FF8498.bit0` is clear, use byte `FF8394`. Otherwise compute
   `byte(2 * demand * 85 / speed)`, where demand is word `FF8430`, or canonical
   word 1800 at `917A` when `FF96A4.bit17` is set. The quotient is truncated to
   a byte, **not saturated**. Write both final and raw load byte/word pairs.
   Reconstruct flow as `(load_word * speed + floor(56889/2)) / 56889`.
   Store `FF8372` and `FF8374 = byte((flow + 8) >> 4)` without byte saturation.
3. **Normal filtering**: run `17FB2` on target `FF837E` and previous `FF837A`,
   with word weight `FF838C`, or `FF838E` when `FF8498.bit0` is set. Cap the
   returned word at `FF8396 << 4`; store `FF837A` and packed `FF837C`.
   Reconstruct flow as `(floor(load_word * 2 * speed / 56889) + 2) >> 1`.
   Recheck the two fault bits: if either now differs to set, skip the filtered
   flow update. Otherwise store word `FF8376` and packed byte `FF8378`.

All paths finally copy `FF837A` to `FF8382` and pack it into byte `FF8384`.
The second fault-bit check is visible in code, but real asynchronous flag
changes are outside this test model.

### Word filter `17FB2`

```text
weight == 0: result = old
otherwise:
    step = signed32((target-old) * weight) arithmetic_shift_right 12
    if step == 0 and target != old: step = sign(target-old)
    result = word(old + step)
```

Canonical word inputs are zero-extended before subtraction. Large weights can
overflow the signed product and produce overshoot or wrap; this is not an
unconditionally bounded interpolation. Weight 4096 produces the target before
the caller's cap. The negative unit-step fallback at `17FF8/17FFA` cannot be
reached with these unsigned word operands: a negative difference and nonzero
weight cannot leave a signed product between 0 and 4095 after 32-bit wrap.
The maximum product magnitude is `65535² = 4294836225`, leaving at least
131071 before wrap to zero. Small positive differences do reach the +1 branch.

## Physical interpretation and limits

The prior direct diagnostic anchors remain valid: `FF837C` is reported as
`3 * byte` **mg/AS/Zylinder**, and `FF8372` as `0.2 * word` **kg/h**. Load is
air mass per intake stroke per cylinder, not injected fuel mass or AFR.

`FF8374` has a nominal 3.2 kg/h step only with the ordinary unsaturated packed
relationship. In the replacement example load=255 and speed=65535, the word
flow is 4700 while its packed byte wraps to 38. The maximum normal filtered-flow
example produces word 4701 and also byte 38 at `FF8378`. Consequently it is unsafe to
treat the byte as a globally monotonic physical measurement. A measurement
snapshot skipped by bit1 can also leave old flow values while load is updated.
The related `A47A` axis interpretation remains conditional on the active path.

There are two explicit unguarded division preconditions:

- Positive accumulated sum requires nonzero sample count (`1D060`).
- Computed replacement requires nonzero speed (`1D24E`), for either demand source.

The native fixture checks these three invalid states separately as divide
exceptions. This does **not** claim that real firmware scheduling reaches them
or that the real CPU exception handler has been analyzed. The normal measured
load path does handle zero speed with a saturated raw load.

With the canonical constant 56889, speed at most 65535 and capped filtered load
at most 4080, reconstructed filtered flow is at most **4701**, far below 65535. Therefore
`1D348/1D350`, which implement a word saturation fallback, are not reachable
under these constraints. This is an explicit bound, not missing ordinary-path
test coverage.

## Reproduce and continue

**PASS: 145,975 cases**, plus three separately recorded invalid-state divide
checks. Accumulator: **40/40** instructions reached; full load producer:
**258/260**; word filter: **34/36**. The four excluded instructions are justified
above. This is instruction reachability over bounded cases, not exhaustive
branch edges, arbitrary state transitions or hardware validation. In particular,
the zero-speed measured edge is checked explicitly rather than inferred from
the shared saturation destination's coverage.

Run from the repository with the existing Unicorn dependency on `PYTHONPATH`:

```powershell
python tools/extract_airload_evidence.py --snapshot <coolant-stage-snapshot> --diagnostics research/mixture/coolant-load-evidence.json --output research/mixture/airload-evidence.json
python tests/native_airload.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/airload-evidence.json --output research/mixture/native-airload.json
```

Exact counts, exceptions, examples and coverage are in `native-airload.json`.
Archive preservation and reimport checks are in `project-airload-verification.json`.
Annotations are reproducible using `tools/build_airload_annotations.py` and
`ghidra_scripts/ApplyAirloadFindings.java` on the preceding cumulative archive.

Follow-up: [parameter sources, stopped-sensor check and mapped estimate](airload-parameter-sources.md)
now traces the eight calibration sources for gains, replacements and filter
coefficients (`FF838C..FF8396`). Physical interpretation of `FF848E`/`FF8322`,
sensor electrical calibration, exact sampling timing and fault-persistence side
effects remain open. This is a complete-body test of the selected routines under
documented boundaries, not completion of all mixture control or validation for flashing.
