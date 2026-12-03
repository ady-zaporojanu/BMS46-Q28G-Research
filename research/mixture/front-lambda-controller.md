# Q28G front lambda controller: complete routine execution

2026-11-19. Firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Addresses refer to the canonical full ROM or explicitly named RAM. No modified
BIN, calibration changes, ECU connection or emissions-function disabling.

This extends [the adaptation chain](diagnostic-adaptation-chain.md). The whole
original function `1D9CE..1DD7A` now executes against an independent RAM model,
including its actual calls to filter `17F0E`. The only substituted callee is
the DTC helper `254CE`: arguments are recorded, return value is zero, and fault
storage/debounce is not executed. Its effects must not be inferred from this test.

## Result and scope

**34,223 cases passed**, including 16,000 successive controller calls in four
synthetic scenarios. All **262/262 controller instructions** were reached across
the tests. The shared filter reached 33/35 instructions; the two unreached
instructions are its one-step decrement fallback. The zero-gain branch is not
exercised by the unchanged gains used by this controller.

All non-stack RAM changes and DTC-call arguments were compared against the
model on every call. Callee-saved registers and balanced stack return were
checked. This is bounded M68020-compatible execution of the CPU32 code, not a
complete hardware emulator or physical lambda/AFR validation. Instruction
coverage is not exhaustive state-space or branch-edge coverage.

Evidence: [native-lambda-integrator.json](native-lambda-integrator.json),
[test source](../../tests/native_lambda_integrator.py),
[coverage](lambda-instruction-coverage.json),
[Ghidra verification](project-lambda-verification.json).
Cumulative program: [Q28G_lambda_controller_annotated.gzf](../../materials/ghidra/Q28G_lambda_controller_annotated.gzf).

## RAM roles established by the routine

| Address | Width | Role in this controller |
|---|---|---|
| FF84F6.bit0 | bit | Overall front-loop permission supplied by another routine |
| FF84F8 | byte | Signed-phase hold active; normal states 00/FF |
| FF84F9 / FF84FA | bytes | Scheduled integral/proportional source parameters |
| FF84FB | byte | Phase source, biased by subtracting 128 |
| FF84FC | signed word | Applied proportional term |
| FF84FE | signed word | Accumulated integral contribution, arithmetic wraps at 16 bits |
| FF8500 | unsigned word | Total bounded correction in Q15; unity 32768 |
| FF8502 | byte | High byte of FF8500, exposed in EDIABAS |
| FF8504.bits7/6 | bits | Lower/upper limit flags, set after limit counter threshold |
| FF8507 | byte | Counter that can clear quality bit after 200 calls without reset |
| FF850C | signed word | Signed phase/hold threshold |
| FF850E | signed word | Signed phase/hold counter |
| FF8510 | byte | Saturating count before another switch decision |
| FF8512 | unsigned word | Consecutive out-of-range-candidate counter |
| FF8517 | byte | Minimum switch-decision delay parameter |
| FF8518 / FF8519 | signed bytes | Previous/current direction; normal current values +1/-1 |
| FF851A / FF851C | words | Selected proportional magnitude / integral step |
| FF851E | word | Filtered first input, from word FFF2D8 shifted left six |
| FF8521 / FF8522 | bytes | Direction-count accumulators; byte increments can wrap |
| FF8523 | byte | Truncated direction-count ratio |
| FF8524.bit7 | bit | Ratio/timeout quality indication, not permission bit FF84F6.bit0 |
| FF852E | word | Smoothed FF8500 feedback consumed by learned-adaptation producer |

Widths and signedness matter. These are controller state variables, not a list
of independently editable calibration constants or fuel-map axes.

## Input filtering and switch direction

Two input filters always run, including when the controller is disabled:

1. `low16(wordFFF2D8 << 6)` into FF851E.
2. `wordFFF3E2` into FF8608, within the second-lambda state block.

Both use the original unsigned-word filter `17F0E`, gain ROM918C=84. For the
gains used here its model is:

```text
delta = arithmetic_shift_right((target - old) * gain, 8)
if delta == 0 and target != old: move one count toward target
result = low16(old + delta)
```

No input voltage calibration or actual ADC sampling rate is established here.
The 10-bit sweep and wider word-wrap cases are synthetic register contents.

FF8510 increases up to 255. A new direction decision is allowed only when it
is **strictly greater** than byte FF8517. The high byte of FF851E is compared
to ROM9189=93: at or above 93 the direction is -1; below 93 it is +1. Thus
the threshold includes equality on the negative-direction side.

On a qualifying direction transition, counters FF8507 and FF8510 clear. If a
hold is not already active, the routine refreshes the integral step from
FF84F9, proportional magnitude from `FF84FA << 3`, and signed phase from:

```text
low16(byteFF84FB - 128 + wordFF8612
      + (byteFF8615 if FF8619.bit0 else 0))
```

The word FF8612 contribution is unconditional on this refresh path; only the
byte FF8615 is conditional. Existing static links identify `2B212` as a writer
of FF8612 and second-lambda routines as writers of FF8619. Their complete
generation/calibration is not executed here and remains follow-up work.

## Signed hold and correction arithmetic

