# QuickFlash 1.06: captura reala Read Tune si Save

Captura reusita este `live/proxy.log`, de la deschiderea driverului pana dupa
salvarea BIN-ului. Executabilul 1.06 este o copie identica a celui instalat,
SHA-256 `A675257FA47712F3EAB191DA13F061C44FE9D709DFBBE65A6934482AB5C0EDE9`.
Originalul de pe Desktop si driverul din Windows nu au fost modificate.

`live/audit.json` este rezultatul scriptului independent
`../../../tests/audit_quickflash_capture.py` (din radacina proiectului: 
`python tests/audit_quickflash_capture.py`).

- 356 cereri, 712 cadre receptionate cu XOR valid, inclusiv ecourile.
- Initial: 9600 8N1; apoi 9600 8E2, flow control dezactivat, timeout 3000/3000 ms.
- Identificare, metadate, VIN; proba A2 cu raspuns FF; ROM 0x2001 / 12 bytes;
  autentificare de diagnoza facuta de QuickFlash; identificare si probe 07/0F
  cu lungime zero; apoi citirea partialului.
- 342 blocuri consecutive, 341 x 96 bytes si 1 x 32 bytes: [0x8000,0x10000).
- Pentru fiecare bloc: FT_Read(9) pentru ecou, FT_Read(2) pentru antet,
  FT_Read(98), respectiv FT_Read(34), pentru restul cadrului.
- Nicio cerere de tensiune intercalata, nicio repetare a blocurilor partialului.
- Toate datele partialului coincid byte cu byte cu BIN-ul anterior QuickFlash.

S-a apasat Save in `live/QuickFlash106_20261115_partial.bin`, la
2026-11-14 23:14:16 UTC. Fisierul are 32768 bytes, CRC-16/ARC E868 si SHA-256
`9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.
Este identic cu datele receptionate, fara schimbari de header sau checksum
pentru aceasta citire. Butoanele de citire au redevenit active.
Nu au aparut transmisii ECU dupa Save pana la 23:16:37 UTC, momentul incheierii
observatiei. Vezi `live/after_save.txt` si `live/after_save_observation.json`.

La initializare, doua fire QuickFlash au citit parti din aceleasi raspunsuri.
Interfata a afisat temporar "Error communicating with ECU". Cadrele globale
au fost valide, iar transferul partialului a folosit un singur fir si s-a
terminat corect. Acest comportament concurent nu este preluat in BMW Lab.

Capturile `live/blocked_*.log` sunt incercari preliminare oprite de lista
de comenzi permise; nu trebuie confundate cu sesiunea completa `live/proxy.log`.
Testele din `offline`, `instrumented`, `actual_profile` si `proxy_offline`
folosesc exclusiv memoria simulata si nu sunt probe de citire a ECU-ului.

Proxy-ul final a permis numai comenzile observate de identificare/citire,
proba A2, autentificarea normala de diagnoza limitata si proba exacta 07/0F
cu lungime zero. Nu au fost trimise comenzi de programare sau erase.
Autentificarea modifica starea volatila de diagnoza; analiza rutinei native
este in `diagnostic_auth.asm`. Nu este implementata in programul BMW Lab.

Codul protejat QuickFlash nu a fost decompilat integral. Captura furnizeaza
dovezi despre aceasta executie si acest ECU; timpii includ costul inregistrarii.
Succesul nu stabileste singur cauza erorilor din cititorul anterior.
