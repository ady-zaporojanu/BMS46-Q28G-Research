# Q28G throttle reference learning, state thresholds and initialization

Storage follow-up: [retained records, CRC and recovery](throttle-retention.md)
now traces both bytes of `FF9802` through the original writer and restore paths.
The text below remains the learning-stage checkpoint; its storage gap is resolved
under the follow-up's explicit emulated-flash limits.

This continues [the intake/throttle signal study](intake-throttle-signals.md).
Target: **01119700F000Q28G**, canonical 262,144-byte firmware, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
All execution checks use unchanged original code and synthetic RAM. No ECU is
accessed and no calibration or firmware bytes are edited.

## Where the two state thresholds come from

Function `18156` executes two real byte lookups (`15A42`) using the same input,
coarse engine-speed byte `FF8334`. It does not calculate a commanded physical
throttle angle, despite the inherited name `calculate_required_Throttle_Angle`.
Research name: **`Throttle_RefreshStateThresholds`**, with the old alias retained.

| Descriptor | Input points | Conditional nominal RPM labels | Output |
|---|---|---|---|
| `858A` | 25, 40, 100 | 1000, 1600, 4000 | `FF8499`: 2, 3, 4 |
| `859A` | 25, 48, 63, 75, 103, 130 | 1000, 1920, 2520, 3000, 4120, 5200 | `FF849A`: all 160 |

RPM labels use the previously established nominal 40-rpm step of `FF8334`;
the real input remains a quantized byte. Both outputs are thresholds for the
internal relative throttle signal `FF848E`, not percentages or degrees.
The canonical integer interpolation gives `FF8499=2` for speed bytes 0..32,
3 for 33..69, and 4 for 70..255. `FF849A` is always 160 after refresh.

The previous `182C8` state logic uses these thresholds with hysteresis: its
bit0-to-bit1 boundary is `relative >= FF8499`; the reverse transition requires
`relative < FF8499-1`. Bit2 selection has priority at `relative >= FF849A`;
leaving bit2 requires `relative < FF849A-1`, subject to preceding branches.
Guard bits and fault-replacement logic can override the normal classification.

Direct callers of the threshold loader are task `10C26` (call `10C8C`) and
initializer `1813A`. These edges do not establish a sampling period.

## Complete reference updater `18172`

Research name: **`Throttle_CheckSignalsAndLearnReference`**, preserving `get_TPS`.
The routine first checks two signal high bytes, then updates learned reference
word `FF9802`. Its direct caller is task `1096E`, call `1098C`.

### Diagnostic requests

The thresholds are inclusive valid ranges; only strict under/over-range values
request faults. Both checks can make a request in one call, in this order:

| Signal high byte | Valid range | Diagnostic index | In-range previous-fault flag |
|---|---|---|---|
| Reference/supply-related `FF8494` | 139..244 | `0x21` | `FF962D.bit5` |
| Normalized position `FF8492` | 9..251 | `0x13` | `FF961F.bit5` |

The call is `254CE(index, reason, 1)`: reason 2 below range, 1 above range,
or 0 in range when its previous-fault bit is set. Otherwise there is no request.
The return value is **not used directly to choose adaptation**. Adaptation reads
fault words later; real `254CE` side effects could change those words. Tests
record arguments and supply arbitrary return values, without simulating DTC
storage or side effects. Consequently they do not prove that a new fault can
never inhibit learning in the same real invocation.

### Canonical adaptation path

ROM byte `85CB` is **1** in this image. With adaptation enabled:

1. If `FF96A4.bit19` or `FF96A8.bit1` is set, retain `FF9802`.
2. Otherwise, if `FF8498.bit0` is set, move the reference toward filtered word
   `FF8496` using original helper `18006`, weight `85B2=3`, then clamp it to
   **2304..12800**, i.e. `9<<8 .. 50<<8`.
3. Otherwise, if previous flag `FF84A0 != 0` and current flag `FF84A2 == 0`,
   add **768** (`85B1=3`, shifted eight bits) to `FF9802` as a wrapping word.
4. Otherwise retain the reference.

Finally, **on every path**, copy `FF84A2` into `FF84A0`.

The helper's mathematical model for its unsigned-word inputs is:

```text
step = floor(((target - old) * weight + 2048) / 4096)
if step == 0 and target != old:
    step = +1 if target > old else -1
new = word(old + step)
```

Weight zero holds the old value in the generic helper. The actual caller here
uses weight 3. Both minimum-step directions occur with that weight. The clamp
is performed by `18172` after the helper, not by the helper itself. Its
coefficient is not a time constant without real invocation timing.

Two important edge behaviors:

- The 768 increment is **not clamped** to the learning range. `0xFD00 + 0x0300`
  wraps to zero in the synthetic boundary case. This documents arithmetic,
  not a claim that a healthy ECU reaches that input state.
- If a fault blocks adaptation during the flag's falling edge, the final copy
  still consumes the edge; it is not automatically retried on the next call.
  Learning with bit0 set also takes priority over this edge increment.

The ROM-disabled branch (`85CB=0`) would set the reference to `50<<8`; its five
instructions at `18228`, `1822A`, `1822C`, `1822E`, `18230` are statically
documented but not executed or patched in the canonical-image test.

## Initialization is not identical to one ordinary update

Initializer `1813A` is named **`Throttle_InitializeThresholdsAndState`**, preserving
`init_Throttle`. It performs, in order:

1. Real `18156` threshold refresh.
2. Real `182C8` throttle processing.
3. Copy normalized `FF8492` into filter storage `FF8496`.
4. Force state `FF8498=1`.

