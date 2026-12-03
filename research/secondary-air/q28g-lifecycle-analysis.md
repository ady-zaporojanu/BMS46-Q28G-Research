# Q28G SAP: lifecycle, retained state and indirect-reference audit

Date: 2026-11-19. Scope is **only** canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
This follow-up does not extend findings to other firmware. Addresses and bit masks are
hexadecimal; ordinary counts are decimal unless explicitly stated otherwise.

This closes several software questions left open in the [integration report](integration-analysis.md).
It does not claim complete hardware knowledge or a verified permanent-disable firmware.

## Results and deliverables

- [77,770 passing native cases/steps](q28g-lifecycle-native-results.json), including an
  exhaustive 65,536-pair isolated test of a newly recognized snapshot routine candidate.
- [Reproducible tests](../../tests/native_secondary_air_q28g_lifecycle.py), with substitutions stated explicitly.
- [Q28G reference closure](q28g-reference-closure.json) and [literal-pointer audit](q28g-pointer-audit.csv).
  The current inventory selects 78 SAP/shared functions, 9,099 byte-verified instructions,
  527 direct references, 324 literal occurrences and 57 indirect call sites requiring context.
- [Latest annotated Ghidra program](../../materials/ghidra/Q28G_SAP_lifecycle_annotated.gzf).
- [Roundtrip verification](q28g-lifecycle-project-verification.json): all 757 previous function bodies
  preserved, one 28-byte candidate added, firmware hash unchanged.
- [2,311 additional driver cases](q28g-driver-native-results.json) exercise the QSPI setup,
  receive/callback, status preprocessing and busy/full queue paths.
- [22 additional Ghidra notes](../../ghidra_scripts/ApplySecondaryAirQ28gLifecycle.java).

The test total includes loop steps and exhaustive input combinations; it is not a count
of independent discoveries, and cannot be converted into a percentage understood.

## 1. SAP work state and retained diagnostic state have different lifetimes

The application vector at `10004` selects entry `10400`. Native entry code at
`10550..1057B` clears `FF8000..FF98FC`, inclusive. Four full-slice tests confirm the
boundary and preserve `FF98FD..FF98FF` outside that slice. Both the SAP work state and
the diagnostic/history bytes are initially in the cleared area.

Startup then enters `1146E`, performs I/O initialization, and calls `10690`.
Within `10690`, the routine historically named `get_checksums` (`2E116`) restores
generic retained records **before** the dedicated SAP initializer and monitor reset.

The real descriptor initializer `2F820` defines:

| RAM start | Length, hex | Last byte | SAP relationship |
| --- | --- | --- | --- |
| `FF95F0` | `1A` | `FF9609` | Unrelated identity data; interpretation excluded from this SAP audit |
| `FF960C` | `196` | `FF97A1` | DTC state and cached SAP score `FF978E` |
| `FF97A4` | `A8` | `FF984B` | Readiness `FF980E`, event count `FF9820`, and shared adaptations/history |
| `FF984C` | `18` | `FF9863` | Shared additional state and recovery counters |

The SAP live block around `FF891C..FF8959` is outside all four retained blocks.
Thus a cached score or completed-event counter can be restored while current pump/valve
session flags, sample counters and completion latches are freshly initialized.

### What was actually executed

Tests execute real `2E116`, real CRC routine `1478A`, and the native copy loops using
synthetic records. They cover primary-only, secondary-only, both-valid, and invalid-primary
with valid-secondary fallback. Bank discovery is intercepted to supply those records;
unrelated identity interpretation is intercepted. No real flash contents were changed.

The writer `2EEE8` was also executed with its final indirect programming callback captured.
Its actual CRC/header/payload selection requests include:

| Source | Length, hex | Synthetic fresh-record destination |
| --- | --- | --- |
| `FF960C` | `196` | `4042` |
| `FF97A4` | `A8` | `41E0` |

These destination values are specific to the tested fresh-record path starting at `4000`;
they are not universal offsets to edit in a BIN. Other records and history can select other
positions. All programming calls were captured, not executed. Setup, discovery and bank-state
classification were explicit fixture substitutions.

**Established:** a concrete software save/restore route exists for SAP score and readiness.
**Not established:** real power-loss durability, hardware flash timing, record exhaustion,
all corrupt-record combinations, or what a particular connected ECU currently retains.
Invalid records can take reset/fallback paths, so preservation is conditional.

## 2. Electrical fault decoding is separate from software output status

