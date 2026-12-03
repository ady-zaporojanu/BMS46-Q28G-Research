# Q28G thermostat: controller phases, ICL615 fallback and cold-entry counter

Date: 2026-11-19. Exact unchanged Q28G image, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
This follows [equipment and scheduler research](equipment-scheduler.md).
Addresses are full-image offsets. No calibration, vehicle or ECU was changed.

The investigation was prompted by a community report about revision **7510883**:
changing a cooling-request speed threshold reportedly yielded approximately99 C,
whereas the original high-speed condition had yielded approximately87 C. That report
is an external observation, not a reproduced Q28G experiment. Its offset convention
and exact firmware still require a full-image comparison.

The reported offsets do have a concrete match in our existing material: the documented
Galletto partial layout starts at full offset `0x8010`. Therefore `01E2/01E4/01E6`
map exactly to `81F2/81F4/81F6`. The local partial and canonical full image have the
same six bytes `BA 03 90 07 FE 01` there: speed186, IAT144 (60 C), outlet254
(142.5 C), with their hysteresis bytes. This supports a partial/full offset explanation;
it does not establish that the sender's7510883 file is identical to Q28G. See the
[documented BIN/XDF layouts](../../materials/catalog/Q28G_START_HERE.md).

## 1. A request beginning at105 C selects a different controller phase

`1EC14` selects the initial controller mode only when none of mode bits3/4/5 in
`FF8555` is already set:

| Coolant input at entry | Original threshold | Selected mode |
| --- | --- | --- |
| raw <204 | `8257=204`, approximately105 C | Bits3+4: nonlinear proportional and integral terms |
| raw >=204 | same threshold | Bits5+2+1+0; save coolant as reference `FF8564`; reset three counters |

In the second phase, the reference term's two stock clamp endpoints are both-1000.
Together with the initial zero other terms, this produces **100% heater demand**.
This is not conditional on selecting the84.75 C versus99.75 C target: both equipment
states enter this phase in the tested eligible105 C start.

The complete original `1F0FA` task was executed, including its real lookup helpers,
request evaluation, target selection, phase management and demand arithmetic.
There are no substituted functions in these task tests. Six additional cases execute
the actual output routine for100 phases: asserted shadow-output phases equal demand.
The external MMIO location is a passive memory store, not an electrical simulation.

**114 C is not evidence of heater OFF.** Starting with raw coolant216 in the tested
eligible state selects the high-coolant target216 and also produces100% demand.
This is a counterexample to treating every occurrence of114 C as an unheated
cruise mode. It does not disprove a mechanical equilibrium temperature on a vehicle.

## 2. The hot-entry phase measures response before changing control mode

`1ECB8` implements staged state:

1. While bit2 is set, wait until coolant falls at least two raw counts from the
   saved reference, or elapsed counter `FF8568` exceeds60. Two counts correspond
   to1.5 C in the normal diagnostic temperature domain.
2. On later calls, increment measurement counter `FF8569`, saturating at255.
   Complete measurement when the temperature drop reaches
   `floor((reference-target)/2)`, or the measurement counter reaches255.
3. Derive duration `FF856A = min(255, floor(measurement * gain /4))`:
   gain10 at `8256` with detected A/C, gain6 at `8276` without it.
4. Run original lookup descriptor `823C`; initialize integral `FF8558` to
   `-10 * lookup_output(FF856D)`; clear measurement-pending bit0.
5. When elapsed counter reaches duration and measurement is complete, clear bit1.
   On the next task call, `1EC14` replaces reference-phase bit5 with bits3+4.

Elapsed time and measurement time are different counters. These units are **task
calls**, not established seconds. The equipment flag changes both the selected
target and this response-derived duration; it is not merely the A/C button state.

With coolant artificially held at raw204 (105 C), both equipment states show:

| Task call | Mode byte | Meaning |
| --- | --- | --- |
| 1–61 | `27` hex | Initial response wait |
| 62–316 | `23` hex | Measurement pending |
| 317 | `20` hex | Measurement timeout and duration complete |
| 318 onward | `18` hex | Proportional/integral mode |

