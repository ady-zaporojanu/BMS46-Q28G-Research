# Draft technical report — not sent

QuickFlash BMS46 v1.07 stops Flash Tune at “E1 / Error preparing ECU” with a BMS46 identification response captured from my ECU. The failure is reproducible in an isolated offline transport replay, before any erase or programming command. A subsequent real-hardware Identify-only test on 2026-12-02 also reproduced the same Substring exception immediately after the physical identity response. All three identification requests succeeded and no request was blocked by the identity-only capture proxy. No real Flash Tune operation was started.

Diagnostic observation found an `ArgumentOutOfRangeException`, HRESULT `0x80131502`, parameter `length`, in `String.Substring(int,int)` during the identification parser. The relevant observed integer is 1749; hexadecimal formatting with `X` gives `6D5` (length 3), followed by `Substring(1,3)`, which requires length 4.

Minimal standalone reproduction:

```csharp
int value = 1749;
string text = value.ToString("X", System.Globalization.CultureInfo.InvariantCulture);
string result = "0" + text.Substring(1, 3); // ArgumentOutOfRangeException
```

The parser input includes trailing ASCII `1749` in the identity response. The replay response matches the earlier real capture exactly. The executable itself was not modified. Identify still displays VIN and the initial firmware field, but Flash Tune preparation fails. No real flash was attempted in this investigation.

Could you check this parser boundary and provide a corrected build? I have deliberately not changed the reported identity or patched the parser because the intended meaning/format of that field needs confirmation.

Licensed binaries, runtime code snapshots and vehicle-identifying captures are not attached to this draft.
