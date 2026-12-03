# Q28G fault publication, CH0 recovery and SAP transitions

Date:2026-11-20. Exact canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Original instructions executed offline; no ECU access or firmware changes.

## Correction to the preceding stage

The [watchdog-reload report](q28g-watchdog-reload.md) left the second CH0 entry
`1A976` unverified and suggested an intervening event/interrupt. **A synchronous
child already changes the relevant input:** `set_DTC(0x24,2,1)` at `1A924`
can publish a new fault bit before the later test at `1A95E`.

The new test runs complete CH0, original set_DTC, its real storage helpers,
complete recovery1BC48 and final reset1B8D4. It does not modify the mask between
instructions, synthesize an interrupt, or replace a callee. Five successive
qualifying evaluations from an empty fault counter reach the second entry.
This supersedes the old reachability uncertainty for the demonstrated path.

## What96A8 actually contains

`FF96A4/96A8/96AC` are the three published fault-mask words, copied from
`FF96B0/96B4/96B8` by the loop at259AE. Canonical ROM85CF is1, so this copy
path is active. The alternate ROM-disabled clear branch is not exercised by
patching the canonical ROM. Full DTC_clear_all26D3E also clears both triples.

The index-to-bit relationship is established by the original set_DTC code:

| Internal index | Published word/bit | Relationship examined here |
|---|---|---|
| 0x23 | 96A8.bit3 | Inhibits the second CH0 recovery entry |
| 0x24 | 96A8.bit4 | Can trigger that entry after qualification |
| 0x31 | 96A8.bit17 | Directly checked by SAP controller |
| 0x32 | 96A8.bit18 | Directly checked by SAP controller |

These are **internal indices**. No new external BMW/P-code or physical sensor
description is inferred from those numbers. Bit4 is a published fault state,
not an independent externally supplied recovery request.

Native tests cover99 summary-copy patterns, including all96 one-hot bits,
and2,048 assertion-boundary cases for index24. A call that makes no fault
update can still refresh the published masks at the common tail.

## Qualification, release and same-call recovery

For internal index24, stock assertion thresholdA9E4+24 is5, incrementAA7C+24
is1, and release thresholdAA30+24 is180. Index23 uses5/1/78. With weight1:

- Five qualifying bad evaluations commit the corresponding bit.
- The published bit remains set during the selected good-evaluation countdown.
- The180th good evaluation for24, or78th for23, removes the committed/published
  bit. Historical/status information is not necessarily erased: the test also
  checks the remaining history bit in the per-index status byte.

These are function evaluation counts, **not seconds or drive cycles**. Pending
state, ignition and other set_DTC gates still matter. The boundary grid varies
ignition, input weight and all256 starting counter bytes; synthetic out-of-range
pending counters test arithmetic only, not plausible engine histories.

The CH0 gate grid starts without bit4 and varies ignition, raw voltage63/64,
980C.bit7, channel1 priority, age8344, an existing bit3 fault and pending counter.
In the positive case, with otherwise qualifying state:

```text
1A848: published96A8 = 0          earlier recovery entry is skipped
1A924: original set_DTC(24,2,1)   pending counter reaches5
259AE: published96A8 = 0x10      copied from committed96B4
1A95E: published96A8 = 0x10      same invocation now observes bit4
1A976: set special-channel flag
1A9B6: complete1BC48 ->1B8D4      SAP accumulation/phase reset
1A9BC:8360 =120                  after completed recovery
```

432 gate cases and five sequences starting with pending count0–4 verify this.
The new reset clears SAP accumulator33760, returns factor143 to128, clears
phase bits0–6, and retains elapsed8254=3098. Existing bit3 or missing980C.bit7
can prevent entry even when index24 commits successfully. Fault commitment
and complete recovery are therefore separate outcomes.

## Producer and clearer of980C.bit7

