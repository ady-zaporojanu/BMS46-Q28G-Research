# Q28G load parameters, stopped-sensor check and mapped load estimate

This continues [the complete airflow/load producer](airload-producer.md).
The eight calibration sources feeding that calculation are now traced into
their original refresh routine `1D388`. A separate stopped-engine plausibility
check is identified at `1D3E8`. The inherited name `handle_Lambda2` at `1CF5C`
is refined to describe the mapped-load estimate that its code actually computes.

Exact target: **01119700F000Q28G**, canonical 262,144-byte image, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Firmware is unchanged; all execution is offline with synthetic RAM.

## Eight parameter sources in execution order

`1D388` executes every row below unconditionally, using the real byte curve
helper `15A42`, word curve helper `15ABC` or bilinear byte helper `1557E`.
All helpers clamp at the table endpoints and interpolate between ascending axes;
the exact integer rounding is checked against a separate model. Complete tables,
addresses and original instruction bytes are in `airload-parameters-evidence.json`.

| Descriptor | Inputs | Output | Meaning established in the caller chain |
|---|---|---|---|
| `9048` | byte `FF8322` | byte `FF8391` | Gain for the mapped estimate in `1CF5C`; all values 128 |
| `8FCE` | bytes `FF8322`, `FF8378` | byte `FF8392` | Gain on the averaged airflow sample; 126–132 |
| `910E` | byte `FF8322` | byte `FF8393` | Gain applied to coarse speed before correction table `9058`; 113–144 |
| `8F94` | word `FF8336` | word `FF838C` | Normal load-filter coefficient; 344–441 |
| `8F62` | word `FF8336` | word `FF838E` | Alternative load-filter coefficient; 164–543 |
| `912C` | bytes `FF8334`, `FF848E` | byte `FF8394` | Replacement-load lookup used when fault flags select it |
| `9036` | byte `FF8316` | byte `FF8395` | Load replacement selected by nonzero `FF84A2` |
| `8FB8` | byte `FF8334` | byte `FF8396` | Filtered-load cap; every value is 255 |

This is a **refresh routine**, not proof of all power-on initialization. Its
direct call at `10CF8` belongs to task body `10C26`, which also calls the tested
speed producer `1A5FE` earlier. The complete task and its timing are not executed
here. Earlier code below `0x1800` uses overlapping RAM for other purposes, so an
address alone is insufficient to infer a runtime calibration parameter in every
firmware context.

### Filter curves and RPM axes

The previous RPM producer evidence establishes `FF8336` as a rounded packed
word with nominal **10 rpm per unit**, conditional on those producer outputs.
It is distinct from byte `FF8334`, whose nominal step is **40 rpm**.

| Curve | Nominal RPM axis | Raw filter weights |
|---|---|---|
| `8F94` | 500, 900, 1700, 2200, 3000, 4800 | 344, 365, 350, 374, 377, 441 |
| `8F62` | 400, 480, 600, 720, 960, 1280, 1600, 1880, 2200, 2600 | 543, 430, 331, 331, 331, 351, 336, 287, 233, 164 |

The consumer chooses `FF838E` when `FF8498.bit0` is set, otherwise `FF838C`.
Its word filter uses a denominator of 4096. These are numerical filter weights,
not durations: without the invocation interval, no millisecond time constant is
established. The canonical weights also narrow the arbitrary-word overflow
examples documented in the preceding stage; normal curve outputs stay far below
the extreme synthetic weights used to test the generic helper.

### Gains, feedback and replacement values

The divisor in `1CFE8` is 128 for both gain stages. Thus `8FCE` supplies a gain
between 126/128 and 132/128, and `910E` between 113/128 and 144/128. This does not
make the input axis `FF8322` a verified temperature or assign it a physical unit.

`8FCE` depends on **previous filtered/reconstructed airflow byte `FF8378`**.
This establishes a feedback link from the earlier load calculation into a later
parameter refresh. It is not an instantaneous algebraic self-consistency solve.
`FF8378` can wrap or be retained on some paths, as documented in the preceding
stage; a single global monotonic kg/h axis would misdescribe those cases.

`8FB8` is constant 255, despite having six speed breakpoints. The consumer
therefore caps the filtered load word at **4080** after a refresh. Its packed
load byte can reach 255, reported by the diagnostic scale as **765 mg/AS/Zylinder**.
That is an air-load boundary, not fuel mass, an AFR target or a tuning recommendation.

`9036` uses the previously established filtered/substituted control-temperature
byte `FF8316`. Its raw points 25,38,74,114 have nominal temperature labels
**-29.25, -19.5, 7.5, 37.5 °C**. Outputs 118,106,75,56 feed the selected load byte,
corresponding to nominal **354,318,225,168 mg/AS/Zylinder** under the diagnostic
conversion. Do not interpret the branch selector `FF84A2` as a fully decoded
operating mode solely from this lookup.

`912C` has speed points 20,30,50,80,110,150, nominally
**800,1200,2000,3200,4400,6000 rpm**. Its other raw axis is
3,13,41,51,64,92,194,253 at `FF848E`. This byte has a direct writer at `18524`
inside `182C8`; that routine carries an inherited throttle-related name.
The complete producer, fallback behavior and angle/percentage conversion remain
unverified in this stage. In particular, do not label it accelerator-pedal
percentage based on the inherited name alone.

