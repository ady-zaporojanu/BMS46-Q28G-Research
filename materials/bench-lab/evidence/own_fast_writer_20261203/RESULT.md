# Proba proprie fast — 3 decembrie 2026

## Stare

**Scriere fast încheiată și două recitiri fără oprirea bancului reușite.**
Ambele citiri sunt identice cu backupul anterior, CRC E868 valid.
Operatorul a precizat că nu a oprit bancul și a cerut verificarea fără reset.
Raportul păstrează `PowerCycleConfirmedByUser=false`,
`VerifiedAfterPowerCycle=false` și `MatchesWholeBeforePartial=true`.
Ulterior, operatorul a confirmat repornirea bancului înainte de pregătirea probei full.
**Verificarea după reset a trecut:** două citiri în 123,345 s, identice cu backupul,
CRC E868 valid, zero reluări. Raport:
`../bench_writer_native/20261202_225023_004_cff1b7a9/verification_20261202_231459_822_de3d18cd/verification.json`.
Resetul este confirmat de operator, nu măsurat de aplicație.

## Rezultate măsurate

- BMS46 Q28G, VIN WBA00000000000001, FT232R DEMO0001.
- Aceeași calibrare, fără modificări; două citiri de backup identice înainte de scriere.
- 161 cereri de programare, 134 blocuri, 32.752 bytes confirmați.
- Durata secvenței de programare: 27,034251 s (backupurile nu sunt incluse).
- Payload exact comparat cu sursa; toate ecourile și răspunsurile asociate.
- Zero erori USB în intervalul programării.
- ACK la viteza veche → FTDI 125.000 baud; finalizare → ACK → FTDI 9.600 baud.
- FT_Close status 0, fără eroare de programare sau reluare automată.
- 2.399 de verificări offline trecute pentru buildul cu verificare explicită fără restart.

## Dovezi

- Sesiune: `../bench_writer_native/20261202_225023_004_cff1b7a9/`.
- `native-fast-capture.pcap`, SHA-256:
  `112851fe9efdf6f2b86b7dbb6d8dd004b55e74f0f7e495b3fe31acd32355ac0f`.
- `native-fast-audit.json` și `audit_fast.py`: audit independent al capturii USB.
- `reference-fast-audit.json`: captura QuickFlash folosită pentru comparație.
- `trial-executable.exe` și `trial-build-hash.json`: executabilul probei reale.
- `final-build-hash.json` și `offline-tests-final.txt`: buildul cu selectorul grafic
  și comanda de verificare după restart. Transportul fast este același.
- `build-with-prereset-check-hash.json`: buildul ulterior cu verificare explicită
  fără restart, aceeași implementare de transport fast.
- Selectorul grafic Normal / Fast a fost verificat prin deschiderea aplicației,
  selectarea modului fast și confirmarea stării deconectate, fără altă scriere.
- Recitirea dublă: subdosarul sesiunii
  `verification_20261202_230111_826_6206f402`, cu raport, BIN și log originale.
- `before-reset-readback.stdout.log` / `.stderr.log`: execuția verificării fără reset.

Hash partial recitit (32.768 bytes), identic cu backupul anterior:
`cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`.

Hash calibrare transferată:
`10e2f4d6f752a9764e943e735bef5d8d7fa7fac634d2d90e01dbbe969b6544b4`.

## Limite

Proba privește numai ECU-ul de referință și rescrierea calibrării neschimbate.
Nu califică fișiere modificate, alte versiuni ECU, recuperarea după întrerupere,
scrierea Full sau funcționarea motorului. Backupul Full disponibil este logic.
Alimentarea este asigurată extern de operator; aplicația nu măsoară tensiunea.
