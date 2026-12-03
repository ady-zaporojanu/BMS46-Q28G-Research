# Q28G overrun-cut trigger: producer, diagnostic identity and scheduler

Subsequent stage: [threshold calibration sources and the ASC inhibit path](overrun-calibration-asc.md) resolves the seven loader curves, the `FF84EA` selector and the receive/intervention writers of `FF8594.bit5`. Remaining-work statements below describe this earlier checkpoint.

This stage resolves the meaning and software transition conditions of `FF84E5.bit7`, previously left as an external trigger in [the secondary-lambda producer report](secondary-lambda-producers.md). The BMS46 diagnostic definition identifies this bit as **Schubabschaltung — overrun fuel cut**. It is a reported software state, not a measurement of injector current or a guarantee of physical fuel delivery.

Canonical unchanged ROM SHA-256: `d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`. No vehicle connection or firmware changes. The former function name `activate_RPM_limiter` at `1C80A` is retained as an alias; the new research name is `Fuel_UpdateSpeedRpmAndOverrunState`, reflecting its multiple responsibilities.

## Identity confirmed through the diagnostic response

The complete chain is:

1. Original response builder `24830`, at `24BBA`, tests `FF84E5.bit7`.
2. At `24BC4` it sets response byte 3, bit 5 (`0x20`).
3. `BMS46DS1` revision 1.9, `STATUS_DIGITAL`, copies response bytes 3–7 into local `S4` at bytecode `17D3A..17D48`.
4. The PRG `BITS` table row `STAT_SCHUB` selects local byte 0, mask/value `0x20`.
5. Bytecode `1822A..18301` stores the comparison result at `S0[0xA]`; `1A372..1A38D` exposes it as `STAT_SCHUBAB_EIN`.
6. The result comment reads `STAT Schubabschaltung 0=Aus / 1=Ein`.

PRG SHA-256: `fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990`. The evidence JSON includes the table row, relevant parsed bytecode, result metadata and source hashes. All 256 flag-byte values combined with four neighboring-status patterns were tested through the **full original response builder**: 1,024 cases matched the expected diagnostic bit. The PRG mapping itself was inspected and asserted from parsed bytecode, not executed by an EDIABAS VM.

## Exact trigger predicates in raw units

The function samples raw bytes `N = FF8334` and `L = FF837C`. Their physical conversion is not newly validated here. Define, using the current RAM values at the indicated stage:

```
T = FF8498.bit0
E = FF8594.bit5
R = FF84ED.bit5
low  = min(255, FF84DC + (FF84DD if FF8359 == 255 else 0))
high = min(255, low + 8 + FF84EC)
load_release = min(255, FF84DE + 15)
```

The constants 8 and 15 are original bytes `A3B1` and `A3A8`. Before evaluating the predicates, the function can update the extra threshold byte `FF84EC` from its transition flags. It stores `low` in `FF84E9` and `high` in `FF84EB`.

**Set condition**, checked first:

```
(L < FF84DE or T) and N > high and not E and R
```

When this is true and bit7 was clear, the function sets bit7 and bit1, clears bit5 of `FF84E5`, loads delay `FF84E6 = FF84DF`, sets `FF8414.bit0`, clears its bit4, clears `FF84ED.bits0/1`, and clears `FF84EC`. If bit7 was already set it takes the same branch without repeating those entry changes. No clear-condition check follows this branch.

If the set condition is false, the **clear condition** is:

```
N < low or (not T and L > load_release) or E
```

If neither applies, bit7 retains its prior state. Equality is intentional: `N == high` does not activate; `N == low` alone does not deactivate; `L == load_release` alone does not deactivate. The two different thresholds and strict comparisons form a hysteresis region.

On an active-to-inactive transition the routine clears bit7 and bit4 of `FF84E5`, clears `FF84E7`, and may establish return-state bit6, `FF8414.bit1`, `FF84ED.bit0` and a new extra threshold of 8 (`A3B2 - A3B1 = 16 - 8`). A later eligible update changes the extra threshold to 12 (`A3B3 - A3B1 = 20 - 8`). These changes are sequenced: clearing `FF84EC` after entry does not retroactively change the already stored `FF84EB` in that invocation.

The function also processes delay `FF84F5`: with `FF84A2 == 0`, it decrements a nonzero byte, or sets ready bit `FF84ED.bit5` when the current byte is zero. It does not always clear that ready bit when this condition ceases to hold. Entry delay `FF84E6` decrements while `FF84E5.bit1` is set; a later call seeing zero clears bit1 and sets bit5. Consequently, these flags are retained state, not independent instantaneous sensor conditions.

## Other responsibilities in the same function

### Vehicle-speed thresholds

The beginning of the function reads speed byte `FF832D` and `A3B7 = 205`, with upper/lower margins `A3B8 = 3` and `A3B9 = 3`. This confirms the already identified VMAX address as part of this routine, without recommending a modified limit.

- Speed below 202 clears `FF84ED.bits2/3` and `FF84F7.bit3`.
- Speed 202–204 clears bit3 but preserves the previously latched bit2.
- Speed above 208 sets both bits2/3 and the corresponding `FF84F7` flag.
- Speed 206–208 can set bit2 if raw `L > FF84E3`; speed exactly 205 does not trigger that branch.

