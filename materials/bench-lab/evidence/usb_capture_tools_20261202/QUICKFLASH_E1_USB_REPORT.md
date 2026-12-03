# BMS46 QuickFlash 1.07: E1 before erase/program, independently captured over USB

Local report draft — not sent to anyone.

## Reproduction

Windows, original licensed QuickFlash 1.07 executable and its original runtime DLL, system `C:\Windows\SYSTEM32\FTD2XX.DLL`, physical FT232R cable, BMS46 on bench. No local FTD2XX shim and no .NET observer were loaded in this run. USBPcap 1.5.4.0 captured only this adapter.

Identify succeeds. Load the unchanged same-ECU 32768-byte partial, leave Fast write and Patch EWS unchecked, select Flash Tune and accept the legal certification personally. UI prints `Preparing ECU...`, `E1`, `Error preparing ECU`, elapsed 00:00. No `Flashing partial...` phase is displayed.

## Capture evidence

The initial Identify and subsequent preparation each send only:

```
12 04 00 16
12 04 0D 1B
12 09 06 00 03 FD 60 0D 8E
```

All six replies are positive A0 responses, identical in both sequences. All echoes and XOR checks match, with no incomplete DS2 frame or reported USB error. No erase/program request was observed. See `decoded_write4/audit.json`.

The preceding Read Tune also displayed E1 but continued after 256 A2 polling replies and finished in 02:09. All 32768 bytes reconstructed from the USB trace match QuickFlash's saved BIN exactly. This validates extraction of this read trace, not flash programming.

## Earlier finding and uncertainty

An earlier isolated observer/replay found an ArgumentOutOfRangeException from Substring during parsing: decimal 1749 formatted with X yields `6D5`, then Substring(1,3) exceeds its length. The identity response in this physical capture also ends with ASCII `1749`. This is a relevant comparison, not direct proof of the managed exception in the present USB-only run.

Two earlier original-app writes reported completion and their post-power-cycle partial readbacks matched each other. Those successful writes were not captured at protocol level. Their difference from the present failing path remains unexplained. Therefore this report does not claim that 1.07 always fails, or that USB capture caused the error.

## Question for the software author

What conditions select this preparation/parser path, and what is the intended interpretation/formatting of the identity field ending in `1749`? Is there a supported fix for E1 with this identity? We have not patched the executable or altered ECU identity responses.

Before sharing captures, review/redact VIN, account identifiers and proprietary binary material. This draft intentionally omits the VIN and account address.
