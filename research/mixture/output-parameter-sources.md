# Q28G output gain, voltage offset, target and period sources

Follow-up: [channel phase wrapping and write gates](output-phase-and-gates.md) executes the real 19F96 routine, including producer integration without call stubs. This report retains its original checkpoint scope.

This follows [bounded output submission and slew](output-driver-and-slew.md).
It connects the downstream arithmetic to eight original calibration descriptors
and the complete producer at **1C052**. Two selected arithmetic slices in the
period handler are checked separately; the complete synchronization lifecycle
is not claimed as tested.

Canonical firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All execution is offline, using unchanged ROM and synthetic inputs.

## Four sources of the normal-path gain FF84B0

Selection order in 1C052 is significant:

| First applicable condition | Descriptor | Inputs | Destination |
|---|---|---|---|
| FF8498.bit0 and FF96A4.bit17 | 95C6 | FF8334 | FF84B0 |
| FF8498.bit0, fault bit clear | 953E | FF8334, FF837C | FF84B0 |
| bit0 clear, FF8498.bit2 and FF8334 > 15 | 93B8 | FF8334 | FF84B0 |
| Otherwise | 9454 | FF8334, FF837C | FF84B0 |

The input comparison is **strictly greater than 15**, so 15 still takes 9454.
Bit0 has priority over bit2. This stage does not assign physical operating-mode
names to these bits or a DTC name to the fault-word bit.

The [verified consumer](output-correction-chain.md) uses this byte divided by
128 on its normal path. Its startup path uses FF84A4/256 instead, even though
1C052 still calculates FF84B0.

Existing evidence establishes a nominal coarse-RPM axis of 40 rpm per unit for
[FF8334](rpm-signal-scaling.md), with quantization caveats, and a diagnostic
scale of 3 mg per intake stroke per cylinder for
[FF837C](coolant-load-scaling.md). These are not new hardware measurements.
The complete raw axes and tables are retained in the evidence JSON.

## Target generation: FF84B2 to FF84B4

The precursor byte FF84B2 has three paths:

1. Any nonzero FF84A2 selects constant ROM[9391] = **138**.
2. Otherwise, FF8498.bit0 selects curve 93E2, whose canonical output is
   **145** at every point.
3. Otherwise, sum the outputs of coolant curve 93F8 and RPM/load map 9568,
   subtract 128, and retain the low byte.

Descriptor 93F8 writes its intermediate to FF84BC; map 9568 writes FF84B2,
which is then replaced by the combined byte. The canonical curve ranges from
128 to 163 and the map from 93 to 155. Thus the combined result is 93..190;
the byte operation does not wrap for these canonical tables.

The common conversion is:

```text
correction = clamp(unsigned_byte(FF84B2) - 128, -47, +47)
FF84B8 = signed_word(correction)
FF84BA = correction + ROM[9390]       # ROM[9390] = 88
FF84B4 = FF84BA
```

Consequences for this ROM:

- Startup path: precursor 138, correction 10, target **98**.
- Nonstartup bit0 path: precursor 145, correction 17, target **105**.
- Combined-map path: correction -35..47, target **53..135**.
- The upper clamp can execute. The lower-clamp assignment at **1C112** cannot
  execute with these table values: the precursor cannot fall below 93.

These targets are raw numbers. They are **not established as degrees** by
their numerical appearance or by the inherited function name.

### Target versus current state

After writing the new target, 1C052 calls 19F96 four times for channels 6..9.
Each call receives the **existing FF84B6**, not the new FF84B4, with third
argument zero. Later, when 1C346 calls 1A05E, the state FF84B6 approaches the
target under the [verified signed-slew rules](output-driver-and-slew.md).

The 19F96 calls are returning stubs in this stage; low-word value, low-byte
channel and third argument are checked. Their peripheral effects and the
real scheduling between tasks remain unverified.

## Battery-derived offset FF84B1

The final lookup in 1C052 is descriptor **940E**. It reads **FF832A** and writes
**FF84B1** indirectly through the generic byte-curve helper. This explains why
searching only direct writes to FF84B1 misses its producer.

| Raw input | Nominal diagnostic voltage | Raw output FF84B1 | Addition in 1A250 |
|---:|---:|---:|---:|
| 74 | 7.0152 V | 125 | 500 |
| 96 | 9.1008 V | 93 | 372 |
| 128 | 12.1344 V | 58 | 232 |
| 147 | 13.9356 V | 41 | 164 |
| 170 | 16.1160 V | 24 | 96 |