The normal CH0 path calls original phase reader1ACC6 and range helper1B3B8.
In the tested stable-capture layout, its coarse phase must fall within inclusive
92–100. Initialization at1ABFC additionally requires96A8.bit3 clear,833A.bit5
clear,833B.bit7 clear,8276.bit1 clear and the marker initially clear. It writes:

```text
FF980A =0x5F00
FF9808 =0x2300
FF980C |=0x80
```

The1,920-case native grid varies the entire0–119 coarse phase range and four
gates/prior-marker combinations. FFFF04/FC/FE/1B are synthetic stable registers;
the phase calculation and comparison execute their real code. The ratio is not
claimed to be a measured mechanical angle here. When the marker is already set,
the qualified path can instead update reference values through real17F0E.

Complete adaptation dispatcher2DD0C clears980C at2DE02 only when its **first
group mask includes bit6**. It also restores9808/980A defaults and other related
state. All128 first-mask combinations and four second-mask combinations are
tested:512 cases, including the actual20648 child. This is an offline analysis
of the dispatcher, not a request to execute adaptation resets on a vehicle.

## Actual fault publication into the SAP controller

Indices31 and32 have assertion threshold20 and increment2. Ten evaluations
with weight1 publish bits17/18 respectively. Two integrated sessions run the
actual initializer2C118, the normal controller2B9B6, real set_DTC and the
controller again, using elapsed3100 and stock temperature word25600.

In this selected pump-started state (flags13), the first post-fault controller
invocation records reason8936=7 and issues pump commands **0, then255**. Its
final pump parameterFFFFE4 is0 and valve-shadow bit0 is clear; the following
invocation issues command0 and leaves parameter1000 and valve-shadow bit0 set.
The third invocation retains that off command/state.

Thus the original software's intermediate transition must be preserved: this
test does **not** support describing publication of either fault as an immediate,
monotonic output shutdown. These are software output states with modeled TPU
completion; actual actuator timing is not measured. The result is limited to
the tested normal-session state, not every diagnostic override or SAP phase.

## Validation, coverage and next work

**5,024 cases PASS;5,328 top-level original routine invocations**, in addition
to real nested callees. No call stubs or injected asynchronous mask changes.
Nine integrated sessions: two fault assertion/release sequences, five CH0
commit-to-recovery sequences and two DTC-to-SAP controller sequences.

Instruction coverage in this suite:

| Routine | Reached / total |
|---|---:|
| set_DTC254CE | 268 /407 |
| DTC_clear_all26D3E | 154 /154 |
| Adaptation dispatcher2DD0C | 78 /78 |
| CH0 handler1A820 | 152 /310 |
| Shared recovery1BC48 | 54 /60 |
| SAP reset1B8D4 | 49 /55 |
| SAP controller2B9B6 | 186 /478 |

Coverage does not prove every input or execution history. CPU execution uses
M68020 rather than physical CPU32; registers/ports are mapped memory and selected
TPU request bits are acknowledged at185C4. Tests do not establish a complete
IRQ schedule, physical pump response or global SAP ramp-cap reachability.

Next useful work: connect the remaining1BC48 callers, especially1B9C8 and its
fault-posting paths, then integrate complete10C26/10D8A callback progression.
Broader set_DTC maturation and retained-history paths remain separate work.

Artifacts: [native results](q28g-fault-recovery-native.json),
[instruction/reference evidence](q28g-fault-recovery-evidence.json),
[coverage](q28g-fault-recovery-coverage.json),
[preservation and fresh-import verification](q28g-fault-recovery-project-verification.json),
[cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_fault_recovery_annotated.gzf).
Seven cumulative notes; no renames or firmware modifications.

Reproduce from the repository root with Unicorn installed:

```powershell
python -X utf8 tests/native_sap_fault_recovery.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <prior-private-export> --output research/secondary-air/q28g-fault-recovery-native.json
python -X utf8 tools/build_sap_fault_annotations.py
```
