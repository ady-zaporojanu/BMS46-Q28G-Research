Latest local research: Q28G fault publication and SAP recovery (`research/secondary-air/q28g-fault-recovery.md`). 5,024 cases / 5,328 top-level calls. Resolves the second CH0 entry through its own synchronous set_DTC child; verifies phase-marker creation/clear and real DTC-to-SAP command ordering. Seven cumulative notes, correction of the preceding reachability uncertainty, no firmware changes or ECU access.

Earlier stage: Q28G shared watchdog reloads and SAP recovery (`research/secondary-air/q28g-watchdog-reload.md`). 1,745 cases / 2,807 top-level native calls, all157 instructions of the dynamic reload routine and seven producer/watchdog sessions. Confirms fixed120, wrapping period-derived reload, inhibit release and refresh-versus-expiry. Seven cumulative notes; real interrupt timing remains open.

Earlier stage: Q28G SAP reset dispatch and watchdog ordering (`research/secondary-air/q28g-reset-dispatch.md`). 3,406 cases plus a no-completion control, complete original dispatcher/watchdog/recovery bodies and real callees. Establishes channel-priority decisions, reset on countdown callN+1, and cleanup pending on peripheral completion. Seven cumulative comments; physical timing and other reset callers remain open.

Earlier stage: Q28G SAP counter and startup-state lifecycle (`research/secondary-air/q28g-counter-lifecycle.md`). 4,356 cases / 98,674 original-function or slice invocations. Real state updates clear the earlier injected freeze at speed20; real low-speed code can sustain a different freeze, while complete runtime reset clears SAP accumulation and retains elapsed time. Seven cumulative notes; reset-dispatch timing and physical reachability remain open.

Earlier stage: Q28G SAP ramp reachability (`research/secondary-air/q28g-ramp-reachability.md`). All65,536 coherent stock temperature words satisfy a no-cap bound when the counter progresses. Two synthetic frozen-counter/off-re-entry sessions reach the cap from original initialization; two frozen-only controls do not. 166,445 native function/slice invocations, seven cumulative comments. Physical reachability and full callbacks remain unproved.

Earlier stage: Q28G SAP input sources and exact comparison boundaries (`research/secondary-air/q28g-input-links.md`), 31,256 producer-consumer cases with original callees. Connects voltage/temperature/lambda/RPM producers to SAP, corrects the voltage boundary to169 accepted /170 first blocked, and distinguishes RPM bin labels from actual word boundaries. Nine cumulative comments; physical calibration and full scheduling remain open.

Earlier stage: Q28G SAP controller/monitor sessions (`research/secondary-air/q28g-controller-sessions.md`): 90 integrated scenarios, 34,738 original-function calls and one no-completion control. Confirms same-call return to automatic SAP after test cleanup, delayed timeout shutdown and override-gated stop behavior. Eight cumulative comments; actual callees, modeled TPU completion, explicit partial coverage.

Earlier stage: integrated Q28G SAP system-test requests (`research/secondary-air/q28g-system-test-chain.md`), 75,584 bounded native/model checks plus a no-completion control. Actual start/stop/result dispatchers, reset/init, table and pump helpers run without call stubs. Confirms consuming result reads, retained old result on restart, and stop-request versus output distinction. Nine notes and three alias-preserving names; controller progression remains open.

Earlier stage: Q28G SAP request-to-output chain (`research/secondary-air/q28g-actuation-chain.md`), 26,632 bounded native/model cases and a no-completion control. Actual dispatcher, callbacks and output helpers now execute together without call stubs. Distinguishes accepted requests from inhibited output and checks all byte values in the shared complement helper. Eight notes, one alias-preserving name, plus a SAP coverage/open-items index (`research/secondary-air/q28g-coverage-and-open-items.md`).

Earlier stage: channel rebuild and central recovery loops (`research/mixture/output-recovery-loops.md`), 12,544 bounded native/model checks. Three complete routines (107 instructions) and both central channel loops (33 instructions) run with actual dependencies. Proves the selector-dependent 4000 retention and eight rebuild calls; nine notes and two alias-preserving names. Peripheral completion is modeled; full parent recovery and hardware timing remain open.

Earlier stage: output inhibit transitions and peripheral acknowledgement (`research/mixture/output-inhibit-transitions.md`), 79,680 bounded native/model cases plus two no-completion controls. Four complete transition bodies (160 instructions) distinguish the 4000 and 8000 flag lifecycles. Actual helpers run with explicit modeled request completion; no call stubs. Ten notes and three alias-preserving names; full recovery and physical timing remain open.

