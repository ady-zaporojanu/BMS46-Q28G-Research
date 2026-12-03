# Q28G lambda diagnostics, learned corrections and fuel application

Analysis date: 2026-11-19. Applies only to canonical Q28G SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All code offsets below are full-read offsets. RAM addresses are not BIN offsets.
This is an analysis of the original firmware, not a modified BIN or tuning XDF.

Annotated cumulative program: [Q28G_mixture_adaptation_annotated.gzf](../../materials/ghidra/Q28G_mixture_adaptation_annotated.gzf).
Import it into Ghidra with the project's CPU32_STATUS_V2 language extension.
It includes the previous thermal and mixture-context work. The four previous
function names remain as searchable aliases. Preservation/reimport results:
[project-adaptation-verification.json](project-adaptation-verification.json).

## What is now connected

The chain is visible from the original EDIABAS diagnostic job, through its response
field and RAM variable, back to learning and forward into the fuel calculation.
This is separate from the DTC8D context routine documented in [README](README.md).

| BMS46DS1 job suffix | Q28G RAM | Response offsets, selector 03 | Original EDIABAS conversion | Unit |
|---|---|---|---|---|
| STATUS_LAMBDA_INTEGRATOR_1 | byte FF8502 | 11 | unsigned byte × 0.0078152 | `[1]` |
| STATUS_LAMBDA_MUL_1 | word FF97F0 | 1D–1E | unsigned big-endian word × 0.00003052 | `[1]` |
| STATUS_LAMBDA_ADD_1 | word FF8514 | 1F–20 | **signed** big-endian word × 0.012755 | `mgASZylinder` |

All three jobs send `12 05 0B 03`. The analog response builder at `24830` copies
these values at `248FC`, `24984` and `2499A`. Offsets are relative to the response
buffer, not the beginning of a captured serial frame with possible framing.
The exact multiplier literals come from the locally extracted BEST/2 job code;
they are not replaced by nearby powers of two. PRG hash and selected instruction
offsets are in [diagnostic-channels.json](diagnostic-channels.json).

The existing 2026-11-17 captures report integrator `1.0003456`, multiplicative
`1.00007936`, and additive `0`. These agree with raw neutral values 128, 32768,
and 0 respectively. The raw values are **inferred from the scaled results** here;
the capture files are not themselves raw response telegrams. This confirms the
neutral display scaling, not running-engine behavior or firmware identity of an
unrelated car. The old capture's malformed extra result names are not used.

## Integrator and feedback

`1D9CE` uses A2=A4=`FF84F6`. Its fragment `1DD0C..1DD16` stores the high byte of
unsigned word `FF8500` into `FF8502`. All 65,536 possible word inputs were tested
for this fragment. The inactive path at `1DD22/1DD28` sets word `8000` and byte
`80` respectively (static evidence, not a complete execution of that parent).

The main fuel routine reads word `FF8500` at `1C3F4` when ROM `85C4` is nonzero,
multiplies its running quantity and shifts right 15. This is the internal Q15
representation; the displayed byte is a coarser diagnostic representation.
At `1DD50..1DD70`, the lambda routine also calls helper `17F0E` with the word
integrator, previous `FF852E`, and ROM `92B2` (32), then stores its result into
`FF852E`. This feedback-generation link is static in this stage; the full
front-lambda switching/filtering dynamics still need a dedicated execution test.

## Learned correction producer: 1DD9E

Renamed `Mixture_UpdateLearnedCorrections`; previous `handler_Emission_System`
is retained as an alias. The original function and real helper calls were run
with unchanged ROM. No helper was replaced with a stub.

Learning requires `FF8516.bit0`, ROM `85C4 != 0`, and ROM `85C5 != 0`.
Stock values are 1 and 3. The function uses:

| Eligibility | State | Output | Gain | Clamp bytes |
|---|---|---|---|---|
| FF8516.bit2 | FF97F4 | FF97F0, multiplicative factor | ROM 92B3 = 12 | 92B5=102, 92B6=154 |
| FF8516.bit1 | FF97F6 | FF97F2, source of additive correction | ROM 92B4 = 10 | 92B7=102, 92B8=154 |

Helper `31A48` takes `(old, feedback=FF852E, gain)`. It calculates
`delta = floor((abs(feedback-32768)*gain + 4096)/8192)` and adds/subtracts delta
according to the sign of feedback's deviation from 32768. If the candidate
falls outside unsigned 16-bit range, it **keeps the previous value**; it does
not saturate to 0 or 65535. Helper `31A24` then clamps to `[low<<8, high<<8]`.
For the stock calibration this is `[26112,39424]`, or `[0.796875,1.203125]` Q15.
These are internal learning limits, not suggested tuning values.

With stock `85D4.bit2=1`, a nonzero byte `FF8334` causes the signed additive
result to be recomputed:

