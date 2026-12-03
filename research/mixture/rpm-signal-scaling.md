# Q28G engine-speed axes and signed speed-change signal

Subsequent stage: [coolant control and diagnostic load units](coolant-load-scaling.md) resolves the `FF8316` temperature path and identifies diagnostic scaling for `FF837C/FF8372`. The remaining-work statements below describe this earlier checkpoint; complete airflow/load-producer validation remains open.

This follows [the overrun threshold and ASC report](overrun-calibration-asc.md). It establishes the diagnostic scale and the producer-side quantization of `FF8334`, and the origin of `FF8358/FF8359`. It does not establish the remaining coolant/load axes or an elapsed-time derivative.

Canonical unchanged ROM SHA-256: `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`. All execution is offline with synthetic RAM. No calibration edit or ECU access.

## Diagnostic anchor: word `FF8338`

The original analog response builder `24830`, for request selector 3, reads word `FF8338` at `24864` and writes it big-endian into response bytes 3 and 4. The complete builder is tested for every 16-bit input. Its unrelated `1E8F6` query is replaced by a zero return; no physical transport is tested.

The local BMS46DS1 BEST/2 definition (`PRG SHA-256 fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990`) contains:

- `STATUS_MOTORDREHZAHL`, request `12 05 0B 03`;
- response index 3 at bytecode `EBC0`, shifted left eight bits, plus response index 4 at `EC03`;
- multiplier literal `0.15625` at `ECAF`, multiplication at `ECBC`, zero offset at `ECC0`;
- result `STAT_MOTORDREHZAHL_WERT` at `ED26` and unit `1/min` at `ED75`.

Thus **diagnostic RPM = unsigned word `FF8338` × 0.15625**. This is supported by inspected BEST/2 bytecode and execution of the firmware response builder, not an executed EDIABAS VM or a tachometer measurement. The evidence JSON includes the full parsed job and hashes of its local source files.

## Normal producer `1A44A`

The 131-instruction function, previously named `handle_Engine_RPM`, now has the research name `EngineSpeed_UpdateFilteredAndDelta`; its old name remains an alias. Direct call sites include `10B84` and `1B5C4`.

It reads the real helper `11842`, which simply returns long `FF822C`. No helper is replaced in either RPM producer test. The timestamp source upstream of that RAM and the physical capture hardware are outside the fixture.

Let `i = (2 × byte[FF8346] + 6) mod 8`. Add unsigned words at `FF8348 + 2i` and `FF8348 + 2((i+7) mod 8)`:

- Sum at most 65535: clear word `FF8276.bit1` and use the sum as the period input.
- Sum greater than 65535: set that bit. If `FF833A.bit7` is set and `FF833B.bit7` clear, use `(timestamp − old FF82D0) × 1000` with 32-bit wrapping. Otherwise use unsigned word `FFFFFC × 240`.
- Save the current timestamp into `FF82D0`.

For period at most `0xB72` (2930), the new raw speed word is 65535. Otherwise it is the low word of unsigned `0x0B6EE000 / period`, truncated toward zero. The fixture checks arithmetic and wrap; it does not infer a physical timer frequency.

The filter uses the previous **unfiltered** word `FF835A`: if that word is zero, use the new word directly; otherwise average the two with integer floor. Store the new unfiltered word in `FF835A` and the filtered word in `FF835C` and `FF8338`. This is a two-sample average on this path, not recursion through the previous filtered output. A separate low-speed condition can set `FF84A2 = 16` when it was zero; the tests include that side effect without assigning a new physical state name.

## Coarse packing and nominal 40-rpm units

Both `1A44A` and `1A5FE` pack an unsigned speed word `w` identically:

```
if w < 65408 (0xFF80):
    word FF8336 = (w + 32) >> 6
    byte FF8334 = (w + 128) >> 8
else:
    word FF8336 = w >> 6
    byte FF8334 = w >> 8
```

The upper branch avoids wrapping the coarse byte from 255 to zero near the top. Since 256 word units correspond to 40 rpm, **the nominal unit of byte `FF8334` is 40 rpm**, rounded to the nearest coarse bin below the upper guard. Multiplying it by 40 is not exactly equal to the diagnostic reading.

The three `FF8334` curve axes from the previous stage can now be interpreted:

| Descriptor | Raw axis | Nominal RPM axis |
|---|---|---|
| `A40E` | 25, 63, 100, 125 | 1000, 2520, 4000, 5000 |
| `A456` | 30, 50, 75, 125 | 1200, 2000, 3000, 5000 |
| `A468` | 25, 100, 133, 156 | 1000, 4000, 5320, 6240 |