The last two steps overwrite the filter/state produced by the nested call,
including on its fault-replacement path. They do not recompute `FF848E/FF848F`
again. Thus immediately after initialization, those diagnostic/internal outputs
need not match a calculation using the newly seeded filter word. The next
ordinary update restores the usual relationship. The initializer does not
itself reset or learn `FF9802`.

## Selected adaptation reset and diagnostic representation

In `2DD0C` (`Vehicle_set_adaptations`), **bit5 of the first mask** sets `FF9802`
to `ROM[85B0]<<8 = 12800`; it does not set it to zero. Tests select only bit5
or no supported group, with an additional ignored high bit, and compare complete
non-stack RAM. Other reset groups and service-command entry paths are not
claimed as validated by this stage. This is an offline code observation, not
an instruction to run a reset on hardware.

Response builder `24830`, selector3, writes only **the high byte** of `FF9802`
at response offset `0x23` (`249C6..249D0`). BEST/2 `STATUS_DK_ADAPTION` reads that
byte, multiplies by literal **0.3922**, and labels the unit **`[1]`**. It does not
expose the low byte or label this result as physical angle or percent. For the
reset word `0x3200`, the displayed numeric representation is **19.61**.

The digital response, selector4, maps `FF8498.bits0/1/2` to response byte3 masks
`0x04/0x08/0x10`. BEST/2 table `BITS` labels them `STAT_LL`, `STAT_TL`, `STAT_VL`;
`STATUS_DIGITAL` exports them as `STAT_LL_EIN`, `STAT_TL_EIN`, `STAT_VL_EIN`.
Metadata describes LL as *Leerlauf* and TL as *Teillast*. Its VL result comment
instead says *Beschleunigungsanreicherung*, so the exact **VL** label is retained
without treating that comment as proof of a unique physical full-load or
acceleration-enrichment meaning. All 256 synthetic state bytes verify the three
firmware response bits; BEST/2 itself is inspected statically, not executed.

## Verification and reproducibility

**PASS: 216,484 native/model cases.** The updater reaches 97/102 instructions,
the threshold loader 6/6, initializer 5/5, learning helper 37/37, and lookup
41/45: **186/195 selected instructions** in total. This is bounded instruction
reachability, not exhaustive branch combinations or hardware validation.

The nine exclusions are explicit: five instructions belong to the ROM-disabled
learning branch described above; lookup `15A86` handles duplicate axis points,
absent from both canonical curves; `15AA0`, `15AA2`, `15AB0` handle descending
output segments, absent from these nondecreasing/constant curves. The exclusions
are specific to these tables and do not imply the generic helper paths are dead
in other callers.

`tests/native_throttle_adaptation.py` compares complete non-stack RAM, preserved
registers and diagnostic-call arguments with an independent model. It covers:

- All pairs of the two diagnostic high bytes.
- All 65,536 target values and all 65,536 old-reference values in separate sweeps.
- Fault gates, state priorities, flag transitions, clamp boundaries and wrap.
- All speed bytes for both threshold tables and initialization with real children.
- Seeded random states and coupled refresh/process/learn sequences.
- The selected reset bit, high-byte diagnostic serialization and digital bits.

The coupled sequence is deliberately synthetic, not a reconstruction of task
timing. The fixture models a compatible M68020 instruction subset, not CPU32
peripherals. Original `18006`, `15A42`, `182C8` and `17F0E` execute; `254CE` is
substituted for diagnostics and unrelated `1E8F6` for response serialization.
No ROM variant is created to force the disabled-learning branch.

```powershell
python tools/extract_throttle_adaptation.py --snapshot <intake-stage-snapshot> --best2-instructions <BMS46DS1.instructions.jsonl> --best2-metadata <BMS46DS1.best2.json> --output research/mixture/throttle-adaptation-evidence.json
python tests/native_throttle_adaptation.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/throttle-adaptation-evidence.json --previous-evidence research/mixture/intake-throttle-evidence.json --output research/mixture/native-throttle-adaptation.json
```

Use the existing Unicorn dependency on `PYTHONPATH`. Input ROM, BEST/2 and prior
evidence hashes are checked/recorded. Exact counts and bounded instruction
coverage are recorded in `native-throttle-adaptation.json`.

## Cumulative Ghidra checkpoint

[Annotated program archive](../../materials/ghidra/Q28G_throttle_learning_annotated.gzf)
SHA-256: `7776a9bda7cb19f49577a863bdf6c198a2a77b8d480b9d5d54a55193c36019bb`.
[Preservation and fresh-import verification](project-throttle-learning-verification.json)
checks 758 function bodies, 45,168 instruction records, all 4,671 preceding
comment records, references, call edges, bookmarks, defined data, types and
function-variable metadata. Sixteen marked notes are added; three names are
refined while retaining the old aliases. The canonical ROM hash is unchanged.
[Instruction reachability](throttle-learning-instruction-coverage.json) records
the nine explicit exclusions separately from successful model comparisons.

`tools/build_throttle_learning_annotations.py` generates
`ghidra_scripts/ApplyThrottleLearningFindings.java` and the preservation verifier.
Apply the script to the preceding `Q28G_intake_throttle_annotated.gzf` checkpoint
with auto-analysis disabled. Its `verify` argument checks the notes and names
without adding them. Earlier cumulative checkpoints remain available separately.

Remaining links: nonvolatile load/save of the adaptation block, complete source
and lifecycle of `FF84A2`, real scheduling and fault side effects, and downstream
consumers beyond the selected state/diagnostic chain. Physical angle and sensor
electrical calibration remain separate from the software representation.
