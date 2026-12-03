# Q28G channel mask helpers and reference writers

This follows [channel phase wrapping](output-phase-and-gates.md). The three
previously opaque helpers called by 1C346 are now executed and modeled:
**19992, 19A1C and 199B0**. They manipulate channel flag words, rather than
queueing events. Selected writer slices also clarify the reference at FFFF1A.

Canonical ROM SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
No ECU access, firmware modification or physical output test is involved.

## Three complete mask helpers

| Routine | Verified operation | Domain |
|---|---|---|
| 19992 | OR low-word argument mask into all four flag words | Channels 6..9 |
| 19A1C | AND each flag word with the complement of the low-word mask | Channels 6..9 |
| 199B0 | OR low-word mask into one mapped channel flag word | Logical index 0..3 |

The four words are **FF8280, FF8282, FF8284, FF8286**, equivalently
`FF8274 + 2*channel`. The first two helpers preserve all bits outside the mask.
The third reads the low byte of the index, selects ROM[14B7E + index], adds 6
and updates that channel. The canonical mapping is `[0,1,2,3]`.

All 65,536 masks are checked for both all-channel helpers, with four
complementary initial patterns: 0000, FFFF, AAAA, 5555. Each individual mask bit
is checked for all four mapped indices. Dirty upper argument bits are included.
Out-of-range mapped indices are not validated.

These routines contain **no calls**, no queue operations and no direct
peripheral writes. Earlier references to “event helpers” described an opaque
test boundary, not an established semantic identity; this stage supersedes
that label for these three routines.

## Effects inside the correction chain

The already verified caller 1C346 supplies masks **1, 2 and 4**:

| Caller condition | Flag effect | Separate arithmetic effect |
|---|---|---|
| FF84E5.bit2 set | Set mask 2 on all channels | Zero common value |
| FF84E5.bit2 clear | Clear mask 2 on all channels | Continue calculation |
| FF84EF nonzero | Clear mask 4 on all channels | Apply FF84EF/128 |
| FF84EF zero | Set mask 4 only on logical indices 1 and 2 | Zero those two values |
| FF84E8 zero, canonical feature enabled | Set mask 1 on all channels | Zero common value |
| FF84E8 nonzero | Clear mask 1 on all channels | Apply FF84E8/64 |

For FF84EF zero, the other two channels retain their previous mask-4 state.
There is no implicit clear for them in this path.

These low mask bits are **not** the 4000/8000 bits checked by 1A250, nor the
4000 bit checked by 19F96. The caller's arithmetic zeroing and the flag update
are separate operations. The producers and lifecycle of the high inhibit bits
are not fully resolved by this stage, even though the generic helpers can
manipulate any supplied 16-bit mask.

## Three types of reference update

Only the following original instruction slices are executed. Their parent
functions, path selection and synchronization lifecycle remain outside scope.

### 1AB00..1AB16: replace low byte, preserve high byte

```text
FFFF1A = (old_FFFF1A & FF00) | low8(D2)
```

All 65,536 initial words are tested with a varying replacement byte. The
upstream source of D2 inside parent 1A820 is not established by this slice.

### 1BAAA..1BAD2: select 59 or 119, preserve high byte

```text
new_low = 119 if old_low > 60 else 59
FFFF1A = (old_FFFF1A & FF00) | new_low
```

The comparison is strict: low byte **60 selects 59**, while 61 selects 119.
All 65,536 initial words are checked, so high-byte preservation is also tested.
These raw constants are not independently established as physical angles.

### Paths beginning at 1B558 and 1B576: source-word high byte

The first selected path reads word **FF9808**, the second reads **FF980A**.
Both clear D4 before loading the unsigned word, shift it right eight bits and
replace the **entire** FFFF1A word. Therefore its new high byte is zero.

Each source is tested for every high byte and low bytes 0, 1, 127 and 255:
1,024 combinations per source. The low source byte is discarded. The branch
that chooses the source, including the upstream 18B1C result, is not executed
by these slice tests.

The [phase gate](output-phase-and-gates.md) uses only FFFF1A's low byte.
Nevertheless preserving versus clearing the high byte matters for accurate
whole-register behavior and possible other consumers. This stage does not
assert that these slices cover every possible indirect writer.

## Original pipeline without returning stubs

For 1,000 seeded scenarios, the test executes:

```text
1C052 producer -> 1C346 correction/submission -> 1C052 producer
```

The original routines now execute for:

- all selected byte curves, maps and the word conversion lookup;
- phase wrapping and phase-write gates at 19F96;
- all three mask helpers;
- four bounded value submissions at 1A250;
- signed target slew at 1A05E.

No call is replaced with a returning stub. The independent model is compared
with complete non-stack memory after **each** of the three calls, including
flag words, target/current state, channel words and accumulator. This tests
state carried from one call to the next; it is not a simulation of the actual
scheduler cadence. Startup is balanced between zero and nonzero, and the zero
and nonzero gain/gate branches are explicitly cycled.

Preserved registers are checked. The original SR capture, interrupt-mask
change and restoration around output submission are observed and verified.
The SR scratch word is compared against the original materialized SR value;
arithmetic outputs are independently modeled.

## Counts, coverage and limits

| Group | Cases |
|---|---:|
| Every mask for all-channel set and clear | 131,072 |
| Single-channel index and mask-bit combinations | 64 |
| Low-byte replacement slice | 65,536 |
| 59/119 selection slice | 65,536 |
| Two source-word high-byte paths | 2,048 |
| Three-call pipeline scenarios | 1,000 |
| **Total** | **265,256** |

The pipeline count is scenarios: its 1,000 scenarios execute 3,000 top-level
calls. All **36 instructions** of the three mask helpers and all **24 selected
writer instructions** are reached. This does not claim full coverage of the
large parent functions containing those slices.

The fixture excludes stack scratch FF9A00..FF9C0F from memory comparison.
ROM bytes are checked against the Ghidra evidence and remain unchanged.
Peripherals are memory-backed; TPU microcode, asynchronous hardware updates,
electrical outputs and clock scale are not simulated. Instruction reachability
is not exhaustive state-space proof or validation of edited calibrations.

## Artifacts

- [Original instruction evidence](output-flags-evidence.json)
- [Native test results](native-output-flags.json)
- [Instruction coverage](output-flags-instruction-coverage.json)
- [Preservation/reimport verification](project-output-flags-verification.json)
- [Cumulative Ghidra archive](../../materials/ghidra/Q28G_output_flags_annotated.gzf)

Ten notes and three descriptive function names are added, with all previous
names preserved as aliases. Earlier comments retain their historical scope.

```powershell
python tools/extract_output_flags.py --snapshot <output-phase-private-snapshot> --output research/mixture/output-flags-evidence.json
python tests/native_output_flags.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-flags-evidence.json --sources research/mixture/output-sources-evidence.json --chain research/mixture/output-chain-evidence.json --phase research/mixture/output-phase-evidence.json --output research/mixture/native-output-flags.json
python tools/build_output_flags_annotations.py
```

Apply `ApplyOutputFlagsFindings.java`, verify with argument `verify`, save,
export and fresh-import; compare using `tools/verify_output_flags_project.py`.

Next: complete synchronization and recovery paths, the origin of D2 in the
low-byte writer, and the high inhibit-bit lifecycle. Physical timing and phase
units still require peripheral configuration evidence and hardware validation.

## Follow-up

[Output inhibit transitions](output-inhibit-transitions.md) verifies four complete routines producing or clearing the high flag bits, with real peripheral helpers and explicit modeled request completion. This resolves selected high-bit transitions; it does not close the complete synchronization/recovery lifecycle.
