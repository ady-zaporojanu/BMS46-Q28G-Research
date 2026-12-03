# Q28G overrun calibration sources and ASC inhibit

Subsequent stage: [RPM scale and signed-change producers](rpm-signal-scaling.md) establishes the nominal input scale of the three `FF8334` curves and the encoding of `FF8358/FF8359`. Raw-only statements below describe this earlier checkpoint; the other physical axes remain open.

This continues [the overrun-trigger analysis](overrun-trigger.md). It identifies seven raw calibration curves, the selective initializer, the runtime engine-speed-limit selector, and the ASC receive/intervention paths that produce or clear `FF8594.bit5`.

Scope: unchanged canonical Q28G ROM, SHA-256 `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`. Native instruction tests use synthetic RAM and explicit packet/diagnostic boundaries. There is no ECU connection, CAN transmission, calibration edit or physical injector test.

## Seven curves loaded by `1CD5E`

The original routine calls the real one-dimensional lookup `15A42` seven times. The catalog below uses **full-ROM offsets and raw bytes**; physical axes and tuning units are not newly established.

| Descriptor | Input RAM | Output RAM | Raw axis | Raw values | Role in the verified consumer |
|---|---|---|---|---|---|
| `A40E` | `FF8334` | `FF84DE` | 25, 63, 100, 125 | 11, 13, 17, 18 | Load-side entry boundary; exit uses this plus 15, capped at 255 |
| `A420` | `FF8316` | `FF84DC` | 24, 80, 104, 171 | 100, 45, 40, 28 | Base of the lower overrun threshold |
| `A432` | `FF8358` | `FF84DD` | 10, 16, 32, 56 | 0, 3, 7, 15 | Conditional addition when `FF8359 == 255` |
| `A444` | `FF8316` | `FF84DF` | 64, 78, 98, 171 | 9, 8, 6, 5 | Entry delay copied to `FF84E6` by the trigger producer |
| `A456` | `FF8334` | `FF84E2` | 30, 50, 75, 125 | 9, 24, 27, 16 | Subtracted from `FF8422`, with zero clamp, into `FF84F2` |
| `A47A` | `FF8374` | `FF84E4` | 26, 102 | 98, 98 | Constant canonical value used by the vehicle-speed branch for `FF84EF` |
| `A468` | `FF8334` | `FF84E3` | 25, 100, 133, 156 | 176, 176, 142, 125 | Load qualification in the intermediate VMAX band |

The loader computes `FF84F2 = max(0, FF8422 - FF84E2)` after the fifth lookup. It does not directly change the overrun-active flag or perform a fuel calculation. All seven lookups are executed on every invocation. Its direct call site is `10CC8` in the currently named `calculate_engine`; this stage does not infer a fixed wall-clock period for that caller.

These curves are **state thresholds and delays**, not seven AFR/fuel-quantity maps. Outputs `FF84E0/FF84E1`, found in neighboring descriptors, are outside this loader and remain a separate consumer follow-up. The earlier ten-entry lambda catalog is unchanged; the new seven descriptors and exact value offsets are carried in `native-overrun-sources.json`.

## Selective initialization at `1CDCC`

The five-instruction initializer writes `FF84E8 = 64`, `FF84EA = ROM[A3AD] = 157`, clears only bit5 of `FF84ED`, and writes `FF84F5 = 150`. Its direct caller is `init_Vehicle` at `1070E`.

It does not itself clear the whole trigger/state block or `FF84E5.bit7`. Five complete RAM-fill patterns were tested, verifying that unrelated non-stack bytes remain unchanged. This says nothing about RAM clearing performed by the surrounding startup code.

## Runtime threshold selection at `1CDF0`

The selector has both a monitoring section and a final priority selection. It is called at `109BC` in callback `1096E`, before the secondary-lambda routines in that callback.

The monitoring section qualifies only when raw `FF8334 > 113`, `FF84E5.bit2` is clear, and raw `FF837C > 95` (constants `A488/A48B`). If qualified:

- With speed byte `FF832D < 10`, clear `FF84F4`, increment `FF84F3` while below 70, otherwise request diagnostic arguments `(0x1F, 8, 1)`.
- With speed byte `>= 10`, clear `FF84F3`, increment `FF84F4` while below 70, otherwise request `(0x1F, 0, 1)` only when `FF962B.bit5` is set.
- If qualification fails, clear both counters. The byte 70 is a branch counter threshold, not an established duration.

The final limit output `FF84EA` is selected independently of those counters:

| Priority | Condition | Raw result |
|---|---|---:|
| 1 | `FF96A8.bit3` and word `FF8276.bit0` | 100 |
| 2 | Otherwise `FF96A4.bit31` | `A3B0 = 140` |
| 3 | Otherwise | `A3AD = 157` |

These raw values feed the engine-speed comparison already verified in `1C80A`. The source bits are not assigned unsupported physical fault names here, and these numbers are not labeled RPM without a verified scale. Diagnostic requests were intercepted; real persistent fault-memory effects are not validated.

## ASC packet producer of the inhibit bit

`receive_ASC_0x153` at `33634` contains the writer. ROM bytes adjacent to its function pointer at `351A6` include identifier `0x0153`; the historical function name and this record identify the intended receive path. Tests inject an eight-byte payload at helper `32ED2`, so they validate the handler logic **after packet acquisition**, not CAN hardware, bus decoding, freshness timing or arbitration.