```text
deviation = signed16((FF97F2 - 32768) & 65535)
FF8514 = low16(arithmetic_shift_right(
    truncate_towards_zero(deviation * ROM[92C2] / byteFF8334), 6))
ROM[92C2] = 25
```

When the divisor byte is zero, **the previous FF8514 is retained**. This output
calculation still runs when learning itself is disabled. Physical scaling of
the divisor input is not newly established by this test.

The auxiliary path gated by byte `FF854D` integrates `FF854A` using the same
feedback, gain `9326=82`, then applies upper limit `9332<<8 = 33792`. Its
arithmetic is tested; its full external subsystem purpose remains unassigned.

`1DD7C` initializes FF97F0/F2/F4/F6 to Q15 unity 32768. Its stock caller's ROM
`85C5.bit7` branch is inactive, but the initializer was executed separately.
The alternate additive formula under `85D4.bit2=0` was not executed: the ROM
was deliberately not patched merely to reach it.

## Learning eligibility: 1DF34

Renamed `Mixture_EvaluateLearningEligibility`; old provisional alias retained.
With stock ROM, overall permission requires **all** of:

- Byte FF8322 < ROM92BE (212).
- Byte FF8316 > ROM92BF (164).
- FF84F6.bit0 set and FF8534.bit0 clear.
- Word FF885A.bit4 clear.
- `(longFF96A4 & 037620FF) == 0` and `(longFF96A8 & 1F060001) == 0`.
- ROM85D4.bit2 set.
- Byte FF837C < byte FF8520.

Existing temperature scaling `0.75*raw-48` makes the two temperature boundaries
111 °C and 75 °C, with the strict comparisons above. Other raw inputs retain
their addresses here to avoid assigning unverified physical units.

When permitted, bit0 is set. Bit1 is set only when wordFF8372 < ROM92BA (100),
byteFF8334 < ROM92C0 (25), and ROM92C3.bit0 is clear. Bit2 is set only when
wordFF8372 > ROM92BC (120), byteFF837C > ROM92C1 (38), and ROM92C3.bit1 is clear.
The stock byte92C3 is FC, so its low two bits are clear.

When permission fails, bit0 is cleared, **bits1/2 are retained**. The high nibble
is set to F when either fault mask or FF885A.bit4 is active; otherwise it is
cleared. On the permitted path the high nibble is retained. Thus a single raw
bit1/2 or stale high nibble is not a sufficient diagnosis of current learning.

## Application in the main fuel calculation

The original fragments of `1C346` were executed separately with boundary inputs:

- `1C404..1C41E`: if ROM85C5.bit0, multiply running D2 by unsigned FF97F0,
  retain the CPU's low 32 product bits, then shift right 15.
- `1C46E..1C492`: if ROM85C5.bit1, add signed FF8514 only when unsigned D2 is
  **strictly greater** than the sign-extended, word-sized absolute value of
  FF8514. Equal/smaller values leave D2 unchanged. The word value 8000 has the
  usual two's-complement negation edge case; the test models the actual word
  operation rather than assuming an unbounded mathematical absolute value.

These fragment tests establish application arithmetic, not a complete rerun of
fuel scheduling, injector hardware or every contributor to injection duration.

## Verification and reproducibility

[native-adaptation.json](native-adaptation.json): **85,950 passing cases**:

- 4,800 complete adaptation-producer cases.
- 15,232 complete eligibility-routine cases.
- 65,536 integrator-to-diagnostic-byte fragment cases.
- 48 multiplicative and 77 additive fuel-application fragment cases.
- 1 unity initializer and 256 complete selector03 response-builder cases.

Executed instruction coverage for these bounded inputs: initializer 7/7,
producer 93/105, eligibility 72/72, clamp 15/15, integrator helper 43/43.
Instruction coverage is not exhaustive state or hardware coverage. The missing
producer paths include calibration alternatives disabled in the canonical ROM.
Full non-stack RAM writes were compared against the independent model for the
producer and eligibility routines. No ECU communication or firmware patching.

Run from repository root with the existing Unicorn dependency available:

```powershell
python tests/native_mixture_adaptation.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-adaptation.json
```

`tools/extract_mixture_diagnostics.py` separately audits local extracted BEST/2
instructions and saved captures using `--best2`, `--instructions`, `--captures`,
and `--output`. The public evidence file contains only selected findings and
hashes; rerunning the extraction requires the corresponding local source files.

## Follow-up

The complete front controller at 1D9CE and its feedback filtering have since been executed: see [front-lambda-controller.md](front-lambda-controller.md). That newer cumulative Ghidra export includes this stage. The remaining-work paragraph below records the boundary at the time of this adaptation-stage report.

## What remained at this stage

The complete front-lambda integrator dynamics at 1D9CE; upstream producers of
learning eligibility inputs; nonvolatile restore/store paths; fault/debounce
interaction; rear-lambda correction; cold-start, warm-up, acceleration and
full-load enrichment; and physical validation. The newly connected adaptation
chain does not mean all mixture maps or safe tuning ranges have been identified.
