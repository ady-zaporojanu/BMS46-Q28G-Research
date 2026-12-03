# Q28G bounded output submission and signed target slew

Follow-up: [output parameter sources](output-parameter-sources.md) identifies the target and battery-offset producer and tests selected period arithmetic. Earlier scope limits below refer to this original checkpoint.

This extends the [complete correction chain](output-correction-chain.md) into
the two previously stubbed downstream routines: **1A250 (77 instructions)** and
**1A05E (46 instructions)**. All 123 instructions are reached by **136,917
bounded native/model cases**, including 2,000 integrated executions of 1C346
with both real downstream routines and the real word lookup.

Canonical firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
The original ROM is read-only in the test fixture and unchanged on disk.
There is no ECU access or firmware writing.

## 1A250: bounding and submission

The routine reads the low 16 bits of its value argument and the low 8 bits of
its channel argument. The validated caller supplies channels 6, 7, 8, 9.
These numbers do not establish a cylinder firing order.

Let `v` be the unsigned input word, `o = 4 * byte[FF84B1]`,
`p = unsigned word[FFFFFC]`, and `m = word[938A] = 375`.
For **nonzero** input, the code performs this exact ordered calculation:

```text
cap = (240*p - 375) modulo 2^32
v = min(v + o, cap)
v = min(v, 65535)
v = max(v, 375)
```

Zero input bypasses the offset and every clamp, remaining zero. The function
writes `v` to `FF82AC + 2*(channel-6)` **before** testing the channel flags.

The flags word at `FF8274 + 2*channel` controls the remaining side effects:

| Flags | Shadow word | Peripheral word | Accumulation |
|---|---|---|---|
| Neither 8000 nor 4000 set | Updated | Updated | Conditional |
| 8000, 4000, or both | Updated | Preserved | Preserved |
| Only 0020 set | Updated | Updated | Conditional |

For an unblocked channel, it writes `floor(v/2)` to
`FFFF02 + 16*channel`: respectively **FFFF62, FFFF72, FFFF82, FFFF92**.
When `v > o`, it adds `floor((v-o)/4)` to the unsigned 32-bit accumulator
`FF82BE`, with wrapping addition. A zero input contributes nothing.

The register/accumulator section captures SR, raises the interrupt mask to 7,
then restores the captured SR through scratch word `FF8232`. Tests verify the
mask and exact restoration from the value materialized by the original
`MOVE SR` instruction. No asynchronous interrupts are injected.

### Boundary behavior

The cap uses **unsigned 32-bit subtraction**. Consequently:

- `p=0` gives cap `FFFFFE89`; `p=1` gives `FFFFFF79`. The subtraction wraps
  and this cap does not constrain the bounded input plus offset.
- `p=2` gives cap 105, but the later minimum raises a nonzero result to 375.
- The minimum does not apply to zero input.
- An odd submitted value loses its low bit when divided by two for the
  peripheral word; the shadow retains the original bounded value.
- The shadow can change while both the peripheral word and accumulator remain
  unchanged, depending on the flags.

These are properties of the original integer operations. The synthetic extreme
states are not asserted to occur on an operating engine and are not suggested
calibration settings. `FFFFFC` is treated as a supplied word in these tests;
its producers, clock scale and runtime bounds are not established here.

## 1A05E: signed slew, with immediate-copy bypass

The target is signed word `FF84B4`; the state is signed word `FF84B6`.
The canonical step is byte `95E2 = 10` **per invocation**.

If neither bit 0020 nor 4000 of word `FF8280` is set:

```text
state > target: state = max(target, state - 10)
state < target: state = min(target, state + 10)
state = target: unchanged
```

If either bit is set, it copies the target immediately. These flags **bypass
the ramp; they do not hold the previous state**. Bit 8000 alone does not bypass
this routine. Notice the different flag meanings from 1A250.

The comparison is signed, including at 7FFF/8000. The comparison around the
step uses sign-extended 32-bit values, avoiding an incorrect unsigned wrap
interpretation at the signed boundaries. Equality and distances up to ten
snap to the target. This routine does not itself write a peripheral register.

A step per call does not establish degrees per second, milliseconds or any
other physical scale. The target producer and invocation cadence remain open.

## Native verification

| Group | Cases |
|---|---:|
| Every unsigned input word, rotating channels and offset bytes | 65,536 |
| Dynamic cap, offset, gate, channel and upper-argument-bit boundaries | 3,240 |
| Every signed state with target zero | 65,536 |
| Signed target/state boundaries and bypass flags | 605 |
| Complete 1C346 with real 1A250 and 1A05E, seeded random inputs | 2,000 |
| **Total** | **136,917** |

The independent model is compared against all non-stack RAM, including the
memory-backed peripheral words, shadow values, accumulator and slew state.
Preserved registers and SR capture/mask/restore are checked. SR scratch is
derived from the original captured SR; arithmetic outputs are independently
modeled. The fixture excludes stack scratch `FF9A00..FF9C0F` from comparison.

The 2,000 integrated cases retain only the returning event-helper stubs at
`19992`, `19A1C`, `199B0`; their call sequence and arguments are checked.
Those helpers may have further effects on real hardware. Original downstream
output routines and the original lookup now run without stubbing.

This is a bounded M68020 execution fixture for selected CPU32 instructions,
not a TPU hardware emulator. Peripheral words are ordinary memory. Instruction
reachability is not exhaustive state-space proof, electrical validation or
evidence of safe modified calibrations. Only channels 6..9 are validated.

## Artifacts and reproduction

- [Original instructions and canonical ROM evidence](output-chain-evidence.json)
- [Native results](native-output-driver.json)
- [Instruction coverage](output-driver-instruction-coverage.json)
- [Preservation and fresh-import verification](project-output-driver-verification.json)
- [Cumulative annotated Ghidra archive](../../materials/ghidra/Q28G_output_driver_annotated.gzf)

Nine notes are added. Names `Output_SubmitBoundedChannelValue` at 1A250 and
`Output_SlewSignedTarget` at 1A05E replace provisional names, retained as
aliases. Earlier comments remain historical checkpoints; the earlier
downstream-stub limitation is superseded only within this report's test scope.

```powershell
python tests/native_output_driver.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-chain-evidence.json --output research/mixture/native-output-driver.json
python tools/build_output_driver_annotations.py
```

Apply `ApplyOutputDriverFindings.java`, verify using argument `verify`, save,
export, fresh-import and compare with `tools/verify_output_driver_project.py`.

Next: resolve the source and units of FF84B4, FF84B1 and FFFFFC; then examine
event-helper side effects and peripheral timing configuration. No physical
pulse width or channel-to-cylinder assignment is claimed by this stage.
