# Q28G channel rebuild and central recovery loops

Follow-up to [output inhibit transitions](output-inhibit-transitions.md).
This stage executes the complete 187AE, 1990C and 186FE routines, and the
**central two channel loops of 1BC48**, from 1BC7A to 1BCDC exclusive.
It does not claim complete validation of the 60-instruction parent or its callers.

Canonical ROM SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All addresses and flag masks are hexadecimal unless otherwise specified.
Function-selector values 11 and 14 below are decimal (hex B and E).

## Main result

The first loop treats a channel whose peripheral selector is 11 differently:
it clears flag 4000 before calling 18B4E. Other selector values take the
187AE path, which preserves 4000. Both paths set 8000.

Then 1990C rebuilds the channel as function 14. A second loop rebuilds all four
channels again. After the tested segment, each channel has:

- Function selector 14, host sequence 1, priority 0 and pending request 3.
- The 16-byte parameter template from ROM14B4A.
- Its interrupt disabled, flag 0020 set, flag 2000 cleared, flag 8000 set.
- Flag 4000 cleared only if its original selector was 11; otherwise preserved.

With original flags `F` and original selector `S`, the final flag word is:

```text
G = (F | 0x8020) & ~0x2000
if S == 11: G &= ~0x4000
```

All 16 combinations of selectors 11/14 across four channels are tested.
Other selector values are verified by the complete selector reader but are not
individually integrated through the recovery loops in this stage.

Following this segment with original 18BF0(channel, 3) clears 8000 and sets
priority 3. In the tested 11/14 combinations, the remaining high inhibit mask is:

```text
0                    when original selector was 11
original_flags&4000   when original selector was 14
```

Thus restoring priority is not universally equivalent to enabling bounded output
submission. Actual hardware may service a pending request once priority changes;
this harness does not run autonomous peripheral execution on a priority write.

## Complete routines

### 187AE — hold with request 3

The historical name `start_action` is preserved as an alias, with descriptive
name `Output_HoldChannelWithRequest3`. The original routine:

1. Saves priority and the status register; masks interrupts and sets flag 8000.
2. Sets priority 0 and executes the original delay helper 1552A with argument 30.
3. Writes word 5 at `FFFF00 + 16*channel` and zero at the next word.
4. Issues request 3, sets priority 3 and waits for acknowledgement.
5. Issues request 3 again, then restores the previous priority and status register.

With the explicit acknowledgement model, selected request bits end at zero.
No function selector, host sequence or interrupt-enable field is changed by
this routine. Old priority 0 is restored to 0 as well. Channels 6..9 and all
four initial priorities/request fields are tested. This is a software hold
sequence; electrical output behavior and physical actuator identity are unproven.

### 1990C — rebuild as function 14

`Output_RebuildChannelFunction14` sets priority 0, runs 1552A(30), selects
function 14 and copies the 16-byte template at ROM14B4A to channel parameter RAM.
It sets host sequence 1, submits request 3 and disables that channel's interrupt.
Its final flag operation is `(old & 0xDFFF) | 0x0020`: **2000 is cleared,
not 4000 or 8000**. At priority 0, the original wait helper returns with request
3 still pending, as established in the preceding stage.

### 186FE — read the peripheral function selector

The low channel byte selects a nibble at shift `4*(channel & 7)`. Channels 0..7
use long FFFE10, and 8..15 use long FFFE0C. The result is the unsigned nibble
0..15. Tests cover every selector on all 16 channels against four patterns in
unrelated fields, including dirty upper argument bits. All non-stack memory
remains unchanged.

## Two recovery loops, precisely bounded

Execution starts at 1BC7A with A3 supplied as FF8274, as initialized by the
preceding parent code. The loop covers channels 6..9 and calls the actual
selector reader, either hold routine, and 1990C. At 1BCCA, the second loop calls
1990C for channels 6..9 again. The test requires the exact rebuild call sequence:

```text
6, 7, 8, 9, 6, 7, 8, 9
```

The template copies overwrite the earlier hold-path parameter writes. The second
pass gives the same final modeled configuration but issues fresh requests;
**the test does not establish that this pass is redundant on real hardware**.

The segment stops before 1BCDC. The earlier channels 2..5 work and the later
channel 10/11/1 configuration and synchronization-state resets are outside this
execution scope. The parent is still named `UNKNOWN_FUN_01BC48`; its complete
purpose is not promoted to a definitive semantic name based on these loops.

Static metadata records callers in functions 1964E, 1A820, 1B3E6, 1B636, 1B7D6
and 1B9C8. The extracted references retain the concrete callsites, including
computed-call references. This is a navigation inventory, not proof of every
caller condition or a complete synchronization state machine.

## Hardware boundary and original delay

No function calls are replaced. The original busy-loop delay 1552A executes:
for argument 30, `30*375 - 3120 = 8130`, arithmetic right shift by 8 produces
31, and DBF executes 32 iterations. This proves the selected arithmetic and
execution path, not a delay in microseconds or milliseconds.

At original wait read 185C4, the harness clears only the selected request bits
in FFFE18. This models immediate acknowledgement, not TPU microcode, timing,
interrupt scheduling, pin behavior or actuator movement. There are 29,120 such
modeled acknowledgements in this test run. The previous stage separately checks
that removing acknowledgement leaves the original polling helper waiting.

## Verification

| Test group | Cases |
|---|---:|
| Complete 187AE hold | 768 |
| Complete 1990C rebuild | 512 |
| Complete 186FE selector read | 1,024 |
| Central two recovery loops | 2,048 |
| Original resume calls following those loops | 8,192 |
| **Total** | **12,544** |

All 107 instructions of the three complete routines and all 33 instructions of
the selected parent segment are reached. This measures instruction coverage,
not every possible input or branch-edge combination of the ECU as a whole.
Tests compare complete non-stack RAM/register space, saved registers, stack
balance, status-register capture/restoration and the loop's final D2/A2 values.
The final high-bit mask is additionally asserted after each resume call.

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
python tests/native_output_recovery.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-recovery-evidence.json --output research/mixture/native-output-recovery.json
python tools/build_output_recovery_annotations.py
```

Files: [instruction evidence](output-recovery-evidence.json),
[native result](native-output-recovery.json),
[coverage](output-recovery-instruction-coverage.json),
[preservation/reimport verification](project-output-recovery-verification.json).

The cumulative [Ghidra archive](../../materials/ghidra/Q28G_output_recovery_annotated.gzf)
adds nine notes and two function names, retaining their old aliases. Original
firmware and prior analysis are verified unchanged after separate import.
No ECU connection, firmware edit, flash or GitHub publication is involved.

Next: complete the parent prefix/tail, relate verified callers to the synchronization
state, and trace the input producer of D2 used by the FFFF1A reference writer.