The earlier diagnostic status bits describe command shadows/TPU parameters. Electrical
driver decoding uses a different collected byte, `FF88B9`, in `27CDC`.

For the slice `282BA..283C1`, define `inverted = ~FF88B9 & FF`:

- Valve field: `(inverted >> 4) & 3`, internal DTC `31` / external BMW `95`.
- Pump field: `inverted & 3`, internal DTC `32` / external BMW `96`.

| Two-bit field | `set_DTC` type argument |
| --- | --- |
| 0 | No call, except conditional type 0 recovery report |
| 1 | 1 |
| 2 | 4 |
| 3 | 2 |

The type-0 report additionally requires the corresponding change-history bit in
`FF88C6` and prior fault-status bit 5 in `FF963D` (valve) or `FF963E` (pump).
The third `set_DTC` argument is 1. All 4,096 combinations of raw byte, two change bits
and two prior-status bits were tested. Storage was intercepted to capture arguments.

These are internal numeric type arguments. Generic PRG type strings must not be blindly
attached to them: physical open/short labels require the complete type-conversion and
driver-format context. This test starts **after** driver collection/preprocessing.

### Where change-history comes from

Controller, initializer, engine-stop and override paths record output changes in `FF88C2`:
bit 0 for the valve, bit 1 for the pump. This is bookkeeping, not feedback from a sensor.
Callback `287A2` transfers that byte into `FF88C6` and clears the source. It also moves
other shared driver flags and advances phase byte `FF88CA` by 5 modulo 256.
All 256 source-byte values were tested through the real callback.

`287DC` prepares the asynchronous driver transaction using descriptors at `151AA` and
`150E4`, with completion callback `287A2`.

### QSPI path and history filter

The [additional driver tests](../../tests/native_secondary_air_q28g_driver.py) execute
the actual preparation, submission, transfer setup, receive handler and completion callback.
They supply passive QSPI receive memory and explicitly call the completion handler;
the hardware transfer itself is not emulated.

- Idle submission launches the transaction; busy submission uses a six-entry queue.
  A full queue reports `FFFFFFFF` and sets the error flag instead of launching it.
- The transfer descriptor supplies eight bytes from `ABFF..AC06` into the low bytes of
  QSPI transmit words. Register setup is `SPCR0=A020`, `SPCR1=8101`, `SPCR2=8700`.
- The receive handler copies the low bytes of eight words at `FFFD00..FFFD0F` into
  `FF88B4..FF88BB`, then calls `287A2`. All 256 possible low-byte values were tested
  independently at each of the eight positions; upper bytes do not enter the copied buffer.
- Before electrical decoding, `27D0C..27D77` shifts collected status and performs a
  history-dependent correction on each two-bit field of the dword at `FF88B6`:
  **previous field 0 + current field 1 becomes current field 3**. Other combinations
  retain the current field. The adjusted dword is stored as history `FF88D8`.
  All 16 field positions and all 4×4 old/new combinations were tested.

Consequently the electrical decoder sees a processed status byte, not unchanged SPI
data. Physical device pin identities, short/open polarity and real response timing still
require hardware/documentation validation. The QSPI software path is now traced and
tested; interpreting the physical source as a measured pump-state signal would still be wrong.

## 3. Canonical initialization narrows the fuel-ramp question

The initializer `2C118` executes real table helpers in these tests. It commands the pump
off, restores the valve-off shadow, preserves only diagnostic handoff bit 7 in `FF8926`,
sets fuel factor `FF8928 = 128`, and clears the accumulator and test requests.

All 256 coolant-byte inputs were tested with the corresponding word input aligned as
`byte << 8`. This does not enumerate all 65,536 possible coolant-word values.
The canonical byte curves produce targets at most 143, upward steps 15..255 and downward
steps 26..255. The result file preserves each profile's actual lookup outputs.

Holding the ramp eligible and isolating its time window, every profile converged to
`max(128, target)` and then returned to neutral 128 during ramp-down. The suspicious
target-cap branch at `2C3FE`, which zeroes the accumulator in an arbitrary synthetic
test state, **was not reached from these initialized profiles**.

This resolves an important distinction: proving the arithmetic of a branch does not prove
that normal initialized state reaches it. These tests do not establish every interrupt,
sensor trajectory, altered calibration or corrupted-RAM case. The time window and active
flags were deliberately held, so the recorded iterations are not real engine time.

## 4. Previously undisassembled snapshot candidate at `2ABCC`

