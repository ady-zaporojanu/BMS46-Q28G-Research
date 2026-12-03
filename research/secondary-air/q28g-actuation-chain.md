# Q28G SAP: native internal request-to-output chain

This follow-up closes the substituted-callback boundary in the earlier
[diagnostic dispatch tests](q28g-links-and-recovery.md). The internal dispatcher,
the SAP callback, the pump wrapper and its parameter/request helpers now execute
as original instructions in one test. No call stubs are used.

Only canonical Q28G is covered, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
ROM bytes are unchanged. This is system documentation, not SAP OFF development,
a firmware patch or a hardware actuation procedure.

## Chain and boundary

```mermaid
flowchart TD
    Q[Internal request buffer] --> D[25106 actuator dispatcher]
    D -->|selector 58, record 150BA| P[2C29E pump callback]
    D -->|selector 74, record 150C0| V[2C21A valve callback]
    P --> W[190B6 channel 14 command]
    W --> A[18C22 complement parameter]
    W --> R[18530 request and 185A8 wait]
    R --> M[Explicit simulated acknowledgement at 185C4]
    V --> S[89A6 shadow and FE60EF software port write]
```

Addresses and selector/flag masks are hexadecimal. Command values 0 and 255,
counts and return statuses below are decimal. This starts at a prepared internal
request, not at the serial/DS2 transport. The valve output port is passive memory.
The TPU microengine, pins, pump and valve mechanics are not emulated.

## Request acceptance versus output change

The dispatcher requires FF8A40 bit 0 set and FF885A mask 0040 clear. For an eligible
known selector, it reloads FF8858 to 30 before invoking the real callback.
It then places the callback's low return byte in response byte 4.

| Request condition | Response status | Other effects |
|---|---:|---|
| Unknown selector FE | 1 | No SAP callback, timeout unchanged |
| Known selector but eligibility gate fails | 4 | No SAP callback, timeout unchanged |
| Eligible SAP command 1..254 | 2 | Timeout reloaded to 30; FF8926 bit 7 set |
| Eligible SAP command 0 or 255 | 0 | Override mask set; real output routine reached |

The callbacks' unavailable status 1 cannot be reached on this unchanged image:
AA15 and AA16 are both 20. Six instructions belonging to that return path are
explicitly excluded from native coverage. Unknown-selector status 1 is a distinct
dispatcher path and is tested.

For the pump, **status 0 does not prove that output parameters changed**.
FF8290 bit 15 makes 190B6 return without changing channel 14 priority, request
bits or complement parameter, but the callback still returns 0. The callback
has already set FF885A mask 0400 and may set FF88C2 bit 1 based on the old
parameter equality. These are software effects, not physical success feedback.

For an invalid command, the timeout refresh and FF8926 bit 7 change happen even
though no new override mask or output call is made. Existing override bits are
preserved. A rejected command is therefore not a complete no-op.

## Pump parameter path

For an unblocked channel, 190B6 normalizes its input to 0 or 255, sets priority 1,
calls 18C22, issues request 2 and returns priority to 0 after the original wait.
Selected request bits clear under the acknowledgement model; unrelated fields
in the priority and request registers remain unchanged.

The newly named shared helper `Output_SetChannelComplementParameter` at 18C22
uses the low channel byte to select `FFFF00 + 16*channel`. Let `P` be the word
at offset +6 and `x` the low argument byte. It writes the word at +4 as:

```text
x == 255: 0
otherwise: P - floor(P*x/256)
```

The endpoint 255 is special; applying the generic division formula to it would
give a different result for many periods. Every byte argument on all 16 channels
is tested at periods 0, 1, 1000 and 65535. This verifies stored parameter arithmetic,
not PWM frequency, duty at a pin or pump speed. With P=0, start/stop both produce
zero in that word, further illustrating why register equality is not pump feedback.

## Valve shadow path

Command 255 clears FF89A6 bit 0; command 0 sets it. Other shadow bits are retained,
and the complete new shadow byte is written to FE60EF. FF88C2 bit 0 is set only
when the selected shadow bit changes. Repeating an accepted command still executes
the port write even if the shadow value is unchanged.

Both old shadow-bit states are integrated with both accepted commands. Physical
pin polarity, driver inversion and valve movement remain unverified.

## Acknowledgement and no-completion control

At the original polling instruction 185C4, the harness clears only the selected
pending request bits. This is the sole active peripheral model; no function call
is skipped or replaced. Initial request/priority values 0..3 are included, so the
chain also exercises an already pending request before issuing the next one.

With this completion model disabled, an internal pump-start request remains in
the original poll loop after 2,000 instructions. Channel 14 request 2 is pending,
and response byte 4 still contains the pre-call sentinel CC. The callback has not
returned to finish the response. This is a bounded no-completion observation;
2,000 is the harness budget, not a firmware timeout or a measured hardware delay.

## Native validation

| Group | Cases |
|---|---:|
| Both selectors, all 256 commands, four dispatcher-gate combinations | 2,048 |
| Accepted commands, gates, inhibit, periods, equality, shadow, priorities and pending requests | 8,192 |
| Unknown selector FE rejection | 8 |
| Complete shared complement helper: 16 channels × 256 bytes × 4 periods | 16,384 |
| **Total** | **26,632** |

One additional no-completion control is excluded from this total. Tests compare
all non-stack RAM/peripheral memory, the entire mapped valve-port page, preserved
registers, exact callback/wrapper sequence and unchanged ROM. Coverage reaches
182 of 188 instructions in the five selected function bodies; the six unavailable
callback-return instructions are excluded with their canonical gate evidence.
This is instruction coverage, not all firmware states or interrupt interleavings.

Evidence: [extracted instructions](q28g-actuation-chain-evidence.json),
[native result](q28g-actuation-chain-native.json),
[coverage](q28g-actuation-chain-coverage.json),
[archive verification](q28g-actuation-chain-project-verification.json).

```powershell
$env:PYTHONPATH = '<directory containing Unicorn>'
python tests/native_sap_actuation_chain.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --evidence research/secondary-air/q28g-actuation-chain-evidence.json --output research/secondary-air/q28g-actuation-chain-native.json
python tools/build_sap_actuation_annotations.py
```

The [cumulative archive](../../materials/ghidra/Q28G_SAP_actuation_chain_annotated.gzf)
preserves all intervening mixture/output research, adds eight notes and one
alias-preserving helper name, and is checked after separate reimport. No GitHub
publication or ECU connection is performed.

See the [current SAP coverage and remaining questions](q28g-coverage-and-open-items.md)
for the whole investigation, rather than interpreting this one chain as complete SAP validation.

## Follow-up

[System-test integration](q28g-system-test-chain.md) now executes the three start/stop/result dispatchers with actual callbacks, initialization, reset, table and pump helpers. Controller progression and physical hardware remain outside that stage.
