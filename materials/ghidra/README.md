# Cumulative Q28G Ghidra archives

Latest local research archive: **`Q28G_SAP_channel_events_annotated.gzf`**.

It retains preceding research and adds seven comments for channel-event recovery. See [the report](../../research/secondary-air/q28g-channel-events.md) and [verification](../../research/secondary-air/q28g-channel-events-project-verification.json): 3,826 cases and seven recorded sequences/controls with real callees. All instructions of1B9C8 and1964E reached; full scheduling and physical IRQ/actuator timing remain open.

Import the `.gzf` into a Ghidra project using the repository's CPU32 language setup (`68000:BE:32:CPU32_STATUS_V2`). The archive contains the analyzed program, labels, renamed functions, preserved aliases, data definitions and comments; it is not just a raw BIN. Earlier archives in this folder are historical checkpoints. The firmware bytes remain canonical and unmodified.

The original program name inherited inside a project may differ from the latest archive filename. Use the dated research markers and verification report to identify the analysis stage. These are research annotations, not recovered OEM source symbols or a validated flashing package.