Earlier stage: channel mask helpers and reference writers (`research/mixture/output-flags-and-reference.md`), 265,256 bounded native/model cases. Resolves three former opaque callbacks as channel-mask operations and checks selected FFFF1A writers. 1,000 three-call scenarios run the original producer, correction/submission and producer again without call stubs. Adds ten notes and three alias-preserving names; parent synchronization and high inhibit-bit lifecycle remain open.

Earlier stage: channel phase wrapping and write gates (`research/mixture/output-phase-and-gates.md`), 136,528 bounded native/model cases. All 67 instructions of 19F96 reached; 2,000 producer integrations now run the real phase routine and lookup helpers without call stubs. Resolves signed wrapping, four bases, byte-distance gating and force precedence. Adds nine notes and one alias-preserving name; physical phase units and TPU behavior remain unverified.

Earlier stage: output gain, battery offset, target and period sources (`research/mixture/output-parameter-sources.md`), 396,501 bounded native/model cases. Eight descriptors, four gain-selection paths, startup/combined target generation, battery-derived additive offset and selected period arithmetic slices. Complete producer and real lookups have four canonical exclusions. Adds ten notes and one alias-preserving name; synchronization lifecycle, phase units and electrical timing remain open.

Earlier stage: bounded output submission and signed target slew (`research/mixture/output-driver-and-slew.md`), 136,917 bounded native/model cases. All 123 instructions of 1A250 and 1A05E reached; 2,000 integrated cases now execute both real downstream routines. Resolves dynamic bounds, shadow-versus-register gates, accumulator behavior and immediate-copy slew bypass. Adds nine notes and two alias-preserving names; TPU timing and physical units remain unverified.

Earlier stage: complete output correction and channel-submission chain (`research/mixture/output-correction-chain.md`), 76,239 bounded native/model cases. Covers all 206 instructions of 1C346, correction order, fault masks, saturation, conversion and four channel submissions. Adds 12 notes and one alias-preserving name. Six lookup exclusions and downstream stubs are explicit; electrical output timing and physical units remain unverified.

Earlier stage: startup multiplier and event counter (`research/mixture/start-factor-event-counter.md`), 70,042 bounded native/model cases. Establishes the unsigned raw/256 startup factor and selected CH1-event source of counter FF8270. All 103 selected instructions reached, including only the 21-instruction consumer prefix. Adds 12 notes and two alias-preserving names; final actuator units and hardware event timing remain open.

Earlier stage: startup-state lifecycle and shutdown-save dispatch (`research/mixture/start-state-lifecycle.md`), 42,328 bounded native/model cases. Resolves the producer behind the throttle-reference state edge, ten curve links and the raw-input/speed shutdown gate. Adds 14 cumulative Ghidra notes and three alias-preserving names. Counter units and physical shutdown remain unverified.

Earlier stage: throttle reference retention, CRC and recovery (`research/mixture/throttle-retention.md`), 64 bounded native cases. Confirms both saved bytes, complete adaptation-block restoration, fallback to a preceding record, and reset defaults when both payloads are invalid. Adds 12 cumulative Ghidra notes and three alias-preserving names. Flash programming is modeled; physical power-loss behavior and write scheduling remain unverified.

Earlier stage: throttle reference learning, thresholds and initialization (`research/mixture/throttle-reference-learning.md`), 216,484 native/model cases. Resolves both state-threshold sources, reference learning/clamping, the separate wrapping increment, selected reset behavior and diagnostic representation. Adds 16 Ghidra notes and three alias-preserving renames; nine canonical-path exclusions are documented.

Earlier stage: intake-air control temperature and throttle-derived axes (`research/mixture/intake-throttle-signals.md`), 348,760 native/model cases. Both complete producers reached (240/240 instructions), with real lookup/filter and three documented helper exclusions. Distinguishes filtered/substituted intake temperature from its diagnostic word and internal throttle position from the rounded, clipped diagnostic percentage. Includes 17 cumulative Ghidra notes and two alias-preserving renames.

Earlier stage: load parameter sources and mapped estimate (`research/mixture/airload-parameter-sources.md`), 335,233 native/model cases. Identifies eight calibration sources, the stopped-sensor check and a mapped-load estimate formerly labeled `handle_Lambda2`. All 93 selected body instructions and 36 byte-filter instructions reached; four lookup exclusions are documented. Cumulative archive and unchanged ROM verified.

