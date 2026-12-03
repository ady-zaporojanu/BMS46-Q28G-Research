# BMW Lab 0.6: citire rapida, fiabilitate neconfirmata

Actualizare cu adaptorul Galletto / EOBD2: trei citiri corecte in aproximativ
62 s, inclusiv doua in acelasi proces; o proba anterioara din aceasta serie
a esuat cu 14 bytes lipsa si nu a salvat BIN. Detalii si limite:
`../galletto1260/RESULT.md`. Executabilul si protocolul au ramas neschimbate.

Anterior, dupa restartul laptopului: o citire a executabilului D2XX curent
a reusit in 66.535 s total / 65.322 s transfer, zero retransmisii, CRC E868,
zero diferente fata de referinta QuickFlash. Audit independent: run1.json;
benchmark.json identifica exact executabilul. Un fragment nativ incomplet
a fost completat fara o noua transmisie. Log:
../../logs/identify_20261115_113252_547_afd286.log.
Acest rezultat confirma integritatea calibrarii citite; nu constituie
verificarea memoriei complete ECU sau dovada disparitiei erorii intermitente.

Optimizarea este implementata; validarea fiabilitatii pe banc ramane incompleta.
Executabilul curent foloseste D2XX, nu transportul COM al primelor doua
citiri rapide reusite. Nu atribuim rezultatele unui candidat altui executabil.

## Implementare curenta

- O citire implicita, 32768 bytes, 0x8000..0xFFFF.
- 342 blocuri: 341 x 96 bytes, ultimul 32 bytes; planul din captura QuickFlash.
- Fara pauza artificiala de 40 ms; cererea urmatoare asteapta cadrul valid.
- Verificare dubla optionala; raportul distinge una de doua treceri.
- Initializare D2XX observata la QuickFlash; comunicatie 9600 8E2.
- Fragmente native pastrate, maximum trei apeluri FT_Read pe segment.
- Timeout-ul opreste sesiunea fara retransmisie si fara BIN complet.
- Numai un cadru complet cu XOR invalid poate permite reluarea aceleiasi cereri,
  dupa 100 ms fara date, maximum doua reluari/cerere si opt/sesiune.
- CRC invalid opreste salvarea. Nu se corecteaza automat datele.
- Fara tensiune, programare, erase, reset sau autentificare.

754 verificari offline trecute: ../../tests/results.txt. Acestea nu dovedesc
stabilitatea conexiunii reale. Versiunea precedenta ramane in
../../backups/v0.5_com_verified.

## Primul candidat COM: doua citiri reusite

| Proba UTC | Total identificare + citire + inchidere | Transfer memorie | Reluari |
|---|---:|---:|---:|
| 10:07:21 | 62.703 s | 61.371 s | 0 |
| 10:09:01 | 62.816 s | 61.749 s | 0 |

Ambele BIN-uri: 32768 bytes, CRC E868, zero diferente fata de QuickFlash,
SHA256 9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a.
Audituri si benchmark arhivate: candidate_before_delayed_frame_fix/.
Hash executabil candidat COM:
4997382d8ff4f3fbf19eae3dba5d56a58ed4a495da71635b3bfb07b1cd5d6f0b.

Cei aproximativ 63 s sunt rezultate ale candidatului COM, separate de noua
citire D2XX de dupa restart. QuickFlash: 60.316 s pentru transfer; comparam aceasta durata cu
coloana Transfer memorie, nu cu durata totala. Sesiunile sunt distincte,
cu logare activa; nu constituie un benchmark statistic amplu.

## Repetari esuate, toate fara BIN complet

Loguri in ../../logs/, ore UTC, 2026-11-15:

| Log | Varianta | Rezultat |
|---|---|---|
| identify_20261115_101027_929_0f5ae1.log | Primul COM | Cadru E300 incomplet; coada sosita dupa 5 s s-a suprapus reluarii. Oprire. |
| identify_20261115_101407_771_2b52eb.log | COM cu asteptare extinsa | 57/100 bytes, fara completare in 9 s. |
| identify_20261115_101713_527_53b786.log | COM cu Receive blocant | Cadru invalid la 0x80C0. |
| identify_20261115_101932_093_470121.log | D2XX | O reluare XOR; ulterior corp incomplet 36/98 la 0xF3E0. |
| identify_20261115_102939_457_d2b9d0.log | D2XX dupa mutarea USB confirmata | IDENT, METADATA si VIN reusite; zero bytes de ecou pentru FIRMWARE in trei apeluri native de circa 3 s. |

