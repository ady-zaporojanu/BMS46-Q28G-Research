# Q28G channel events, shared recovery and SAP

Date: 2026-11-20. Exact canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All execution is offline, on unchanged original instructions and real callees.
No ECU access or firmware edits.

## Result and scope

The two remaining direct callers examined here, `1B9C8` and `1964E`, now
execute through complete shared recovery `1BC48` and SAP reset `1B8D4`.
The suite passes **3,826 cases / 3,834 top-level calls**, plus real nested calls.
All 163 instructions of `1B9C8` and all 58 of `1964E` are reached. This is
instruction coverage across selected synthetic states, not proof of every
history, physical event or complete SAP behavior.

The important distinction is between a local channel correction and a shared
recovery. Only the latter reaches SAP cleanup in these tests. Cleanup clears
the SAP accumulator at `FF891C`, restores factor `FF8928` to 128 and clears
phase bits 0–6 at `FF8926`; elapsed `FF8254` remains 3098 in the sentinel state.

## Channel 1 event dispatch: 1B9C8

`1B9C8` snapshots `FFFF14` into D4 once. Its high byte selects the event;
the routine pushes that byte into the five-byte history `FF82C4..FF82C8`
and sets `FF88CB=255`. The raw event codes below are not assigned physical
fault names without further TPU/electrical evidence.

Let `local_flags` mean `FF835E.bit4=0` and `FF835E.bit7=1`.

| Raw high byte | Condition | Action |
|---|---|---|
| `81` | Always | Full recovery; saturating counter `82CA` |
| `82` | `84A2!=0` and `local_flags` | Skip full recovery |
| `82` | Otherwise | Full recovery, then actual `set_DTC(0x24,8,1)` |
| `83` | `84A2==0` | Skip phase comparison and recovery |
| `83` | `84A2!=0`, phase outside accepted interval | Full recovery, then actual `set_DTC(0x24,8,1)` |
| `83` | `84A2!=0`, phase inside interval | No full recovery |
| `84` | `local_flags`, regardless of `84A2` | Local correction and channel request |
| `84` | Otherwise | Full recovery |
| Other byte | Any tested baseline state | History/marker updates only; no full recovery or DTC post |

Events `82/83` set `FF8276.bit4` and saturate counters `82CB/82CC`.
Event `84` saturates `82CD`. For events `82/83/84`, an additional counter
`9846/9844/9845` increments only if raw speed `8334>20`, incoming startup
state `84A2==0`, and that counter is below 255. This increment also sets
`82D9=255`; an already saturated counter leaves `82D9` unchanged.
These tests do not assign km/h units to raw `8334`.

The event grid covers all 256 raw status bytes at baseline and 1,152
combinations of the four recognized events, startup state, flag combinations,
speed boundaries, counters 0/254/255 and initial pending-IRQ state.

### Event 83 phase interval

The original code computes:

```text
r = low_byte(FFFF18) modulo 30
channel = ROM[14B36] + 2 = 5
q = high_byte(word[FFFF04 + channel*16]) = high_byte(FFFF54)
accepted = (q - 2 <= r <= q + 3)
```

The two comparisons use long arithmetic. The interval is inclusive and does
not wrap at 0 or 30. In particular a reference of 0 accepts remainders 0–3;
the lower margin is negative rather than wrapping to a large unsigned byte.
The suite tests all 256 input phase bytes against references
0, 1, 2, 10, 27, 29, 30 and 255: 2,048 cases. These are raw phase/count values,
not a newly established mechanical-angle scale.

### Event 84 local correction

The local path preserves both parameter high bytes and writes:

```text
FFFF18.low = 59
FFFF1A.low = 59 if old FFFF1A.low <= 60 else 119
18530(channel=1, request=1)
```

Thirty-six cases test the 60/61 boundary, other low-byte extremes, three
high-byte patterns and two startup states. The real request helper runs.
SAP sentinels remain unchanged because this path does not call `1BC48`.

### Pending-IRQ check and captured versus live status

`18792(1)` reads pending bit 1 at `FFFE20`. If the first read is clear,
the event routine clears the live high byte of `FFFF14` and checks again.
If the second read is set, it writes the captured word OR `8100`.

An explicitly modeled arrival sets that pending bit at `1BA04`, between the
two reads. Captured `025A` then produces live `835A`, but dispatch/history
still use captured event `02`, so event `83` is not executed in that call.
This test changes a hardware-input register deliberately; it does not replace
a callee or claim a real interrupt was delivered. A no-arrival control and
the static initial-pending grid cover the other read outcomes.

