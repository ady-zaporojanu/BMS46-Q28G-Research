# Real ECU preflight — 2026-12-02, 22:19 Bucharest

The user authorized proceeding toward an actual partial rewrite and reported that the ECU is on the bench with stable supply. The preflight failed before programming was enabled. **No real erase or write was attempted.**

The unmodified QuickFlash 1.07 executable was run against the physical FTDI DEMO0001 device on COM1, through an identity-only logging proxy. The proxy loads `C:\Windows\System32\ftd2xx.dll`, does not synthesize replies, and permits only identity 00, metadata 0D, and the exact 13-byte VIN read at 0x3FD60. Its offline guard tests passed 515 checks. It is not a flash-capable capture proxy and must not be used for programming.

On pressing **Identify**, the ECU returned three valid positive replies. VIN ending `0000001` matches the saved read filenames, and QuickFlash displayed BMS46 / Firmware 1430940. The identity reply is identical to the replay used in the earlier offline investigation.

The local first-chance exception observer captured `System.ArgumentOutOfRangeException`, parameter `length`, at `System.String.Substring(Int32 startIndex, Int32 length)` immediately after the physical identity response. This confirms the identification-parser exception occurs on the real transport too. The UI still displays the initial identification fields: **E1 was not displayed by this Identify-only action**, and the Flash Tune button was not pressed. Its relation to E1 is established by the earlier offline Flash Tune reproduction, not by a new real flashing trial.

Exactly three transmitted commands, with no blocked command:

1. `12 04 00 16`
2. `12 04 0D 1B`
3. `12 09 06 00 03 FD 60 0D 8E`

There was no diagnostic authentication, boot entry, erase, data programming or reset command. Therefore the guard did not cause this exception by blocking a request. No BIN was loaded or written. The application was closed after collection, releasing the physical cable.

`audit.py` validates all six received frames (three echoes and three positive replies), their XOR checksums, identity equality, physical backend module path, executable hash and unchanged original backup hashes. The 1.07 executable SHA-256 remains `c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb`.

The original requested real partial rewrite is **not completed**. Next prerequisite is a QuickFlash build/verified fix that handles this identity without the parser exception. Actual write capture and post-write validation remain outstanding; the identity-only proxy cannot be reused for a flash operation.