Ultimul proces s-a incheiat si a inchis cablul. Nu exista teste in fundal.
Nu s-a trimis nicio comanda de programare a memoriei ECU.

## Control QuickFlash

Copie izolata QuickFlash 1.06 cu proxy de capturare:
../quickflash106/control_20261115/.

Prima proba a fost oprita de filtrul proxy: acesta fixa incorect un nonce
variabil. blocked_nonce.log NU este dovada unui defect QuickFlash. Filtrul
copiei izolate a fost corectat pe baza rutinei native analizate; limitele de
autentificare si interdictia comenzilor de programare au ramas.

A doua proba, proxy.log, a transmis IDENT 12 04 00 16 la 10:24:56.627 UTC.
FT_Write a raportat succes, 4 bytes. FT_Read a returnat zero bytes pentru
ecou (circa 3 s), apoi zero bytes pentru antet (circa 3 s). Filtrul nu s-a
activat. Interfata a afisat Error communicating with ECU; nu s-a ajuns la
citirea memoriei sau Save. QuickFlash a fost apoi inchis.

Este un test al copiei instrumentate, nu o masuratoare electrica. Eroarea
apare si in proba QuickFlash, dar cauza exacta (software, driver, cablu sau
conexiune cu ECU) ramane nedeterminata. Nu afirmam ca ECU este defect.

## Incidente USB si limita verificarii

Inainte de testele rapide, driverul raporta Flags=1, Type=3, fara serie;
deschiderea COM1 era blocata. Reconectarea USB confirmata de utilizator,
cu ECU alimentat, a permis cele doua citiri rapide. Dupa noile intreruperi,
utilizatorul a confirmat mutarea USB in alt port direct; ultima proba D2XX
a esuat din nou. Mutarea portului nu a rezolvat reproductibil problema.

Urmatoarea verificare utila: acelasi banc cu alt cablu K+DCAN cunoscut ca
functional, ori masurarea RX/TX si K-line. Nu am efectuat aceste verificari.
Repetarea reconectarilor nu este considerata remediere.

benchmark.py se foloseste numai cu audituri noi puse explicit in radacina
acestui director. Cele doua audituri istorice au fost mutate intentionat,
pentru a nu prezenta viteza lor ca validare a versiunii curente.

## Citirea lunga QuickFlash salvata ulterior de utilizator

Fisier: ../quickflash106/live/WBA00000000000001_BMS46_1430940_partia long timel.bin.
Comparatie offline: ../quickflash106/live/long_read_comparison.json.
Are 32768 bytes, dar 23363 bytes difera fata de referinta. Primii 6912 bytes
(72 blocuri) sunt identici. De la offset 0x1B00 (ECU 0x009B00), TOT restul
repeta blocul de 96 bytes aflat anterior la offset 0x1AA0, inclusiv primii
32 bytes ai acelui bloc in ultimul segment al fisierului.
CRC stocat 8316, CRC calculat FF72: INVALID.

Aceasta citire a fost facuta cu executabilul QuickFlash de pe Desktop,
nu cu copia noastra instrumentata. Nu avem captura TX/RX pentru operatia
respectiva. Repetitia exacta este compatibila cu reutilizarea unui bloc vechi
la pierderea comunicatiei, dar nu dovedeste mecanismul intern si nici alterarea
memoriei ECU. Nu trebuie folosit acest BIN la programare. Referintele bune
raman nemodificate. Finalizarea barei de progres nu garanteaza validitatea BIN.

## QuickFlash dupa o noua repornire a alimentarii bancului

Utilizatorul raporteaza: QuickFlash a esuat dupa 16 s; a oprit si repornit
alimentarea, apoi citirea a reusit in 1 min 2 s. Fisier:
../quickflash106/live/WBA00000000000001_BMS46_1430940_partialnounou.bin.
Comparatie independenta nounou_comparison.json: 32768 bytes, zero diferente
fata de referinta, SHA256 9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a,
CRC calculat/stocat E868. Duratele provin din relatarea utilizatorului;
nu exista captura TX/RX pentru cele doua incercari.

