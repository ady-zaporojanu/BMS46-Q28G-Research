# Q28G lambda readiness, permission and signal monitoring

2026-11-19. Canonical ROM SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All ROM addresses are full-read offsets; FF-prefixed addresses are RAM/registers.

This continues [the front lambda controller](front-lambda-controller.md).
The complete original `1D552..1D9CC` routine is now executed against an
independent RAM model. Its old name `run_Lambda1_test` understates its role:
it both monitors the signal and produces permission FF84F6.bit0 used by the
actual controller at 1D9CE. New name: `Lambda_UpdateReadinessAndPermission`.

## Verification

**24,960 passing cases**; all **309/309 instructions** of 1D552 and **18/18**
of helper19A94 reached. Coverage is across bounded tests, not all possible
states or physical operating conditions. The real17F0E filter and real19A94
channel helper execute. Only DTC helper254CE is substituted to capture its
three arguments and return zero. Actual fault storage/lifecycle is not tested.

Full non-stack RAM comparison, saved-register checks and balanced stack return
are performed for each complete permission/controller execution. Standalone
19A94 tests verify the exact output mask and lack of non-stack RAM writes.

- [Native results](native-lambda-permission.json)
- [Reproducible test](../../tests/native_lambda_permission.py)
- [Instruction coverage](permission-instruction-coverage.json)
- [Preservation/reimport verification](project-permission-verification.json)
- [Cumulative annotated program](../../materials/ghidra/Q28G_lambda_permission_annotated.gzf)

No ROM changes, ECU connection, coding, fault clearing or flash operation.

## Main state and permission

Byte **FF84F6** combines a signal-state high nibble and low status bits:

| Bits | Established behavior |
|---|---|
| 0 | Actual front-loop permission consumed by1D9CE |
| 1 | Set when bit2 is set and at least one of bits6/7 is set |
| 2 | Coolant readiness latch with hysteresis |
| 3 | Inhibition from specified fault masks, calibration gate or channel-stop mask |
| 4–7 | Signal-state nibble; ordinary states10,20,40,80 |

The final decision at1D998 is:

```text
permission = (byteFF84F7 == 0) && state.bit1 && !state.bit3
```

Permission is written to FF84F6.bit0 and mirrored into **wordFF852C.bit8**.
The other bits of the status word are preserved. It is insufficient to inspect
temperature, one state bit or an EDIABAS connection indicator alone.

Initialization at1D48A statically sets state10 and clears FF84F7. This
initialization link was inspected, not included in the new execution counts.

## Coolant hysteresis

The threshold byte is ROM9183 when FF8498.bit0 is set, otherwise ROM9182.
Both are117 in this Q28G. ROM9184=6 is the hysteresis difference.

- Coolant byteFF8316 **>117** sets readiness bit2.
- Coolant **<111** clears bit2.
- Values111 through117 inclusive retain its prior value.

Using the previously established coolant scale0.75*raw-48, the calibration
boundaries are39.75 °C and35.25 °C. Due to strict comparisons and byte steps,
raw118 (40.5 °C) first satisfies the upper condition; raw110 (34.5 °C) satisfies
the lower condition. These boundaries do not imply that the entire loop is
enabled, nor establish a universal warm-up threshold for other firmware.

## Signal-state sequence

The observed signal is the high byte of filtered wordFF851E, produced by1D9CE.
This routine also tracks its extrema atFF8525/FF8526 and smooths it into
wordFF8528 with ROM97AA=10 through real17F0E. That slower filtered high byte
is used by a separate plausibility monitor below.

| Starting high nibble | Condition | Result |
|---|---|---|
| 10 | signal<61 or signal>126 | Change to20; clear FF8505 |
| 20 | Pre-call FF8505>=10 | Change to40; FF8505 increments on every state20 call |
| 40 | 61<signal<126 | Change to80; clear FF8506 |
| 80 | signal<61 or signal>126 | Change to40 |
| 80 | signal within inclusive61..126 and pre-call FF8506>=250 | Change to10; FF8506 increments on this in-window path |

Thresholds come from9186,9185,9187,9188. Boundary inclusion differs between
the40 and80 paths. Counters are bytes and can wrap. A high nibble other than
the four listed values does not enter any of these transition branches, though
the final low-bit decision still runs. No physical timebase is assigned.

## Operating inhibition byte FF84F7

The routine starts with the existing byte, then applies these branches in order:

1. OR20 if `(FF8498.bit2 && byteFF8334>ROM917F=15)` or byteFF84A2!=0 or
   FF9804.bit0 or FF8926.bit2.
2. Otherwise OR80 if FF881E.bit2 or byteFF8531!=0 or FF8504.bit5.
3. Otherwise, if byteFF837C>byteFF8503, increment byteFF8511 until its pre-call
   value reaches ROM917E=15; then OR40. Before that threshold old inhibition
   bits remain unchanged.
4. Otherwise clear the upper three bits using AND1F and clear FF8511.

These are **prioritized, retained bits**, not three fresh booleans recomputed
independently every call. Lower bits0..4 of an existing FF84F7 are preserved
by this logic and still prevent permission because the final test requires
the entire byte to be zero. Their external writers are not resolved here.

