# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_controller_sessions_annotated.gzf`**.

It retains all preceding research and adds eight cumulative comments for integrated SAP controller/monitor sessions. See the report (`../../research/secondary-air/q28g-controller-sessions.md`) and preservation verification (`../../research/secondary-air/q28g-controller-sessions-project-verification.json`): 90 scenarios, 34,738 completed calls and a no-completion control. Actual callees execute with modeled TPU completion; selected trajectories only, not full scheduler or hardware validation.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