### Actual outer dispatch and fault qualification

Seven nonzero/non-one event values execute through complete outer routine
`10DBC`, which calls `1B9C8` at `10E42`. A five-event `82` sequence replenishes
the input event register for each event, then runs the actual dispatcher,
recovery and `set_DTC(0x24,8,1)` bodies. Published `96A8.bit4` becomes set
on the fifth evaluation in this state. Recovery occurs on each event;
fault qualification is not a prerequisite for this recovery path.

This complements the [earlier CH0 result](q28g-fault-recovery.md), where the
newly published fault can itself qualify a later recovery decision. Neither
test establishes the complete real interrupt sequence or an external P-code.

## Channels 2–5: 1964E

For input channel `c` in 2–5, the handler uses word `FF8274+2*c`:

- Nonzero low 15 bits with high bit clear calls actual `187AE`, which sets
  the high bit and programs the channel.
- Only bit `8000` set calls actual `1884C` with period `FF829A`, clears that
  high bit and programs the divided period. With input 1000 the tested
  channel parameter becomes 500.
- Bit `0020` calls actual `18766`, disabling the selected IRQ-enable bit
  in `FFFE0A`.

The test distinguishes these direct call sites from helpers invoked later
inside full recovery, which may touch other channels.

Next the real `11842` reads the 32-bit system ticks at `FF822C`. Recovery is:

```text
previous = long[FF829C + 4*(c-2)]
now = original_11842()
if now == previous and FF833B.bit7 == 0:
    original_1BC48()  # includes SAP reset 1B8D4
long[FF829C + 4*(c-2)] = now
```

It is **equality of sampled ticks**, not a demonstrated long inactivity
timeout. The sampled value is stored after recovery as well. A 320-case
grid covers all four channels, eight channel words, five old/current tick
pairs including `FFFFFFFF`, and both bit-7 gate states. Four two-call
sequences demonstrate a changed timestamp followed by an equal timestamp:
only the second call recovers.

## Known shared-recovery callers

All six statically resolved direct callers now have selected executable
evidence across the cumulative research:

| Caller | Evidence |
|---|---|
| `1964E` | This report: equal sampled ticks with gate clear |
| `1A820` | [Fault publication and CH0 recovery](q28g-fault-recovery.md) |
| `1B3E6` | [Watchdog reload / channel modes](q28g-watchdog-reload.md) |
| `1B636` | [Countdown expiry and full recovery](q28g-reset-dispatch.md) |
| `1B7D6` | [Priority-dependent dispatch](q28g-reset-dispatch.md) |
| `1B9C8` | This report: channel-1 event conditions |

This closes the two previously untested direct-caller links. It does not
exclude unresolved computed references or prove every branch of every caller.

## Coverage and remaining work

| Routine | Instructions reached / total in this suite |
|---|---:|
| Event handler `1B9C8` | 163 / 163 |
| CH2–5 handler `1964E` | 58 / 58 |
| Outer channel-1 dispatch `10DBC` | 12 / 42 |
| IRQ-pending reader `18792` | 11 / 11 |
| IRQ-disable helper `18766` | 8 / 8 |
| Channel setup `187AE` | 46 / 46 |
| Channel restore `1884C` | 47 / 47 |
| Tick reader `11842` | 2 / 2 |
| Shared recovery `1BC48` | 54 / 60 |
| SAP reset `1B8D4` | 55 / 55 |

The harness uses M68020 execution, aliased RAM/register memory and explicit
TPU-request acknowledgement at `185C4`. Physical CPU32/TPU behavior, output
polarity and timing remain unverified. Next useful work is the normal `10DBC`
capture/scheduler path, its status-1 branch, and full `10C26/10D8A` callback
progression. Broader DTC history and arbitrary interleavings remain open.

Artifacts: [native results](q28g-channel-events-native.json),
[original instruction evidence](q28g-channel-events-evidence.json),
[coverage](q28g-channel-events-coverage.json),
[preservation/reimport verification](q28g-channel-events-project-verification.json),
[cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_channel_events_annotated.gzf).
Seven new cumulative comments; no function renames or firmware modifications.

Reproduce from the repository root with Unicorn installed and a private
`ExportPrivateEvidence.java` export of the preceding cumulative project:

```powershell
python -X utf8 tests/native_sap_channel_events.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <prior-private-export> --output research/secondary-air/q28g-channel-events-native.json
python -X utf8 tools/build_sap_channel_annotations.py
```