This establishes those **input axes**, not the physical units of their output values.

For the previous `FF84EA` selection, the raw `FF8334 >= threshold` comparison first becomes true at the following speed-word values, assuming these producer outputs and the other consumer conditions:

| Raw threshold | Nominal RPM | First word | Diagnostic RPM at first comparison |
|---:|---:|---:|---:|
| 100 | 4000 | 25472 | 3980 |
| 140 | 5600 | 35712 | 5580 |
| 157 | 6280 | 40064 | 6260 |

These are quantization boundaries of a software comparison, **not measured physical intervention speeds**. The consumer's other branches, capture dynamics and hardware actions still matter.

## Signed change feeding `A432`

After calculating the new filtered word, `1A44A` computes:

```
d = clamp((new_filtered >> 2) - (previous_FF835C >> 2), -254, 255)
if d >= 0:
    FF8358 = d
    FF8359 = 1
else:
    FF8358 = -d - 1
    FF8359 = 255
```

The two words are each truncated **before subtraction**. The negative magnitude is offset by one: `d = -1` produces magnitude 0 with sign 255; `d = -254` produces magnitude 253. It is not an ordinary absolute value. The zero-difference case has sign 1.

The earlier overrun consumer only adds the `A432 -> FF84DD` contribution when `FF8359 == 255`. That therefore selects the decreasing-speed case from this producer. In that branch, raw axis values `10,16,32,56` correspond to signed quarter-word differences `-11,-17,-33,-57`, respectively. One quarter-word bin nominally represents 0.625 rpm, but separate truncation and saturation must be retained. **No rpm/s unit is established**: a verified elapsed time between samples is still missing, and there are multiple callers.

## Fallback producer `1A5FE`

The 56-instruction function, previously `calculate_Engine_RPM`, is now `EngineSpeed_UpdateFromFallbackCapture` with its original alias preserved. Direct callers include `10C62` and `1AB2E`.

If word `FF8276.bit5` is clear, it leaves RAM unchanged. Otherwise:

- Bit2 set: new speed word zero.
- Bit2 clear: multiply word `FFFFFC` by eight **with 16-bit wrap**. If the result is at most 97, use 65535; otherwise use integer `0x619000 / result`.
- Write `FF835A`, `FF8338` and the same packed `FF8336/FF8334` outputs.
- Set all eight capture-ring words at `FF8348` to 65535.

This routine does not refresh `FF8358`, `FF8359` or `FF835C`. They can retain an earlier value on this path. All 65,536 counter inputs are tested, including the shift wrap.

## Other writes and scope of the relationship

The listed direct writers are not an exhaustive alias analysis. A reset block at `1B8F8..1B916` clears `FF8336`, `FF8334`, `FF8338`, `FF8358`, `FF835A` and `FF835C`; it does not clear `FF8359` in those instructions. Earlier interrupt-oriented code also touches overlapping storage: `B32` writes a long at `FF8332`, while `B46/B54` increment the bytes of `FF8338`. Their active context is not established here. Consequently, the packing relationship is proved **at the outputs of the two tested producers**, not as an unconditional invariant at every firmware address or time.

## Validation and artifacts

**PASS: 204,776 cases; all 187 producer instructions reached (131/131 and 56/56).** The native test compares whole non-stack RAM and preserved registers for both producers. It exercises the full 16-bit normal-period and fallback-counter grids, missing/zero-state branches, both period alternatives, timestamp wrap, signed-change boundaries and 8,000 deterministic random ring/filter states. It separately tests the full analog response builder for all 65,536 speed words. Exact counts and instruction coverage are in `native-rpm-signals.json`.

```powershell
python tests/native_rpm_signals.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/rpm-signal-evidence.json --output research/mixture/native-rpm-signals.json
```

Use the same Unicorn dependency on `PYTHONPATH` as the other native tests. The M68020-compatible fixture is not a complete CPU32/peripheral emulator. Instruction reachability is not exhaustive path coverage.

- `tools/extract_rpm_evidence.py`: extracts and byte-checks the local instruction evidence; records BEST/2 source hashes.
- `rpm-signal-evidence.json`: portable evidence for the diagnostic conversion and producer code.
- `tests/native_rpm_signals.py` / `native-rpm-signals.json`: independent model and original instruction execution.
- `project-rpm-signals-verification.json`: cumulative preservation and fresh GZF reimport check.
- `materials/ghidra/Q28G_rpm_signals_annotated.gzf`: cumulative annotations; unchanged firmware.

Next work: coolant `FF8316`, weighted/load signals `FF8374/FF837C`, actual capture timing and overlapping-write contexts. No flash-ready XDF follows from this stage alone.
