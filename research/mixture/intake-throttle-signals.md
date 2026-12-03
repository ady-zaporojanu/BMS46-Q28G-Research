# Q28G intake-air control temperature and throttle-derived axes

This continues [the load-parameter sources](airload-parameter-sources.md).
The complete producers `17BB0` and `182C8` are traced and tested against their
original machine code. Diagnostic response serialization is checked separately,
with conversion literals verified in the existing BMS46DS1 BEST/2 disassembly.

Exact target: **01119700F000Q28G**, canonical 262,144-byte image, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
No ROM bytes are changed and no ECU is accessed.

## Intake-air temperature: `17BB0`

The routine copies sensor word `FFF3CE` into `FF831E`, then executes the real
word lookup `15ABC` with descriptor `15166`. Its ten input points are
3648,8960,12800,18304,28544,41024,52416,56704,59840,62080. Outputs decrease from
57344 to 2731. The resulting unfiltered temperature word is `FF8320`.

Raw sensor values below 1280 request `(0x15,2,1)` from diagnostic function
`254CE`; values above 64512 request `(0x15,1,1)`. Inclusive endpoints are valid.
An in-range value with `FF9621.bit5` set requests `(0x15,0,1)`. A nonzero **low
byte of the diagnostic return**, not simply the existence of the fault request,
selects substitution. No request means no substitution.

| Path | Filter word `FF830C` | Control byte `FF8322` |
|---|---|---|
| Normal, or diagnostic return low byte zero | `17F0E(FF8320, old FF830C, 48)` | High byte of filtered word |
| Diagnostic return low byte nonzero | `132 << 8` | 132 |

The real filter uses signed arithmetic shift by eight, with a minimum step when
needed, as established in the previous coolant study. Invocation frequency is
not established, so weight 48 is not a time constant in milliseconds.

### Diagnostic versus control temperature

Analog response builder `24830`, selector 3, serializes `FF8320` at response
bytes 7/8. BEST/2 job `STATUS_AN_LUFTTEMPERATUR` reads those offsets and applies
the literal **`word * 0.0029297 - 48`, unit `Grad C`**. The binary nominal factor
is `0.75/256`, slightly different from that literal; the diagnostic formula is
preserved rather than silently replaced.

Control byte `FF8322` consequently has the nominal representation
**`0.75 * byte - 48 °C`**, but can be filtered or substituted. Its default 132
means nominal **51 °C**. Substitution does not replace unfiltered word `FF8320`;
control and reported sensor temperature can therefore differ substantially.

The previously raw temperature axes can now be labeled conditionally on this
control signal:

| Descriptor | Raw `FF8322` axis | Nominal control-temperature axis, °C |
|---|---|---|
| `9048` | 0,128,255 | -48,48,143.25 |
| `8FCE` | 31,91,157 | -24.75,20.25,69.75 |
| `910E` | 11,91,197 | -39.75,20.25,99.75 |

These are not guaranteed instantaneous sensor temperatures. No voltage,
resistance or external electrical calibration is established by this analysis.

## Throttle processing: `182C8`

The inherited name `get_Engine_Throttle_Pedal` is refined to
**`Throttle_UpdateNormalizedPositionAndState`**, preserving the old alias.
The diagnostic job and computation support throttle-position processing; they
do not establish an accelerator-pedal percentage sensor or physical angle.

### Sensor normalization and an important zero-divisor path

The function copies `FFF3D6` to `FF8490` and `FFF3D4` to `FF8494`:

```text
divisor = floor(141 * FF8494 / 256)
if divisor != 0:
    normalized = min(65535, floor((FF8490 << 15) / divisor))
    FF8492 = normalized
else:
    FF8492 = 0
    normalized input retained for the normal filter = raw FF8490
```

Thus **a zero normalization divisor does not feed zero to the filter**. It
clears the diagnostic normalized word while retaining the original sensor word
in the register subsequently passed to filtering. This edge is tested across
the complete 16-bit reference input range. It is not a hardware plausibility
claim about what the sensor will produce on a vehicle.

### Normal branch

When `FF96A4.bit19` and `FF96A8.bit1` are both clear:

1. Filter the normalized/retained word with real `17F0E`, previous `FF8496` and
   canonical weight 48; store the new `FF8496`.
2. Compute `relative = max(0, highbyte(FF8496) - highbyte(FF9802))`.
   This is the internal **`FF848E`** axis used by the load tables.
3. Update state byte `FF8498` using the relative value, byte thresholds
   `FF8499/FF849A`, previous state and guard bits `FF8594.bit5/bit6`.
4. Compute positive raw change `clamp((raw - FF849E) ASR7, 0, 255)` into `FF849B`.
   Shift history `FF849E = old FF849C`, `FF849C = raw`. No elapsed-time derivative
   is inferred without sampling cadence.
5. Convert relative position to diagnostic byte
   **`FF848F = min(254, floor((355 * relative + 128) / 256))`**.

The multiply is synthesized at `184F8..1850A`: form `5*x`, retain it in D0,
form `45*x`, then `(45*x << 3) - 5*x = 355*x`. The native test rejected an
initial arithmetic transcription of 315; the corrected factor is 355.

State selection has explicit hysteresis:

- Either guard bit forces state 2.
- Relative value at least `FF849A` selects state 4.
- Otherwise, previous state bit1 plus `relative < FF8499 - 1` selects state 1.
- Otherwise, previous state bit0 plus `relative >= FF8499` selects state 2.
- Otherwise, previous state bit2 plus `relative < FF849A - 1` selects state 2.
- Otherwise retain the entire prior byte.

The subtraction at threshold zero is signed (`-1`), not byte wrapping. These
are numerical state selections; their complete operating semantics and all
threshold/adaptation producers are separate work.