Rezultatul sustine repornirea alimentarii ca posibila recuperare in aceasta
situatie. Nu dovedeste necesitatea ei dupa fiecare citire si nu izoleaza
starea ECU de restul conexiunii bancului. Nu mai atribuim recuperarea numai
restartului laptopului. Nu s-a modificat protocolul aplicatiei pe baza acestei
singure observatii. Urmatorul test discriminant ar fi doua citiri QuickFlash
consecutive fara schimbarea alimentarii, apoi compararea ambelor BIN-uri.

## A doua citire raportata reusita: partialnnnnnn.bin

Comparatie offline nnnnnn_comparison.json: 32768 bytes, dar un byte diferit
fata de referinta si fata de partialnounou.bin. Offset fisier 0x109D,
adresa ECU 0x00909D: referinta 7A, noua citire 7B (un bit diferit).
CRC stocat E868, calculat 670E: INVALID. Fisierul nu este modificat sau corectat.
Succesul afisat de QuickFlash nu confirma integritatea citirii. Observatia
nu valideaza inchiderea/redeschiderea aplicatiei ca remediere; secventa exacta
alimentare/USB/aplicatie intre citiri nu a fost confirmata explicit. Fara
captura TX/RX nu se poate localiza originea diferentei si nu se poate deduce
ca memoria ECU s-a modificat. Nu se foloseste acest BIN la programare.

## QuickFlash ramas deschis, pauza de aproximativ un minut

Utilizatorul declara ca a pastrat QuickFlash deschis si a asteptat circa
un minut inainte de Read. Fisier: partialnu inchis .bin din directorul live;
audit: ../quickflash106/live/nu_inchis_comparison.json.
32768 bytes, o diferenta fata de referinta: offset 0x0D31 / ECU 0x008D31,
59 -> FF. CRC stocat E868, calculat FA86: INVALID.
Byte-ul diferit in partialnnnnnn.bin (offset 0x109D) este acum corect, 7A.

Erorile in locuri diferite intre citiri sustin ipoteza unei achizitii sau
transmisii instabile, fara a identifica componenta vinovata. Aceasta proba
nu valideaza pauza de un minut ca remediere. Fara captura TX/RX nu se poate
atribui diferenta exact transportului ori procesarii QuickFlash. Nu corectam
manual BIN-urile si nu le folosim la programare.

## QuickFlash inchis si redeschis explicit de utilizator

Fisier: ../quickflash106/live/WBA00000000000001_BMS46_1430940_partialinchissideschis.bin.
Audit: ../quickflash106/live/inchissideschis_comparison.json.
32768 bytes, zero diferente fata de referinta, CRC calculat/stocat E868,
SHA256 9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a.
Utilizatorul confirma inchiderea si redeschiderea QuickFlash inainte de citire.
Aceasta proba sustine redeschiderea aplicatiei ca posibila recuperare;
nu stabileste o regula necesara sau suficienta pentru fiecare citire.
Nu exista captura TX/RX, iar starea alimentarii/USB nu a fost observata
independent. Fisierul bun nu implica validarea unei operatii de programare.

## Fisierul partialgalleto.bin

Dupa identificarea USB a adaptorului EOBD2 / FT232R serial DEMO0002,
utilizatorul indica noul fisier partialgalleto.bin in directorul live.
Audit: ../quickflash106/live/galleto_comparison.json.
32768 bytes, zero diferente fata de referinta, CRC calculat/stocat E868,
SHA256 9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a.
Nu exista captura TX/RX sau durata masurata pentru aceasta citire; aplicatia
si cablul folosite nu au fost observate independent in timpul transferului.
Un BIN corect nu dovedeste inca stabilitatea la citiri repetate sau ca vechiul
cablu este cauza unica a erorilor.

## Diagnostic FTDI ulterior

Aplicatia a primit diagnostic UART/cozi/latenta citita/rezultat FT_Close.
Sapte citiri complete cu diagnosticul nou si trei citiri de control ale
executabilului anterior au fost corecte. Cauza erorilor istorice NU este
declarata rezolvata. Raportul actual este ../ftdi_diagnostics/RESULT.md.
