# Verificare după cele două scrieri capturate prin USB

Utilizatorul a confirmat resetarea bancului. QuickFlash afișa o citire deja terminată, `Partial read complete`, 01:02. Fișierul nou `_last.bin` a fost salvat la 23:41:38, după scrierea standard capturată. Verificarea a folosit această citire, fără o nouă comandă către ECU.

- 32768 octeți, identificare calibrare `01119700F000Q28G`.
- CRC stocat și calculat: **E868**, valid.
- SHA-256: `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`.
- Identic octet cu octet cu recitirea verificată anterior.
- Zona de la offset 0x10 până la sfârșit coincide exact cu payload-urile capturate pentru Fast write și standard.
- Față de fișierul de intrare există exact patru diferențe, la offseturile 0–3: `FF FF FF FF` → `AA 55 AA 55`. Același antet exista și în recitirile precedente; semantica lui exactă necesită corelare cu firmware-ul.

Datele detaliate și proveniența sunt în `verification.json`; copia arhivată este `verified_readback.bin`; `verify.py` reproduce comparația offline.

Aceasta validează recitirea partialului după scrierea standard prin QuickFlash. Nu validează memoria completă, funcționarea motorului sau un writer propriu. Implementarea și validarea writer-ului nostru rămân de făcut.
