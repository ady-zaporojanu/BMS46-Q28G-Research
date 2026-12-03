# Q28G SAP: requests, controller progression and monitor results

Date: 2026-11-20. Exact unchanged `01119700F000Q28G` only, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

The previous [system-test request integration](q28g-system-test-chain.md) stopped
at the dispatcher/callback boundary. This stage runs those requests together with
the actual controller `2B9B6`, monitor `2D142`, pump helper `190B6` and the real
canonical early-return path in DTC routine `254CE`. No callees are replaced.

The important distinction is between **test state**, **output commands**, and
**physical actuator state**. They are not interchangeable.

## Findings established by the integrated sessions

### Completion hands control back to the normal SAP controller

The monitor clears request bytes `FF8929/FF892A` when it finishes, then reports
state `6`, with result `1` for pass or `0` for fail. It does not call the pump
helper or change the valve port directly. Outputs retain their preceding software
state until the controller runs.

At `2BC02`, the controller notices its existing system-test flag, performs test
cleanup, then falls through to normal control at `2BC8E` **in the same invocation**.
The following actual helper-call sequences were asserted after both monitor
completion and explicit stop, with otherwise eligible synthetic inputs:

| Elapsed operand `FF8254` | Calls to pump helper `190B6` | Final software output state |
|---|---|---|
| 0 | `[0]` | Pump parameter off; valve-off shadow |
| 2000 | `[0, 255]` | Pump requested on again by normal control; valve-off shadow while the normal delay begins |
| 7000 | `[0, 0]` | Cleanup followed by normal elapsed-limit shutdown |

The numeric operand is an internal counter, not seconds. Other inputs, prior
flags and call orders can select other paths. This is not a permanent stop latch.
The factor `FF8928` returns from test value `154` to neutral `128` during cleanup.

### Terminal result and timeout do not mean immediate output shutdown

With an eligible sample on each monitor call:

- Lambda high byte `0` or `79`: 20 settling calls, then 100 qualifying samples;
  terminal result `6/1` on monitor call 120.
- High byte `80`, `81`, `103` or `255`: 20 settling calls, then 200 accepted but
  nonqualifying samples; terminal result `6/0` on call 220.
- High byte `90` prevents sampling in the timeout sessions. The 1200th controller
  call still requests on and increments `FF8934` to 1200. The next monitor call
  reports `7/0`; only the following controller call takes the timeout-off branch.

Pass/fail clears both request bytes. In contrast, timeout leaves them set, and
leaves `FF8934` at 1200. Repeated controller calls therefore remain in its
timeout-off branch until the stop request clears the requests.

Reading state `6` or `7` returns the old result and consumes it to `5/0`, as already
proven in the preceding stage. These integrated sessions additionally establish
that the read neither changes the output parameters nor clears pending timeout
requests. State `5` alone is not evidence that the physical pump is off.

### Explicit stop is subject to earlier controller gates

The stop callback itself changes requests/state/result, not output commands.
Introducing diagnostic override mask `0400`, `0800` or `0C00` before stop makes
the controller take its earlier override gate and preserve the active software
output state. Removing that mask in the test fixture allows cleanup to execute.
This is a controlled external-state perturbation, not a demonstrated real
diagnostic-client sequence that sets and clears those masks.

The reason byte `FF8936` remains `1` in these scenarios because the existing test
flag has priority over the override reason `5` in reason selection. A single
reason code does not enumerate every active gate.

### Real DTC calls preserve the known canonical gate behavior

Failure actually enters `254CE(0x33, 8, 1)`. Success enters
`254CE(0x33, 0, 1)` only when seeded `FF963F.bit5` is set. Canonical byte `AA17`
is zero; the real routine returns without changing that seeded status. The
monitor can therefore produce a pass/fail result independently of stored DTC
changes. This does not establish OEM originality of the research BIN or explain
why its byte has that value. No calibration was changed.

## Reproducible checks and coverage

[`native_sap_controller_sessions.py`](../../tests/native_sap_controller_sessions.py)
completed **90 scenarios / 34,738 original-function calls**, plus one intentionally
unfinished no-completion control:

- 72 result scenarios: six lambda high bytes, two prior-DTC states, three elapsed
  operands, and one or two monitor calls per controller call.
- 12 stop scenarios: stop after 0, 1, 21 or 1199 controller calls, at three elapsed
  operands.
- Three timeout scenarios and three stop-under-override scenarios.
- The additional negative control waits at `185CC` after 2000 instructions with
  `FF8934=1` and test flag set, but the valve-off shadow still present. The counter
  increment precedes successful output completion; this is not atomic rollback.

The call count includes initialization for that negative control. Calls are
checked steps within scenarios, not 34,738 independent engine operating points.

| Function | Instructions executed in this stage | Total defined instructions |
|---|---:|---:|
| Controller `2B9B6` | 251 | 478 |
| Monitor `2D142` | 316 | 493 |
| DTC `254CE` | 37 | 407 |

Unexecuted addresses are retained in the [coverage report](q28g-controller-sessions-coverage.json).
These numbers deliberately do **not** claim complete branch or SAP coverage.
See [native results and scenario details](q28g-controller-sessions-native.json)
and [Ghidra preservation/reimport verification](q28g-controller-sessions-project-verification.json).

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
# Export a private instruction snapshot using ghidra_scripts/ExportPrivateEvidence.java.
python tests/native_sap_controller_sessions.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot '<exported snapshot directory>' --output research/secondary-air/q28g-controller-sessions-native.json
python tools/build_sap_controller_session_annotations.py
```

## Ghidra artifact and remaining boundaries

The [cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_controller_sessions_annotated.gzf)
adds eight comments and preserves all existing names, aliases and earlier research.
The firmware remains unchanged. No ECU communication, flashing or publication
was performed.

The harness uses original ROM instructions in the existing M68020 fixture with
the documented RAM aliases. TPU request completion is explicitly modeled at
`185C4`; `FE60EF` is passive memory. Sensor values, diagnostic request buffers and
call schedules are supplied by the fixture. Neither the actual periodic scheduler
nor sensor producers execute here. Electrical polarity, relay behavior, actual
engine response, elapsed time and peripheral failures remain unverified.

Next useful work: reconcile the SAP input operands with the newer producer proofs,
then add actual scheduler/elapsed-counter execution to selected sessions. The
[overall open-items index](q28g-coverage-and-open-items.md) remains authoritative.
