# BMS46 Q28G — collaborative Ghidra research

Reproducible, **offline** reverse-engineering workspace for the BMW/Siemens BMS46
firmware revision **01119700F000Q28G**. Share and review annotations in Git, then
rebuild a local Ghidra project from a firmware image you are entitled to use.

## Current update — 3 December 2026

See [the v0.3.0 research update](docs/UPDATE_2026-12-03.md) for 50 additional topic reports, cumulative Ghidra checkpoints, corrected XDFs, and [reader/writer source and bench evidence](materials/bench-lab/README.md).

Download the [v0.3.0 repository and research bundle](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.3.0). The older v0.2.0 historical collection remains available separately.

**Latest Ghidra:** [Q28G_SAP_channel_events_annotated.gzf](materials/ghidra/Q28G_SAP_channel_events_annotated.gzf). The counts and JSONL reconstruction below describe the original baseline; later findings are in the cumulative program and linked reports. Full-write captures are not a qualified native full writer.

**Download and browse the actual research materials:**
[full/partial BINs, XDF/XML and annotated Ghidra program](materials/README.md) are
included in this repository. The [complete v0.2.0 collection](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.2.0) also
contains the ready-to-open Ghidra project and historical research.
See [MATERIALS.md](docs/MATERIALS.md) for usage and provenance.

[Română](README.ro.md) · [Quick start](docs/QUICKSTART.md) ·
[Findings](docs/FINDINGS.md) · [Contributing](CONTRIBUTING.md) ·
[Attribution](NOTICE.md) · [Reconstruction limits](docs/RECONSTRUCTION.md)

This is an extension of existing community research, including
[Bartek0x00/BMS46-Wiki](https://github.com/Bartek0x00/BMS46-Wiki), not a claim of
sole authorship. The isolated CPU32 language derives from Ghidra and the
[CPU32 patch by Brad Ackerman](https://github.com/NationalSecurityAgency/ghidra/commit/fafd1bb00aaca30ee546de0485896ba4de1bacab).
See [NOTICE.md](NOTICE.md) for licensing and the scope of our additions.

## Original reconstruction baseline

| Item | Reconstruction baseline snapshot |
| --- | ---: |
| Functions and body ranges | 756 |
| Address/type comment records | 4,523 |
| Non-default global labels | 3,259 |
| Instruction boundaries, without firmware bytes | 45,151 |
| Data definitions | 3,211 |
| Data-type records / structures | 37 / 10 |
| Memory blocks / flow overrides / bookmarks | 4 / 2 / 47 |

- Text snapshots suitable for diffs and pull requests.
- CPU32_STATUS_V2 language sources, importer, private exporter and verifier.
- Firmware identity checks; no automatic analysis or hardware communication.
- Portable native fan-demand tests: **74,049 bounded cases** on Unicorn's M68020
  common instruction subset. This does **not** validate CPU32 peripherals or a real fan.
- Research notes, confidence rules, open tasks, issue/PR templates and offline CI.

The inherited function-role catalog has 14 CONFIRMED, 116 HIGH and 626 LOW/UNKNOWN
entries. These are historical claim-specific classifications, **not a percentage
of firmware understood**. Later comments contain additional bounded findings;
descriptive names alone are not proof. The project remains research in progress.

## Firmware identity

```text
Revision:  01119700F000Q28G
Size:      262144 bytes (0x40000)
Base:      0x00000000
SHA-256:   d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d
Language:  68000:BE:32:CPU32_STATUS_V2
Ghidra:    12.1.2 (pinned reconstruction baseline)
```

The exact canonical image and matching partial layouts are linked in
[the material quick start](materials/catalog/Q28G_START_HERE.md). The packed Ghidra
program is under `materials/ghidra/`; mutable project databases are release assets.
Do not substitute another BMS46 revision. Annotations alone do not reconstruct ROM bytes.
The material manifest preserves provenance and unresolved third-party license status.

## Start here

Python 3.10 or later is sufficient for checks and annotation review:

```sh
python tools/validate.py
python -m unittest discover -s tests -p "test_*.py"
```

To open the research in Ghidra, follow [QUICKSTART](docs/QUICKSTART.md): install the
isolated processor language, supply your canonical ROM, and run the guarded build.
The build creates a new project and verifies it; it refuses existing projects.

## Working together

Use a branch per finding. Discuss an address/routine in an issue, include bounded
evidence and confidence, submit a small annotation diff, then rebuild and verify.
The shared artifact is `annotations/q28g/`, **not** a `.rep` folder that Git cannot
merge. Read [CONTRIBUTING.md](CONTRIBUTING.md) before exporting changes.

Useful next tasks: physical fan/TPU timing, receive error paths, injector/dwell
units, uncertain function roles, and explicit comparison with other firmware
revisions. See [ROADMAP](docs/ROADMAP.md).

## Scope

The reconstruction toolkit is offline. The separately documented bench collection now
includes guarded reader/partial-writer source and historical captures; it is not a universal
flashing utility or a qualified full writer. Disassembly, decompilation and emulator behavior are analysis evidence,
not a guarantee of hardware behavior. The reconstruction preserves the documented
annotation contract, not every internal Ghidra database object.

Original tooling/documentation and inherited MIT material: [MIT](LICENSE).
Processor extension: [Apache-2.0](licenses/Apache-2.0.txt), with provenance in
[NOTICE](NOTICE.md). Firmware rights are not granted by these licenses.
