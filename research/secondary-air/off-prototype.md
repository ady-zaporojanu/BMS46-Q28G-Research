# Dedicated SAP-off code prototype for Q28G

**Status: emulator-only prototype; NOT a flash-ready firmware.**

This follow-up goes beyond the failed calibration-only candidates. It changes four
code entry points, keeps the complete calibration region intact, and closes the
known automatic, one-shot-error, system-test and diagnostic Start paths in bounded
offline execution. No modified BIN was exported and no ECU was connected.

Exact input: `01119700F000Q28G`,262144 bytes, SHA-256
`d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d`.

## Mechanism

| Entry | Prototype behavior | Reason |
| --- | --- | --- |
| Automatic SAP handler`0x2B9B6` | Tail-jump to existing off/state initializer`0x2C118` | Reaches the manufacturer's existing pump-off/valve-off sequence and resets SAP operating state; bypasses the error-state restart branch too |
| Pump diagnostic callback`0x2C29E` | Return1, unavailable | Direct diagnostic Start cannot override the automatic off state |
| Valve diagnostic callback`0x2C21A` | Return1, unavailable | Blocks independent valve activation |
| SAP system-test start`0x25068` | Return1, unavailable | Does not start a test that the disabled subsystem cannot perform |

The original state initializer clears pending system-test state, restores the valve
off bit, requests pump command0 through wrapper`0x190B6`, clears operating bits0..6
in`FF8926`, sets correction`FF8928=128`, and clears related counters. Bit7 is retained
as in the original initializer; it does not enable the main fuel correction branch.

Main fuel calculation`0x1C346` applies the SAP multiplier only when`FF8926.bit0`
or bit5 is set, using`FF8928 / 128`. The prototype clears those enables and restores
the neutral factor, instead of merely suppressing the output while leaving the
SAP fuel compensation active. This is code-level state consistency, not measured
air/fuel ratio or engine validation.

The shared equipment bit`0x85D4.4`, monitor enable`0x85D7`, all calibration tables,
rear lambda-heater code and DTC/readiness code remain unchanged. Returning unavailable
is deliberate; the prototype does not falsely acknowledge a successful actuator test.
Readiness may remain incomplete or faults may still be reported; those outcomes have
not been validated and are not hidden by this prototype.

## Output-path review

The saved Ghidra call graph identifies four callers of the pump TPU wrapper`0x190B6`:

- RPM/reset routine`0x1B8D4`: requests0.
- Automatic SAP handler`0x2B9B6`: redirected to off initialization.
- SAP initializer`0x2C118`: requests0.
- Pump diagnostic callback`0x2C29E`: returns unavailable before commanding output.

The known valve-bit activating paths are the automatic handler and valve callback,
both intercepted. Other reviewed output-shadow writers change bits1,2,3 or4, preserving
the valve bit0. Hardware initialization restores byte`0xFD` from ROM`0x35183`, whose
bit0 is set, consistent with the software off path. This review covers identified
direct references and decoded functions; absence of every possible indirect write,
interrupt race or undocumented hardware path has not been formally proven.

[Original-code path evidence](off-prototype-evidence.json) contains byte-verified
instructions, function callers and output-shadow write references used in this review.

## Native verification

[4,200 passing cases](off-prototype-results.json):

- 1,152 automatic-handler combinations including prior active flags, both error
 flags that defeated zero duration, operating inhibits, temperatures and overrides.
 Each result matches native off initialization over all64KiB of mapped RAM and
 the passive4KiB output region.
- 768 direct pump/valve/system-test requests covering all byte arguments.
- 512 requests through the actual native actuator dispatcher and selector table:
 response contains callback status1; no SAP command is issued.
- 256 thermostat actuator-dispatch cases preserve stock conversion and success response.
- 512 post-catalyst lambda-heater cases match the stock result and mapped RAM exactly.
- 1,000 stateful cycles repeat Start attempts, system-test requests and error flags;
 each periodic SAP call requests only0 and restores neutral SAP state.

The reversible [manifest](off-prototype-manifest.json) checks the exact original
hash and expected bytes. Four spans total18 bytes,17 of which differ. Restoration
reconstructs the exact original image. The complete`0x8000..0xFFFF` calibration
region is byte-identical. The manifest and test are review artifacts, not an
approved programming package.

```sh
python tests/native_secondary_air_off_prototype.py --rom materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin --output local-work/sap-off-prototype-results.json
```

## What is not validated

The test captures calls to the low-level TPU wrapper; it does not run an actual pump,
TPU microengine or electrical circuit. This distinction also applies when wrapper
availability flags could prevent an off command from reaching hardware.
It does not simulate the complete ECU boot or every interrupt/context. Re-running
the existing initializer every periodic call adds its table-lookup work; execution
time and concurrent effects require review. Checksums, ECU acceptance, DTC/readiness,
physical outputs and engine operation are unverified.

The next meaningful validation is independent review of the patch and output writers,
checksum/boot acceptance research, then controlled bench validation. A passing offline
test is not authorization or evidence that this is ready for a road vehicle.

The original annotated Ghidra project and canonical firmware remain intact; no prototype
changes have been applied to that saved project. All new material is local and unpublished.
