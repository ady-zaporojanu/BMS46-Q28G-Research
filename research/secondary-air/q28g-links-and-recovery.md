# Q28G SAP: indirect links, scheduling and retained-record recovery

Exact canonical Q28G only. Date: 2026-11-19. No ECU communication, firmware patch,
flashable output or SAP OFF development. Original BIN SHA-256:
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

This follows [the lifecycle analysis](q28g-lifecycle-analysis.md). It replaces the
earlier substituted record-discovery tests with native discovery in bounded cases,
classifies the previously listed indirect calls, and adds dispatchers missed by
the previous direct-reference-based selection.

## Findings

### 1. Indirect calls: 57 classified sites, five additional dispatch sites

The previous audit counted 57 syntactically indirect calls, **not 57 proven unknown
destinations**. [Machine-readable bindings](q28g-resolved-links.json) and
[call-site CSV](q28g-resolved-indirect-calls.csv) give the instruction, constant load
or descriptor, target and qualification for every one:

| Binding | Sites | Meaning |
| --- | ---: | --- |
| Constant address register | 38 | Shared helpers, interpolation, CRC and other callees loaded in function prologues |
| Transaction descriptor callback | 1 | `2167A` calls `287A2` for SAP driver descriptor `FF88DC` |
| Relocated flash callback | 18 | Writer `2EEE8` calls through `FF8A9A`, initialized to `FF8000` |

`2F94C` copies `0x2EC` bytes from ROM `147BC` into RAM `FF8000` and sets
`FF8A9A`. This explains why the writer's callee does not appear as an ordinary ROM
function call. Its electrical implementation is not emulated in this work.

Constant-register bindings assume normal function entry and preservation of
callee-saved registers by intervening callees; they are not symbolic proofs for
arbitrary corrupted execution states. Transaction bindings are descriptor-specific.

The follow-up also adds **five call sites / nine context-qualified edges** outside
that original closure: four diagnostic dispatcher sites and one scheduler site.
The JSON keeps these separate so the old coverage count is not misrepresented.

### 2. Diagnostic requests reach SAP through tables

| Dispatcher / call site | Record | Selector | SAP callback |
| --- | --- | --- | --- |
| `25106` / `251BA` | `150BA` | `58` | `2C29E` pump override |
| `25106` / `251BA` | `150C0` | `74` | `2C21A` valve override |
| `252DA` / `25368` | `150D2` | `02` | `25068` system-test start |
| `2537C` / `2540A` | `150D8` | `02` | `250AE` system-test stop |
| `2541E` / `254C0` | `150DE` | `02` | `250CC` result/read-and-consume |

These dispatchers require `FF8A40.bit0 = 1` and `FF885A.bit6 = 0`. Eligible
requests refresh timeout `FF8858` to 30 and forward request byte 4 as the callback
argument. The earlier callback tests describe the separate validation inside SAP.
The result callback writes its own response: its dispatcher does not copy D0 into
the response, unlike the other tested dispatchers.

[5,120 native cases](q28g-dispatch-native-results.json) cover all 256 argument
bytes and all four gate combinations for each of the five routes. Callback bodies
are intercepted in this test; this is not serial transport or physical actuation.

### 3. Interrupt → scheduler → SAP callbacks

Application vector base is `10000`:

```mermaid
flowchart TD
    V[Vector 40 at 10100] --> I[10D1C timer interrupt handler]
    I --> P[117CC periodic countdown]
    P --> Q[11300 enqueue descriptor]
    I --> D[1138C dispatch when outermost handler exits]
    Q --> D
    D --> J[11418 indirect call through descriptor]
    J --> R[108C2: elapsed state and fuel ramp]
    J --> M[10B60: SAP response monitor]
    J --> C[1096E: SAP controller and electrical status]
    J --> H[10AEA: diagnostic timeout, cached score and readiness]
```

| Descriptor | Callback | Period in service ticks | Dispatches in 1,000 ticks |
| --- | --- | ---: | ---: |
| `105E2` | `108C2` | 20 | 50 |
| `105EC` | `10B60` | 49 | 20 |
| `105F6` | `1096E` | 98 | 10 |
| `10600` | `10AEA` | 977 | 1 |

All four descriptors have priority 50 and flags `42` hex. Native countdown,
enqueue and dispatch reproduce these periods exactly; [events are retained](q28g-scheduler-native-results.json).
The hardware-housekeeping routine and callback bodies are intercepted. The IRQ
exception frame/RTE and other concurrent jobs are outside this test. **Ticks are
not milliseconds** without oscillator/timer validation.

