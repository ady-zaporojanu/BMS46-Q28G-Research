# Prima scriere parțială proprie — BMS46 Q28G

**Proba standard cu calibrarea neschimbată a reușit**, iar datele au fost
verificate prin două citiri live după resetul bancului.

Data locală: **3 decembrie 2026**, UTC+02. Jurnalele tehnice folosesc UTC
(2 decembrie, 22:xx UTC); datele se referă la aceeași sesiune.

## Rezultate măsurate

| Verificare | Rezultat |
|---|---|
| ECU | BMS46, Flash ID `01119700F000Q28G`, VIN `WBA00000000000001` |
| Interfață | FT232R `DEMO0001`, 9600 baud, 8E2 |
| Preflight separat | Două citiri identice, CRC valid, backupuri salvate |
| Preflight înaintea scrierii | Alte două citiri identice pe același handle, reidentificare și backup verificat |
| Programare proprie | 159 cereri, o singură comandă de ștergere a calibrării |
| Transfer | Prefill de 96 bytes FF, apoi 134 blocuri, 32.752 bytes în `[0x8010,0x10000)` |
| Confirmări | Toate ecourile și răspunsurile prezente; fiecare bloc confirmat |
| Durată programare | 77,616 s, de la prima cerere a secvenței până la ultimul răspuns |
| Durată transfer | 65,099 s, de la prefill până la ultima cerere cu date |
| Finalizare `0A` | Două cereri; rezultat final `A0 00` |
| Reset | Operatorul a confirmat oprirea minimum 10 s și repornirea; intervalul nu este măsurat electronic |
| Recitire 1 | 62,067 s; CRC E868; zero reluări |
| Recitire 2 | 62,044 s; CRC E868; zero reluări |
| Comparație | Cele două fișiere de 32 KiB sunt identice între ele și cu backupul imediat anterior |

Primii patru bytes ai fișierului de intrare sunt FF, în timp ce backupul curent
și ambele recitiri conțin AA 55 AA 55. Motorul nu transmite primii 16 bytes ai
partialului prin `07/02`. Calibrarea efectiv transmisă coincide integral cu
sursa și cu recitirile; diferența de antet este păstrată explicit în raport.

## Dovezi

- Sesiune nativă: `evidence/bench_writer_native/20261202_221433_836_421540e8`.
  Conține sursa, backupul curent, Full-ul logic de referință, identificarea,
  preflight-ul, jurnalul TX/RX și rezultatul finalizării.
- `native-bench-capture.pcap`: captură USB independentă a preflight-ului și
  scrierii. 851 cadre TX, 1.702 cadre RX, toate perechile ecou/răspuns complete.
- `capture-audit/summary.json`: reconstrucția datelor efectiv trimise pe USB.
- `capture-audit/native-verification.json`: auditul comenzii de ștergere,
  subcomenzilor, datelor și confirmărilor.
- `usb-status-audit.json`: zero înregistrări de eroare USB în intervalul întregii
  secvențe de programare. Captura are separat patru statusuri `0xC0010000` înainte
  de programare și patru după ultimul răspuns, la deschiderea/închiderea legăturii.
- `post-reset-verified/verification.json`: verificarea finală, independentă,
  a două rapoarte live noi, hash-urilor, CRC-ului și tuturor bytes calibrării.
- `post-reset-verified/readback-1.bin` și `readback-2.bin`, cu rapoarte și jurnale.
- `tests/fixtures/partial_write/native-standard.json`: captura programării proprii
  păstrată ca test de regresie; include valorile noi de pregătire și finalizarea
  în două interogări, față de trei în captura QuickFlash standard anterioară.

`write-result.json` rămâne în mod intenționat rezultatul istoric de la sfârșitul
programării (`AwaitingPowerCycleAndReadback`, `LiveWriteValidated=false`).
Verificarea ulterioară este un document separat, fără rescrierea dovezii inițiale:
`post-reset-verified/verification.json` are `BenchTrialValidated=true`.

## Hash-uri

| Material | SHA-256 |
|---|---|
| Captură proprie | `7a95e0991bb8bc6d5b88633faffcad67bc1ec1f6d6fafba7a5364786c2eba825` |
| Fișierul de intrare | `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a` |
| Backup curent și ambele recitiri | `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f` |
| Payload `[0x8010,0x10000)` | `10e2f4d6f752a9764e943e735bef5d8d7fa7fac634d2d90e01dbbe969b6544b4` |

## Limita concluziei

Este validată **o scriere proprie standard a aceleiași calibrări pe acest ECU**.
Nu declarăm încă validate: calibrări modificate, modul rapid, alte versiuni ECU,
recuperarea după întreruperea alimentării sau funcționarea motorului pe mașină.
Full-ul păstrat este logic, cu regiuni completate FF; nu este un dump fizic integral.
Nu au fost schimbate calibrări de performanță, opțiuni EWS sau alte funcții.

Recorderul USB și conexiunile FTDI au fost închise la finalul probelor.