With bit2 set, bit3 selects zero versus `FF84E4` for `FF84EF`; without bit2 the routine writes 128 and clears `FF84F0`. The byte delay `FF84F1` can be processed twice in one invocation: once in the intermediate-speed branch and again in the common bit2 branch. It is therefore not automatically a one-decrement-per-call timer. Stock `A3B6` is zero, which excludes the two increment paths for `FF84F0`.

### Engine-speed state and peripheral boundary

The function compares raw `FF8334` with `FF84EA`, sets `FF84E5.bit2` at or above the threshold, and clears it when at or below `FF84EA - A3AF` with `A3AF = 2`. Certain branches request channel 13 states 0 or 1 through `1863A`.

`1863A` executes its original instructions in the fixture and changes the emulated longword `FFFE1C` bits26/27. This verifies the register-bit operation, **not a physical TPU/injector effect**.

The preceding helper `1910E` reaches more hardware-service routines at high raw engine speed. It is replaced by a recorded return-only hook for the full-domain producer tests. A further 752 cases execute its real quiescent path (`FF8334 <= 187`, `FF8276.bit13` clear). Thus the **whole `1C80A` body** is checked under an explicit callee boundary; the full hardware behavior and high-speed effects of `1910E` are not claimed validated. The test records and reports this limitation rather than treating the helper as verified.

## Connection to secondary lambda and task timing

The consumer already verified at `2B2AE` uses this **overrun-cut status bit** to initiate bias qualification when its initial state permits. While active, the same signal can clear lower bias flags and its counter, after which later instructions can still load the bias. The diagnostic identity clarifies the input; it does not change the previously verified multi-call activation sequence.

Three real periodic descriptors were registered and dispatched for 2,000 ticks:

| Descriptor | Callback | Relevant call | Repeat | Initial phase | First dispatch | Count |
|---|---|---|---:|---:|---:|---:|
| `105D8` | `107FA` | Front lambda `1D9CE` | 10 | 5 | 15 | 199 |
| `105E2` | `108C2` | Producer `1C80A` at `10902` | 20 | 3 | 23 | 99 |
| `105F6` | `1096E` | Secondary status/contributions | 98 | 1 | 99 | 20 |

This extends the previous two-group test. Original registration, periodic countdown, queue and dispatch execute, while callback bodies and helper `107B0` are substituted. The callback call sites are checked statically against ROM. These are internal service ticks with immediate dispatch in a reduced task set; no real seconds, full engine job load, interrupt interleaving or producer/consumer latency is established.

## Validation and coverage

`native-lambda-trigger.json` records **92,232 passing cases**: 65,536 raw engine-speed/load pairs, 7,680 speed/status/delay combinations, 8,192 trigger/transition flag combinations, 72 speed-limit boundaries, 10,000 deterministic random states, and 752 real-quiescent-helper cases. Whole non-stack RAM and preserved registers are compared with an independent model; channel-helper arguments are checked as well.

The tests reach **280 of 286 original instructions**. The remaining six are excluded by unchanged canonical constants, not silently treated as tested:

| Unreached addresses | Reason |
|---|---|
| `1C8D4`, `1C8D6`, `1C920`, `1C922` | Unsigned byte cannot be below stock `A3B6 = 0` |
| `1CAAE` | Requires `A3B3 <= A3B1`, but stock values are 20 > 8 |
| `1CBFC` | Requires `A3B2 <= A3B1`, but stock values are 16 > 8 |

`native-overrun-diagnostic.json` adds 1,024 full response-builder cases and the PRG evidence chain. `native-lambda-trigger-schedule.json` records the three task timelines. The fixture is an M68020-compatible instruction subset, not a full CPU32/peripheral emulator. State grids, random testing and instruction reachability do not prove every path or physical behavior.

The new cumulative archive is `materials/ghidra/Q28G_overrun_trigger_annotated.gzf`. Its old-function aliases, prior comments, instruction bytes and fresh-import preservation are checked in `project-overrun-trigger-verification.json` and `overrun-trigger-instruction-coverage.json`.

## Reproduction and remaining work

With the repository's Unicorn dependency on `PYTHONPATH`:

```powershell
python tests/native_lambda_trigger.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output research/mixture/native-lambda-trigger.json
python tests/native_lambda_schedule.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --include-trigger --output research/mixture/native-lambda-trigger-schedule.json
```

`tests/native_overrun_diagnostic.py` additionally takes `--best2` (the parsed BMS46DS1 JSON with the recorded PRG hash) and `--integration research/secondary-air/integration-evidence.json`; the compact result carries the necessary table/bytecode excerpts for review.

Remaining work: trace the calibration loaders for `FF84DC..FF84E4` and `FF84EA`, validate their physical axes, follow the external inhibit `FF8594.bit5`, and analyze the high-speed/peripheral path of `1910E` separately. This result is a research explanation of original behavior, not a modified tuning calibration or proof of physical injector shutdown.
