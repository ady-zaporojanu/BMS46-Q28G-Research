## Follow-up: channel rebuild and recovery loops

[Complete helpers and bounded central recovery loops](output-recovery-loops.md): 12,544 checks, 107 complete-routine instructions and 33 slice instructions reached. Resolves the function11/function14 split, eight rebuild calls and conditional4000 retention after resume. Original dependencies run with explicit request completion; parent prefix/tail and hardware behavior remain open.

## Follow-up: output inhibit transitions

[Four complete transition routines and explicit peripheral acknowledgement](output-inhibit-transitions.md): 79,680 cases plus two no-completion controls. All 160 main-body instructions reached; single clear-4000 instruction checked exhaustively. The 4000 and 8000 bits have distinct producers and clear paths. No call stubs; request completion is modeled, not physical TPU execution. Full recovery remains open.

## Follow-up: channel masks and reference writers

[Three complete mask helpers, selected reference writers and no-stub pipeline](output-flags-and-reference.md): 265,256 cases. All 36 helper instructions and 24 selected writer instructions reached. The three callbacks manipulate RAM masks; the complete producer/correction/producer sequence runs for 1,000 scenarios without call stubs. Parent synchronization, high inhibit-bit lifecycle and physical timing remain open.

## Follow-up: channel phase wrapping and write gates

[Complete 19F96 with real producer integration](output-phase-and-gates.md): 136,528 cases, all 67 instructions reached. Establishes signed modulo30720, four channel bases, strict byte-distance threshold30 and low-byte force precedence. The 2,000 integration cases have no call stubs. Physical phase units and peripheral timing remain open.

## Follow-up: output parameter sources

[Eight descriptors, complete producer and selected period slices](output-parameter-sources.md): 396,501 cases. Resolves FF84B0 selection, FF84B4 target generation and indirect FF84B1 battery-curve writer. Four canonical instruction exclusions are documented. Period divide/store is checked for every bounded input, but the full synchronization handler and physical timing remain unverified.

## Follow-up: bounded output submission and signed target slew

[Complete 1A250 and 1A05E, including integrated caller tests](output-driver-and-slew.md): 136,917 cases, all 123 instructions reached. Establishes the dynamic cap, shadow update despite inhibit flags, register division, accumulation and signed step of ten per call. Bypass flags copy the target immediately. Registers are memory-backed; peripheral timing and final physical units remain open.

## Follow-up: complete output correction and channel submission

[Full 1C346 calculation, conversion and four-channel arguments](output-correction-chain.md): 76,239 bounded native/model cases; all 206 consumer instructions reached. Includes fault-gated factors, signed-offset edge behavior, saturation and the lookup/linear boundary. Six canonical lookup exclusions and downstream helper stubs are explicit. Electrical timing, final units and channel-to-cylinder assignment remain open.

## Follow-up: startup multiplier and event counter

[Factor arithmetic, CH1 event source and timer slots](start-factor-event-counter.md): 70,042 cases, all 103 selected instructions reached. Confirms FF84A4 uses denominator 256; FF8270 counts selected handler events rather than an established seconds scale. Consumer coverage is explicitly limited to its first 21 instructions. Hardware cadence and downstream output conversion remain open.

## Follow-up: startup-state lifecycle and shutdown-save dispatch

[Complete state updater, throttle-reference edge and shutdown gate](start-state-lifecycle.md): 42,328 cases, all 125 updater and 46 gate instructions reached, original lookup/timer getters and explicit diagnostic/event/shutdown stubs. Ten curve links and a static shutdown-to-retained-writer call are documented. Physical units of the mapped word and real timing remain open.

## Follow-up: throttle reference retention and recovery

[Retained block, CRC, predecessor recovery and defaults](throttle-retention.md): 64 bounded native cases verify both bytes of `FF9802`, entire-block copying, 17 programming-call boundaries and all 16 single-bit corruptions of the newest reference. The canonical learned snapshot is 6932; reset/default is 12800. Original discovery/CRC/restore execute, while flash programming is modeled. Write scheduling and physical power-loss behavior remain open. Earlier sections retain their original checkpoint scope.

