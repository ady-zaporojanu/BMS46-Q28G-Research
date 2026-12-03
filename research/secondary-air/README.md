# Q28G secondary-air system research

Exact firmware: `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Date: 2026-11-20. Offline inspection and bounded native tests only.

**Latest Q28G-only follow-up:** [channel events and SAP recovery](q28g-channel-events.md), 3,826 cases / 3,834 top-level calls. Complete1B9C8 and1964E instruction coverage with real callees, event/phase gates, local correction, duplicate ticks and actual fault qualification. Seven new comments in the [cumulative archive](../../materials/ghidra/Q28G_SAP_channel_events_annotated.gzf); [verification](q28g-channel-events-project-verification.json). Known direct recovery callers now have selected executable evidence; normal scheduler and physical timing remain open.

**Previous Q28G-only follow-up:** [fault publication, CH0 recovery and SAP command transitions](q28g-fault-recovery.md),5,024 cases /5,328 top-level invocations. Resolves secondCH0 entry through the actual synchronous set_DTC child, corrects the preceding uncertainty, and verifies phase-marker writers and selected fault/controller ordering. Seven notes in the [cumulative archive](../../materials/ghidra/Q28G_SAP_fault_recovery_annotated.gzf), with [verification](q28g-fault-recovery-project-verification.json). Physical timing and remaining callback paths stay open.

**Previous Q28G-only follow-up:** [shared watchdog reload producers](q28g-watchdog-reload.md), 1,745 cases / 2,807 top-level calls. Whole dynamic producer, selected CH0 paths and seven integrated countdown/refresh sessions; seven notes in the [cumulative archive](../../materials/ghidra/Q28G_SAP_watchdog_reload_annotated.gzf), with [reimport verification](q28g-watchdog-reload-project-verification.json). Shared recovery state, not SAP activation settings; real IRQ timing remains open.

**Previous Q28G-only follow-up:** [reset dispatch and watchdog ordering](q28g-reset-dispatch.md), 3,406 cases and a no-completion control. Entire1B7D6/1B636/1BC48 bodies run with actual children; confirms priority-dependent decisions, countdown ordering and completion-dependent SAP cleanup. Seven comments in the [cumulative archive](../../materials/ghidra/Q28G_SAP_reset_dispatch_annotated.gzf); [verification](q28g-reset-dispatch-project-verification.json). Other callers and full timing remain unverified.

**Previous Q28G-only follow-up:** [counter/startup-state lifecycle](q28g-counter-lifecycle.md), 4,356 cases and 98,674 original-function/slice calls. Connects original state writers, low-speed producer, elapsed counting and complete runtime SAP reset. Distinguishes a removed injected freeze from a producer-driven low-speed witness, and the effect of inserting reset. Seven comments in the [cumulative archive](../../materials/ghidra/Q28G_SAP_counter_lifecycle_annotated.gzf); [verification](q28g-counter-lifecycle-project-verification.json). Full reset dispatch and physical feasibility remain open.

**Previous Q28G-only follow-up:** [ramp target-cap reachability](q28g-ramp-reachability.md). 65,536 stock-word arithmetic checks, 1,025 sampled initializations, 16 sessions and166,445 native function/slice calls. Distinguishes a progressing-counter exclusion bound from two synthetic frozen-counter/cycling witnesses. Seven cumulative comments in the [new archive](../../materials/ghidra/Q28G_SAP_ramp_reachability_annotated.gzf); [fresh-import verification](q28g-ramp-reachability-project-verification.json). Physical feasibility and full callback integration remain open.

**Previous Q28G-only follow-up:** [input producers and exact comparison boundaries](q28g-input-links.md), 31,256 integrated cases using original callees. Covers selected voltage/temperature/lambda/RPM paths, with prior load/flow units reconciled separately. Nine new notes in the [cumulative archive](../../materials/ghidra/Q28G_SAP_input_links_annotated.gzf); [fresh-import verification](q28g-input-links-project-verification.json). Synthetic inputs and partial paths; full scheduler and physical calibration remain open.

**Previous Q28G-only follow-up:** [controller and monitor sessions](q28g-controller-sessions.md): 90 scenarios / 34,738 original-function calls and a no-completion control. Establishes same-call automatic restart after test cleanup, timeout/output ordering and override-gated stop. Eight cumulative notes in the [new archive](../../materials/ghidra/Q28G_SAP_controller_sessions_annotated.gzf); [fresh-import verification](q28g-controller-sessions-project-verification.json). Selected trajectories only; real scheduler and physical outputs remain open.

**Previous Q28G-only follow-up:** [integrated system-test start/stop/result](q28g-system-test-chain.md), 75,584 native/model checks and one no-completion control. Actual callback/init/reset/table/pump bodies run without call stubs. Confirms result consumption, retained prior result on restart and deferred output effects of stop. Nine notes and three dispatcher names in the [latest cumulative archive](../../materials/ghidra/Q28G_SAP_system_test_annotated.gzf); [fresh-import verification](q28g-system-test-project-verification.json). Controller progression remains open.

**Previous Q28G-only follow-up:** [actual internal diagnostic request-to-output chain](q28g-actuation-chain.md), 26,632 native/model checks and one no-completion control. Runs dispatcher, pump/valve callbacks and real output helpers together without call stubs. Adds eight cumulative Ghidra notes and one alias-preserving name. See the [coverage and remaining questions](q28g-coverage-and-open-items.md), [archive from that stage](../../materials/ghidra/Q28G_SAP_actuation_chain_annotated.gzf) and [fresh-import verification](q28g-actuation-chain-project-verification.json).

**Previous Q28G-only follow-up:** [indirect links, scheduler and record recovery](q28g-links-and-recovery.md).
Classifies all 57 previously listed indirect sites in their calling contexts and adds
five dispatcher sites / nine context-specific edges. Includes 5,120 diagnostic dispatch
cases, 1,000 scheduler ticks, original record discovery, three save/restore cycles,
17 interrupted-write boundaries and two corruption probes. The
[annotated program from that stage](../../materials/ghidra/Q28G_SAP_links_annotated.gzf)
adds 74 comments while preserving the prior analysis and firmware bytes.
See [fresh-import verification](q28g-links-project-verification.json).

**Previous Q28G-only follow-up:** [lifecycle, retained records and indirect-reference audit](q28g-lifecycle-analysis.md).
Includes 77,770 native lifecycle cases/steps plus 2,311 driver-path cases, QSPI status
preprocessing, conditional save/restore of SAP score/readiness, and an explicitly
unreferenced 28-byte code candidate. That [annotated Ghidra program](../../materials/ghidra/Q28G_SAP_lifecycle_annotated.gzf)
and [fresh-import verification](q28g-lifecycle-project-verification.json) preserve the
prior analysis and original firmware. The scope of current work is Q28G only.

| Topic | Evidence |
| --- | --- |
| Indirect dispatch, scheduling and original record recovery | [Latest links report](q28g-links-and-recovery.md), [bindings JSON](q28g-resolved-links.json) |
| Controller, monitor, calibrations and RAM | [Consolidated software map](complete-analysis.md) |
| Readiness, diagnostic status and TPU wrapper | [Integration report](integration-analysis.md) |
| Startup, retained data, electrical decoding and QSPI | [Q28G lifecycle report](q28g-lifecycle-analysis.md) |
| Direct references, pointer literals and shared helpers | [Q28G closure JSON](q28g-reference-closure.json), [pointer CSV](q28g-pointer-audit.csv) |
| Corrected TunerPro descriptions | [Research XDF](../../materials/library/tunerpro/BMS46_Q28G_v1.09_SAP_RESEARCH_CORRECTED.xdf) |
| Calibration-only disable assumptions | [Counterexample audit](configuration-audit.md) |
| Separate code experiment, not hardware validated | [Emulator-only prototype](off-prototype.md) |

**Previous integration follow-up:** [readiness, reporting, TPU command path and firmware variants](integration-analysis.md).
Adds 10,935 native cases, 24 additional Ghidra comments and an exact-code comparison of
41 full-size files. Readiness completion does not imply a passed test; reported pump
status comes from software command parameters, not measured pump operation.
That stage has an [annotated Ghidra program](../../materials/ghidra/Q28G_SAP_integration_annotated.gzf)
and [fresh-import verification](integration-project-verification.json).

**Controller and calibration findings:** [controller, monitor and calibration audit](complete-analysis.md).
Adds 4,631 canonical-ROM native cases, nine calibration tables, 296 direct RAM references,
eight XDF metadata corrections and a Ghidra annotation script. The older XDF's
monitor min/max descriptions were reversed; a valid stock monitoring window is
confirmed. A separate zero DTC-enable entry in this BIN suppresses plausibility-fault
storage despite that valid monitor window; it does not stop the pump. State bit 6
denotes the valve/monitor-active phase, not physical pump
feedback: the pump command precedes that flag during normal delayed-valve startup.

The [corrected XDF](../../materials/library/tunerpro/BMS46_Q28G_v1.09_SAP_RESEARCH_CORRECTED.xdf)
is a separate derivative; original files are preserved. These findings do not make
the off prototype flash-ready.

Separate earlier experiment: [dedicated SAP-off code prototype](off-prototype.md) passes4,200
bounded emulator cases, including the error and diagnostic activation routes.
It preserves the shared lambda-related calibration, but is not flash-ready or
hardware validated. The calibration-only audit below remains valid.

## Confirmed diagnostic on/off commands

| Component | BMW BMS46DS1 jobs | Actuator selector | Native callback |
| --- | --- | --- | --- |
| Secondary-air pump (SLP/SAP) | `STEUERN_SLP`, `START_SEK_LUFT`, `STOP_SEK_LUFT` | `0x58` | `0x2C29E` |
| Secondary-air valve (SLV) | `STEUERN_SLV`, `START_SLV`, `STOP_SLV` | `0x74` | `0x2C21A` |

The PRG Start jobs place255 in command byte4; Stop jobs place0 there. The six-byte
actuator records at `0x150BA` and `0x150C0` connect these IDs to the functions above.
These are diagnostic overrides, not persistent changes to the vehicle configuration.

Both callbacks require nonzero ROM bytes `0xAA15` and `0xAA16` (both stock20).
They set `FF8926.bit7` before argument validation, accept only0 or255 and return0
for accepted values,2 for other values; the unavailable branch returns1.
Rejected intermediate values still set that RAM flag and are not a no-op.

- **Pump callback `0x2C29E`:** sets `FF885A` mask`0x0400`, checks TPU14 parameter
  words `FFFFE4`/`FFFFE6`, and invokes low-level wrapper `0x190B6` with0 or255.
  That wrapper uses TPU channel14 and may be gated by `FF8290.bit15`.
- **Valve callback `0x2C21A`:** sets `FF885A` mask`0x0800`, clears output-shadow
  `FF89A6.bit0` for the Start command, sets it for Stop, then writes shadow to
  `FE60EF`. This is software output-bit polarity, not independently measured pin polarity.

The normal handler consults both override masks, so temporary diagnostic control is
distinct from the normal operating state machine. These checks establish code paths;
they do not guarantee an attached physical pump turns when a request is accepted.

## Configuration gate and normal state machine

`0x2B9B6` controls both outputs. It checks **ROM `0x85D4.bit4`** at `0x2BA04`
and again in its normal-operation gate at `0x2BAF6`. Canonical byte is`0x1D`, so
the bit is set. When clear, the initial reason-selection branch reports code4
in RAM`FF8936`, and the normal activation gate is not entered.
The system-test entry at`0x25068` also tests this bit at`0x25070`.

This is a confirmed feature gate in these paths. It is **not** a verified complete
permanent-disable recipe: the independent diagnostic callbacks, fault-monitoring,
readiness behavior and all downstream dependencies have not been audited as a
single modified configuration. No bit, checksum or firmware file was altered.

**Follow-up correction:** this feature bit also gates the post-catalyst lambda-heater
diagnostic callback and related monitoring. It is **not exclusive to SAP**.
Zero maximum duration is also insufficient in error-state and diagnostic paths.
See [the permanent-disable candidate audit](configuration-audit.md) and its native
counterexamples before interpreting either candidate as a complete disable.

Other normal-operation conditions visible in the handler include operating-state
RAM, diagnostic overrides, elapsed counters, RPM/load thresholds and fault flags.
The historical `Engine_Voltage` label in that routine has not been independently
revalidated here; its raw comparison must not be presented as a proven voltage limit.

`0x2C118` initializes state, commands the pump off, restores the valve off shadow
and loads several tables. Its old name `enable_Secondary_Air_Valve` is misleading:
calling it is not equivalent to switching the pump on.

## Corrections to existing analysis

The old name **`control_Secondary_Air_Valve` at`0x2C29E` actually maps to the pump**
according to the BMW PRG and native selector table. The actual valve callback is
`0x2C21A`. Proposed symbol corrections are saved in
[native-evidence.json](native-evidence.json). They are now applied in the annotated Ghidra programs linked
above; those local artifacts have not been published to GitHub by this follow-up.

Another trap: this PRG's `ECU_CONFIG` returns **literal1** for `SLP_VORHANDEN`,
rather than extracting this feature bit from the ECU response. Therefore that job's
reported presence alone does not prove the installed hardware or firmware gate state.
Some `STATUS_DIGITAL` result comments also contain obvious copied descriptions;
result names, byte extraction and native code must be cross-checked.

## Validation and reproduction

[2,048 native callback cases](native-results.json) cover every byte command0..255,
both prior valve-bit states and both TPU parameter equality states. The ROM was
read-only. The low-level pump wrapper was intercepted and its argument recorded;
TPU hardware was not emulated. The valve peripheral address was passive memory.
The complete scheduler, transport, automatic state machine and physical hardware
were not executed. The zero calibration-gate branch is statically observed, not
tested by altering the stock ROM.

[Evidence](native-evidence.json) includes byte-matched native instruction records,
stock data records, seven full diagnostic jobs with PRG identity, and proposed names.

```sh
python tests/native_secondary_air.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/secondary-air-results.json
```

No vehicle connection or output activation occurred. This report is a local follow-up.