### Replacement branch

If `FF96A4.bit19` or `FF96A8.bit1` is set:

- Write `FF848E = 255`, `FF848F = 255`, `FF8496 = 0xFF00`, `FF849B = 0`.
- Retain the two raw-history words `FF849C/FF849E`.
- Guard bits, `FF96A4.bit20` or `FF96A8.bit0` force state 2.
- Otherwise choose flow threshold 300 if `FF96A4.bit17` is set, or 75 otherwise.
  Flow `FF8372` below that threshold selects state 1.
- Otherwise, load byte `FF837C >235` and coarse speed `FF8334 >30` select state 4.
- Otherwise previous state bit2 selects state 2; previous state bit0 is retained
  until flow reaches threshold+23, then becomes state 2. Other states retain.

The normalized word still updates before this replacement selection. These
fault bits are inputs to this routine; their complete persistence and sources
are not simulated here.

## `FF848E` is not the diagnostic percentage byte

Analog builder `24830` puts **`FF848F`**, not `FF848E`, at response offset `0x30`.
BEST/2 `STATUS_DKP_WINKEL` reads it and contains the literal **`0,393701`**
multiplier, zero offset and unit **`%`**. The comma is preserved from the
disassembly; BEST/2 is inspected, not run in a VM in this stage.

On the ordinary path the relationship to the internal axis is the composed,
rounded and clipped expression:

```text
diagnostic percentage representation =
    min(254, floor((355 * FF848E + 128) / 256)) * 0.393701
```

This is not a globally linear throttle angle. For example raw internal values
172 and 183 produce diagnostic bytes 239 and 254; any larger ordinary-path
internal value also produces 254. The replacement path instead writes 255 to
both bytes; **255 must not be interpreted as ordinary full throttle merely by
applying the display multiplier**. The nominal diagnostic endpoint 254 is
approximately 100%, while physical position and degraded-operation meaning
require the path/context.

Consequently the `848E` axes in correction `9058`, replacement table `912C` and
mapped estimate `8FF0` should remain **internal relative throttle-position units**,
with optional explicitly derived diagnostic-equivalent labels. Labeling the raw
axis directly as degrees or percentages would be misleading.

## Test scope and remaining work

**PASS: 348,760 native/model cases.** Main producer coverage is 53/53 for
`17BB0` and 187/187 for `182C8`. The real filter reaches 33/35 instructions:
`17F52/17F54` are its negative unit-step fallback, unreachable here because a
negative difference times positive byte weight already shifts to at most -1.
The real lookup reaches 44/45: `15B06` substitutes a unit interval for duplicate
axis points, excluded by the strictly increasing canonical `15166` input axis.
These are 317/320 selected instructions reached, not exhaustive branch/state
coverage. The diagnostic response is tested separately over all 65,536 input
words and all 256 throttle bytes.

`tests/native_intake_throttle.py` compares complete non-stack RAM and preserved
registers against a separate model. It tests the full intake sensor range with
two diagnostic returns, full throttle sensor and normalization-reference ranges,
replacement boundaries, random states and response serialization. Original
lookup `15ABC` and filter `17F0E` execute.

`254CE` is replaced by a diagnostic recorder with controlled return; fault
storage/debouncing is not simulated. The analog-response test replaces unrelated
query `1E8F6`. Sensor registers are synthetic RAM, not an analog or peripheral
model. This is bounded instruction/state testing, not an on-vehicle calibration
or flash validation.

The fixture executes the compatible instruction subset using an M68020 model;
it is not a CPU32 peripheral emulator. BEST/2 conversion evidence is static,
independent of the native firmware response test.

```powershell
python tools/extract_intake_throttle_evidence.py --snapshot <parameter-stage-snapshot> --best2-instructions <BMS46DS1.instructions.jsonl> --output research/mixture/intake-throttle-evidence.json
python tests/native_intake_throttle.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/mixture/intake-throttle-evidence.json --output research/mixture/native-intake-throttle.json
```

Use the existing Unicorn dependency on `PYTHONPATH`. The BEST/2 source digest is
checked by extraction. Exact counts and coverage are in `native-intake-throttle.json`;
archive preservation and reimport are in `project-intake-throttle-verification.json`.

## Cumulative Ghidra checkpoint

[Importable annotated program](../../materials/ghidra/Q28G_intake_throttle_annotated.gzf)
SHA-256: `88d70063c3a26999e010c1bedb1ed0adfcc80fc4fcec25d44b3c8f8d9a16174a`.
The [preservation report](project-intake-throttle-verification.json) checks all
758 function bodies, 45,168 instruction records and 4,666 preceding comment
records. Existing comment text is retained; 17 marked notes are appended.
The two old function names remain aliases. References, call edges, bookmarks,
defined data, types and function-variable metadata are preserved. A fresh import
matches the exported checkpoint and canonical ROM digest.

`tools/build_intake_throttle_annotations.py` generates the annotation script
`ghidra_scripts/ApplyIntakeThrottleFindings.java` and preservation verifier.
Apply it to the preceding `Q28G_airload_parameters_annotated.gzf` checkpoint,
with auto-analysis disabled; the script's `verify` argument checks without
adding notes. Do not expect the original baseline archive to contain all the
intermediate cumulative stages required by this script.

Next links: sources of throttle reference/adaptation word `FF9802` and thresholds
`FF8499/FF849A`, other consumers of the state/change signals, and actual timing.
Electrical sensor transfer and physical throttle-angle calibration remain open.

Follow-up now available: [reference learning, state-threshold sources and initialization](throttle-reference-learning.md). It resolves the selected `FF9802` updater, both `FF8499/FF849A` tables, selected reset and diagnostic representation. Real timing, nonvolatile persistence and complete downstream consumers remain open.
