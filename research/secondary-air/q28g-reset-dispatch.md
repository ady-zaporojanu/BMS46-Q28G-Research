# Q28G SAP reset dispatch and watchdog ordering

Date: 2026-11-20. Exact canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Offline execution only; unchanged firmware and no ECU access.

This continues the [counter lifecycle](q28g-counter-lifecycle.md). Complete
`1B7D6`, `1B636` and `1BC48` now execute with their actual children. The tests
establish selected reset triggers, ordering and completion dependencies, rather
than assuming that entry into a reset routine instantly clears SAP.

## Channel-state dispatch at1B7D6

The original reader `18674(channel)` extracts a two-bit priority field from
`FFFE1C`. Zero versus nonzero is used below. This field is not evidence of a
physical sensor measurement or peripheral request completion.

Let M=`FF8682.bit7`, I=`FF8A40.bit0`, H=`FF980D.bit7`, Q=channel priority.

| Condition | Selected action |
|---|---|
| M=1, I=1, Q=0 | Local channel setup |
| M=1, any other I/Q combination | No setup/recovery for that channel |
| M=0, Q=0 | No setup/recovery for that channel |
| M=0, Q!=0, H=0 | Local channel setup |
| M=0, Q!=0, H=1 | Complete recovery1BC48 |

Channel1 is evaluated first, with local setup1B6C8. Channel0 follows, with local
setup1A7EE. The second decision uses the state **after** the first child's effects.
The 3,072-case grid evaluates both actual decision boundaries and runs every
chosen child without replacing calls. Synthetic input fields cover all four
priority values, flags and the final dispatcher branch.

The final branch requires `FF8276.bit5=1` and `FF833B.bit7=0`. If `FFFF13=0`,
it clears8276 bits6/2 and invokes1B8B2; otherwise it sets those bits. This uses
post-child state too: setup/recovery can alter the flags before this decision.

## Countdown watchdog at1B636

The first branch has precedence:

1. If `FF833B.bit7=1`, decrement8360 when nonzero and return. On a zero-entry
   invocation, clear833B and call complete recovery1BC48.
2. Otherwise, require `FF8276.bit5=1` and bit6=0. Decrement82D8 when nonzero;
   on zero entry call1BC48, increment82CE and9847 with saturation255, then set
   82D9=255.
3. If neither condition qualifies, do not dispatch recovery.

Ten sequential tests start each counter at0/1/2/20/255. With no external reload,
recovery occurs on call **N+1**, not the decrement-to-zero call. These are call
counts, not seconds. Another288 cases cover branch precedence, boundary values
and the two saturating error counters. The first branch does not perform the
second branch's post-recovery error bookkeeping.

## Complete recovery, not just the former loop slice

Earlier [recovery-loop evidence](../mixture/output-recovery-loops.md) exercised
only a central slice of1BC48. This stage runs all60 instructions, its real channel
helpers, CH1/CH0 setup and final1B8D4. The original1552A busy loop executes too;
no physical delay calibration is claimed. Function selections0/11/14, mode inputs
and prior startup states are varied across36 direct cases.

On successful completion, the final1B8D4 call clears SAP accumulation and phase
flags, restores neutral factor128, commands outputs off, and retains elapsed8254.
The ramp is then called to confirm it cannot continue accumulating in that state.

Completion matters: a negative control disables the harness's TPU acknowledgement
model. Recovery stalls in the original185C4/185CA/185CC loop within its3,000-
instruction budget, **before** final SAP cleanup. Accumulator33760 and factor143
remain at their seeded values. Calling1BC48 is therefore not equivalent to proving
cleanup has completed; physical completion timing remains outside this model.

## Checks and limits

**3,406 cases PASS**, comprising36 complete-recovery variants,3,072 dispatcher
cases,288 watchdog boundary cases and10 countdown sessions. There are4,008
top-level original routine invocations, in addition to actual nested callees,
and one separately counted no-completion control. No call stubs.

All instructions reached in the three main routines:1B7D6 **63/63**,1B636
**38/38**,1BC48 **60/60**. Priority reader18674 and setup routines1B6C8/1A7EE/
1A6E8/1B8B2 also have complete instruction coverage in this suite. Final reset
1B8D4 is **49/55** here (the previous suite reached55/55). Ramp coverage is only
its disabled-state return path, **9/70**; this is not a repeat of the cap proof.
Instruction coverage does not prove every input combination or trajectory.

The harness clears only the selected request bits at185C4 to model TPU completion;
the negative control leaves them pending. Peripheral registers and valve output
are mapped memory, with M68020 instruction execution rather than a physical
CPU32/TPU ECU. Inputs are synthetic. Other1BC48 callers, interrupts, full10C26,
counter reload timing and the physical capture/voltage sequence remain open.
These results do not establish that every low-speed freeze necessarily resets
before a ramp cap, nor that a cap is physically reachable.

Artifacts: [instruction/call evidence](q28g-reset-dispatch-evidence.json),
[test results](q28g-reset-dispatch-native.json),
[coverage](q28g-reset-dispatch-coverage.json),
[preservation and fresh-import verification](q28g-reset-dispatch-project-verification.json),
[cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_reset_dispatch_annotated.gzf).
Seven comments appended, no renames or ROM changes.

Reproduce with Unicorn installed, from the repository root:

```powershell
python -X utf8 tests/native_sap_reset_dispatch.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <previous-private-export-directory> --output research/secondary-air/q28g-reset-dispatch-native.json
python -X utf8 tools/build_sap_reset_annotations.py
```

Next useful work: trace the writers/reloads of8360,82D8 and833B.bit7, then couple
their actual producers to these countdown paths. The remaining reset callers
and preceding10C26 effects must be reconciled before a full scheduling claim.
