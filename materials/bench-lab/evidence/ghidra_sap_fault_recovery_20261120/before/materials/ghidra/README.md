# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_watchdog_reload_annotated.gzf`**.

It retains preceding research and adds seven comments for shared watchdog reloads and their SAP recovery link. See the report (`../../research/secondary-air/q28g-watchdog-reload.md`) and verification (`../../research/secondary-air/q28g-watchdog-reload-project-verification.json`):1,745 cases, seven producer/countdown sessions, real callees and explicit hardware model. Remaining CH0 entry and physical IRQ timing are unproved.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
