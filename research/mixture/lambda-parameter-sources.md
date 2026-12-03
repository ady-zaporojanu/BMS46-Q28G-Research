# Q28G lambda parameter sources and secondary phase path

2026-11-19. Exact canonical ROM SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
ROM addresses below are full-read offsets. RAM addresses are separate.

This extends the [controller](front-lambda-controller.md),
[permission](lambda-readiness-permission.md) and
[adaptation](diagnostic-adaptation-chain.md) analyses by finding the lookup
descriptors that write the parameters. Direct RAM-write reference lists did
not expose these writers because the generic lookup routines obtain the output
pointer from the descriptor itself.

## Verified result

**141,612 passing native cases**, using unchanged original code and **no stubs**:

- 65,536 complete calls to1D50A: all raw input pairs0..255, each calling four
  two-input tables and two one-input curves.
- 75,776 complete calls to2B212: a raw input grid plus enabled/disabled,
  signal, step-source and accumulator-boundary cases.
- 300 separate helper2AC5C cases covering direction and overflow rejection.

Full non-stack RAM was compared to an independent interpolation/state model
for complete caller tests. Selected callee-saved registers and return stack
were checked. Standalone helper tests check its return value and preserved
first argument. Instruction coverage: **17/17** in1D50A, **42/42** in2B212,
**26/26** in2AC5C. This is not exhaustive hardware or state-space validation.

Evidence and artifacts:

- [Native results and decoded tables](native-lambda-parameters.json)
- [Test source](../../tests/native_lambda_parameters.py)
- [Raw parameter catalog](lambda-parameter-catalog.json)
- [Catalog builder](../../tools/catalog_lambda_parameters.py)
- [Instruction coverage](parameters-instruction-coverage.json)
- [Ghidra preservation/reimport verification](project-parameters-verification.json)
- [Cumulative program](../../materials/ghidra/Q28G_lambda_parameters_annotated.gzf)

The catalog has **nine natively checked descriptors and one explicitly static
follow-up descriptor**. It is not a flash-ready XDF. No physical axis conversion,
safe tuning range or compatibility with a different firmware/file layout is
implied. No ECU connection or ROM changes were made.

## Six front-loop parameter sources: 1D50A

New name: `Lambda_LoadFrontControlParameters`; old provisional name retained
as an alias. Calls the real1557E two-input byte lookup and15A42 one-input byte
curve in this order:

| Descriptor | Value bytes start | Size | Output RAM | Verified role |
|---|---|---|---|---|
| 91A4 | 91C2 | 10×6 | FF84FA | Proportional source byte |
| 92DA | 92F4 | 6×6 | FF8517 | Switch-decision delay |
| 91FE | 921C | 10×6 | FF84F9 | Integral-step source byte |
| 9258 | 9276 | 10×6 | FF84FB | Biased phase source |
| 918E | 919E | 6 | FF8503 | Operating-inhibition threshold |
| 92C8 | 92D6 | 4 | FF8520 | Adaptation-learning threshold |

All four two-input tables read **byteFF8334** and **byteFF837C**. Both curves
read **byteFF8334**. The word "source" matters: the controller applies additional
scaling/selection, and several parameters are loaded only on particular paths.

- FF84FA spans10..51 in the stored grid. The front controller refresh uses
  `source<<3`; its disabled path uses `source<<4` for the selected magnitude.
- FF84F9 spans4..86, loaded into the selected integral-step word.
- FF84FB spans130..148, with128 subtracted before the controller adds secondary
  contributions. Its standalone base contribution is therefore2..20 counts.
- FF8517 spans7..12. The switch decision requires the controller's saturating
  byte counter to be **strictly greater** than this value.
- FF8503 is compared to rawFF837C by the permission/inhibition routine1D552.
- FF8520 is compared to rawFF837C by adaptation-eligibility routine1DF34.

These are regulator/eligibility parameters; they are not six base injection
quantity or AFR-target maps.

### Raw axes

The common10×6 tables use:

```text
X: 20,25,31,37,44,50,63,75,100,125
Y: 25,38,49,64,91,114
```

The6×6 delay table uses X=`20,40,60,80,100,150`, with the same Y axis.

Curve918E: X=`89,113,125,131,148,153`, values=`190,171,150,137,115,0`.
Curve92C8: X=`33,60,105,150`, values=`100,107,113,100`.

The catalog preserves raw values and source RAM addresses. This stage does
not assign verified RPM, load or percentage conversion formulas to these axes.

## Lookup descriptor layout and rounding

