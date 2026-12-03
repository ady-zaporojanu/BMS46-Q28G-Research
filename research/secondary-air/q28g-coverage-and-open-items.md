# Q28G SAP research coverage and open questions

This is an evidence index, not a completeness percentage. Scope: unchanged
01119700F000Q28G only. “Native” below means original instructions executed in a
bounded software harness; it does not mean an ECU or engine test. Historical
prototype material is not part of the current system-understanding objective.

| Area | Established evidence | Boundary / next useful work |
|---|---|---|
| Normal controller 2B9B6, initialization 2C118 | State bits, reason selection, delays, diagnostic overrides, selected cold-start/error trajectories | Selected controller/monitor sessions now use real output bodies; arbitrary sensor/event trajectories and real scheduling remain open |
| Pump/valve diagnostic commands | Actual request table → dispatcher → callbacks → output helpers now run together | Serial transport and real actuator response untested |
| SAP response monitor and calibrations | Coolant/load/lambda windows, thresholds, inhibiting faults, scoring and corrected XDF labels | Actual measured lambda response, sensor timing and full engine trajectories unverified |
| Fuel multiplier and ramp 2C336 | Prior bound/witnesses now coupled to actual startup-state and low-speed producers; complete runtime reset clears A while retaining elapsed | Selected dispatcher/watchdog/recovery plus fixed and dynamic reload producers now verified; second CH0 entry now resolved via synchronous set_DTC; selected paths of all six known direct recovery callers now execute; full callback timing and physical cap feasibility remain open |
| Diagnostic system-test start/stop/result | Actual three dispatchers, callbacks, reset/init/table/pump bodies run together; all read state/result byte pairs and terminal-result consumption tested | 90 request/controller/monitor sessions establish cleanup, automatic restart, timeout and result ordering; physical output effects and real scheduling remain open |
| Periodic scheduling | Interrupt/scheduler links, descriptor periods and bounded native enqueue/dispatch | Scheduler callback bodies and IRQ frame/RTE substituted/outside prior test; tick-to-time calibration and interleavings open |
| Electrical diagnosis / QSPI | Descriptor/callback chain, injected receive-data processing and fault mapping | Identify physical driver and validate actual electrical status encoding/timing |
| Readiness and reporting | Completion edges, cached score, BMW/OBD reporting, distinction between done and passed | Full MIL behavior and real multi-drive-cycle behavior unverified |
| Retained records | Original record discovery, save/restore, block-specific fallback and interrupted-call boundaries | Real flash programming/erase, torn writes and power collapse untested |
| Indirect references | Prior 57 sites classified; five further dispatcher sites / nine contextual edges recorded | Context-qualified static bindings do not exclude arbitrary computed references |
| Snapshot candidate 2ABCC..2ABE7 | Original instructions tested, no resolved caller or pointer found | Runtime reachability remains unknown; not a usable service command |
| Monitor fault index 3E / external A2 | Included in blocking mask | No matching PRG description found in prior audit; physical meaning unresolved |
| Inputs and units | 31,256 producer-consumer cases connect selected voltage, temperature, lambda and fallback RPM paths; load/flow units reconciled from prior evidence | Complete parent callbacks, fault/substitution integrations, learned-correction physical meaning and hardware calibration remain open |
| Physical outputs | Software port shadow, TPU request/priority/parameter semantics | Pump feedback, valve polarity, pins, oscillator and actual timing require electrical evidence |

## Source reports

- [Channel events, phase windows and duplicate-tick recovery](q28g-channel-events.md)

- [Fault publication, synchronous CH0 recovery and direct SAP transitions](q28g-fault-recovery.md)

- [Shared watchdog reloads, mode transitions and producer/countdown sessions](q28g-watchdog-reload.md)

- [Complete reset dispatch, watchdog and completion dependency](q28g-reset-dispatch.md)
- [Counter/startup-state writers and complete runtime reset](q28g-counter-lifecycle.md)
- [Ramp bound, constructive cap witnesses and counter-freeze controls](q28g-ramp-reachability.md)
- [Core controller, monitor, calibration and RAM inventory](complete-analysis.md)
- [Readiness, output-wrapper and reporting integration](integration-analysis.md)
- [Startup, QSPI, retention and reference closure](q28g-lifecycle-analysis.md)
- [Indirect links, scheduling and original record recovery](q28g-links-and-recovery.md)
- [Actual diagnostic request-to-output chain](q28g-actuation-chain.md)
- [Input producers, filtering and exact comparison boundaries](q28g-input-links.md)
- [Controller/monitor sessions and output-state ordering](q28g-controller-sessions.md)
- [Integrated system-test start/stop/result chain](q28g-system-test-chain.md)
- [Broader output calculation chain](../mixture/output-correction-chain.md)
- [Later input producers and battery-offset sources](../mixture/output-parameter-sources.md)

## Practical continuation order

1. Extend the now-integrated request/controller/monitor sessions with real elapsed-counter and scheduler execution; retain the explicit TPU completion model.
2. Extend the reconciled input links to producer fault/substitution paths and intervening callback state changes; physical scaling of the second voltage input remains unverified.
3. Extend normal10DBC capture/scheduler and status-1 paths, then complete10C26/10D8A progression. Selected paths of all six known1BC48 callers now execute;1B9C8 and1964E have full instruction coverage. Actual TPU status generation, broader DTC history and physical IRQ timing remain open.
4. Integrate scheduler callbacks and reset/timeout transitions incrementally, recording the remaining hardware substitutions.
5. Use documented hardware measurements for physical timing, driver status and output polarity; static analysis alone cannot establish them.

The existing graph and tests are substantial, but neither a file count nor a passing
test count establishes “everything SAP is known”. Every remaining boundary above
is retained explicitly instead of being marked complete by inference.
