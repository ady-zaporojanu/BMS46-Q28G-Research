# Writer de calificare pe banc — BMS46 Q28G

Implementare adăugată la 3 decembrie 2026. Extinde motorul offline descris în
`BMS46_Q28G_PARTIAL_WRITE.md` cu un adaptor FTDI nativ separat și o probă
strict limitată la rescrierea calibrării neschimbate.

**Prima probă reală a reușit:** 159 cereri de programare, 134 blocuri de calibrare,
finalizare în aproximativ 77,6 secunde după preflight. După oprirea și repornirea
bancului confirmate de operator, două citiri live de aproximativ 62 de secunde
fiecare sunt identice cu backupul anterior și au CRC E868 valid, fără reluări.
Raport și dovezi: `evidence/own_partial_writer_20261203/RESULT.md`.

## Limitele versiunii

- ECU de referință: BMS46, Flash ID `01119700F000Q28G`, VIN
  `WBA00000000000001`, număr BMW din IDENT `1430940`.
- Adaptor de referință: FT232R `DEMO0001`; comunicație 9600 baud, 8E2,
  cu trecere sincronizată la 125.000 baud pentru modul fast.
- Calibrarea din fișier trebuie să fie identică cu cea recitită din ECU.
- Alte ECU-uri, alte adaptoare și calibrările modificate sunt
  respinse în această versiune de calificare.
- Modul fast are implementare și dovezi separate în `BMS46_Q28G_FAST_WRITE.md`.
- Alimentarea stabilă a bancului este asigurată extern de operator. Aplicația
  nu măsoară tensiunea; nu au fost reintroduse cereri UBATT.
- Full-ul de referință este un backup **logic**, nu o copie fizică integrală.

## Flux

1. Verifică imaginea, CRC-ul și hash-ul Full-ului de referință.
2. Obține exclusivitate față de celelalte operații BMW Lab și verifică dacă
   alte programe de diagnoză țin cablul ocupat.
3. Deschide FTDI în mod doar citire și identifică ECU-ul real.
4. Citește de două ori întreaga zonă de 32 KiB. Cere citiri identice, CRC valid,
   profil corect și calibrare neschimbată.
5. Salvează și verifică pe disc sursa, backupul curent, Full-ul de referință,
   identificarea și raportul preflight; reidentifică ECU pe același handle.
6. Numai pentru comanda explicită de scriere armează filtrul de programare.
   Acesta permite o singură ștergere a calibrării, prefill-ul observat și
   blocurile exacte, în ordine, ale imaginii validate.
7. Respectă pauze conservatoare derivate din captura standard și validează
   ecoul, adresa, lungimea, XOR-ul și confirmarea fiecărui bloc.
8. Așteaptă finalizarea, închide handle-ul și marchează rezultatul drept
   `AwaitingPowerCycleAndReadback`. Acest rezultat singur nu înseamnă verificare
   după reset.
9. Operatorul oprește bancul minimum 10 secunde și îl repornește. Urmează
   identificare și recitire, cu verificare CRC și comparație byte cu byte.

## Interfața grafică, versiunea 0.9

1. Deschide `BMW Lab Identifier.exe`, caută interfața și selectează adaptorul.
2. Apasă **Scriere pe banc**. Deschiderea ferestrei nu trimite comenzi ECU.
   Alege **Normal** (implicit) sau **Fast** în selectorul modului de scriere.
3. Alege BIN-ul și apasă **Verifică fișierul**: validare offline a structurii
   Q28G și a CRC-ului. Sunt acceptate partial 32 KiB cu baza 0x8000 și Full logic
   256 KiB; din Full se extrage numai calibrarea. Nu se transformă implicit
   fișiere Galletto cu baza deplasată.
4. **Verifică pe banc** face identificarea, două citiri comparate și backupul,
   fără programare. **Scrie aceeași calibrare** repetă aceste verificări pe o
   conexiune nouă și solicită confirmarea după salvarea backupurilor, înainte
   de armarea scrierii. Referința Full logic trebuie să fie copia verificată.
5. După transfer și închiderea conexiunii, oprește alimentarea bancului minimum
   10 secunde și repornește-o. Bifează confirmarea și apasă **Verifică după restart**.
   Aplicația verifică identitatea ECU, citește de două ori, verifică CRC-ul și
   compară calibrarea recitită cu cea transferată. Primii 16 bytes, netransmiși,
   sunt raportați separat.
6. Pentru reluare după închiderea aplicației, folosește **Reia verificarea unei
   scrieri salvate** și selectează `write-result.json`. Nu se reia programarea.

Fiecare verificare după restart produce un subdosar nou `verification_*`, cu
BIN, raport de citire, log și `verification.json`. Rezultatul scrierii originale
nu este rescris. Resetul fizic este confirmat de operator, nu măsurat de aplicație.
Validarea privește calibrarea, nu integritatea întregii memorii fizice sau
funcționarea motorului. Sesiunile simulate, incomplete sau cu erori sunt respinse.

Închiderea ferestrei în timpul unei operații este blocată; oprirea programării
necesită confirmare și nu este prezentată drept finalizare reușită. Nu există
retry automat de scriere. Noua interfață a fost verificată offline; validarea
hardware anterioară privește motorul nativ folosit și de interfață.

## Comenzi CLI

Ambele comenzi cer: serialul, calea BIN-ului, calea Full-ului de referință și
profilul literal `STANDARD-BENCH-0000001`.

- `--bench-write-preflight`: execută numai verificările și backupul; nu armează
  și nu trimite comenzi de programare.
- `--bench-write-unchanged`: repetă toate verificările în sesiunea curentă și
  execută proba standard. Un raport preflight vechi nu poate arma o conexiune nouă.

Pentru fast: `--bench-write-fast-unchanged SERIAL PARTIAL FULL FAST-BENCH-0000001`.
Pentru verificarea unei sesiuni după restart confirmat de operator:
`--verify-bench-readback DOSAR_SESIUNE USER-POWER-CYCLED`.

Fiecare rulare creează un dosar unic în `evidence/bench_writer_native`, cu
`transcript.log`, `identity.json`, `preflight.json`, `intended_partial.bin`,
`before_partial.bin` și `full_logical_reference.bin`. Scrierea produce și
`write-result.json`; o excepție produce `failure.json`.

## Oprire și erori

Crearea fișierului `abort.request` în dosarul rulării cere oprirea controlată
la următoarea verificare a anulării. Nu întrerupe o tranzacție FTDI prin
terminarea forțată a procesului. După intrarea în ștergere, oprirea poate lăsa
calibrarea incompletă: rezultatul indică necesitatea evaluării recuperării.

Nu există retransmisie automată după timeout sau comandă transmisă incomplet,
reconectare automată în timpul programării, salt peste blocuri sau reluare
automată a unei sesiuni oprite. Erorile UART și erorile D2XX opresc transportul.
Nicio rutină de recuperare universală nu este declarată validată.

## Implementare și teste

- `src/FtdiProgramming.cs`: adaptor D2XX, filtru pentru scriere neschimbată,
  verificarea UART și temporizările standard.
- `src/BenchWrite.cs`: sesiune live, verificări, backupuri, jurnal și anulare.
- `src/ProgrammingStream.cs`: asamblarea ecourilor și răspunsurilor fragmentate.
- `tests/FtdiProgrammingTests.cs`: driver simulat, întreaga captură standard
  prin adaptor, fragmentare, erori native, scriere scurtă și interdicția reluării.

Compilarea include și regresia capturii primei probe proprii. Calificarea hardware
este documentată separat în `evidence/own_partial_writer_20261203`.