For1557E: three32-bit big-endian pointers (X input, Y input, output), byteNx,
byteNy, Nx byte X-axis points, Ny byte Y-axis points, then Nx×Ny byte values.
Values are indexed `values[x_index][y_index]`; Y varies fastest in ROM.

For15A42: two32-bit big-endian pointers (input, output), a16-bit big-endian
point count, byte axis points, then byte values.

Original lookups clamp at the axis endpoints. At an exact knot the appropriate
value/one-dimensional interpolation is used. Single-axis interpolation rounds
the **magnitude of the value difference**, then adds/subtracts that rounded
change according to direction. Interior two-axis interpolation uses the combined
positive weighted numerator with half the denominator added before division.
These are not interchangeable with arbitrary floating-point rounding at ties.
The complete raw front input grid matched the independent integer model.

## Secondary phase routine: 2B212

New name: `Lambda_UpdateSecondaryPhaseContribution`. It always evaluates:

| Descriptor | Value start | Size | Output |
|---|---|---|---|
| 9828 | 9846 | 10×6 | FF860F, phase multiplier |

Only if **FF85FC.bit0** is set does it also evaluate:

| Descriptor | Value start | Size | Output |
|---|---|---|---|
| 9802 | 9818 | 4×4 | FF860E, secondary signal threshold |
| 97EE | 97FD | 5 | FF8614, accumulator step |

Descriptor9802 readsFF8334/FF837C. Its raw axes are X=`35,50,75,100`,
Y=`47,74,100,123`; stored values43..155. Descriptor97EE readsbyteFF8374,
axis=`100,170,180,190,199`, values=`50,60,70,80,90`.

The enabled routine compares `unsigned_wordFF8608 >> 6` againstbyteFF860E.
At equality or above it writes directionFF860D=-1 and decrements unsigned
accumulatorFF8610 bybyteFF8614; below it writes+1 and increments.

Helper2AC5C is renamed `Lambda_StepSecondaryAccumulator`. It rejects an update
that would leave0..65535 by retaining the old value; it does **not** saturate.
Its actual direction argument is3333hex for decrement, FEFEhex for increment;
generally mode<=8000hex decrements and mode>8000hex increments.

When disabled, threshold/step/direction/accumulator are retained. The final
phase calculation still executes on every call:

```text
FF8612 = low16(arithmetic_shift_right(
    signed16(low16(FF8610 - 32768)) * unsigned_byteFF860F, 15))
```

### The canonical zero multiplier

**All60 values in descriptor9828 are zero in this exact ROM.** The original
lookup therefore writesFF860F=0 for every raw input pair, and each2B212 call
writesFF8612=0 on both enabled and disabled paths. The internal accumulator
can still move when enabled; its contribution through this multiplier is zero.

This is established using the original ROM, not by patching the table or
claiming unsupported nonzero configurations have been tested. It also does
**not** establish that every influence of the second lambda sensor is absent.

## A separate nonzero phase-bias path: static follow-up

Descriptor **9882** readsbyteFF8374 and writesbyteFF8615. It is a5-point curve,
raw axis=`5,6,24,31,125`, all five stored values=`70` (value bytes at9891).
The caller contains a15A42 invocation at2B3E6 within2B2AE.

The already executed front controller consumes this byte only whenFF8619.bit0
is set during its phase refresh:

```text
phase = low16(FF84FB - 128 + wordFF8612
              + (byteFF8615 if FF8619.bit0 else0))
```

Thus the zero FF8612 path does not justify concluding "second lambda disabled".
The complete2B2AE state/gate routine has **not** been executed in this stage.
The catalog marks9882 as static, unlike the other nine descriptors. Its
physical meaning and exact gate history require the next investigation.

## Reproduce

From repository root, with the existing Unicorn dependency available:

```powershell
python tests/native_lambda_parameters.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-lambda-parameters.json
python tools/catalog_lambda_parameters.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --native research/mixture/native-lambda-parameters.json --output research/mixture/lambda-parameter-catalog.json
```

The rear grid uses both enable states across different pairs; the additional
boundary cases exercise both states and all256 step-source inputs. It is not
every possible combination of all RAM values. All lookup helper calls are real.

## Remaining work

Complete2B2AE and FF8619 gate history; secondary readiness at2AD0A; physical
axis conversions; actual task scheduling; adaptation persistence; and separate
starting/warm-up/transient enrichment. These findings improve the analysis
project and raw definitions; they do not turn the catalog into a validated
flashable tuning package.

## Subsequent validation

The static-only `9882` caller gap described in this stage is now addressed by [the complete secondary-bias state-machine analysis](secondary-bias-state.md). The current catalog includes that new native evidence; the original stage results above remain unchanged.
