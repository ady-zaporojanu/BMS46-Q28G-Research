# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_reset_dispatch_annotated.gzf`**.

It retains preceding research and adds seven comments for complete dispatcher1B7D6, watchdog1B636 and recovery1BC48. See the report (`../../research/secondary-air/q28g-reset-dispatch.md`) and verification (`../../research/secondary-air/q28g-reset-dispatch-project-verification.json`):3,406 cases plus a no-completion control, real callees, explicit hardware model. Remaining callers and physical timing are unproved.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
