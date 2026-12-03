# Diagnostic to Q28G firmware correlation

## Confirmed native chain

The DS0 and DS1 status jobs used by the supplied BMW IPO send the literal
telegram `12 05 0B 03`. Q28G validates the packet, dispatches command `0x0B`
at `0x126A8`, and calls `read_vehicle_data @ 0x24830`. The handler writes a
fixed response record directly from RAM and internal registers. Its byte
positions match the BEST2 response-byte reads in both PRGs.

This closes **54** program/result links (27 signals
in each of DS0 and DS1). **48** rows reach user RAM,
representing **24** unique RAM variables; the other
6 rows reach three memory-mapped internal
registers. **40** RAM-link rows, covering
**20** unique variables, also have a cataloged
producer or non-diagnostic consumer.

## Formula and unit boundary

- Formula-confirmed link rows: **36/54**.
- Unit-confirmed link rows: **54/54**.
- Unresolved BEST2 formula windows remain present as
  `UNRESOLVED_BYTECODE`; the diagnostic-to-address link does not depend on
  inventing their scaling.
- IPO-only Fahrenheit conversions (`C * 1.8 + 32`) remain presentation
  transforms and are not calibration formulas.

## Calibration boundary

Function catalogs can show that a producer/consumer also reads particular
calibration objects. That is recorded as `FUNCTION_ASSOCIATIONS_ONLY`.
It does not prove that a diagnostic signal names or defines any one
calibration object. No XDF semantic name is promoted from this association.

## Evidence and safety

Every row in `catalogs/diagnostic_runtime_links.csv` records the source PRG
hash, Q28G hash, job/result, telegram offset, response bytes, formula/unit
status, handler, runtime address, producer/consumer set, and evidence
explanation. `catalogs/ram_variables.csv` preserves all 1,536 previously
cataloged RAM targets and augments the 24 linked addresses.

This stage is static only. No diagnostic job, actuator, RAM reader, ECU
connection, or write path was executed.
