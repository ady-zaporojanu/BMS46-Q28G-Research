# Q28G permanent SAP-disable candidates: dependency audit

Date: 2026-11-19. Canonical Q28G SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

## Result

There is a persistent calibration gate affecting secondary air, but **it is shared
with the post-catalyst lambda heater**. A separate maximum-duration calibration
suppresses normal cold-initialized operation in the tested states but **does not
block every activation route**. A monitor enable changes diagnosis, not pump control.
No exclusive, complete, validated permanent SAP-off setting is established here.

A later [code-level prototype](off-prototype.md) closes the tested activation
routes without changing this shared configuration. It is emulator-only; this
does not turn any of the calibration-only candidates below into a valid solution.

| Candidate | Confirmed result | Counterexample / collateral effect |
| --- | --- | --- |
| `0x85D4.bit4`, stock set | Gates automatic SAP and system-test entry | Also gates rear lambda-heater command and monitoring; direct SAP actuator callbacks remain available |
| Maximum-duration curve `0x98DA` | Supplies runtime bound `FF891E` from coolant word `FF830A` | Zero suppresses tested normal activation, but error-state recovery, system test and diagnostic Start can still issue pump-on |
| Diagnostic enable `0x85D7`, stock1 | Read by secondary-air monitor `0x2D142` | Zero does not stop automatic pump activation in the native counterexample |
| `0xAA15` / `0xAA16` | Availability gates in diagnostic callbacks | Not a proven automatic-operation disable; these are not assumed dedicated global SAP switches |

## Shared feature gate: concrete collateral effect

All known direct references to ROM byte`0x85D4` were inspected from the saved
Ghidra export. Direct tests of bit4 occur at:

- `0x25070`: secondary-air system-test entry.
- `0x282BA`: output-monitoring branch containing DTC calls0x31/0x32.
- `0x2858E`: monitoring branch containing DTC0x35.
- `0x2A1DA`: **post-catalyst lambda-heater diagnostic callback**.
- `0x2BA04`, `0x2BAF6`: SAP reason selection and normal-handler gate.

The identity of`0x2A1D4` is independently tied to BMS46DS1
`STEUERN_LS_HEIZUNG_HK`, selector`0x1F`, via table record`0x150B4`.
With permission flag`FF87E7.bit0` set, stock callback accepts command255 and writes
3120 to`FFF434`. Clearing the shared feature bit makes it return1 and leave that
output untouched. This was executed on both images in the offline fixture.

The two raw-byte telemetry readers and other-bit readers of`0x85D4` do not make
it an SAP-only byte. Indirect accesses outside the current reference export have
not been exhaustively proven absent.

## Maximum-duration curve: promising normal-operation control, not all-path disable

Descriptor`0x98DA` has input`FF830A`, output`FF891E`, eight unsigned-word points.
Axis occupies`0x98E4..0x98F3`; values occupy`0x98F4..0x9903`.
Initializer`0x2C118` evaluates it. The neighboring curve`0x9904` supplies`FF8924`,
which acts as a start-delay boundary in the normal handler.

In memory-only experiments, all-zero maximum-duration values produce`FF891E=0`.
Normal start requires elapsed counter`FF8254` above its start-delay boundary, while
the timeout path rejects elapsed values above`FF891E`. Cold-initialized boundary
tests across278 coolant inputs therefore issue no pump-on command.

However, the actual handler has other paths:

1. With`FF96A8` mask`0x20000` or`0x40000` and the one-shot latch initially clear,
   the first handler call issues **[off,on]**, the next issues **[off]**, even with
   zero maximum duration. `FF8927.bit0` records this one-shot path. The exact
   physical duration and error identity have not been independently measured here.
2. Requested system test (`FF892A` and`FF8929`) enters a separate activation branch.
3. Direct diagnostic pump Start (`0x2C29E`) does not consult that duration curve.

Thus it would be incorrect to describe the zero-duration curve as “the pump can
never run again.” Nor do these tests establish readiness completion or absence
of diagnostic faults after a calibration change.

## Monitor switch is not an actuation switch

The existing v1.09 XDF already labels`0x85D7` as **SAI Diagnostic Enable**. Native
references at`0x2D16A`,`0x2D35C`,`0x2D560` support that monitoring role. A synthetic
image with only that byte zero still commands the pump on in the same normal-start
state as stock. Hiding or bypassing a diagnostic result and stopping the pump are
different effects; the former does not establish the latter.

## Reproduce

- [Native comparison results](configuration-native-results.json):1,805 cases,
  including explicit failed-candidate counterexamples.
- [Byte-matched dependency and diagnostic evidence](configuration-evidence.json).
- [Test source](../../tests/native_secondary_air_configuration.py).

```sh
python tests/native_secondary_air_configuration.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/sap-configuration-results.json
```

Synthetic alternatives exist only in emulator memory. The low-level TPU command
is intercepted to record requested values; no hardware is emulated or activated.
The initializer, interpolation and handler code execute unmodified. All original
files remain unchanged. No modified BIN, patch, checksum adjustment, ECU write or
GitHub publication was produced by this audit.

Remaining work for an all-path conclusion: account for diagnostic overrides,
the one-shot error-state branch, monitor/readiness dependencies, all lower-level
output writers and complete reset/operating-state transitions. Existing evidence
supports the distinctions above, not a ready-to-flash permanent-disable recipe.
