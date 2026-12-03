# Q28G throttle reference: retained records, CRC and recovery

Follow-up: [startup-state and shutdown-save dispatch](start-state-lifecycle.md)
now traces the state producer and one shutdown call path to the retained writer.
Physical write timing and hardware shutdown remain outside the verified scope.

This follow-up closes the storage question left by
[throttle reference learning](throttle-reference-learning.md). The learned word
`FF9802` is part of a retained adaptation block. Both bytes are saved and restored;
the diagnostic response exposes only its high byte. A stored value is not a
factory calibration or an XDF editing target.

Scope: the canonical 256 KiB Q28G image, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
No ECU was accessed and no modified firmware file was produced.

## Data layout and canonical snapshot

Original function `2F820` initializes four retained block descriptors:

| RAM start | Length (hex bytes) | Role established here |
|---|---:|---|
| `FF95F0` | `1A` | Separate retained block; contents not interpreted here |
| `FF960C` | `196` | Separate retained block; contents not interpreted here |
| `FF97A4` | `A8` | Adaptation block containing the throttle reference |
| `FF984C` | `18` | Separate retained block; contents not interpreted here |

The pointer at `FF8A60` and size word at `FF8A64` describe the third block.
`FF9802 - FF97A4 = 5E`, so the two reference bytes are offsets `5E..5F`
of its 168-byte payload.

The unmodified canonical dump restores from primary record `4D5C` and secondary
record `4AB0`. Its primary adaptation payload is at `4F3C`, and the reference
is at `4F9A`: bytes `1B 14`, decimal **6932**. This is a **learned snapshot**.
The previously verified reset value is `3200`, decimal **12800**. They are
different for a reason; neither is a temperature or a physical throttle angle.

For an identified record, the code follows pointers:

```text
record + 0x10 -> block header
header + 0x02 -> stored CRC word
header + 0x04 -> payload pointer
payload + 0x5E -> saved throttle reference word
```

Scratch records created by the original writer use payload offset `1E0` and
reference offset `23E`, checked by following those pointers. These are record
offsets, not fixed BIN calibration addresses. Moving/rewriting records changes
the absolute storage address.

## Writer and restore paths

`2EEE8` writes retained state. The adaptation section at `2F352` computes the
original `1478A` CRC over the full `FF97A4..FF984B` payload, constructs an
eight-byte block header, programs the header and payload, then programs a
two-byte block marker. Whole-record finalization follows later.

`2E116` discovers and restores retained records. In its two-candidate adaptation
path beginning at `2E32E`:

1. Validate the primary adaptation payload against the stored CRC.
2. If valid, copy all `A8` bytes to RAM.
3. Otherwise validate and copy the secondary adaptation block (`2E392`).
4. If both fail, call `2DE96`, which calls the adaptation-default routine
   `2DD0C` with both masks set to `FF`.

The native tests confirm that an erased scratch store and two corrupt candidate
adaptation blocks both restore reference **12800**. This is block-level recovery;
discovery pointers can still identify a record whose adaptation payload fails
its own CRC. Other blocks need not fall back together.

The retention path preserves reference values outside the learning clamp too.
This does **not** expand a valid calibration range: it means persistence is a
byte-copy operation rather than a second throttle-value validator.

## Original-instruction checks

[Native results](native-throttle-retention.json) contain **64 bounded cases**:

| Test | Cases | Observed result |
|---|---:|---|
| Canonical dump restore | 1 | Reference 6932 and complete stored block restored |
| Erased scratch NVM | 1 | Default reference 12800 |
| Full-block save/restore patterns | 26 | Both reference bytes and all 168 block bytes preserved |
| Two successive records | 1 | New block selected, predecessor retained |
| Interruption after each complete programming call | 17 | Old block through call 16; new block after call 17 |
| Flip each of the 16 newest reference bits | 16 | CRC rejects new block; complete old block restored |
| Corrupt both candidate reference words | 1 | Default reference 12800 |
| Selected reset, save and restore | 1 | Reset reference 12800 persists |

The two-record fixture uses records at `4000` and `42AC`. The tested second write
makes 17 programming calls. Its adaptation block marker is written at call 7,
but that alone does not make the record selectable. After call 16, discovery
reports primary `FFFFFFFF` and secondary `4000`; the old block remains readable.
After call 17, the new block is selected. These observations concern this exact
fixture and call-boundary model, not arbitrary electrical power loss.

Instruction reachability for the selected functions is recorded separately in
[the coverage report](throttle-retention-instruction-coverage.json). The layout
initializer reaches 39/43 instructions: the other four increment odd lengths,
while all four canonical sizes are even. Restore reaches 393/475, writer
431/566, discovery 220/331, and the default wrapper 5/5. The remaining paths in
the larger routines are **untested**, not declared unreachable. In particular,
erase, flash-error handling and all malformed-record combinations are not covered.

Only the relocated flash entry `FF8000` is substituted, by the previously used
[retained-state fixture](../../tests/native_secondary_air_q28g_retention.py).
It models programming operation 2 as `old_byte AND supplied_byte`, returns a
successful status and writes only scratch NVM `4000..7FFF`. Record discovery,
CRC calculation, payload copying and defaults execute original instructions.
Code/calibration and the firmware input file are checked unchanged.

This is bounded M68020 execution of the relevant CPU32-compatible instructions,
not a full ECU hardware emulator. It does not validate flash electrical timing,
partially programmed words, erase/recycling behavior or physical power-loss recovery.

## Ghidra and reproduction

The cumulative [Ghidra archive](../../materials/ghidra/Q28G_throttle_retention_annotated.gzf)
adds 12 notes and three clarified names, retaining historical names as aliases:

| Entry | New name | Preserved old name |
|---|---|---|
| `2F820` | `RetainedState_InitializeBlockLayout` | `UNKNOWN_FUN_02F820` |
| `2E116` | `RetainedState_RestoreValidatedBlocks` | `get_checksums` |
| `2EEE8` | `RetainedState_WriteRecord` | `UNKNOWN_FUN_02EEE8` |

[Preservation verification](project-throttle-retention-verification.json) checks
the preceding cumulative analysis against the updated project and a fresh import
of the packed archive. Earlier comments remain historical checkpoints; appended
retention notes resolve their previously open storage question.

From the repository root, with the native-test dependencies installed:

```powershell
python tools/extract_throttle_retention.py --snapshot <previous-private-snapshot> --output research/mixture/throttle-retention-evidence.json
python tests/native_throttle_retention.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/throttle-retention-evidence.json --output research/mixture/native-throttle-retention.json
python tools/build_throttle_retention_annotations.py
```

Apply `ghidra_scripts/ApplyThrottleRetentionFindings.java` to the preceding
throttle-learning checkpoint, then run it with argument `verify`. Save before
packing a new archive; import that archive into a fresh project and run
`tools/verify_throttle_retention_project.py` with before/after/reimport snapshots.
The source evidence includes 1,515 original instructions with byte checks.

## Still open

- Full producer/lifecycle of flag `FF84A2`, which controls the separate
  reference-increment transition described in the preceding report.
- The real scheduler conditions and timing that request retained-state writes.
- Broader interaction between restored references, diagnostic fault updates and
  subsequent learning on actual hardware.
- Physical scale of the internal relative throttle signal and remaining mixture
  consumers. This storage result does not establish those units.
