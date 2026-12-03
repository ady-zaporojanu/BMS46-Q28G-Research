# Q28G channel phase wrapping and write gates

Follow-up: [channel masks and reference writers](output-flags-and-reference.md) removes the remaining opaque mask-helper boundaries from the tested output pipeline and verifies selected FFFF1A writers. This report retains its original checkpoint scope.

This extends the [output parameter producer](output-parameter-sources.md) by
executing the complete **67-instruction 19F96** routine, previously replaced
by a returning stub. The new integrated cases run 1C052, both original lookup
helpers and 19F96 with **no call stubs**.

Canonical firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
ROM is unchanged and protected against writes in the native fixture. No ECU
connection, flash operation or calibration modification is involved.

## Input interpretation and wrapping

The first argument supplies a **signed low word**. The second supplies an
unsigned low-byte channel; the validated domain is channels **6..9**. The
third supplies a low-byte force flag. Upper argument bits are not used for
these decisions.

Canonical ROM tables are:

| Channel | Index from 14B7A | Base from 14B8A | Destination word |
|---:|---:|---:|---|
| 6 | 0 | 0100 (256) | FFFF64 |
| 7 | 1 | 5B00 (23,296) | FFFF74 |
| 8 | 2 | 1F00 (7,936) | FFFF84 |
| 9 | 3 | 3D00 (15,616) | FFFF94 |

The calculated value is:

```text
phase = (base[channel] - 128 * signed16(input)) modulo 30720
```

The actual code repeatedly subtracts 30720 while the result is at least 30720,
then adds 30720 while negative. For the complete signed 16-bit input domain,
the pre-wrap arithmetic fits in signed 32 bits. The independent model uses
mathematical nonnegative modulo; tests execute the original loops.

The result lies in **0..30719**. With these bases, it is always a multiple of
128, giving 240 distinct positions in the numeric cycle. Adding 240 to the
mathematical signed input repeats the result when both inputs remain in the
signed domain. This is **not a claim of 240 crankshaft degrees**, or any other
physical scale. Cylinder order is likewise not established here.

Examples of calculated words, before the write gate:

| Input | Channel 6 | Channel 7 | Channel 8 | Channel 9 |
|---:|---:|---:|---:|---:|
| 98 | 4800 | 2A00 | 6600 | 0C00 |
| 105 | 4480 | 2680 | 6280 | 0880 |

These are hexadecimal register values, not measured angles or times.

## The gate compares the old register with a separate reference

Let:

```text
old = unsigned_word[FFFF04 + 16*channel]
reference = unsigned_word[FFFF1A] & 255
distance = abs((old >> 8) - reference)
blocked = (word[FF8274 + 2*channel] & 4000) != 0
```

The distance is an ordinary absolute difference of unsigned bytes. It is
**not circular distance**, and does **not** compare the old word with the
newly calculated phase. For example, bytes 255 and 0 are distance 255, not 1.
The old word's low byte and reference word's high byte do not affect the gate.

The canonical threshold is ROM[95E3] = **30**:

| Condition | Behavior |
|---|---|
| Low byte of force argument is nonzero | Write, regardless of flag or distance |
| Force low byte zero; channel bit 4000 set | Keep old word |
| Force low byte zero; bit 4000 clear; distance > 30 | Write |
| Force low byte zero; bit 4000 clear; distance <= 30 | Keep old word |

Bit 8000 alone does not block this routine. Force value `00000100` does not
force a write because its low byte is zero. Values 1 and 255 do force it.
Distance exactly 30 preserves the old word; 31 permits a normal write.

The destination words end in **64/74/84/94**, distinct from the bounded output
value words ending in **62/72/82/92** written by
[1A250](output-driver-and-slew.md). Both remain memory-backed peripheral
locations in the native fixture.

## Producer integration

The already analyzed 1C052 producer calculates a new FF84B4 target, but passes
the **current FF84B6 state**, channels 6..9 and force zero to 19F96. The new
2,000 seeded integration cases execute all four real calls. They verify both
changed and preserved channel registers together with the producer's table
outputs and all other non-stack memory.

Direct call references also occur at 19D5A and 1AFC0, in functions 19C8A and
1AD52. Their complete caller behavior is not newly validated in this stage;
the full routine tests independently cover the force and gate combinations.

The absence of call stubs applies to this producer integration, not to every
earlier test suite in the repository. No TPU microcode or physical pin state
is simulated.

## Tests and limits

| Group | Cases |
|---|---:|
| Every signed input word, rotating channels, forced submission | 65,536 |
| Every pair of gate bytes 0..255 | 65,536 |
| Wrap boundaries, channels, argument upper bits, force and flags | 3,456 |
| Complete producer with real phase routine and lookups | 2,000 |
| **Total** | **136,528** |

All **67/67 instructions** of 19F96 are reached, including both normalization
loops, both absolute-difference directions and all write-gate outcomes.
The independent arithmetic model is compared with complete non-stack RAM and
preserved registers. The fixture excludes stack scratch FF9A00..FF9C0F.
Original ROM bytes are checked against the Ghidra evidence before execution.

Instruction coverage is not exhaustive state-space proof. Arbitrary channel
values outside 6..9 are not validated. The M68020 fixture executes selected
CPU32-compatible instructions with peripheral words represented as ordinary
memory; electrical timing, clocks and TPU execution remain outside scope.

## Artifacts and reproduction

- [Original instructions, references and constants](output-phase-evidence.json)
- [Native test results](native-output-phase.json)
- [Instruction coverage](output-phase-instruction-coverage.json)
- [Preservation and fresh-import verification](project-output-phase-verification.json)
- [Cumulative Ghidra archive](../../materials/ghidra/Q28G_output_phase_annotated.gzf)

Nine notes and the name `Output_WrapAndGateChannelPhase` are added at this
checkpoint. The provisional name at 19F96 is retained as an alias, and earlier
comments remain intact as historical checkpoints.

```powershell
python tools/extract_output_phase.py --snapshot <output-sources-private-snapshot> --output research/mixture/output-phase-evidence.json
python tests/native_output_phase.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-phase-evidence.json --sources research/mixture/output-sources-evidence.json --output research/mixture/native-output-phase.json
python tools/build_output_phase_annotations.py
```

Apply `ApplyOutputPhaseFindings.java`, verify with argument `verify`, save,
export and fresh-import. Compare with `tools/verify_output_phase_project.py`.

Next: the complete period-source synchronization lifecycle, the writers of
FFFF1A and channel flags, and peripheral configuration needed to establish
physical phase units. No modified calibration is validated for vehicle use.
