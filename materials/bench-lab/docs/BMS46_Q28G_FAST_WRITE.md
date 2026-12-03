# Scriere parțială fast — BMS46 Q28G

## Transport

Captura QuickFlash `read_write5.pcap` arată două tranziții, cu confirmarea
completă primită la viteza veche înainte de schimbarea adaptorului:

| Etapă | Cerere DS2 | FTDI după răspunsul A0 |
|---|---|---|
| Înainte de prefill | `12 08 91 01 E8 48 03 29` | 125.000 baud |
| După finalizare | `12 08 91 00 25 80 03 2D` | 9.600 baud |

Captura USB conține setup `40 03 18 00 00 00 00 00` pentru viteza rapidă.
Divizorul 24 corespunde la 3.000.000 / 24 = 125.000 baud, conform
[documentației FTDI](https://ftdichip.com/Support/Knowledgebase/an232b_05calc.htm).
Formatul UART rămâne 8E2. Nu se introduc purge/reset sau comenzi UBATT.

Secvența de calibrare rămâne aceeași: un prefill FF distinct și 134 blocuri,
32.752 bytes în `[0x8010,0x10000)`. Protocolul nu modifică primii 16 bytes ai
partialului prin aceste blocuri.

Pauzele conservatoare folosite pentru proba proprie: 2.050 ms înainte de
comanda fast, 20 ms după schimbare până la prefill, 60 ms între blocuri;
celelalte pauze păstrează profilul standard. Captura de referință are pauze
între blocuri de aproximativ 52–57 ms și o secvență de programare de 23,594 s.
Durata unei probe proprii trebuie măsurată separat, nu dedusă din această valoare.

## Verificări

- Modul fast trebuie cerut explicit; normal rămâne implicit.
- Identitate 0000001 / Q28G, adaptor DEMO0001, calibrare neschimbată și backup
  Full logic fixat prin SHA-256, ca la proba standard.
- Două citiri identice și backup salvat înainte de armare.
- Nu se transmit date până la confirmarea ECU și aplicarea vitezei pe gazdă.
- Schimbarea baud este blocată dacă răspunsul nu este exact A0, dacă au rămas
  date în coadă sau dacă driverul FTDI raportează eroare.
- Nu există retransmisie sau revenire automată după o tranziție ambiguă.
- O eroare după ștergere marchează necesitatea evaluării recuperării.
- Finalizarea transferului nu înlocuiește restartul și două recitiri cu CRC
  și comparație. Confirmarea restartului vine de la operator.

## Rulare

Interfața: **Scriere pe banc → Mod scriere → Fast**. Rezultatul este păstrat
într-o sesiune distinctă, cu `Fast=true` în preflight și în verificarea finală.

CLI pentru proba limitată, cu aceleași argumente de fișier ca la standard:
`--bench-write-fast-unchanged SERIAL PARTIAL FULL FAST-BENCH-0000001`.

După restart confirmat de operator:
`--verify-bench-readback DOSAR_SESIUNE USER-POWER-CYCLED`.
Aceasta efectuează numai identificarea și citirile pentru verificare.

Verificare explicită fără oprirea bancului:
`--check-bench-readback-before-reset DOSAR_SESIUNE`.
Aceasta citește de două ori și compară aceleași date, dar salvează
`PowerCycleConfirmedByUser=false` și `VerifiedAfterPowerCycle=false`.
Nu înlocuiește proba de persistență și pornire după reset.

## Dovezi

Prima probă proprie a încheiat programarea în 27,034 s, cu 134 blocuri
confirmate și zero erori USB. La cererea operatorului, verificarea a fost făcută
fără oprirea bancului: două citiri identice cu backupul anterior, CRC E868 valid.
Ulterior, două citiri după restartul confirmat de operator au fost identice cu
backupul anterior, CRC E868 valid, zero reluări (123,345 s total).

`evidence/own_fast_writer_20261203` păstrează hash-ul executabilului folosit
în probă, testele offline, captura USB și auditul tranzițiilor.
`audit_fast.py` verifică perechile ecou/răspuns, payload-ul, confirmările celor
134 blocuri, ordinea ACK → baud gazdă → următoarea cerere și statusurile USB.
Starea probei hardware și recitirii se consemnează separat în `RESULT.md`.

Testele includ captură fast prin adaptorul nativ simulat, fragmente de
1/7/64/255 bytes, răspuns lipsă sau negativ, ecou corupt, date suplimentare,
eșec FTDI la ambele tranziții și imposibilitatea reutilizării după eroare.
