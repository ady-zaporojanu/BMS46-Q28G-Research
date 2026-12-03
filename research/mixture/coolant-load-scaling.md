# Q28G coolant control temperature and diagnostic load units

This continues [RPM and signed-change scaling](rpm-signal-scaling.md). It traces the temperature axes of `A420/A444` through the original coolant handler and initializer, and establishes the diagnostic units of `FF837C` and `FF8372`. The full load producer `1CFE8` is included as static evidence, not presented as natively validated here.

Canonical ROM SHA-256: `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`. Firmware is unchanged; execution uses synthetic RAM, without ECU access.

## Diagnostic anchors and an important distinction

The full analog response builder `24830`, selector 3 / request `12 05 0B 03`, copies:

| Source RAM | Response bytes | BEST/2 job | Literal multiplier / offset | Literal unit |
|---|---|---|---|---|
| word `FF8314` | 5, 6, big-endian | `STATUS_MOTORTEMPERATUR` | `0.0029297`, `-48` | `Grad C` |
| byte `FF837C` | 9 | `STATUS_LAST` | `3.0`, `0` | `mg/AS/Zylinder` |
| word `FF8372` | 21, 22, big-endian | `STATUS_LL_LUFTBEDARF` | `0.2`, `0` | `kg/h` |

The local BMS46DS1 PRG hash is `fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990`. Parsed job instructions, conversion literals, result names and source hashes are in `coolant-load-evidence.json`. These definitions are inspected, not run in an EDIABAS VM. The firmware response-field mapping is tested over every 16-bit temperature and airflow value and every 8-bit load value.

**Diagnostic temperature comes from `FF8314`, not from control byte `FF8316`.** The latter follows filtering or substitution. A plausible diagnostic reading therefore does not alone prove the control path is using that same temperature.

The temperature multiplier literal is slightly different from the binary-friendly nominal value `0.75 / 256 = 0.0029296875`. Keep the literal when reproducing diagnostics. The maximum difference over an unsigned word is approximately **0.0008192 °C**. A nominal coarse control-byte axis is **`0.75 × byte − 48 °C`**, with truncation and substitution described below; do not claim exact identity with the diagnostic result.

## Word conversion table `150F2`

Real helper `15ABC` reads sensor-register data copied to `FF8312`, converts it through the canonical 13-point word table, and writes word `FF8314`:

```
X:  2624  3264  4160  5312  8704 14464 23552 48320 57664 60608 62656 63936 64704
Y: 65535 64584 60757 57344 50517 43691 36864 23211 16384 12971  9558  6144  2731
```

It clamps outside the endpoints. Inside a segment it rounds the absolute interpolation step with `width // 2` before division, then subtracts it for this decreasing table. No voltage or resistance calibration of physical sensor register `FFF3CC` is inferred. The original lookup executes in the tests; its zero-width guard cannot be reached by this strictly increasing canonical X table.

## Periodic handler `1786E`

Research name: `Coolant_UpdateFilteredOrSubstitute`, retaining alias `handler_Engine_Coolant_Temp`. Its 123 instructions are exercised with real lookup `15ABC` and real filter `17F0E`. Direct callers include periodic callback `10992` and initializer `17AD2`.

Each call copies unsigned sensor word `FFF3CC -> FF8312` and refreshes `FF8314` through the table. It computes `reference = max(0, (word FF831C >> 8) − 27)`, then evaluates these ordered conditions:

| Condition | Action |
|---|---|
| Sensor word `< 1920` | Request diagnostic arguments `(0x16, 2, 1)` |
| Sensor word `> 64960`, word `FF8256 < 45` | Force the substitution path without that diagnostic call |
| Sensor word `> 64960`, word `FF8256 >= 45` | Request `(0x16, 1, 1)` |
| Otherwise, converted word's high byte `< reference` | Request `(0x16, 8, 1)` |
| Otherwise, `FF9622.bit5` set | Request `(0x16, 0, 1)` |
| None of the above | Use the filtered path |

When a diagnostic call occurs, **its returned low byte** selects substitution if nonzero, filtering if zero. The native fixture substitutes `254CE`, checks all argument triples, and supplies both outcomes (including 256/257 to check low-byte behavior). Persistent diagnostic state and the production meaning of its return remain separate work. `FF8256` thresholds are retained as raw counter values, not asserted to be seconds.

### Substitution path

Let `backup = word FF831C >> 8`. If `backup >= 139`, use byte **207**; otherwise use `backup`. Store that byte in `FF8316`, write `FF830A = byte << 8`, and mark `FF8319 = 255`.

Byte 207 has nominal temperature **107.25 °C**. The early return **retains `FF8318`**, so substitution is not a reset of every temperature status flag. Diagnostic word `FF8314` still contains the latest table conversion rather than the substitute.

`FF8319 == 255` alone is not an unambiguous fault indicator: the normal filtered high byte can also be 255 in synthetic states. Interpret it together with the executed path and diagnostic state.

### Filtered path

Call the original word filter with target `FF8314`, previous state `FF830A`, and canonical coefficient `ROM[8583] = 5`. Store the filtered word in `FF830A`, and its truncated high byte in both `FF8316` and `FF8319`.

The tested filter formula for unsigned input words and byte coefficient is:

```
if weight == 0: keep previous
step = floor((target - previous) * weight / 256)
if step == 0 and target != previous: take one step toward target
result = word(previous + step)
```

