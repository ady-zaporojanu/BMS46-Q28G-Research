# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_ramp_reachability_annotated.gzf`**.

It retains all preceding research and adds seven comments about the SAP ramp cap/reset branch. See the report (`../../research/secondary-air/q28g-ramp-reachability.md`) and preservation verification (`../../research/secondary-air/q28g-ramp-reachability-project-verification.json`):65,536 arithmetic temperature-word checks,1,025 sampled original initializations and16 sessions, totaling166,445 native function/slice calls. Two synthetic frozen-counter/cycling sequences reach the cap without accumulator seeding; ordinary progressing-counter assumptions exclude it. Physical feasibility and complete callbacks remain unproved.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