## Follow-up: throttle reference learning and state thresholds

[Reference learning, two threshold curves, initialization and selected reset](throttle-reference-learning.md): 216,484 cases; 186/195 selected instructions reached, with nine canonical/table exclusions documented. The low state threshold changes with coarse RPM; the upper threshold remains 160. Reference learning is clamped, but a separate flag-edge increment wraps. Reset bit5 restores 12800; diagnostics expose its high byte with unit `[1]`. Nonvolatile persistence and real scheduling remain open.

## Follow-up: intake-air temperature and throttle axes

[Complete sensor-processing bodies and diagnostic conversion links](intake-throttle-signals.md): 348,760 cases, all 240 main-body instructions reached, real lookup/filter with three documented helper exclusions. Establishes nominal control-temperature axes for `9048`, `8FCE`, `910E`; distinguishes internal `FF848E` from diagnostic `FF848F`. Includes replacement and zero-divisor behavior. Physical throttle angle, adaptation sources and hardware timing remain open. Earlier sections below describe their original checkpoints.

## Follow-up: load parameter sources and mapped estimate

[Eight calibration sources, stopped-sensor plausibility and corrected mapped-estimate name](airload-parameter-sources.md): 335,233 native/model cases, 93/93 selected body instructions and 36/36 byte-filter instructions reached. Four lookup fallback instructions are excluded by strictly increasing canonical axes. Includes real sequential loader/consumer execution, constant cap/unity gain, RPM-dependent weights and a feedback link. Physical scaling of `FF8322` and `FF848E` remains open.

## Earlier stage: airflow accumulation and complete load producer

[Signed sensor accumulation, measured/filtered/replacement load and exact packing](airload-producer.md): 145,975 native/model cases plus three invalid-state divide checks. All 40 accumulator instructions and 258/260 load-producer instructions reached; four total exclusions including the filter are justified by arithmetic bounds. Real lookup and filter execute. Replacement-flow byte wrap, retained values and diagnostic-request boundaries are explicit. Electrical calibration and asynchronous timing remain open.

## Earlier stage: coolant control and load diagnostic units

[Coolant filtering, substitution, initialization and diagnostic load/flow units](coolant-load-scaling.md): 221,344 cases, all 177 main-routine instructions reached, plus 77/80 helper instructions with three explicit exclusions. Two temperature axes are identified. The subsequent airflow/load stage above completes the selected producer bodies under its documented test boundaries.

## Follow-up: RPM scale and signed change

[Diagnostic conversion, two complete speed producers and signed-change encoding](rpm-signal-scaling.md): 204,776 cases, 187/187 producer instructions reached. Three curve inputs are now linked to a nominal 40-rpm coarse scale with explicit rounding; `A432` is linked to the decreasing-speed signal. Other physical axes and elapsed-time derivatives remain open.

## Follow-up: threshold sources and ASC inhibit

[Seven raw curves, initialization, threshold selection and ASC receive/intervention](overrun-calibration-asc.md): 348,421 native/model cases, 315/315 instructions reached. The external inhibit bit is traced into accepted packet modes and retention/clearing branches. Physical units and real packet transport remain outside the verified scope. Earlier sections below are stage snapshots.

## Follow-up: overrun-cut trigger identified

[Trigger predicates, diagnostic mapping and three task groups](overrun-trigger.md) link `FF84E5.bit7` to `STAT_SCHUBAB_EIN`. Original producer body tested under an explicit hardware-helper boundary; 280/286 instructions reached, six excluded by canonical constants. No firmware modification.

## Follow-up: secondary status producers and scheduling

[Complete producer, selective initializer and real periodic queue checks](secondary-lambda-producers.md): 209,262 native/model cases, 345/345 producer instructions and 8/8 initializer instructions. Support phases, diagnostic blocking and the handshake are now traced into their producer. The full trigger producer remains a separate follow-up.

