# Ronin Suite: analiza citirii BMS46

## BIN furnizat

Fisierul `C:/Users/REDACTED/Downloads/WBA00000000000001_BMS46_Calibration_32KB.bin`
este identic cu `../quickflash106/live/QuickFlash106_20261115_partial.bin`:
32768 bytes, zero diferente, CRC calculat si stocat E868.
SHA-256: `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.
Utilizatorul a confirmat ca l-a citit cu Ronin pe acelasi ECU, banc si cablu.
Raport verificabil: `bin_comparison.json`.

## Executabil si metoda

Arhiva originala contine un singur executabil, `Ronin_Suite.exe` (40538750 bytes).
SHA-256: `c740fe205ab94fa947c2ce91088e36aed9bd406af1a708a7105929f7d561cf03`.
Este o arhiva PyInstaller cu Python 3.11 si module aplicative compilate Cython.
Formatul arhivei este documentat in [codul oficial PyInstaller](https://raw.githubusercontent.com/pyinstaller/pyinstaller/develop/PyInstaller/archive/readers.py).
Inventarele sunt in `archive_index.json` si `pyz_index.json`.

Modulele relevante sunt `kline`, `flasher`, `read_tuning`, `ecu_profiles`.
Au fost inspectate simbolurile, semnaturile si constantele, apoi executate
numai rutinele de citire selectate, cu modulul serial inlocuit de un transport
simulat. Harness-ul refuza deschiderea unui port fizic. Nu a fost pornit GUI-ul
Ronin si nu a fost executata nicio rutina de programare, autentificare sau EWS.
Licentierea nu a fost modificata. Nu se pretinde recuperarea integrala a sursei.

`inspect_offline.py` produce `api_inspection.txt`. `probe_read.py` produce
`read_probes.json` si verifica rezultatele prin assert-uri. Runtime-ul local
este Python 3.11.9 embedded de la python.org; nu modifica instalarea sistemului.
Timpul din simulari este virtual, nu o masuratoare a vitezei pe ECU.

## Comportament confirmat prin modulele reale, transport simulat

| Element | Rezultat |
| --- | --- |
| Interfata | pyserial / port COM, nu D2XX direct |
| Configurare | 9600, 8E2, timeout serial 20 ms, write timeout 2 s |
| Linii modem | DTR activ, RTS inactiv |
| Profil implicit BMS46 | 64 bytes/bloc, 40 ms pauza, polling 5 ms, flush activ |
| Plan partial | 512 cereri 0x06, de la 0x8000 la 0xFFC0 inclusiv |
| Rezultat simulat complet | 32768 bytes identice cu imaginea oferita simulatorului |
| XOR invalid o data | Repeta aceeasi cerere, apoi continua |
| Lipsa raspunsului o data | Repeta aceeasi cerere dupa timeout si drenare |
| Lipsa persistenta | Trei incercari totale, apoi TimeoutError |
| Raspuns trunchiat | Timeout si reluare limitata |
| Coada intarziata in perioada de drenare | Citeste si elimina coada; asteapta din nou liniste, apoi repeta |
| Refuz ECU | `_read_memory_range` opreste dupa prima cerere |
| Payload scurt, XOR valid | `_read_memory_range` opreste dupa prima cerere |
| Raspuns valid fara ecou | Acceptat in simulare |
| Byte suplimentar dupa un cadru valid | Ignorat in simulare |

`_read_chunk` returneaza statusul/payload-ul; verificarea statusului si a lungimii
se face in apelantul `_read_memory_range`. Testarea exclusiva a primului strat
ar fi dat o concluzie gresita despre acceptarea refuzurilor sau datelor scurte.
Ronin goleste si bufferele seriale inaintea tranzactiilor si dreneaza RX la retry.
Un timp finit de liniste nu garanteaza ca nu vor sosi ulterior alte date vechi.
Aceste comportamente permisive nu au fost copiate in BMW Lab.

Exista un profil BMS46 optimizat separat, 96 bytes / 10 ms / polling 1 ms.
Constantele si `_read_memory_range` testat confirma profilul implicit de 64 bytes.
Setarea efectiva folosita in citirea utilizatorului nu este cunoscuta din BIN.

## Aplicarea in BMW Lab 0.5

Implementare C# independenta in `../../src/ComWire.cs`, fara module Ronin.
Foloseste COM-ul asociat exact seriei FTDI selectate, 9600 8E2, DTR=True,
RTS=False, timeout serial 20 ms, blocuri de 64 bytes si pauza de 40 ms.
Asteapta golirea cozii TX cu limita de 2 secunde. Receptia foloseste parserul
strict BMW Lab, cu termen de 3 secunde pentru tranzactie si polling de 5 ms.
Fara stergerea bufferelor, eliminarea zgomotului sau comenzi ECU suplimentare.

Raman doua treceri complete comparate, XOR/status/lungime/adrese verificate,
CRC raportat, salvare atomica si filtrul care interzice tensiunea/programarea.
Un XOR invalid complet poate fi reluat limitat, dupa liniste verificata.
La timeout, parserul COM pastreaza datele si asteapta 3 secunde fara bytes noi,
maximum 9 secunde/tranzactie. Numai linistea confirmata si verificarea
suplimentara de 100 ms permit retry pe aceeasi adresa. Nu sunt eliminate date
intarziate si nu se avanseaza peste blocuri nereceptionate.

909 verificari offline au trecut. Primul test COM, fara recuperare la timeout,
a terminat prima trecere si s-a oprit la 0x9DC0 in a doua, primind numai 21/68
bytes de cadru: `../../logs/identify_20261115_000726_383_c577e1.log`. Nu a salvat
BIN. Acesta a motivat recuperarea stricta descrisa mai sus. Testul cu aceasta
recuperare este `../../logs/identify_20261115_001104_703_9620c9.log`. Diferentele COM, liniile modem, blocul si pauza
au fost schimbate impreuna pentru acest profil, deci un succes nu izoleaza
singur cauza exacta a esecurilor D2XX anterioare.

Testarea metodei publice `read_calibration` cu profil BMS46 a confirmat
512 cereri exclusiv de citire, un rezultat de 32768 bytes identic cu imaginea
simulata si nicio autentificare: `read_calibration_probe.json`.

## Rezultatul real final BMW Lab 0.5

Sesiunea `identify_20261115_001104_703_9620c9.log` s-a incheiat cu succes:
4 cereri de identificare, 1024 de cereri de memorie (512 pe trecere), zero
reluari, zero cereri de tensiune. Cele doua treceri sunt identice byte cu byte.
Auditul independent verifica tot traficul si BIN-ul: `bmw_lab_com_audit.json`.
Comparatia cu fisierul Ronin furnizat este in `bmw_lab_vs_ronin.json`.

BIN: `../../reads/WBA00000000000001_BMS46_20261115_001422_689_c815d6de_partial.bin`.
32768 bytes, CRC calculat/stocat E868, zero diferente fata de QuickFlash si Ronin.
Durata de la inceputul identificarii pana la salvare: aproximativ 198 secunde.
Aplicatia a inchis portul inainte de salvare; a ramas deschisa cu rezultatul.
Captura UI: `../../tests/live-partial-com.png`.

SHA-256 executabil validat:
`75a8b0d180d349d0107db7ac094baddcb4ce54444759a6a37c7cb9ce3a09a766`.
Nu au fost scrise date in ECU. Recuperarea la timeout a fost testata offline;
aceasta sesiune reala nu a avut nevoie sa o exercite. Succesul confirma aceasta
sesiune; nu dovedeste absenta tuturor intreruperilor sau cauza fizica exacta.
