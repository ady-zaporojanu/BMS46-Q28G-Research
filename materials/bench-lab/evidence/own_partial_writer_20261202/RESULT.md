# Rezultat — writer parțial BMS46 Q28G, verificare offline

Implementat în C# și compilat cu succes. **2.292 verificări trecute**, dintre
care 1.481 noi pentru protocolul de scriere și recepția cadrelor. Rezultatul
complet este în `offline-tests.txt`, iar hash-urile surselor, executabilului și
datelor de test sunt în `verification-manifest.json`.

| Probă | Rezultat |
|---|---|
| Captura standard | 160 schimburi consecutive, cereri generate identice cu captura |
| Captura rapidă | 162 schimburi consecutive, cereri generate identice cu captura |
| Transfer calibrare | 134 blocuri, 32.752 bytes identici cu sursa; prefill separat de 96 bytes |
| Pregătire variabilă | Calcul din IDENT confirmat în ambele capturi |
| Partial / full logic | Aceeași calibrare produce aceleași cadre |
| Recitirea existentă după reset | Calibrare identică; antetul cu diferența de 4 bytes este raportat separat |
| Răspuns absent la fiecare pas | Oprire fără retransmisie |
| Fiecare bloc: XOR, adresă, răspuns negativ sau trunchiat | Oprire imediată |
| Ecou 255 bytes fragmentat în 1/2/7/62/64/128/255 bytes | Reconstituit fără pierderi și fără retransmisie |
| Ecou lipsă, bytes suplimentari, anulare, finalizare perpetuu ocupată | Oprire; fluxul cu eroare nu este reutilizat automat |

Rapoarte CLI: `standard-simulation.json` și `fast-simulation.json`.
Acestea au fost generate înainte de adăugarea testelor fluxului de bytes;
compilarea finală a repetat toate testele și a adăugat verificările respective.

## Limită explicită

**Nicio scriere nouă pe ECU nu a fost făcută în această implementare.**
Scrierile reale de referință și recitirea lor sunt cele efectuate anterior cu
QuickFlash. Motorul propriu are protocol și transport abstract testate offline;
nu are încă adaptorul FTDI de programare și calificarea pe banc.

Urmează integrarea transportului nativ, preflight-ul live și o scriere standard
controlată a aceleiași calibrări, cu captură și recitire după reset.
Nu se activează automat modul rapid sau alte familii ECU.

Documentație completă: `docs/BMS46_Q28G_PARTIAL_WRITE.md` în rădăcina proiectului.