## Follow-up: complete secondary bias state machine

[Activation, expiry, signal stop and retained front phase](secondary-bias-state.md): 23,628 native/model checks, 117/117 instructions, real curve lookup and cumulative Ghidra annotations. The catalog now includes native caller evidence for all ten descriptors; physical axes remain unverified raw values.

## Follow-up: parameter sources

[Front parameter tables and secondary phase path](lambda-parameter-sources.md), with native lookup verification and an explicitly graded raw catalog. Older sections remain stage snapshots.

## Follow-up: readiness and permission

[Complete permission/state routine and coupled controller checks](lambda-readiness-permission.md). Earlier sections below are stage snapshots.

## Follow-up: complete front lambda controller

[Full controller execution and findings](front-lambda-controller.md), including filtering, switching, hold, clamping and DTC requests. Previous sections below remain historical stage snapshots.

## Follow-up: diagnostic and learned-correction chain

See [the new analysis](diagnostic-adaptation-chain.md): 85,950 native cases, three diagnostic channels, learning eligibility and fuel application. The inventory below remains the earlier context-stage snapshot.

# Q28G — inventar amestec și clarificarea erorii 8D

## Rezultatul acestei continuări

Analiza amestecului există deja; nu pornim de la zero. Inventarul selectează
57 de funcții din catalog după denumire, categorie și legături cunoscute:

| Dovezi disponibile | Funcții |
|---|---:|
| Execuție nativă verificată în această etapă | 1 |
| Teste de execuție consemnate anterior, nerepetate aici | 14 |
| Transfer prin identitate de cod și analiză statică | 11 |
| Catalog sau analiză statică, fără test de execuție identificat în inventar | 31 |

Aceste numere nu reprezintă procentul descifrat al amestecului. Selecția nu
include automat fiecare funcție care poate influența injecția. O denumire sau
un calificativ HIGH moștenit nu înseamnă verificare completă pe Q28G.
Inventarul păstrează explicația dovezii originale pentru fiecare funcție.

**Clarificare nouă:** funcția `0x01E05A`, numită anterior
`handler_Lambda_Regulation`, gestionează un context asociat erorii BMW `8D`
și o cerere condiționată către mecanismul de ștergere a erorii. Nu este
calculul principal al corecției de amestec. Denumirea nouă în Ghidra este
`Mixture_DTC8D_TrackContextAndRequestClear`; numele vechi rămâne ca alias.

Verificare: **8.982 cazuri native**, toate cele **100 de instrucțiuni** ale
funcției executate în ansamblul testelor, comparație RAM în afara stivei și
verificarea registrelor păstrate. Nu înseamnă toate combinațiile posibile de
stare. Apelul intern pentru administrarea erorilor a fost înlocuit cu un
capturator de argumente; stocarea și temporizarea DTC nu sunt emulate aici.

## What was already present

- `01C346`: main fuel calculation / TPU submission; catalog records 1,216
  complete native cases. This step does not rerun that earlier harness.
- `01C626`: demand conversion / TPU parameter submission; 3,520 prior wrapper
  cases recorded, also not rerun here.
- `020766`: per-channel Q14 factor updates; 1,760 prior cases recorded.
- `01D9CE get_Lambda`, `01CF5C handle_Lambda2` and related routines have inherited
  byte-identity/static evidence, distinct from the native tests above.
- Front-sensor test `01D552`, rear adaptation routines `02AD0A`, `02B212`,
  `02B2AE`, and reset group semantics remain incomplete in the consolidated map.
- Existing EDIABAS analysis and vehicle captures include
  `STATUS_LAMBDA_INTEGRATOR_1`, `STATUS_LAMBDA_ADD_1`, `STATUS_LAMBDA_MUL_1`.
  The availability of those jobs does not establish every underlying RAM
  producer or its complete firmware control path.

## Native finding at 01E05A

Firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Only canonical `01119700F000Q28G` was tested. No claim for revision 7510883.

