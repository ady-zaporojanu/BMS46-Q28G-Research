# Q28G SAP ramp: bounded reachability of the target-cap branch

Date: 2026-11-20. Exact canonical `01119700F000Q28G`, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.
Offline execution of unchanged instructions only; no ECU access or firmware edits.

The target-cap/reset branch is **reachable in a synthetic sequence starting from
the original initializer**. It is **unreachable under the progressing-counter
assumptions below**. Neither result establishes whether the synthetic sequence
can occur on a running engine. Earlier unit tests seeded a large accumulator;
the new witnesses do not seed ramp state after initialization.

## State and original behavior

| Symbol here | Q28G RAM | Meaning within this analysis |
|---|---|---|
| A | `FF891C` word | Ramp accumulator |
| F | `FF8928` byte | Q7 fuel multiplier; neutral128 |
| T | `FF8930` byte | Target used by the ramp comparisons |
| s / d | `FF8931` / `FF8932` bytes | Increment / decrement |
| U / D | `FF892C` / `FF892E` words | Start-increase / start-decrease thresholds |
| E | `FF8254` word | Elapsed counter |

`2C118` initializes A=0, F=128 and loads the stock curves. `2C336` requires
flags8926 bits6 and3, with bit5 clear. For U<=E<D and F<T it increases A by s
(with a separate65280 saturation), then compares `(A+256)>>8` with T.
The normal conversion is `F=(((A+128)>>8)+128)&255`. If the cap comparison
succeeds, `2C3FE` first writes F=T; `2C408..2C40C` then writes
`A=(T-F)<<8=0`. This ordering is confirmed by the actual instructions and tests.
For E>=D the routine instead subtracts d with a zero floor and converts F.

## Bound when the elapsed counter progresses

Assumptions: one fixed stock initialization, coherent temperature word830A and
byte8316=`830A>>8`, E initially0, E increments before each ramp invocation,
at most one ramp invocation per increment, no counter reset or direct ramp-state
write, and only normal controller paths. System-test mode is excluded. The bound
conservatively permits F to be reset to128 on every invocation; controller gates
can only reduce the opportunities to accumulate within this model.

All65,536 temperature words were enumerated using ROM-verified curve descriptors.
Only high bytes90..108 produce T>128. For T<=128, A remains0 and F>=128 under
these assumptions, so the increase gate cannot open.

For T>128, the available count is `N=max(0,D-max(U,1))`, hence A<=N*s before
the decrease phase. The cap would require A>=256*T-256.

| Temperature high byte | T | s | Maximum N | Upper bound A | Minimum A for cap |
|---|---:|---:|---:|---:|---:|
| 90 | 133 | 32 | 1000 | 32000 | 33792 |
| 91..108 | 143 | 15 | 1000 | 15000 | 36352 |

Both bounds also stay below32640, preventing byte wrapping in the normal F
conversion. Decay cannot increase A. Therefore the cap is unreachable in this
bounded model, even with repeated normal resets of F. This is not a proof over
all RAM writers, interrupts, changing initialization inputs or complete firmware.

## Constructive counterexamples with a frozen counter

The actual slice `108DA..108EA` increments E only if84A2 is zero and E<65535.
After normal startup, a nonzero84A2 does not by itself stop the selected controller
path when flag8926 bit0 is already set. Runtime-limit shutdown at `2BEE4` resets
F to128 **without clearing A**; subsequent eligible re-entry retains A.

Each witness runs the real initializer, advances the real elapsed slice and
normal controller to the increase window, then supplies synthetic freeze84A2=1.
It repeatedly supplies control-input832C=170 for shutdown and0 for re-entry,
executes both actual controller calls, the frozen elapsed slice and the ramp.
There are no post-initialization harness writes to A, F, target, phase flags or
table-derived limits. Lookup/output helpers are original code too.

| Initialization word | Frozen E | T / s | Off/re-entry cycles | A before final increase | A at comparison | Result |
|---|---:|---|---:|---:|---:|---|
| 23209 | 3098 | 133 /32 | 1056 | 33760 | 33792 | F=133, A=0 |
| 25600 | 3100 | 143 /15 | 2424 | 36345 | 36360 | F=143, A=0 |

The next ramp call leaves F=T and A=0 unchanged. Two controls with the same
frozen counter but **without** off/re-entry cycling never reach the cap: they
settle at A1152/F133 and A3720/F143. Freezing alone is insufficient in these
controls. The event sequence is deliberately artificial; it does not execute
the voltage-input producer, all84A2 writers or physical sensor/peripheral timing.
It disproves an unconditional dead-code claim, not establishes an engine defect.

## Checks and reproducibility

- 65,536 arithmetic temperature-word checks, distinct from native executions.
- 1,025 sampled original-initializer checks against the ROM curves.
- 18 elapsed-slice boundary/freeze/saturation checks.
- 12 progressing-counter sessions: three temperatures, stable/cycling input,
  both callback orders at coincident points on a virtual20/98-period grid.
- Four frozen-counter sessions: two witnesses and two controls.
- 166,445 original-function/slice invocations in total; no call stubs.

The harness supplies A3=`FF8254` for the elapsed slice. It does not execute the
entire108C2 callback,1096E callback or native scheduler. The grid periods come
from the [earlier descriptor analysis](q28g-links-and-recovery.md), not a new
wall-clock calibration. TPU completion at185C4 is explicitly modeled, and FE60EF
is passive mapped memory. Unicorn uses M68020, not a complete physical CPU32 ECU.

Instruction coverage is intentionally partial:108C2 **5/35**, initializer2C118
**54/59**, controller2B9B6 **268/478**, ramp2C336 **69/70**. The unreached ramp
instruction2C3E6 is the65280 saturation assignment. Full missing-address lists
are retained in the result; earlier tests remain separate evidence.

Run with Unicorn available, from the repository root:

```powershell
python -X utf8 tests/native_sap_ramp_reachability.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --snapshot <prior-private-export-directory> --tables research/secondary-air/q28g-system-test-evidence.json --output research/secondary-air/q28g-ramp-reachability-native.json
python -X utf8 tools/build_sap_ramp_annotations.py
```

Artifacts: [ROM-verified evidence](q28g-ramp-reachability-evidence.json),
[native results and explicit limits](q28g-ramp-reachability-native.json),
[coverage](q28g-ramp-reachability-coverage.json),
[preservation/fresh-import verification](q28g-ramp-reachability-project-verification.json),
[cumulative annotated Ghidra program](../../materials/ghidra/Q28G_SAP_ramp_reachability_annotated.gzf).
Seven comments are appended; existing names, analysis and ROM bytes are preserved.

Next useful work is tracing all84A2 producers and counter resets, then integrating
the relevant callback bodies. Physical reachability remains open until the
synthetic input sequence is reconciled with those producers and scheduling.
