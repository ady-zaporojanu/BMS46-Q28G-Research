# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_fault_recovery_annotated.gzf`**.

It retains preceding research and adds seven comments for fault publication, synchronous CH0 recovery and SAP transitions. See the report (`../../research/secondary-air/q28g-fault-recovery.md`) and verification (`../../research/secondary-air/q28g-fault-recovery-project-verification.json`):5,024 cases and nine integrated sessions with real callees. Corrects the earlier second-CH0-entry uncertainty; physical IRQ and actuator timing remain unproved.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