If FF8736.bit1 is set, FF8531 is first replaced by ROM9318 (stock0), and that
trigger bit is cleared. A nonzero FF8531 is then decremented after inhibition
evaluation. Names and physical meaning of every upstream flag remain to be
confirmed; the addresses above are intentionally explicit.

## Fault masks and four channel flags

State.bit3 is set when any of these is true:

- `(longFF96A4 & 020000FF) != 0`.
- `(longFF96A8 & 1F81E000) != 0`.
- ROM85D4.bit2 is clear (not the stock setting).
- Helper19A94 returns nonzero.

Otherwise bit3 clears. The mask helper reads bit15 of four consecutive words
at **FF8280, FF8282, FF8284, FF8286**, mapping them to result bits6,7,8,9.
All16 combinations were checked, including the exact returned mask.
It is renamed `Lambda_CollectFourChannelStopBits`; no unverified actuator or
physical wiring identity is assigned to these four words.

## Separate signal-monitor qualification

FF8504.bit3 qualifies a plausibility monitor. It is distinct from FF84F6.bit3
(the permission inhibitor). Qualification requires:

- FF85E4.bit2 set.
- FF96AC.bit5 clear.
- FF96A4.bit18 clear and `(FF96A4 & 000600FF)==0`.
- `(FF96A8 & 1F87E000)==0`.
- Coolant raw>ROM9182+ROM9184, hence **>123**.

While qualified, wordFF850A counts to `ROM9181<<5 = 5024`. Only after its
pre-call value meets that threshold does byteFF8527 progress toward its own
condition: monitor bit3 is set only when the pre-call byte is **>ROM92C7=25**.
Failures clear the bit and both qualification counters.

Separately, an inhibition byte, rawFF8334<=ROM97AC=30, or rawFF837C<FF8603
clears byteFF8527 and wordFF8508 before qualification processing. Thus the
state of the first word counter alone does not establish that monitoring runs.
These are execution counts, not milliseconds or seconds.

## Internal diagnostic requests

The native test observed all four request argument combinations:
`254CE(19hex, 0/1/2/4, 1)`. These are internal request indices/types, not a new
claim that an arbitrary OBD P-code is present. They are separate from the
29hex mixture-limit requests analysed in the front controller.

In state10, existing monitor bitFF8504.bit3 plus wordFF97EE greater than
ROM931D<<8 (17920) can increment byteFF852A. At pre-call count>=ROM931E=250,
the routine sets FF8504.bit2, requests type4 and sets FF85EB.bit2.

When state.bit6 and monitor bit3 are set, slower filtered high byteFF8528 is
tested against ROM92C4=241 and ROM918D=4:

- Above241: at wordFF8508>=250 set FF8504.bit0 and request type1.
  Before250, increase that counter only if correctionFF8500<689Chex.
- Below4: at the same counter threshold set FF8504.bit1 and request type2.
  Before250, increase only if correctionFF8500>970Ahex.
- In inclusive4..241: clear wordFF8508 and apply **AND E8** to FF8504;
  request type0 only if FF9625.bit5 is set. Set FF85EB.bit2 on this path.

**AND E8 clears bits0,1,2,4 but preserves bit3 and bits5,6,7.** In assembly
the immediate is displayed as `#-0x18`; interpreting that as `~0x18` would
incorrectly clear the qualification bit. In-range recovery therefore does
not mean all monitor state or stored diagnostic information was erased.

## Coupled permission → controller examples

Three synthetic240-step sequences call the original1D552 then original1D9CE
each step. Both are checked against their models. This is an **explicit test
order**, not a recovered firmware task schedule (the routines have different
known scheduler callers108C2 and107FA).

- Warm-up with initial state40: permission remains off through raw117 and
  becomes enabled after raw118 once the other conditions are satisfied.
- FF84A2 asserted on steps60..99 sets inhibition20 and disables the controller;
  releasing it with the lower-priority clearing conditions satisfied allows
  permission again at step100.
- FF8280.bit15 asserted on steps60..99 sets state.bit3 and disables the
  controller; releasing it removes this inhibition and allows permission again.

The real controller receives those permission bits and takes its neutral-output
path while disabled. This establishes the software link without claiming an
actual warm-up drive, measured emissions, sensor voltage or engine behavior.

Reproduce with the existing Unicorn dependency available:

```powershell
python tests/native_lambda_permission.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-lambda-permission.json
```

## Follow-up

The six front parameter descriptors and one secondary phase path have since been executed: see [lambda-parameter-sources.md](lambda-parameter-sources.md) and its newer cumulative Ghidra program. The remaining-work paragraph below records this earlier stage.

## What remained at this stage

External origins of the inhibition/status bits; scheduled P/I/phase/delay
parameters; second-lambda correction; actual scheduler period; and persistent
adaptation storage/restoration remain separate. Warm-up, starting and transient
fuel-enrichment maps also remain outside this proof. No change is proposed to
the original monitoring or permission gates.
