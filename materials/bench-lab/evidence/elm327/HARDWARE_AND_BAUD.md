# ELM Bluetooth — fotografii si comparatie baud, 15 noiembrie 2026

## Rezultat

SPP/COM7 si OBD ISO 9141-2 functioneaza. Trei cereri de citire PID 00 au primit
acelasi cadru cu checksum valid. Configurarea solicitata la 9600 nu este
confirmata fizic. Nu avem dovada de DS2, firmware reprogramabil sau backup ELM.
Utilizatorul nu are osciloscop sau analizor logic. Nicio scriere ECU/Flash nu
a fost efectuata. Executabilul BMW Lab 0.7 are acelasi SHA-256 ca checkpoint-ul.

## Ce se vede efectiv in cele patru fotografii

Fotografiile originale sunt pastrate in `photos`, cu SHA-256 in manifest.

| Element | Observatie si limita |
|---|---|
| Cip mare, 16 pini | Sigla JL si marcaj incepand cu AC23BP, terminat cu 505-69A2. Zona intermediara nu este suficient de clara pentru transcriere sigura; utilizatorul a propus AC23BP-M505-69A2. Marcajul nu a fost asociat cu un model comercial prin documentatie oficiala. |
| Rol JL | Apropierea si traseul vizibil spre antena sustin ipoteza unui SoC radio/control. Nu demonstreaza modelul, arhitectura sau faptul ca toate functiile OBD sunt aici. |
| Circuit cu 8 pini | Marcaj LM393 lizibil. Familia este comparator dublu, nu memorie Flash. Rolul exact pe placa necesita urmarirea traseelor. |
| Cristal | Inscriptionat 24.000 MHz. Nu reprezinta masurarea ceasului MCU sau a vitezei K-line. |
| Antena | Structura serpuita la marginea placii, langa JL. Compatibila vizual cu o antena PCB; protocolul Bluetooth SPP este confirmat separat prin comunicatie. |
| Placa perpendiculara | Trei LED-uri marcate RED, BLUE, GREEN si traseele lor. Aceasta placa este pentru indicatoare. |
| Etaj K-line | Exista comparator si componente discrete, dar conexiunile la pinul OBD K-line nu sunt mapate. Nu atribuim inca LM393 functia de transceiver complet. |
| Alimentare | Se vad componente cu 3 pini, dar marcajele/layout-ul nu permit identificarea sigura a tuturor regulatoarelor si protectiilor. Nu se atribuie 3.3 V/5 V unor pini din fotografie. |
| Memorie externa | Nu este identificata o memorie externa in zona vizibila. Aceasta nu dovedeste absenta pe cealalta fata sau capacitatea memoriei interne. |

Fotografiile prezinta aceeasi fata a placii principale din mai multe unghiuri,
plus cele doua fete ale placii de LED-uri. Fata inferioara a placii principale
nu este documentata complet. Nu recomandam dezlipirea doar pentru identificare.

Sursa pentru functia familiei LM393: [Texas Instruments](https://www.ti.com/product/LM393).
[SDK-ul oficial Jieli AC63](https://github.com/Jieli-Tech/fw-AC63_BT_SDK) documenteaza
mai multe familii, dar nu stabileste corespondenta acestui marcaj. Capacitatile
si pinii unui AC632N sau alt model nu se transfera automat acestui adaptor.

## Probe software live

Utilitar: `investigate.py`; instructiuni: `README_INVESTIGATE.md`.

- Info: `investigation_20261115_142459_9f8b62aa.json` / `.jsonl`.
- Comparatie: `investigation_20261115_142512_7fb71dd0.json` / `.jsonl`.
- Reset adaptor: `investigation_20261115_142524_842c95d9.json` / `.jsonl`.

| Ordine | Configurare ceruta | Raspuns configurare | Raspuns OBD valid | Durata pana la prompt |
|---|---|---|---|---|
| 1 | ATIB10 / 10400 | KBusBaud=10400 OK | 48 6B 12 41 00 BE 1F F8 10 EB | 3.031 s |
| 2 | ATIB96 / 9600 | KBusBaud=10400 OK | acelasi cadru | 0.484 s |
| 3 | ATIB10 / 10400 | KBusBaud=10400 OK | acelasi cadru | 0.500 s |

ATPC a primit OK inainte de fiecare proba. Numai prima citire a afisat
BUS INIT: OK. Nu deducem ca ATPC a provocat o reinitializare fizica completa
la aceasta clona. Diferenta de durata include initializarea si transportul;
nu demonstreaza o diferenta de baud. Bitmap-ul PID este BE1FF810 in toate trei.

Observatiile sustin ipoteza ca ATIB96 nu modifica efectiv configuratia folosita,
dar nu exclud raportarea gresita sau alte particularitati ale clonei. Nu putem
separa complet ipotezele doar cu aceste raspunsuri. Un bit ideal la 9600 dureaza
104.167 us, iar la 10400 dureaza 96.154 us; aceste valori sunt calculate, nemasurate.

ATZ a returnat ELM327 v1.5. Dupa reset, ATI, @1, @2, DP, DPN, IGN si PPS au
returnat aceleasi informatii ca inainte; ATRV a trecut de la 12.8 la 12.7 V.
Nu a fost necesara redeschiderea Bluetooth. OBD nu a fost retestat dupa ATZ.
Tensiunea este indicatia adaptorului, fara calibrare independenta in aceasta proba.
Resetarea finala lasa setarile de pornire ale firmware-ului; nu presupunem
masurata viteza K-line dupa reset. Portul a fost inchis normal dupa fiecare sesiune.

Semantica standard IB/PC/Z provine din [documentatia Elm](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf).
Comportamentul clonei este evaluat separat prin capturi. Raspunsul OK nu certifica
implementarea completa a comenzii. Nici succesul OBD nu certifica DS2 BMW.

## Ce ramane necunoscut

Modelul exact JL, arhitectura, Flash/RAM, pinii UART/debug/programare, accesul
la firmware original, protectia la citire, spatiul liber pentru firmware nou,
paritatea si framing-ul DS2, maparea etajului K-line si tensiunile interne.
Nu avem un dump ELM si nu este justificata incarcarea unui firmware destinat
unui alt model JL. Pentru urmatorul pas hardware este utila o fotografie
lizibila a fetei inferioare, doar daca este accesibila fara dezlipire, apoi
identificarea prin documentatie a modelului si traseelor. Masurarea continuitatii
se face nealimentat; valorile rail-urilor necesita multimetru si puncte identificate.