For a fresh-packet descriptor state, the routine marks equipment bit `FF9805.bit2`. It may first request clearing a prior communication fault. If `FF96A4.bit26` is set, it then returns before updating the ASC state fields or inhibit bit.

Otherwise payload byte0 bits0/1 are copied into `FF85C8.bits0/1`; payload byte1 bit1 controls `FF8734.bit7`. Two values are computed using canonical `ROM[9A5A] = 130`:

```
upper = floor(130 * (payload[3] + 1) / 256)
lower = floor(130 * (payload[4] + 1) / 256)
```

No percentage, torque or angle unit is inferred from this arithmetic. **Validation compares the converted values**, so distinct payload bytes can still compare equal after truncation.

| Payload byte0 low two bits | Accepted condition |
|---|---|
| `00` | `upper >= 130` and `lower == 0` |
| `01` | `upper < 130` and `lower == 0` |
| `10` | `upper != lower` and `lower != 0` |
| `11` | Never accepted by these conditions |

On an accepted packet, the handler clears `FF85C8.bit4`, optionally requests `(0x1B, 0, 1)` for a prior fault, copies packet mode bit1 to **`FF8594.bit5`**, and stores `upper -> FF859B`, `lower -> FF85C7`.

On a rejected packet it sets `FF85C8.bit4`, requests `(0x1B, 8, 1)` and returns. The inhibit bit and the previously stored converted values are **retained**, not replaced with the rejected packet's values. Some earlier state bits have already been updated; rejection is not a rollback of the whole handler.

This directly links the external input of `1C80A` to the accepted ASC receive mode. It does not establish the complete physical meaning of that ASC request or the behavior of the real traction controller.

### Missing-message path

If the descriptor's pointed state byte is nonzero, the handler clears that byte. With detected ASC equipment and `FF885E == 0`, it requests `(0x1A, 8, 1)` or `(0x1A, 4, 1)` depending on `FF89A8.bit3`.

- A **zero diagnostic return** exits before clearing the previous inhibit and ASC state.
- A nonzero return, or the other missing-message paths, sets `FF85C8.bit5`, clears its bit0, clears `FF8594.bit5`, and clears `FF8734.bit7`.

Both return values were tested. The production meaning and persistence rules of the diagnostic return are not inferred from the stub. Therefore, "message absent" must not be simplified to "inhibit immediately cleared."

## Intervention processing at `20E54`

This original routine has no substituted helper calls in the test. Its direct call site is `10BA8` in `UNKNOWN_FUN_010B6E`.

If either `FF96A4.bit26/27` is set, it sets `FF85C8.bit6`; **only when `FF85C7 == 0`** does this path clear `FF8594.bit5`. Otherwise it preserves that bit. With neither source bit set, it clears bit6 of `FF85C8`.

It then selects an internal value starting at 130, applying upper bounds from `FF859B` when state bits0/4/5 permit, then `FF85C6`, then `FF88EA`. `FF85C4.bit7` resets the intermediate value to 130 before the latter two bounds. With inhibit bit5 still set, a lower bound `FF85C7` can raise the result. The final value is stored in `FF8598`.

It updates further intervention/source bits in `FF8594` according to the selected source and comparison with `FF859C`, the **ROM byte** at `000085CA` (canonical 1), and `FF84A2`. The ROM address must not be confused with RAM `FF85CA`. Some early-return branches retain other source flags; this code is not a fresh one-hot assignment on every call. Tests compare the full byte and surrounding RAM to preserve that detail.

## Validation and limitations

**PASS: 348,421 native/model cases; all 315 instructions across five original functions reached.** Per-function coverage is 30/30 (`1CD5E`), 5/5 (`1CDCC`), 59/59 (`1CDF0`), 76/76 (`20E54`) and 145/145 (`33634`). Tests include all 65,536 pairs in the loader's selected raw-input grid, all **262,144 combinations** of packet mode and payload bytes3/4, selector boundaries, missing-message diagnostic returns, intervention flags and deterministic random states.

The model compares whole non-stack RAM, preserved registers and diagnostic-call arguments. Lookup `15A42` is real. `1CD5E`, `1CDCC` and `20E54` execute without helper substitution. Explicit boundaries for the other routines are `32ED2` (supplied packet), `259EE` (controlled diagnostic status), and `254CE` (recorded arguments/controlled return). No physical CAN or persistent diagnostic storage is emulated.

Artifacts:

- `tests/native_overrun_sources.py` and `native-overrun-sources.json` — reproducible execution and raw curve catalog.
- `project-overrun-sources-verification.json` and `overrun-sources-instruction-coverage.json` — cumulative Ghidra preservation and fresh-import verification.
- `materials/ghidra/Q28G_overrun_sources_annotated.gzf` — cumulative annotated program.

With the repository's Unicorn dependency on `PYTHONPATH`:

```powershell
python tests/native_overrun_sources.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-overrun-sources.json
```

The execution fixture remains an M68020-compatible subset, not a complete CPU32 system. Instruction reachability is not exhaustive path coverage. Remaining work includes physical input scaling, neighboring post-entry state consumers, real receive/diagnostic helper behavior and the previously delimited `1910E` peripheral path. These findings do not make an automatically safe tuning XDF.