Earlier stage: airflow accumulation and complete load producer (`research/mixture/airload-producer.md`), 145,975 native/model cases plus three invalid-state divide checks. Covers signed sensor averaging, real correction lookup/filter, replacement priorities and byte wrap. Four unreachable instructions are justified by canonical bounds. New cumulative Ghidra annotations preserve the previous analysis and unchanged ROM.

Earlier stage: coolant control temperature and diagnostic load units (`research/mixture/coolant-load-scaling.md`), 221,344 cases. Both coolant routines fully reached; real filter/lookup have three explicitly excluded instructions. Documents filtered versus diagnostic temperature, replacement selection, two temperature axes and the load/airflow diagnostic units.

Earlier stage: RPM axis scaling and signed speed-change producers (`research/mixture/rpm-signal-scaling.md`), 204,776 cases and 187/187 producer instructions reached. Diagnostic scale 0.15625 rpm/word unit, nominal coarse scale 40 rpm, exact rounding and negative-change encoding are documented. Three curve input axes now have evidence-backed nominal RPM labels.

Earlier stage: overrun threshold curves and the ASC inhibit path (`research/mixture/overrun-calibration-asc.md`), 348,421 native/model cases and 315/315 instructions reached. Includes seven raw curves, threshold selection, accepted/rejected packet behavior and cumulative Ghidra annotations. Physical scaling and hardware boundaries remain explicit.

Earlier stage: overrun fuel-cut trigger and its diagnostic identity (`research/mixture/overrun-trigger.md`), 92,232 producer cases, 1,024 response checks and the three related periodic task groups. Hardware-helper boundaries and six constant-excluded instructions are explicit.

Earlier stage: secondary lambda status producers and task scheduling (`research/mixture/secondary-lambda-producers.md`), 209,262 native/model cases, selective initialization, diagnostic handshake and original periodic queue/dispatch checks.

Earlier stage: complete secondary phase-bias state machine (`research/mixture/secondary-bias-state.md`), 23,628 checks, retained-phase timing, and a cumulative Ghidra archive with fresh-import verification.

Earlier stage: Q28G lambda parameter sources and secondary phase path (`research/mixture/lambda-parameter-sources.md`), 141,612 native cases and a raw calibration catalog.

Earlier stage: Q28G lambda readiness and permission (`research/mixture/lambda-readiness-permission.md`), complete routine execution and coupled controller tests.

Earlier stage: complete Q28G front lambda controller execution (`research/mixture/front-lambda-controller.md`), 34,223 test cases and cumulative Ghidra annotations.

Earlier stage: Q28G mixture adaptation and diagnostic chain (`research/mixture/diagnostic-adaptation-chain.md`), with native checks and a cumulative Ghidra export.

# BMS46 Q28G — collaborative Ghidra research

**Mixture follow-up:** existing evidence inventory and DTC8D context (`research/mixture/README.md`) distinguish earlier fuel/lambda work from remaining gaps. The cumulative Ghidra update adds ten notes and refines one misleading function name, checked in 8,982 native cases with unchanged ROM.

Reproducible, **offline** reverse-engineering workspace for the BMW/Siemens BMS46
firmware revision **01119700F000Q28G**. Share and review annotations in Git, then
rebuild a local Ghidra project from a firmware image you are entitled to use.

**Download and browse the actual research materials:**
full/partial BINs, XDF/XML and annotated Ghidra program (`materials/README.md`) are
included in this repository. The [complete v0.2.0 collection](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.2.0) also
contains the ready-to-open Ghidra project and historical research.
See MATERIALS.md (`docs/MATERIALS.md`) for usage and provenance.

Română (`README.ro.md`) · Quick start (`docs/QUICKSTART.md`) ·
Findings (`docs/FINDINGS.md`) · Contributing (`CONTRIBUTING.md`) ·
Attribution (`NOTICE.md`) · Reconstruction limits (`docs/RECONSTRUCTION.md`)

**Follow-up research:** map-cooling thermostat and VMAX (`research/thermostat-vmax/README.md`)
includes 40,128 bounded native tests, a newly delimited diagnostic callback and an
XDF target-mode caption correction. The annotated follow-up is separate from the
unchanged v0.2.0 baseline; an application/verification script is provided.
The thermostat transition follow-up (`research/thermostat-vmax/controller-transitions.md`)
adds complete-task trajectories, message-failure cooling requests and a bounded
cold-entry counter-wrap reproduction. Its cumulative Ghidra snapshot retains SAP research.
The thermal-system map (`research/thermostat-vmax/thermal-system-map.md`) adds sensor
filtering/fallback, diagnostic-source distinctions, speed-weighted fan control,
electrical feedback and retained A/C equipment, with 88,722 further cases/steps.