Demand remains100% in this deliberately unresponsive-temperature scenario. It is
not a prediction of a vehicle's thermal response. A second injected decreasing-
temperature trajectory demonstrates earlier transitions and different durations
for the two targets; exact events are in [native results](transitions-native-results.json).

## 3. ICL615 carries two distinct inputs, plus conditional failure behavior

The actual receiver `33CFA` distinguishes:

- Message byte0.bit5 → cooling request `FF8554.bit4`.
- Message byte0.bit7 → live equipment signal `FF85D1.bit0`, which is separately
  latched into detected-equipment `FF9805.bit0` by the previously mapped path.

Consequently, a cooling request and detected A/C equipment are not interchangeable.
The byte0.bit5 mapping is not proof that pressing the dashboard A/C button alone
always creates this message bit.

When the descriptor's failure flag is set, the receiver clears that flag and may
apply fallback: fan-demand and ambient-temperature data are cleared, the live
equipment indication is cleared, and **if A/C was previously detected**, cooling
request bit4 is set. Without detected A/C, this branch does not clear a previously
set request bit4; it leaves it unchanged.

Fallback is conditional: when `FF885E` is zero, the DTC helper must return nonzero
for execution to continue; a zero return exits earlier. The tests explicitly vary
this return and the bypass byte. DTC storage and message transfer are substituted,
while the receiver's branches execute native instructions.

This gives a software explanation for an A/C-related cooling request even without
a current valid equipment message. It does not establish which physical wiring,
bus failure or driver action caused a particular vehicle observation.

## 4. Requests have release delays and precedence

Using the complete original task and retained previous-request state:

- Loss of the speed request holds activity for300 task calls.
- Loss of the external request holds it for60 task calls.
- Losing both together selects300 calls: the speed release assignment runs last.

The first release call already decrements the assigned count; activity clears on
call300 or60 respectively. Target retention during this interval means no currently
active request bit does not necessarily mean zero heater demand.

## 5. Cold inhibit has a state-dependent zero-counter wrap path

Low-IAT inhibition sets at raw71 or below (about5.25 C) and clears only above raw91
(about20.25 C). A fresh inhibited state blocks the ordinary high-speed request;
the high-coolant branch has separate precedence.

However, entering inhibition from an **already active** ordinary cooling request
follows a different path. Native execution reproduced the following without editing
the timer or firmware:

1. Start an eligible speed request with IAT raw100 and coolant raw204.
2. Decrease the injected IAT one raw count per task invocation down to72.
3. At raw71, the code retains active bit0, sets release bit7 and clears request bits.
   This branch does not initialize release counter `FF8570`, which is still zero.
4. `1F0B0` decrements the16-bit counter: **0 →65535**. It clears activity only on zero.
5. Holding these synthetic conditions produces65536 task calls before activity clears.

The test checks every decrement and the active flag over the entire bounded sequence.
This is a **reproduced software edge case**, not an established vehicle defect or
the explanation for the Discord temperature report. Other task inputs, output gates,
temperature changes and interruptions can alter the path on actual hardware.

## Evidence and limits

- [Native tests and event traces](transitions-native-results.json):68,858 cases/steps.
- [Reproducible test](../../tests/native_thermostat_transitions.py).
- [Byte-checked Ghidra export](transitions-code-evidence.json).
- [Annotation script](../../ghidra_scripts/ApplyThermostatTransitionFindings.java).
- [Updated Ghidra program](../../materials/ghidra/Q28G_thermal_transitions_annotated.gzf).
- [Preservation and fresh-import verification](transitions-project-verification.json).

```text
python tests/native_thermostat_transitions.py --rom CANONICAL.bin --output results.json
python tools/export_thermostat_transitions.py --rom CANONICAL.bin --evidence RAW_GHIDRA_EXPORT --output code-evidence.json
```

No physical85 C lower limit, air-flow explanation for99 versus87 C, or equivalence
to firmware7510883 is proven here. Target, demanded duty, actual electrical heating
and measured coolant temperature must be kept separate.
