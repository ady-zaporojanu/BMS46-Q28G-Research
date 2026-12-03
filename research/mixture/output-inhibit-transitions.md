# Q28G output inhibit transitions and peripheral acknowledgement

This follows [channel masks and reference writers](output-flags-and-reference.md).
The high flag bits **4000 and 8000 have separate producers and clear paths**.
Four complete transition routines now run as original instructions, including
their real peripheral helpers. Request completion is an explicit hardware model,
not a replacement function return or a claim that TPU microcode is emulated.

Canonical ROM SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
ROM bytes remain unchanged. No ECU connection or write is involved.

## Established transitions

Flags are words at `FF8274 + 2*channel`; channels 6..9 correspond to
`FF8280/82/84/86`. All addresses below are hexadecimal.

| Routine | Verified effect | Important distinction |
|---|---|---|
| 18B4E | Set 8000 after a request/priority/wait sequence | Preserve 4000 and other flag bits |
| 18BF0 | Set supplied priority, clear 8000 | Does not clear 4000 or await a request |
| 1989C | Initialize channels 6..9, set 4000 | Preserve an existing 8000; leave request 2 pending at priority 0 |
| 19BC0 | Transition one channel selected by pending bitmap FF8298 | Selected channel ends with both C000 bits set |
| 1BC96, single instruction | Clear 4000 | Parent recovery branch is not fully tested |

### Hold sequence, 18B4E

The channel is taken from the low argument byte. A zero parameter word at
`FFFF06 + 16*channel` is replaced by 100. With nonzero mode low byte, that
parameter is copied to `FFFF04 + 16*channel`; otherwise that phase word is zeroed.
The original sequence calls 18530 with request 2, 1863A with priority 3,
185A8 to wait, and 1863A with priority 0. It then sets flag 8000. The captured
status register is restored through scratch word FF8232.

“Hold” describes the software sequence. Actual electrical output and physical
shutdown behavior require hardware validation. This function does not establish
that an injector, cylinder or other actuator has physically stopped.

### Restore priority, 18BF0

This routine passes the low priority byte to 1863A, then clears 8000 only.
For example, flags C000 become 4000, which still blocks bounded submission at
1A250. Priority values 0..3 are tested. The helper clears a two-bit field but
does not mask the replacement argument to two bits, so larger values are outside
the verified input domain.

### Pending transition, 19BC0

The low-byte logical index 0..3 selects ROM[14B7E + index] + 6; the canonical
table is identity. If that channel's bit is absent from FF8298, the low return
byte is 1 and no non-stack state changes. Otherwise:

1. Clear the channel bit in FF8298.
2. Run 18B4E(channel, 1), then set 4000.
3. Select peripheral function 11 and copy the 16 bytes at ROM14B5A to
   `FFFF00 + 16*channel`. This overwrites the earlier parameter/phase values.
4. Set host sequence 0, issue request 2, and disable the selected interrupt.
5. If the entire FF8298 word is now zero, set channel 1 priority to 3.
6. Return low byte 0.

The request remains pending at priority 0. Channel flags end as old flags OR C000.
The complete 1989C initializer performs steps 3–4 for all four channels after
setting priority 0 and ORing 4000; it does not itself set 8000.

## Peripheral model boundary

Real original helper instructions manipulate these fields:

| Helper | Register/field |
|---|---|
| 18530, request | Long FFFE18, two bits per channel |
| 185A8, wait | Read FFFE1C priority and poll FFFE18 request |
| 185D2, host sequence | Long FFFE14, two bits per channel |
| 1863A, priority | Long FFFE1C, two bits per channel |
| 186A2, function | Nibble in FFFE10 for channels 0..7; FFFE0C for 8..15 |
| 18766, interrupt disable | Clear channel bit in word FFFE0A |

When an existing request is pending at priority 0, 18530 temporarily enables
priority 1 to await it, then restores priority 0. After submitting a new request,
it calls 185A8 again. **185A8 returns immediately if priority is zero**, even if
the request is pending; otherwise it loops until the selected request bits clear.
There is no timeout inside this helper.

The native harness clears only the selected pending request bits immediately
before the original read at 185C4. No helper call is stubbed or skipped. This
models completion, not latency, interrupt scheduling or TPU microcode. Unrelated
request fields and all non-stack memory are checked for preservation.

Two negative controls disable that completion model. With priority 3 and request
2, channels 6 and 9 remain in the original loop after a budget of 2,000
instructions, with request bits still pending. The instruction budget belongs
to the test harness; it is not a firmware timeout.

## Recovery boundary

All 65,536 input flag words are checked for the single ANDI instruction at 1BC96:
only 4000 clears. Static context at 1BC90 checks whether 186FE returned selector
11; the following call at 1BCA0 invokes 18B4E(channel, 1), which sets 8000.
Thus this branch cannot simply be labeled “output fully enabled”. Full parent
1BC48 control flow, scheduling and synchronization recovery remain unverified.

## Reproducible validation

| Native/model group | Cases |
|---|---:|
| Complete 18B4E | 1,536 |
| Complete 18BF0 | 64 |
| Complete 19BC0 | 12,288 |
| Complete 1989C | 256 |
| Single clear-4000 instruction | 65,536 |
| **Total** | **79,680** |

The two negative controls are additional and excluded from this total. All
160 instructions of the four transition bodies are reached. These are bounded
test combinations, not exhaustive coverage of the complete ECU state space.
The harness checks non-stack memory, preserved registers, return byte where
defined, status-register restoration, balanced returns and unchanged ROM.

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
python tests/native_output_inhibit.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/output-inhibit-evidence.json --output research/mixture/native-output-inhibit.json
python tools/build_output_inhibit_annotations.py
```

Evidence: [extracted instructions](output-inhibit-evidence.json),
[native result](native-output-inhibit.json),
[instruction coverage](output-inhibit-instruction-coverage.json),
[cumulative archive verification](project-output-inhibit-verification.json).

The cumulative archive is
[Q28G_output_inhibit_annotated.gzf](../../materials/ghidra/Q28G_output_inhibit_annotated.gzf).
It adds ten notes and three descriptive function names with old aliases retained.
Prior analysis and canonical ROM are checked again after a fresh archive import.

Remaining work: full synchronization/recovery callers, other producers and
consumers of the channel state, source of D2 in the FFFF1A writer, and physical
phase/time units. This stage does not add tuning values or a flash-ready patch.

## Follow-up

[Central recovery loops](output-recovery-loops.md) now execute the original selector/hold/rebuild dependencies and both channel loops, extending the single-instruction4000-clear check. The complete parent prefix/tail and callers remain outside native validation.
