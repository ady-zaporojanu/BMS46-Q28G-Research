# BMS46 Q28G bench research — public derivatives

This directory collects the reader/partial-writer implementation, offline tests,
and accumulated acquisition/diagnostic/bench evidence through **3 December 2026**.
It is a research snapshot, separate from the E46 Suite user interface project.

## Start with the current results

- [Logical full reads](evidence/full_read/RESULT.md): acquired versus synthesized ranges, CRC and corrupted-read investigations.
- [Partial-read investigations](evidence/fast_read/RESULT.md) and [FTDI diagnostics](evidence/ftdi_diagnostics/RESULT.md).
- [Native normal partial write](evidence/own_partial_writer_20261203/RESULT.md).
- [Native fast partial write](evidence/own_fast_writer_20261203/RESULT.md), including two reads before and two after operator-confirmed reset.
- [Full fast/normal capture](evidence/quickflash_full_write_20261203/operator_fast_and_normal_0122/RESULT.md).
- [Full fast/normal with EWS Patch](evidence/quickflash_full_write_20261203/operator_ews_fast_and_normal_014204/RESULT.md).
- [Partial protocol](docs/BMS46_Q28G_PARTIAL_WRITE.md), [fast transport](docs/BMS46_Q28G_FAST_WRITE.md) and [bench writer state](docs/BMS46_Q28G_BENCH_WRITER.md).

Full reads are logical images, not physical dumps of all chip contents. Native
partial-write validation concerns one reference setup and unchanged calibration.
Full-write captures have not been independently read back. EWS checkbox captures
do not establish engine-start or immobilizer behavior. No native full writer is
implemented here.

## Source and offline testing

`src/` contains the C# protocol, read plans, frame handling, partial programming
state machine and FTDI transport. `tests/` contains captured-plan fixtures and
negative-path tests. Public fixtures substitute synthetic identity fields;
original/source and derivative hashes are distinguished in the publication manifest.

On Windows with the .NET Framework compiler installed, run from this directory:

```powershell
.\build.ps1
```

The build invokes `--self-test` only. It does not open a cable or write an ECU.
The resulting executable and generated test logs are local build outputs, not
release inputs. The published bench identity/adapter constants are synthetic;
they do not authorize any physical write. Do not remove guards to use an unknown
ECU. Historical helper scripts can include hardware operations and absolute paths;
inspect them individually instead of running the evidence tree wholesale.

## Evidence layout

The `evidence/` hierarchy retains reports, results, original analysis source and
sanitized text/hex transcripts. Dates and failures remain historical: a successful
later run does not retroactively validate an earlier failed acquisition.
Reports may mention original-only files; archived local links are rendered as
plain reference paths to avoid presenting unavailable inputs as download links.

See [the publication inventory](../../research/bench-publication-manifest.json)
for every included file, original hash, distributed hash and transformation flag,
and the excluded-file inventory. In particular:

- **No raw PCAPs are redistributed.** USB/device inventories and vehicle identifiers
  can be embedded in them; decoded derivatives carry the useful observed exchanges.
- Known full, short and packed VIN values are replaced with synthetic identities;
  corresponding complete DS2 frame XORs are recomputed. These are explicitly
  modified derivatives, not byte-identical originals or replay instructions.
- USB serials, email/user-path fields and MAC addresses are redacted/substituted.
- Proprietary executables, DLLs, license/activation files, installed dependencies,
  media and large generated database exports are not bundled here.
- Public BIN test fixtures are synthetic/privacy-transformed or calibration-only
  fixtures. **Never flash them.** Older firmware research objects are separately
  catalogued under `../library/firmware`.

Raw-capture audit scripts retain their original logic and source hashes; scripts
requiring original PCAPs/private BINs cannot reproduce those checks from derivatives.
Run `python tools/validate_bench_publication.py` from the repository root.
The public publication audit validates the distributed files and DS2 derivatives
separately. Privacy review is bounded and not a blanket guarantee about every
undocumented firmware field. No third-party firmware/tool license is granted by
the license of our source code.
