# Q28G SAP input sources, filtering and comparison boundaries

2026-11-20. Unchanged canonical `01119700F000Q28G` only, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

This follows the [integrated controller/monitor sessions](q28g-controller-sessions.md).
It connects selected original input producers to the actual SAP consumers and
reconciles remaining operands with previously verified producer/diagnostic evidence.
**31,256 bounded producer-consumer cases pass**, with no substituted callees.
Inputs are synthetic; TPU completion is modeled and output ports are passive memory.

## Input inventory and evidence boundaries

| SAP operand | Established source | Interpretation and qualification |
|---|---|---|
| `FF830A`, `FF8316` | Coolant routine `1786E`, word lookup `150F2`, filter `17F0E` | Control temperature word/high byte, potentially substituted; nominal word × 0.75/256 − 48 °C, byte × 0.75 − 48 °C |
| `FF8322` | Intake routine `17BB0`, word lookup `15166`, filter `17F0E` | Filtered/substituted intake control temperature, nominal byte × 0.75 − 48 °C |
| `FF832C` | `17C92` copies two input high bytes; `17D42` filters their maximum | Combined voltage-related byte; not identical to diagnostic battery byte `FF832A` |
| `FF8334` | Normal `1A44A` or fallback `1A5FE` speed producer | Rounded coarse speed; nominal 40 rpm/bin, distinct from diagnostic word × 0.15625 rpm |
| `FF837C` | Load selection in `1CFE8` | Measured/filtered/replacement load; diagnostic scale 3 mg per intake stroke per cylinder |
| `FF8372`, `FF8374` | Flow paths in `1CFE8` | Word diagnostic scale 0.2 kg/h; coarse byte normally rounded in 3.2 kg/h bins, but replacement path can truncate/wrap |
| `FF851E` | Front-lambda routine `1D9CE` | Filtered signal from `low16(FFF2D8 << 6)`; not an established AFR or voltage scale |
| `FF8654` | Learned correction clamp, selected path `2CF1E..2CF64` | Correction-related word, not elapsed time; full physical pressure/altitude interpretation remains open |
| `FF8254`, `FF8922`, `FF8934` | Elapsed task, valve phase, system-test controller | Different counters with different update conditions; not interchangeable durations |

The first four selected producer families plus lambda filtering execute in the
new integration tests. Load/flow and learned-correction relationships above are
cross-reconciled from earlier evidence, not rerun as complete integrated producers
in this stage. Relevant reports:
[coolant and diagnostic units](../mixture/coolant-load-scaling.md),
[intake and throttle](../mixture/intake-throttle-signals.md),
[RPM packing](../mixture/rpm-signal-scaling.md),
[load producer](../mixture/airload-producer.md),
[lambda producer](../mixture/front-lambda-controller.md),
[correction-word input](integration-analysis.md).

## Voltage gate: 169 accepted, 170 first blocked value

The comparison at `2BAA6`, and the equivalent normal start/runtime/re-entry
checks, is against byte **169** (`A9`), with unsigned continuation at or below it.
Therefore normal start and re-entry permit `FF832C <= 169`; an active normal
session shuts down when it becomes `>= 170`. Earlier prose describing a
"ceiling of 170" was ambiguous and has been corrected.

The data path is:

```text
17C92:
    FF832A = word[FFF3D2] >> 8
    FF832B = word[FFF3C6] >> 8
17D42:
    target = max(FF832A, FF832B) << 8
    FF8310 = original_word_filter(target, old FF8310, 48)
    FF832C = FF8310 >> 8
```

Initializer `17D98` instead seeds the word and byte directly from the maximum.
The low input bytes do not affect these source copies. History matters for the
periodic filtered path; a newly changed input high byte need not immediately
change the decision in the same way as initialization.

Only `FF832A` has the inspected `STATUS_UBATT` scale `0.0948 V/raw unit`.
That does not establish the second channel's divider or calibrate the combined
gate physically. This report intentionally does not label 170 as a verified
vehicle-voltage threshold. The system-test branch bypasses these normal-mode
checks; the new normal-mode cases do not override the earlier session findings.

## Temperature gates use control values

The monitor requires:

- `FF8316 > 89`: first eligible control byte 90, nominal **19.5 °C**.
- `FF8322 > 51`: first eligible control byte 52, nominal **−9 °C**.

Both differ from the unfiltered diagnostic words (`FF8314`, `FF8320`) when
filtering or substitution is active. Valid-input integrations execute the real
sensor tables and filters, compare their outputs to the independent integer
model, then execute `2D142` and check whether settling advances or is blocked.
No fault-return or substitution path is selected in these new tests. Those
producer paths retain their earlier, separately documented test boundaries.

SAP initialization curves using `FF830A` or `FF8316` consequently have control
temperature axes, not guaranteed instantaneous displayed sensor temperatures.
This clarifies the axes; it does not establish seconds for their count outputs.

## RPM: bin labels versus exact software boundaries

The two documented producers pack diagnostic word `w` as:

```text
coarse = (w + 128) >> 8     if w < 65408
coarse = w >> 8            otherwise
diagnostic_rpm = w * 0.15625
```

The new tests run the actual fallback producer for capture inputs 0..8191,
followed by the SAP controller. The earlier producer study separately covers
normal production and the full wrapped 16-bit fallback range. Enumerating the
word-to-bin relationship gives these exact comparison boundaries:

| Comparison | Diagnostic-word boundary | Equivalent diagnostic RPM |
|---|---:|---:|
| Normal start rejects `FF8334 >= 145` | First rejected word 36992 | 5780 |
| Runtime shuts down for `FF8334 > 145` | First rejected word 37248 | 5820 |
| Re-entry requires `FF8334 + 5 < 145` | First rejected word 35712 | 5580 |
| Normal monitor requires `10 < FF8334 < 28` | Accepted words 2688..7039 | 420..1099.84375 |

These are conditional software relationships at producer outputs, not measured
physical intervention speeds. Multiplying a coarse limit by 40 supplies a bin
label, which differs from its first accepted/rejected diagnostic-word boundary.
The monitor's normal RPM/load gates are bypassed in the qualified system-test path.

## Lambda filtering and sample qualification

`1D9CE` updates `FF851E` with weight 84 even when front-loop permission is clear.
The new tests run that whole original routine in this inactive-loop context for
all 1024 low-range sensor values and seven prior filter states, then run SAP's
monitor with settling count 20:

- Filtered high byte 82..102 inclusive prevents sample acceptance.
- Outside that window, an otherwise eligible call increments total samples.
- Only high byte below 80 increments qualifying samples.

Consequently bytes 80 and 81 can be accepted but nonqualifying. The result
depends on the filtered value, not simply the current register sample. This is
not an oxygen-voltage conversion, AFR target, or active closed-loop engine test.

## Load and airflow comparisons, reconciled with prior evidence

For load `FF837C`, start requires byte below 196; runtime rejects above 196;
re-entry requires byte plus 26 below 196. Nominal diagnostic equivalents are
start below 588, runtime above 588, and re-entry below 510 mg per intake stroke
per cylinder. The normal monitor accepts bytes 31..82, or 93..246 in that unit.

For coarse airflow `FF8374`, normal-path conversion is
`min(255, (word FF8372 + 8) >> 4)`. Thus start `<50` corresponds to word at most
791 (158.2 kg/h), runtime `>50` starts at word 808 (161.6 kg/h), and re-entry
`byte+5<50` permits word at most 711 (142.2 kg/h), **on this conversion path**.
The replacement path can truncate/wrap rather than saturate; these must not be
declared unconditional all-path physical thresholds.

The monitor compares the full airflow word against `FF8956`. Canonical monitor
reset sets that threshold to 4000 through the constant `99E2` table, giving a
strict `<800 kg/h` diagnostic-scale boundary while that value is retained.
It is not a time or pressure threshold.

## Scheduling evidence and limits

Static callback `1096E` calls coolant, intake, the two battery routines and the
voltage filter before `2B9B6` at `10A6A`. It also runs many intervening functions.
Monitor `2D142` belongs to a separate callback `10B60`.

This stage executes selected sequences directly, not the whole callback. In
particular, battery diagnostic routine `17CB4` is inspected but not inserted
between the tested copy and filter. No claim is made about its fault persistence,
all intervening state changes, interrupt interleavings or real-time freshness.

## Validation and artifact

| Group | Cases |
|---|---:|
| Filtered voltage → start / active / re-entry | 4096 each |
| Initialized voltage → start | 512 |
| Coolant producer → monitor | 1560 |
| Intake producer → monitor | 1536 |
| Lambda filter → monitor | 7168 |
| Fallback RPM producer → start | 8192 |
| **Total** | **31,256** |

The complete voltage copy/filter/initializer bodies reach 9/9, 28/28 and 29/29
instructions. Other bodies intentionally exercise selected paths; all missing
addresses are retained in [coverage](q28g-input-links-coverage.json).
[Native results](q28g-input-links-native.json) include the exact bin boundaries;
[instruction evidence](q28g-input-links-evidence.json) hashes the prior unit sources.

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
python tools/extract_sap_input_links.py --snapshot '<ExportPrivateEvidence output>' --output research/secondary-air/q28g-input-links-evidence.json
python tests/native_sap_input_links.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/secondary-air/q28g-input-links-evidence.json --output research/secondary-air/q28g-input-links-native.json
python tools/build_sap_input_annotations.py
```

The [cumulative Ghidra program](../../materials/ghidra/Q28G_SAP_input_links_annotated.gzf)
adds nine comments, with prior names and all earlier analysis retained. See
[preservation and fresh-import verification](q28g-input-links-project-verification.json).
No firmware edits, ECU operations or publication were performed. The next major
boundary remains actual scheduler/counter integration and the unresolved
fuel-ramp cap trajectory, followed by physical measurement where required.