The raw literal sweep found two RAM-address literals beyond the recorded end of `2AA36`.
The next 28 original bytes form four instructions:

```text
2ABCC  clear byte FF891A
2ABD2  copy FF85EB to FF85EC
2ABDC  copy FF85EF to FF85F0
2ABE6  return
```

Both source bytes were exhaustively varied over all 65,536 pairs. The routine copies
the expected previous-state snapshots and leaves readiness `FF980E` and event count
`FF9820` unchanged in those tests.

No resolved caller or full 32-bit literal pointer to entry `2ABCC` was found in this Q28G
image. It may be unused code; an unrecognized computed reference is also possible.
Ghidra now labels it **`SAP_SharedMonitorSnapshot_UnreferencedCandidate`**. The name
explicitly preserves that uncertainty. It is not presented as a usable reset/service command.

## 5. Monitor-blocking faults

The native monitor masks are `FF96A4 & 015020FF` and `FF96A8 & 5F060001`.
The evidence JSON expands them into internal index, external BMW byte, bit location and
the matching original `BMS46DS1` PRG row. The mapped groups are:

| Internal indices | External BMW bytes | PRG descriptions, summarized |
| --- | --- | --- |
| `00..03` | `64..67` | Ignition outputs, cylinders 1–4 |
| `04..07` | `68..6B` | Injector outputs, cylinders 1–4 |
| `0D` | `71` | Tank ventilation valve output |
| `14` | `78` | Air-mass sensor signal |
| `16` | `7A` | Coolant-temperature signal |
| `18` | `7C` | Main-relay battery voltage |
| `20` | `84` | Air-mass sensor reference voltage |
| `31..32` | `95..96` | SAP valve and pump-relay outputs |
| `38..3B` | `9C..9F` | Catalyst-damaging misfire, cylinders 1–4 |
| `3C` | `A0` | Aggregate catalyst-damaging misfire |
| `3E` | `A2` | No matching PRG description found; unresolved |

These masks inhibit the plausibility monitor; they are not a complete list of everything
that can stop or command the pump. In particular, the controller's special electrical-fault
path must be read separately from monitor inhibition.

## 6. Reference coverage and remaining work

**Follow-up:** [indirect links and record recovery](q28g-links-and-recovery.md) now
executes original record discovery and bounded interrupted-write/corruption recovery,
classifies the 57 indirect sites, and adds diagnostic/scheduler dispatcher routes.
The limitations below describe this earlier stage; real flash and arbitrary execution
coverage remain unverified.

The audit combines all exported direct references to named SAP state/calibrations,
four-byte literal scans including sign-extended RAM forms, resolved caller edges,
data-table pointers, and explicit shared startup/retention helpers. Every selected
instruction is checked against canonical ROM bytes.

The resulting graph is deliberately broader than the core controller. Shared DTC,
startup and record-management code has other responsibilities. The presence of a
function in the graph does not mean the whole function is exclusively SAP-related.

The literal scan also finds address-register loads and embedded descriptor fields that
Ghidra does not report as direct dereferences at that exact byte offset. The CSV retains
these rather than hiding them. Lack of such a reference is not by itself a missing function.

Open items remain explicit:

1. Physical driver identity, response timing and electrical error encoding upstream of the tested QSPI path.
2. Runtime reachability of the new snapshot candidate.
3. Full record-discovery/recovery behavior and real flash/power-cycle validation.
4. Physical output polarity, ADC scaling and ECU oscillator/time-base measurement.
5. Interrupt interleavings, arbitrary computed accesses and all engine trajectories.

This is a deeper, reproducible Q28G software map, not a claim that an open-ended hardware
system has been exhaustively proven. The previous OFF prototype stays emulator-only.

## Reproduction

```sh
python tests/native_secondary_air_q28g_lifecycle.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/q28g-lifecycle-results.json
python tools/audit_q28g_sap_closure.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence PATH_TO_RAW_EXPORT --best2 PATH_TO_BMS46DS1.best2.json --output local-work/q28g-sap-audit
```

Apply `ApplySecondaryAirQ28gLifecycle.java` to a copy of the integration-annotated project.
Use its `verify` mode after packing/reimporting. The older annotation scripts' verification
expects 757 functions and should be run **before** this follow-up adds the candidate.
The combined Python verifier accepts `--integration-notes 24 --lifecycle-notes 22
--include-snapshot-candidate` and verifies the exact four new instructions as the only
allowed disassembly additions.