The existing EDIABAS table describes external fault `8D` as
`Lambdaregelung Regelanschlag` (lambda regulation at its limit).
The function is called from scheduler callback `1096E`, call site `10A8E`.

### List handling is order-dependent

For each of `FF96BF` entries starting at `FF96C0`, the function sets or clears
`FF984B.bit2` based on whether `(entry - 100) & 255 == 0x29` (entry `8D`).
Thus the **last entry** determines the result. An empty list clears the bit.
Examples verified on original instructions:

| List | Resulting presence bit |
|---|---|
| empty | clear |
| 8D | set |
| 8D, 00 | clear |
| 00, 8D | set |

This is an observation, not a diagnosis of a BMW software bug. Upstream list
ordering and intended invariants still need analysis. No patch is suggested.
If bit2 is clear, the routine zeroes all three context bytes `FF9849..FF984B`.

### Capture and reuse of context

If `FF8504` has bit6 or bit7 set, context bit1 is latched. If context bit0 is
not yet set, the function stores:

```text
FF9849 = max(byte[FF8334] - 9, 0)
FF984A = byte[FF837C] - floor((51 * byte[FF837C] + 128) / 256)
FF984B.bit7 = (byte[FF8316] > byte[ROM85E2])
FF984B.bit0 = 1
```

The two raw-input threshold bytes are **not identified as fuel trims**.
Their physical units are not newly established in this test. ROM `85E2` is159
(71.25 C using the previously documented coolant conversion); equality belongs
to the lower side. This is a context split, not a cooling target.

Once context exists, the original function requests `254CE(0x29, 0, 1)` only
when all the following hold:

- `FF84F6.bit0` is set.
- Context bit1 is clear.
- `FF875A >= FF9849` and `FF875C >= FF984A`.
- Current coolant is on the same side of `85E2` as stored in context bit7.
- `FF9635.bit5` is set (the shared fault status at `FF960C + 0x29`).

The request does not prove that the error is physically resolved or immediately
removed from storage. The shared helper has further gates and its complete
storage/debounce path was not executed in these tests.

### Links retained for further work

- Static instructions at `21FC4..21FDA` update `FF875A`/`FF875C` only when
  incoming `D6b`/`D4b` are greater. Full producer semantics remain separate.
- `init_Lambda1` clears context flag bits1/2 at `1D4FE` and `1D502`.
- Existing adaptation reset code zeroes the three context bytes at
  `2DE46`, `2DE4C`, `2DE52`. No lambda-only reset selector is inferred.
- The bytes are inside the previously documented retained adaptation region.
  This step did not retest flash save/restore or perform any ECU reset.

## Artifacts and reproduction

- [Inventory CSV](inventory.csv): 57 selected functions and their actual evidence tier.
- [Inventory and references](inventory.json): direct references and caller.
- [Native results](native-fault-context.json): case groups and executed addresses.
- [Annotated Ghidra program](../../materials/ghidra/Q28G_mixture_context_annotated.gzf).
- [Project preservation report](project-verification.json).

```text
python tests/native_mixture_fault_context.py --rom CANONICAL.bin --output research/mixture/native-fault-context.json
python tools/inventory_mixture.py --raw PREVIOUS_PRIVATE_EXPORT
```

The native harness uses Unicorn 2.1.4 and the existing `native_machine.py`.
It executes a bounded M68020-compatible subset, not a complete CPU32 engine model.
`ApplyMixtureContextFindings.java` appends ten comments and changes one function
name on a **new copy** of the cumulative thermal project. `verify` mode checks
these annotations. Firmware bytes, prior comments and all function bodies must
remain unchanged; the packed project is reimported to check preservation.

Next useful work: consolidate the actual correction path around `01D9CE` and
the rear adaptation chain, linking diagnostic results to RAM producers; trace
the upstream ordering of the fault list before explaining the order-dependent
context behavior as a vehicle-level effect. No new XDF gain or repair claim is
derived from this context routine.