## Stopped-engine sensor plausibility: `1D3E8`

Direct call `10A88`, inside task `1096E`. The routine acts only when:

- speed word `FF8338 == 0`;
- diagnostic guard `FF83A0.bit2` is clear;
- configuration word `FF8276.bit12` is clear.

It sets bit2 while checking raw sensor word `FF836E`:

| Test | Internal request to `254CE` |
|---|---|
| sensor `<2240` (ROM `912A`) | `(0x14, 2, 1)` |
| sensor `>63680` (ROM `9128`) | `(0x14, 1, 1)` |
| within inclusive endpoints and `FF9620.bit5` set | `(0x14, 0, 1)` |
| within inclusive endpoints without that bit | No request |

It then clears bit2. A skipped check leaves flags untouched. These are **raw
sensor thresholds**, unlike the averaged/converted thresholds 10 and 3300 in
the running producer. No electrical units or externally displayed DTC number
are inferred from the internal request arguments. The diagnostic persistence
function is substituted in tests: arguments and temporary guard bit are checked,
but storage, debouncing and side effects inside `254CE` are outside this stage.

## Correcting the inherited `handle_Lambda2` label

`1CF5C` first runs table `8FF0` using `FF8334` and `FF848E`, writing byte
`FF8379`. The table has six speed points and seven points on the other raw axis.
It then computes:

```text
if FF96A4.bit19 or FF96A8.bit1:
    FF8385 = FF837C
    FF8386 = FF837C                 # bypass smoothing
else:
    FF8385 = min(255, (FF8379 * FF8391 + 64) >> 7)
    FF8386 = filter_17E66(FF8385, previous FF8386, ROM[8FB6])
```

Canonical table `9048` writes gain 128, so after that refresh the ordinary
multiply/divide is unity. Canonical filter weight `8FB6` is 10.
`17E66` uses the low signed word of `(target-old)*weight +128`, arithmetic shift
by eight, and a minimum one-count step when rounding would stall unequal values.
Both positive and negative one-count paths are exercised. Weight zero holds.
Other generic weights are not newly validated by this test.

The name **`AirLoad_UpdateMappedEstimate`** describes this observed computation;
`handle_Lambda2` remains an alias for compatibility. There is no direct lambda
sensor input, AFR target or lambda integrator update in this function body.
That does not exclude downstream mixture effects. Units of `FF8385/FF8386`
are not independently proven merely because their fallback copies diagnostic
load `FF837C`. Direct call `10856` belongs to task `107DE`.

## Verification and reproducibility

**PASS: 335,233 cases**: 204,088 in the parameter/stopped-sensor/coupled-consumer
suite and 131,145 in the mapped-estimate/filter suite. The three selected bodies
reach **93/93 instructions**, and byte filter `17E66` reaches **36/36**.
The shared lookup helpers reach 44/45 (`15A42`), 44/45 (`15ABC`) and 148/150
(`1557E`). The four missing instructions (`15A86`, `15B06`, `1567A`, `156C4`)
substitute a width of one when an interpolation segment has width zero.
All canonical axes used here are strictly increasing, so those fallback
instructions are excluded by the table data. No edited/duplicate-axis tables
were introduced merely to increase coverage. Aggregate reachability is 365/369;
it is not exhaustive branch, joint-state or hardware coverage.

`tests/native_airload_parameters.py` checks whole non-stack RAM and preserved
registers for the loader, stopped-sensor routine and 2,048 sequential calls into
the original complete load consumer. All eight native lookups execute. It covers
all 65,536 byte-input pairs for both 2D tables, all 65,536 word-speed inputs,
all 65,536 stopped-sensor inputs, independent random inputs and gate boundaries.
Those grids do not exhaust every joint input combination or asynchronous state.

`tests/native_load_estimate.py` separately executes the complete mapped estimate
and its real lookup/filter, including every raw lookup pair, every target/old
pair for canonical filter weight 10, fallback combinations and zero-weight hold.
It has **no substituted calls**.

```powershell
python tools/extract_airload_parameters.py --snapshot <airload-stage-snapshot> --output research/mixture/airload-parameters-evidence.json
python tests/native_airload_parameters.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/airload-parameters-evidence.json --load-evidence research/mixture/airload-evidence.json --output research/mixture/native-airload-parameters.json
python tests/native_load_estimate.py --snapshot <airload-stage-snapshot> --output research/mixture/native-load-estimate.json
```

Use the existing Unicorn dependency on `PYTHONPATH`. Exact results and instruction
coverage are recorded in the two native JSON reports. The fixture executes the
M68020-compatible instruction subset, not analog sensors or CPU32 peripherals.
Archive preservation is recorded in `project-airload-parameters-verification.json`.

Remaining work: complete producer `182C8` for `FF848E`, control signal `FF8322`,
the meaning of operating flags at their sources, actual refresh/sample timing,
and downstream consumers of the mapped estimate. No BIN edits or flash validation
are included in this research stage.

Follow-up now available: [intake-air control temperature and complete throttle processing](intake-throttle-signals.md). It resolves the nominal `FF8322` control-temperature representation and the producer of `FF848E`, including its separate diagnostic-byte conversion. Earlier raw-unit limitations above describe this checkpoint; physical throttle angle and hardware calibration remain unverified.