Driver feedback follows a different interrupt path:
`vector43 / 1010C → 215EE → 21614 → descriptor+8 → 287A2` for descriptor `FF88DC`.
The existing [driver tests](q28g-driver-native-results.json) validate buffer copying
and callback execution with injected receive data. This feeds the later `27CDC`
electrical-status processing, not a direct physical pump-speed measurement.

### 4. Original record discovery and complete restore now execute natively

Running original `2E116` on the unchanged canonical image, with **no hooks**, selects
primary record `4D5C`, secondary `4AB0` and restores SAP score/readiness/event-count
as `[0, 105, 0]`. The complete diagnostic block at `FF960C` and adaptation block at
`FF97A4` match the selected stored payloads byte-for-byte. No private identity bytes
are exported in this report.

For writer tests only, the in-memory NVM region `4000..7FFF` is made writable and
initially blank. The original file, program code and calibrations stay unchanged.
Only relocated electrical flash entry `FF8000` is substituted: program operation 2
uses bitwise AND of existing and requested bytes and returns success. Original
relocation, record selection, headers, CRC generation/checking and copies all run.

Three successive write → clear RAM → original restore cycles select record bases
`4000`, `42AC`, `4558` and recover the deliberately distinct SAP triples exactly.
The initial record uses 16 program calls; subsequent writes use 17 then 18.

### 5. Interrupted writes and corruption expose block-level recovery

Starting from one complete record, the second write was interrupted after **each of
its 17 program calls**, followed by RAM reset and the original loader:

- Boundaries 1–15 restore the older primary record.
- Boundary 16 leaves no primary marker, but the loader restores the older secondary.
- Boundary 17 restores the newly committed record.

This models interruption **between completed programming calls**, not torn writes,
erase failure, supply collapse or timing on real flash hardware.

Separate corruption of the newest record's diagnostic payload and adaptation payload
demonstrates **block-level fallback**, not necessarily whole-record rollback:

| Corruption probe | Restored score | Readiness | Event count |
| --- | ---: | ---: | ---: |
| None, new record | 34 | 105 | 1 |
| Diagnostic payload byte at `42EE` | 123 (older) | 105 (newer) | 1 (newer) |
| Adaptation payload byte at `448C` | 34 (newer) | 97 (older) | 2 (older) |

Therefore SAP cached score and readiness can come from different retained generations
after recovery. Live monitor state remains separately initialized. See
[native retention evidence](q28g-retention-native-results.json).

### 6. The snapshot candidate remains unreferenced

For `2ABCC..2ABE7`, the broader scan found no full 32-bit entry pointer, no exported
Ghidra reference into the body and no matching aligned raw branch encoding among
Bcc/BRA/BSR, DBcc, absolute-long JSR/JMP or PC-relative JSR/JMP/PEA/LEA.

This strengthens the unreferenced classification but **does not prove dead code**.
Computed address arithmetic, external pointers and other encodings are not excluded.
The existing 65,536 native input-pair tests establish its effects, not reachability.

## Remaining boundaries

The software relationships above are reproducible. We still cannot claim “every SAP
relationship proven”: physical driver identity/status encoding, output polarity,
real timing, actual flash erase/power-cycle behavior, all interrupt interleavings
and the snapshot candidate's runtime reachability remain unverified. There is no
credible completeness percentage for these open-ended properties.

## Reproduce

Use Python with Unicorn 2.1.4 installed. Pass the canonical BIN as `--rom`:

```text
python tests/native_secondary_air_q28g_retention.py --rom CANONICAL.bin --output retention.json
python tests/native_secondary_air_q28g_scheduler.py --rom CANONICAL.bin --output scheduler.json
python tests/native_secondary_air_q28g_dispatch.py --rom CANONICAL.bin --output dispatch.json
python tools/resolve_q28g_sap_links.py --rom CANONICAL.bin --evidence RAW_EXPORT_DIRECTORY --closure research/secondary-air/q28g-reference-closure.json --output OUTPUT_DIRECTORY
```

The latest Ghidra artifact is [Q28G_SAP_links_annotated.gzf](../../materials/ghidra/Q28G_SAP_links_annotated.gzf).
Its annotation script requires `q28g-resolved-links.json`; use `verify` after that
path to check an existing annotated program without changing it. Prior comments
are retained as chronological evidence; newer notes explicitly supersede the
earlier record-discovery substitution limitation.

## Follow-up: actual actuator callback chain

[Request-to-output integration](q28g-actuation-chain.md) replaces substituted pump/valve callbacks with original execution through the real output helpers. Its explicit peripheral acknowledgement model and exclusions are documented. The system-test dispatcher routes, scheduler bodies and physical hardware remain separate boundaries.