For nonnegative phase, the positive-to-negative transition can hold the
positive proportional term while the signed counter increments to the phase
threshold. For negative phase, the negative-to-nonnegative transition can hold
the negative term while the counter decrements. An already active hold also
enters this logic. During a pending hold, the integral increment is zero.
On completion the hold/counter clear and signed terms are restored.

Outside the hold, the current direction multiplies the selected integral step
and proportional magnitude. The routine then constructs a **word-sized**
candidate:

```text
candidate = low16(32768 + proportional_term + accumulator + integral_increment)
```

Stock bounds are ROM918B<<8 = 26112 and ROM918A<<8 = 39424, equivalent to
Q15 factors 0.796875 and 1.203125. The comparisons are unsigned. At a candidate
inside the inclusive bounds, the accumulator accepts its increment, FF8500
accepts the candidate, the limit counter clears, and FF8504.bits7/6 clear.

Outside the bounds the output clamps, while the accumulator does **not** accept
that call's increment. This is an observed anti-windup behavior. Word overflow
still follows CPU arithmetic; the test covers synthetic wrap cases rather than
pretending every impossible operating state is physically meaningful.

## Limit counter and mixture fault request

When a candidate remains outside the bounds, FF8512 increments until it reaches
`ROM917C << 8 = 25*256 = 6400`. The call that raises 6399 to 6400 still only
increments the counter; a subsequent saturated call takes the flag/request path.

- Below the lower bound: FF8504.bit7 set; request `254CE(29hex, 2, 1)`.
- Above the upper bound: FF8504.bit6 set; request `254CE(29hex, 1, 1)`.

The request is suppressed if `(longFF96A4 & 00122000) != 0` or
`(longFF96A8 & 00060001) != 0`. Flags can still be set while the call is
suppressed. Each bit of each mask was tested separately. The opposite limit
flag is not forcibly cleared on the saturated path; both flags can therefore
reflect prior state until the inclusive in-range path clears them.

This links to the previously analysed DTC8D context consumer: that routine
observes FF8504.bits7/6 and latches its context bit. The shared DTC helper uses
the internal index 29hex, while prior list analysis associated it with 8Dhex.
This test does **not** prove how quickly the helper records or clears a fault.

The 6400 threshold is a **call count**, not seconds. Fault requests may repeat
on later calls because fault storage was intentionally stubbed in the test.

## Ratio/quality state

On the relevant positive-to-negative transition, when FF8522 is nonzero:

```text
FF8523 = low8(floor(64 * FF8521 / FF8522))
FF8521 = FF8522 = 0
```

If the denominator is zero, the previous ratio and count bytes are retained.
The quality bit FF8524.bit7 is set only for `ROM92C5 < ratio < ROM92C6`, namely
**39 < ratio < 89**; equality fails. A separate FF8507 counter clears the bit
when its pre-call value is at least 200. Do not label this bit as an AFR target
or proof that the physical sensor is healthy.

## Disabled behavior and learned-adaptation feedback

If FF84F6.bit0 is clear, or ROM85D4.bit2 is clear, the output becomes unity
32768/diagnostic byte128. The proportional and integral terms, phase counter,
and active-hold byte clear, and the quality bit clears. Selected magnitudes are
loaded from FF84F9 and `FF84FA << 4` on this path (different proportional shift
from the switching path).

This is **not a full reset**: sensor filtering continues, the saturating decision
timer was already updated, and fields such as limit flags/counter are retained.
The last filter always smooths FF8500 into FF852E with gain ROM92B2=32, including
while disabled. The learned-adaptation routine `1DD9E` consumes that feedback;
the prior report already tests its use.

## Sequential examples, not road tests

All examples use synthetic parameters integral step20, proportional source25,
neutral starting feedback, and explicitly repeated calls. Step indices start0.

| Scenario | Calls | First DTC request step | Final Q15 output |
|---|---:|---:|---:|
| Input alternates every 40 calls | 800 | none | 32248 |
| Steady high input | 7200 | 6724 | 26112 |
| Steady low input | 7200 | 6722 | 39424 |
| Alternating input, disabled on steps300–399 | 800 | none | 32368 |

The first-request steps include initial filter and accumulator transients and
are not universal thresholds. No elapsed-time or vehicle AFR claim follows.

Reproduce from repository root with the existing Unicorn dependency:

```powershell
python tests/native_lambda_integrator.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-lambda-integrator.json
```

## Follow-up

The upstream permission/state routine1D552 has now been executed and connected to this controller in bounded sequential tests. See [lambda-readiness-permission.md](lambda-readiness-permission.md) and its newer cumulative Ghidra program. The paragraph below preserves the remaining-work boundary at this earlier stage.

## What remained at this stage

The upstream permission/state machine at 1D552 is linked statically but not
executed in this stage. It writes FF84F6 and uses thermal hysteresis, operating
states and fault masks. Scheduled P/I/phase/delay parameter sources, second-lambda
influence, call scheduling/time base and nonvolatile adaptation persistence
remain to be established. Cold-start/warm-up/acceleration enrichment is separate.
The complete mixture system and safe editable fuel maps are not yet validated.
