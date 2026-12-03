# Q28G shared recovery watchdog: producers and SAP consequences

Exact canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Date: 2026-11-20. Offline execution, unchanged firmware, no ECU access.

This extends [reset dispatch](q28g-reset-dispatch.md) with the producers of
`FF8360`, `FF82D8` and selected transitions of `FF833B`. These are **shared
channel/recovery states**, not SAP-specific activation or duration settings.
Their connection to SAP is the completed `1BC48 -> 1B8D4` recovery chain.

## Fixed entry reload and the request flag

The initial path in complete CH0 handler `1A820` requires:

- `FF96A8.bit4 = 1`;
- `FF833B.bit7 = 0`;
- `FF980C.bit7 = 1`;
- the high byte of `FFF3D2`, read by original `17C92`, is **strictly greater
  than ROM `85C3 = 63`**. This comparison is in raw units, not 63 volts.

At `1A87E` it sets `833B.bit7` and `980D.bit7`, processes channel records6–9,
and calls full recovery `1BC48`. **After recovery returns**, `1A8C4` loads
`8360 = 120`. CH0 then calls `1B3E6`, whose first timestamp stage retains120.
The 20-case grid covers the raw voltage boundary and request/permission gates;
the seven integrated sessions include expiry on watchdog call121 with no refresh.

A second static path sets the same flags at `1A976` and reloads120 at `1A9BC`,
also after recovery. Its additional checks involve count8344, channel1 priority,
8276/833B, voltage,980C and96A8. **It is not dynamically covered here.** **Follow-up correction:** [fault-recovery analysis](q28g-fault-recovery.md) now
executes this path. The synchronous set_DTC child at1A924 changes96A8 before
the later check. An external interrupt is not required for the demonstrated
case; the preceding inference based on stable inputs missed this child effect.

For an existing bit7 state, CH0 also has an exit: if96A8.bit4 is clear and all
four words at `FF8280/82/84/86` have bit15 set, it clears the entire833B byte
at `1AA26` and calls recovery. All16 record masks with request bit4 clear/set
are executed in32 cases. This path does not set bit7 again.

## Dynamic reload at1B610–1B61C

Original `1B3E6` runs from its entry to return, with its original callees.
The state progresses through timestamp and capture stages:

1. If833B.bit5 is clear, set it, clear8276.bit6, clearFFFF08 and save the
   original system-tick reader11842 result to8366. **No reload occurs here.**
2. If bit5 is set but bit4 is clear, set bit4 and compute
   `P = ((current_tick - saved_tick) * 250) mod 2^32`; update saved_tick.
3. Otherwise form `C = (FFFF08 << 16) | FFFF0A` and compute
   `P = (C * 2) mod 2^32`; clearFFFF08.

Both period paths storeP at8362. At the common reload tail:

```text
FF8360 = ((P >> 11) + 4) & 0xFF
```

The addition/store are **byte-width, wrapping rather than saturating**. Native
tests cover every reload-byte result and adjacent capture boundaries, timestamp
wrap and32-bit multiply wrap. For exampleC=258048 producesP=516096 and reload0.
This is a synthetic arithmetic edge, not proof of a physically valid capture.

For `P > 0x1FFFF`, if833B.bit6 is already set, the routine first invokes recovery
and clears833B, then still executes the common reload tail. Without bit6 it
reaches the reload without that recovery. Thus a freshly written8360 byte does
not, on its own, prove that its watchdog branch remains enabled.

Other verified branches include:

- At entry, `(FFFF18 & 0xFF00) >= 0x1E00`,833B.bit6 set and84A2 zero cause
  `833B = 1` followed by recovery; this branch does not refresh8360.
- FFFF12 within inclusive56–60 sets833B.bit1 and clears8344; outside it clears
  bit1. This is a raw channel qualification window, without a physical unit claim.
- After actual speed producer1A44A, coarse speed8334 below7, negative byte8359
  and startup state84A2 zero select recovery and a whole-byte833B clear, then
  the common reload. Tests use the original producer, not substituted outputs.

All157 instructions of1B3E6 were reached across the suite. This does not prove
every path combination or every sensor/interrupt history.

## Fallback watchdog82D8

Actual channel1 setup `1B6C8` loads `FF82D8 = 255` at `1B7C8`, but also sets
8276 bits0–7. In particular bit6 inhibits the fallback watchdog. A watchdog
call immediately after setup therefore **does not decrement255**.

The integrated test then invokes actual dispatcher1B7D6 with its qualifying
state andFFFF13=0. The dispatcher clears bit6 and calls actual1B8B2; only then
does fallback countdown run. With no refresh, recovery occurs on the256th
enabled watchdog invocation. These are invocation counts, not milliseconds.

## Refresh versus expiry

Seven sessions execute producers and watchdog together:

| Producer/input | Reload | Watchdog calls to recovery, without refresh |
|---|---:|---:|
| Capture0 or1023 | 4 | 5 |
| Capture1024 | 5 | 6 |
| Capture65535 | 67 | 68 |
| Initial CH0 qualifying entry | 120 | 121 |
| CH1 setup followed by dispatcher release | 255 | 256 |

The seventh session runs300 producer/watchdog pairs. Repeated capture1024
refreshes8360 to5 before each tick; each tick leaves4, with no recovery. This
establishes ordering dependence within the chosen software sequence. It does
not establish interrupt frequency or the real engine's capture trajectory.

## Same RAM addresses in the low-ROM code

The static reference inventory also finds:

- `00822`: a **word** clear at82D8 in low-ROM periodic-scheduler initialization;
- `0096A`: a **word** increment there when low-ROM counter82D4 wraps its low10bits;
- `00CA0`: a8360 byte store from a buffer/message field in low-ROM protocol code.

These functions belong to the separate low-ROM startup/protocol graph rooted
at000400; they have different uses of the same RAM. They are recorded as
references, not injected as application watchdog reloads. The previously
verified application bulk RAM clear also covers these bytes. An explicit
reference list is not proof that every possible indirect or wide write is known.

## Validation and remaining boundaries

**1,745 cases PASS;2,807 top-level native invocations**, plus actual nested
callees. No call stubs. Coverage includes1B3E6 **157/157**, watchdog1B636
**38/38**, voltage reader17C92 **9/9**, tick reader11842 **2/2**; CH0
**84/310**, channel1 setup **53/63**, recovery **54/60** in this suite. The
preceding suite separately covers full recovery/setup instructions.

M68020 software execution with synthetic RAM and peripheral registers, not a
physical CPU32/TPU. Only selected request bits are acknowledged at185C4. No
full interrupt scheduling, elapsed physical time, pump response or engine tests.
No claim that a SAP ramp cap is physically reachable or globally excluded.

Next: reconcile96A8/980C and the second CH0 entry with actual event/interrupt
producers; integrate the remaining1BC48 callers and full10C26/10D8A callbacks.

Artifacts: [native results](q28g-watchdog-reload-native.json),
[instructions and references](q28g-watchdog-reload-evidence.json),
[coverage](q28g-watchdog-reload-coverage.json),
[Ghidra preservation/reimport verification](q28g-watchdog-reload-project-verification.json),
[cumulative archive](../../materials/ghidra/Q28G_SAP_watchdog_reload_annotated.gzf).
Seven comments appended; no renames or ROM changes.

Reproduce from repository root with Unicorn installed:

```powershell
python -X utf8 tests/native_sap_watchdog_reload.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <prior-private-export> --output research/secondary-air/q28g-watchdog-reload-native.json
python -X utf8 tools/build_sap_reload_annotations.py
```