The arithmetic shift floors negative products. With nonzero weight and a negative difference, the step is already at most -1; consequently the helper's explicit decrement fallback at `17F52/17F54` is unreachable for these word/byte argument types. The +1 fallback is reachable and prevents stalling on a small positive difference. The test includes all 256 coefficient bytes against endpoint/small-difference inputs, not only coefficient 5.

### High-temperature state byte `FF8318`

On the filtered path, set it to 1 when `FF8A40.bit0` is set, control byte `FF8316 > 230`, and either:

- word `FF8256 >= 15` and `FF84A2 == 0`; or
- byte `FF9806 > 230`.

Otherwise clear it if the enable bit is off or control byte `< 228`; retain it in the remaining cases. Nominal threshold labels are 124.5 °C for byte 230 and 123 °C for byte 228, but the actual comparisons are strictly `>` and `<`. This is a software state interpretation; its full downstream consumers are not newly established here.

## Initializer `17A10`

Research name: `Coolant_InitializeReferenceAndUpdate`, preserving alias `get_Engine_Coolant_Temp`. Direct callers include `106C0` and `26F7C`. The full 54-instruction routine executes its nested handler in the tests.

It first converts the sensor word and seeds `FF830A/FF8316` without filtering, then chooses reference word `FF831C`:

1. If `FF96A4.bit22` is clear and the sensor word is **strictly** between 1920 and 64960, use `min(converted high byte, 139) << 8`.
2. Otherwise, if bit21 is clear and other sensor word `FF831E` is strictly between 1280 and 64512, use `FF8322 << 8`.
3. Otherwise use canonical byte 65, shifted left eight bits (nominal 0.75 °C).

The second path compares `FF8322` against byte 139 at `17ABE`, but **there is no subsequent clamp or conditional branch**: the comparison result is discarded. Tests include values 138, 139 and 255. Do not add a cap to a model just because the first path has one.

It then calls the real periodic handler again and copies the resulting control byte into `FF831A`. Initializer validity uses strict endpoints, whereas the periodic fault tests use `<` / `>`; exact endpoint cases are tested separately.

## Temperature axes and load interpretations

The previous raw-only overrun curves now have nominal temperature axes:

| Descriptor | Input | Raw axis | Nominal °C axis |
|---|---|---|---|
| `A420` | `FF8316` | 24, 80, 104, 171 | -30, 12, 30, 80.25 |
| `A444` | `FF8316` | 64, 78, 98, 171 | 0, 10.5, 25.5, 80.25 |

These are **control-temperature** axes, potentially filtered or substituted. This does not establish time units for the delay output of `A444`.

`FF837C` is the directly serialized diagnostic load byte with factor **3 mg per intake stroke per cylinder** (`mg/AS/Zylinder`). That provides unit context for consumer comparisons against this byte. For example, the `A40E` output values 11,13,17,18 correspond nominally to 33,39,51,54 in that unit; the `A468` outputs 176,176,142,125 to 528,528,426,375. These are load boundaries, not AFR targets or fuel quantities.

For `FF8374`, static `1CFE8` evidence links it to word `FF8372`, whose diagnostic definition is in kg/h. On the ordinary path at `1D1BE..1D1E4`, byte `FF8374 = min(255, (word FF8372 + 8) >> 4)`, giving a nominal unsaturated step of **3.2 kg/h**. The fallback at `1D2A0..1D2AC` truncates to a byte without that saturation, and earlier code also reuses overlapping storage. Therefore the `A47A` raw input points 26 and 102 have conditional nominal labels 83.2 and 326.4 kg/h on the ordinary path; **the complete load producer and a global all-path scale are not yet validated**. This narrows the former unknown weighted signal to an airflow-related value, not a standalone time counter.

## Reproduction and remaining scope

**PASS: 221,344 cases.** Both main routines reach all instructions (123/123 and 54/54). The real filter reaches 33/35 and word lookup 44/45; the three excluded instructions and their arithmetic/table preconditions are explained above. Overall reachability is 254/257 across these four functions, not a claim of exhaustive paths or hardware coverage.

```powershell
python tests/native_coolant_signals.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/coolant-load-evidence.json --output research/mixture/native-coolant-signals.json
```

Use the existing Unicorn dependency on `PYTHONPATH`. Exact counts, reached instructions and the three excluded helper instructions are recorded in `native-coolant-signals.json`. Producer tests compare whole non-stack RAM, preserved registers and diagnostic-call arguments; standalone filter checks compare its word result. Analog-response checks compare the three fields and response length. The M68020-compatible fixture is not a CPU32 peripheral or analog sensor simulator.

Artifacts: `tools/extract_coolant_load_evidence.py`, `coolant-load-evidence.json`, `tests/native_coolant_signals.py`, `native-coolant-signals.json`, `project-coolant-signals-verification.json`, and cumulative `materials/ghidra/Q28G_coolant_signals_annotated.gzf`.

Follow-up now available: [airflow accumulation and complete load producer](airload-producer.md), including filtered and replacement paths, exact packing, arithmetic exclusions and division preconditions. The static-only statements above describe this earlier checkpoint. Temperature-state consumers, real sampling time, diagnostic persistence, physical sensor behavior and on-vehicle tuning validation remain outside this stage.
