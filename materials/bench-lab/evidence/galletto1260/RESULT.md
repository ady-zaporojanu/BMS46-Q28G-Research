# Verificare BMW Lab 0.6 cu Galletto / EOBD2

Data: 15 noiembrie 2026. Adaptor FT232R EOBD2, seria DEMO0002,
driver FTDI 2.12.36.20. Executabilul aplicatiei nu a fost modificat:
SHA256 c89337549ca53de0e6158f85feb843294e12567bc1084d3f1a9398e064ef07b2.

Rezultat: trei citiri complete corecte, precedate de o citire incompleta
oprita. Viteza normala este comparabila cu QuickFlash; cauza defectului
intermitent NU este stabilita si versiunea ramane in testare.

| Proba | Durata totala | Transfer memorie | Rezultat |
|---|---:|---:|---|
| Seria A, prima citire | oprire dupa circa 47,5 s | incomplet | 14 bytes lipsa la 0xCEC0; fara BIN |
| Proces separat | 61,844 s | 60,629 s | BIN identic cu referinta, CRC E868 |
| Seria B, citirea 1 | 61,788 s | 60,522 s | BIN identic cu referinta, CRC E868 |
| Seria B, citirea 2 | 61,413 s | 60,220 s | BIN identic cu referinta, CRC E868 |

Toate cele trei citiri complete au 32768 bytes, zero retransmisii si zero
fragmente native incomplete. SHA256 comun:
9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a.
Auditurile verifica independent fiecare bloc, ecourile, XOR, CRC, toate
cererile, absenta tensiunii si egalitatea cu referinta.

## Ce s-a verificat

Seria A trebuia sa execute trei citiri, dar s-a oprit la prima eroare.
Nu a lansat urmatoarele doua si nu a salvat un BIN incomplet. Cele 210
blocuri complete (20160 bytes) dinaintea erorii sunt identice cu referinta.
Cadrul final are 86/100 bytes (corp 84/98). Dupa doua asteptari suplimentare
nu au mai sosit bytes. Aplicatia nu a retransmis cererea si a inchis portul.
Audit: `series_20261115_a/failure_audit.json`.

Urmatoarea proba a folosit executabilul normal cu --read-partial.
Audit: `standalone_run_audit.json`.

Seria B a executat doua operatii Program.ReadPartial in ACELASI proces,
prin runner-ul explicit `../../tests/ReadSeries.cs`, fara repornirea
procesului. Conexiunea a fost inchisa/redeschisa de aplicatie la fiecare
operatie, cu o secunda pauza intre ele. Nu au fost solicitate interventii
de alimentare sau USB intre probe. Starea electrica nu a fost masurata
independent. Nu s-a testat prin click-uri in GUI; s-a apelat exact metoda
folosita de butonul Read Partial. Audit: `series_20261115_b/audit_summary.json`.

Aceasta pereche reusita arata ca repornirea intregii aplicatii nu a fost
necesara in aceasta proba. Nu explica prima eroare si nu garanteaza toate
citirile viitoare. Nu s-au introdus retry-uri permisive, corectii de BIN,
autentificare, reset sau alte comenzi pentru a obtine rezultatele.

## Comparatie de viteza

Totalul BMW Lab include deschiderea/configurarea cablului, identificarea,
citirea si inchiderea conexiunii; exclude salvarea pe disc.
Transferul se masoara de la prima cerere de memorie la ultimul RX.
Captura QuickFlash anterioara: 60,316 s transfer. Proba separata BMW Lab:
60,629 s. Ambele au 342 cereri si interval median de 176 ms intre cereri.
Detalii: `timing_comparison.json`.

Cele aproximativ 1 min 2 s afisate de QuickFlash sunt raportate de utilizator;
nu avem aici o masurare simultana pe acelasi cablu a totalului QuickFlash.
Rezultatele provin din sesiuni distincte; nu sunt un studiu statistic extins.

## Verificari offline si artefacte

Executabilul curent a trecut din nou cele 754 verificari offline din
`../../tests/results.txt`. Protocolul si executabilul nu au fost recompilate
sau schimbate in acest test. Au fost adaugate doar runner-ul opt-in pentru
probe pe banc, auditul `../../tests/audit_read_series.py` si rapoartele.
Runner-ul necesita argumente explicite, foloseste un director nou de dovezi,
accepta maximum trei citiri si se opreste la prima eroare sau diferenta.

Ultimul BIN corect:
`../../reads/WBA00000000000001_BMS46_20261115_120911_235_99c53fb1_partial.bin`.
La final, procesul de test s-a incheiat si enumerarea FTDI a confirmat
adaptor liber (Flags=0). Nicio operatie nu ramane activa pe ECU.