The voltage labels use the existing inspected `STATUS_UBATT` conversion
**raw × 0.0948 V**, documented in the
[voltage-input analysis](../secondary-air/integration-analysis.md) and its
[original evidence](../secondary-air/integration-evidence.json).
This is the separate diagnostic battery byte, not FF832C's filtered maximum
of two inputs. The offset decreases as this input increases.

The last column is the verified **raw** addition `4*FF84B1` for nonzero inputs
in 1A250. It is not a measured injector dead-time in milliseconds. Outside the
axis endpoints the original lookup clamps; inside it interpolates with its
integer rounding. All 256 possible raw battery inputs are exercised through
the producer tests.

## FFFFFC: captured-period arithmetic and setup value

The original handler 1B3E6 has several synchronization paths. This stage
preserves its complete instruction evidence but executes only two slices:

**1B474..1B49E** assembles the supplied words:

```text
D3 = low32(2 * ((word[FFFF08] << 16) | word[FFFF0A]))
word[FFFF08] = 0
lowword(D4) = word[FFFF04]
long[FF8362] = D3
```

**1B500..1B50E** writes:

```text
word[FFFFFC] = lowword(unsigned D3 / 120)
```

All 131,072 values D3 = 0..1FFFF are exercised through the latter original
slice. Static branch inspection at 1B49E shows that values above 1FFFF bypass
this update. On this bounded update path, FFFFFC is therefore 0..1092.
That is not an invariant for every consumer: setup 1B6C8 explicitly writes
**FFFF** at 1B746, and another initialization copies a register template.

The alternative initial-measurement path at 1B458..1B470 statically computes
`low32((timestamp - previous_timestamp)*250)` before common processing. This
path's timing and synchronization are **not** included in the native slices.

Combining the divide with the previously tested downstream cap gives:
`240*floor(D3/120) - 375`, with unsigned 32-bit subtraction, on that selected
normal update path. Thus small values can still produce the previously
documented subtraction wrap; whether those states occur during a real output
event requires lifecycle analysis. Clock frequency and physical time units
are not derived from the arithmetic alone.

## Verification scope

| Test group | Cases |
|---|---:|
| Every raw RPM/load pair for all four gain selections | 262,144 |
| Startup, strict threshold, coolant and voltage boundaries | 1,260 |
| Seeded random producer states | 2,000 |
| Every bounded period input through original divide/store slice | 131,072 |
| Capture-word assembly boundaries | 25 |
| **Total** | **396,501** |

The producer executes the real 15A42 and 1557E lookup routines. Tests compare
whole non-stack RAM, preserved registers, callback order and arguments.
The divide/store slice compares its complete non-stack memory result; the
capture slice checks D3, FF8362, the cleared capture word and captured D4 word.
No ROM or calibration is modified to force otherwise unreachable branches.

Four canonical exclusions are expected:

- **1C112**: lower clamp, excluded by the canonical precursor range.
- **15A86**: duplicate-axis fallback, excluded by strictly increasing axes.
- **1567A**, **156C4**: duplicate Y/X axis fallbacks, likewise excluded.

These exclusions leave 77/78 producer instructions, 44/45 byte-curve helper
instructions and 148/150 map-helper instructions reached. This is instruction
reachability over bounded cases, not exhaustive control-flow or hardware proof.

## Artifacts

- [Original source instructions and eight descriptors](output-sources-evidence.json)
- [Native test results](native-output-sources.json)
- [Coverage](output-sources-instruction-coverage.json)
- [Preservation/reimport check](project-output-sources-verification.json)
- [Cumulative Ghidra archive](../../materials/ghidra/Q28G_output_sources_annotated.gzf)

Ten notes are added. The inherited name `calculate_Engine_Injection` is retained
as an alias for `Output_LoadFactorOffsetAndTarget`; the new name describes the
verified work without asserting physical phase units.

```powershell
python tools/extract_output_sources.py --snapshot <output-driver-private-snapshot> --output research/mixture/output-sources-evidence.json
python tests/native_output_sources.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-sources-evidence.json --output research/mixture/native-output-sources.json
python tools/build_output_sources_annotations.py
```

Apply `ApplyOutputSourcesFindings.java`, verify using argument `verify`, save,
export and fresh-import. Compare snapshots with
`tools/verify_output_sources_project.py`.

Next: 19F96 and its output-phase conversion, the complete period-source
synchronization lifecycle, and peripheral clock/TPU configuration. Physical
timing, cylinder assignment and safety of edited calibrations remain open.