**Q28G secondary-air research:** SAP research index (`research/secondary-air/README.md`)
links controller/monitor calibration, electrical decoding, readiness, retained records,
native tests and the latest annotated Ghidra program. The Q28G lifecycle follow-up
preserves the previous 757 functions and adds one explicitly unreferenced code candidate;
it does not change firmware bytes or establish a flash-ready OFF configuration.
The latest link/recovery analysis (`research/secondary-air/q28g-links-and-recovery.md`)
adds diagnostic and scheduler dispatch, context-qualified indirect targets and native
retained-record recovery tests, with a new annotated Ghidra archive.

This is an extension of existing community research, including
[Bartek0x00/BMS46-Wiki](https://github.com/Bartek0x00/BMS46-Wiki), not a claim of
sole authorship. The isolated CPU32 language derives from Ghidra and the
[CPU32 patch by Brad Ackerman](https://github.com/NationalSecurityAgency/ghidra/commit/fafd1bb00aaca30ee546de0485896ba4de1bacab).
See NOTICE.md (`NOTICE.md`) for licensing and the scope of our additions.

## What is included

| Item | Reconstruction baseline snapshot |
| --- | ---: |
| Functions and body ranges | 756 |
| Address/type comment records | 4,523 |
| Non-default global labels | 3,259 |
| Instruction boundaries, without firmware bytes | 45,151 |
| Data definitions | 3,211 |
| Data-type records / structures | 37 / 10 |
| Memory blocks / flow overrides / bookmarks | 4 / 2 / 47 |

- Text snapshots suitable for diffs and pull requests.
- CPU32_STATUS_V2 language sources, importer, private exporter and verifier.
- Firmware identity checks; no automatic analysis or hardware communication.
- Portable native fan-demand tests: **74,049 bounded cases** on Unicorn's M68020
  common instruction subset. This does **not** validate CPU32 peripherals or a real fan.
- Research notes, confidence rules, open tasks, issue/PR templates and offline CI.

The inherited function-role catalog has 14 CONFIRMED, 116 HIGH and 626 LOW/UNKNOWN
entries. These are historical claim-specific classifications, **not a percentage
of firmware understood**. Later comments contain additional bounded findings;
descriptive names alone are not proof. The project remains research in progress.

## Firmware identity

```text
Revision:  01119700F000Q28G
Size:      262144 bytes (0x40000)
Base:      0x00000000
SHA-256:   d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d
Language:  68000:BE:32:CPU32_STATUS_V2
Ghidra:    12.1.2 (pinned reconstruction baseline)
```

The exact canonical image and matching partial layouts are linked in
the material quick start (`materials/catalog/Q28G_START_HERE.md`). The packed Ghidra
program is under `materials/ghidra/`; mutable project databases are release assets.
Do not substitute another BMS46 revision. Annotations alone do not reconstruct ROM bytes.
The material manifest preserves provenance and unresolved third-party license status.

## Start here

Python 3.10 or later is sufficient for checks and annotation review:

```sh
python tools/validate.py
python -m unittest discover -s tests -p "test_*.py"
```

To open the research in Ghidra, follow QUICKSTART (`docs/QUICKSTART.md`): install the
isolated processor language, supply your canonical ROM, and run the guarded build.
The build creates a new project and verifies it; it refuses existing projects.

## Working together

Use a branch per finding. Discuss an address/routine in an issue, include bounded
evidence and confidence, submit a small annotation diff, then rebuild and verify.
The shared artifact is `annotations/q28g/`, **not** a `.rep` folder that Git cannot
merge. Read CONTRIBUTING.md (`CONTRIBUTING.md`) before exporting changes.

Useful next tasks: physical fan/TPU timing, receive error paths, injector/dwell
units, uncertain function roles, and explicit comparison with other firmware
revisions. See ROADMAP (`docs/ROADMAP.md`).

## Scope

This repository does not flash, patch or code an ECU, and does not connect to
EDIABAS. Disassembly, decompilation and emulator behavior are analysis evidence,
not a guarantee of hardware behavior. The reconstruction preserves the documented
annotation contract, not every internal Ghidra database object.

Original tooling/documentation and inherited MIT material: MIT (`LICENSE`).
Processor extension: Apache-2.0 (`licenses/Apache-2.0.txt`), with provenance in
NOTICE (`NOTICE.md`). Firmware rights are not granted by these licenses.
