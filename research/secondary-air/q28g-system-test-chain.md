# Q28G SAP: integrated system-test start, stop and result

This stage replaces the callback substitutions in the three system-test routes
of the earlier [dispatcher tests](q28g-links-and-recovery.md). Original request
dispatchers, callbacks, monitor reset, off-state initialization, interpolation and
pump output helpers execute together. No call stubs are used.

Canonical firmware SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Firmware bytes remain unchanged. Tests start at internal request dispatch, not
serial transport. The automatic controller and scheduler do not advance here.

## Actual request routes

Addresses and masks below are hexadecimal; states, return values and counts are decimal.

| Route | Dispatcher | Table record | Callback | Response |
|---|---|---|---|---|
| Start | 252DA | 150D2 | 25068 | Status at byte 3, length 1 |
| Stop | 2537C | 150D8 | 250AE | Status at byte 3, length 1 |
| Read result | 2541E | 150DE | 250CC | State/result at bytes 3/4, length 2 |

All three records use selector 02. Eligibility requires FF8A40 bit 0 and clear
FF885A mask 0040. Unknown selector FE returns status 1; an eligibility failure
returns 4. For result reads, both errors also zero response byte 4. Start/stop
leave that byte untouched because it is outside their one-byte payload.

An eligible request reloads FF8858 to 30 **before** invoking its callback.
Consequently, a start rejected by the callback as busy still refreshes this
timeout. This number is not converted to seconds in this analysis.

## Start first initializes an off state

The canonical feature bit at 85D4 is enabled. With FF88B0 equal to zero, the
start callback returns 4 without initialization. For a nonzero state it:

1. Calls 2D936 to reset the SAP monitor.
2. Calls 2C118 to initialize the off state and load calibration-derived parameters.
3. Sets request bytes FF892A and FF8929 to 1.
4. Sets FF88B0 to zero and returns status 0.

This arms later controller activity; it is not a direct pump-start command.
All 256 initial state-byte values are tested, but that does not establish that
every byte is reachable during normal ECU operation.

**FF88B1, the previous result byte, is not cleared by this start path.** A client
must interpret it with the returned test state. An old result byte observed while
the state is zero is not evidence that the newly requested test has completed.

The monitor reset clears FF8952/53/54/58/59 and FF85EF bit 0. It also executes
descriptor 99E2. The off-state initializer sets valve shadow FF89A6 bit 0 and
writes the output port, commands pump-off through actual 190B6, retains only bit 7
of FF8926, clears FF8927 bit 0, sets factor FF8928 to 128 and clears words
FF8922/FF891C/FF8934. Existing FF885A override flags are preserved by this path.

When FF8290 bit 15 inhibits the pump wrapper, the start request can still return
success while the pump parameter remains unchanged. As with
[direct actuator requests](q28g-actuation-chain.md), acceptance is not physical feedback.

## Original tables and independent numerical model

Both byte and word interpolation routines run as original instructions. Their
results are checked independently using axes/values decoded from the canonical ROM.

| Descriptor | Input | Output | Width |
|---|---|---|---:|
| 99E2 | FF8654 | FF8956 | 16 bits |
| 98DA | FF830A | FF891E | 16 bits |
| 9904 | FF830A | FF8924 | 16 bits |
| 9996 | FF8316 | FF8931 | 8 bits |
| 99A8 | FF8316 | FF8932 | 8 bits |
| 9984 | FF8316 | FF8930 | 8 bits |
| 9950 | FF830A | FF892C | 16 bits |
| 996A | FF830A | FF892E | 16 bits |

99E2 is exceptional: all four axis entries equal 32768 and all four output
entries equal 4000. It is a degenerate constant descriptor, not a strictly ordered
four-point curve. The extraction explicitly permits this identified exception.
The harness leaves its learned input FF8654 at zero; it does not claim a native
exhaustive sweep of that word. The other tests sweep all 256 high coolant bytes,
with low bytes 0, 1, 127 and 255, and set FF8316 to the corresponding high byte.
This is 1,024 sampled word inputs, not all 65,536 possible coolant words.

## Stop is a request-state change

The actual stop callback clears FF8929 and FF892A, sets FF88B0 to 5 and FF88B1
to zero, then returns 0. It calls no initializer or output helper. Whole-memory
comparisons confirm that pump parameters and valve shadow are preserved during
the stop request itself, including independently initialized active-looking values.

Any later output shutdown belongs to controller progression, which this stage
does not execute. A successful stop response is not proof of physical pump-off.

## Reading a terminal result consumes it

The callback first copies the old state and result into the response. If state
is 6 or 7, it then stores state 5 and result zero. Every other state preserves
those two RAM bytes.

```text
RAM before read:       state 6 or 7, result R
First response:        old state, R
RAM after first read:  state 5, result 0
Second response:       state 5, result 0
```

All 65,536 state/result byte pairs are checked. For both terminal states, all
256 result bytes are checked again with a second original dispatcher call.
This is a consuming acknowledgement, not a passive read. Separately, 256 sequences
execute start attempt → stop → read and finish with response 5/0.

## Failure boundary during start initialization

The active peripheral model clears only selected request bits at the original
TPU polling read 185C4. All function bodies run. FE60EF is passive memory;
TPU execution, physical output movement and real timing are not modeled.

With request completion disabled, an eligible start from state 5 remains in the
original poll loop after a budget of 2,000 instructions. The response byte is
still the CC sentinel, state remains 5, and FF8929/FF892A are already zero.
Initialization cleared those requests before waiting; the final start-request
commit has not occurred. Some reset effects have already happened, so this is
not an atomic rollback. The instruction budget is a test limit, not a timeout in ECU code.

## Verification and archive

| Test group | Cases |
|---|---:|
| Three routes, states, command bytes and gates | 576 |
| Starts with real initialization, coolant and output conditions | 8,192 |
| All read state/result byte pairs | 65,536 |
| Second reads after terminal-result consumption | 512 |
| Every start state byte | 256 |
| Stop after each start attempt | 256 |
| Read after each stop | 256 |
| **Total** | **75,584** |

One additional no-completion control is excluded from this total. The harness
checks all non-stack RAM/peripheral memory, the mapped valve-port page, saved
registers, return/stack balance, and the actual callback/reset/output call sequence.
Across the eight selected bodies, **254 of 257 instructions** are reached. The
three unavailable-start return instructions are excluded because canonical
85D4 bit 4 is set. This is not a claim of full instruction/branch coverage of
all shared helpers, all controller states or hardware interleavings.

Files: [instruction and table evidence](q28g-system-test-evidence.json),
[native results](q28g-system-test-native.json), [coverage](q28g-system-test-coverage.json),
[project/reimport verification](q28g-system-test-project-verification.json).

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
python tests/native_sap_system_test.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/secondary-air/q28g-system-test-evidence.json --output research/secondary-air/q28g-system-test-native.json
python tools/build_sap_system_test_annotations.py
```

The [cumulative Ghidra archive](../../materials/ghidra/Q28G_SAP_system_test_annotated.gzf)
adds nine notes and names the three dispatcher functions, retaining the previous
names as aliases. Prior SAP and mixture/output research is preserved. No hardware
access, firmware change, flash operation or publication is involved.

Next boundary: actual controller progression after start/stop, its output effects,
and the eventual production of a terminal state/result under bounded sensor trajectories.

Follow-up: [controller/monitor sessions](q28g-controller-sessions.md) now address
selected progression and output-command sequences with actual callees. Hardware
and complete scheduler/trajectory coverage remain open.
