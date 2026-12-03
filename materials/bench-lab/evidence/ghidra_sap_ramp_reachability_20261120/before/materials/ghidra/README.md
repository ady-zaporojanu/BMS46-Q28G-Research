# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_input_links_annotated.gzf`**.

It retains all preceding research and adds nine comments linking selected input producers to SAP. See the report (`../../research/secondary-air/q28g-input-links.md`) and preservation verification (`../../research/secondary-air/q28g-input-links-project-verification.json`): 31,256 bounded cases, original callees, corrected voltage boundary and RPM quantization details. Full scheduling, fault-path integrations and physical calibration remain open.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
