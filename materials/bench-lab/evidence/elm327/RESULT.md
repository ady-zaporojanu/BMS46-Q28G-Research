# Investigatie ELM327 Bluetooth — 15 noiembrie 2026

**Actualizare ulterioara:** fotografiile au fost primite si inspectate; s-au
executat comparatia 10400/9600/10400 si resetarea adaptorului. Vezi
`HARDWARE_AND_BAUD.md` pentru starea curenta si `README_INVESTIGATE.md` pentru
utilitar. Textul de mai jos pastreaza constatările etapei initiale; cerinta
initiala de fotografii a fost indeplinita partial (fata inferioara lipseste).

## Rezultat principal

Comunicatia PC–adaptor prin Bluetooth SPP **functioneaza**. Comunicatia de
diagnoza OBD ISO 9141-2 cu adresa ECU `12` a produs trei raspunsuri cu antet,
lungime, serviciu/PID si checksum valide. Nu s-au efectuat citiri Partial/Full,
scrieri ECU, stergeri de erori, programare ELM sau dump de firmware ELM.
Aplicatia BMW Lab 0.7 si checkpoint-ul ei nu au fost modificate.

## Identificare si probe

- Nume Bluetooth in Windows: `OBDII`.
- Adresa dispozitivului: `00:00:00:00:00:00`.
- Port serial iesire asociat dispozitivului: **COM7**; serviciu RFCOMM/SPP,
  UUID `00001101-0000-1000-8000-00805F9B34FB`.
- Windows are si o inregistrare BLE pentru aceeasi adresa, serviciu `FFF0`.
  BLE/GATT nu a fost testat live; modelul cipului Bluetooth ramane necunoscut.
- Portul virtual a fost deschis cu 38400, 8N1. Acest lucru NU masoara viteza
  UART dintre modulul Bluetooth si MCU si nici viteza fizica a K-line.
- `ATI`: `ELM327 v1.5`.
- `AT@1`: `OBDII to RS232 Interpreter`.
- `AT@2`: `?`.
- `ATDP`: `ISO 9141-2`; `ATDPN`: `3` (protocol selectat, initial nu dovada de ECU).
- `ATRV`: **12.7V**, indicatie a adaptorului, necalibrata fata de un multimetru.
- `ATIGN`: `ON`; nu dovedeste cablarea sau comutarea reala a contactului pe banc.
- `ATPPS`: tabela parametrilor a fost citita si salvata; nu este firmware dump,
  nu masoara Flash/RAM si nu demonstreaza implementarea fiecarui parametru.

La prima cerere `0100`, adaptorul a afisat `BUS INIT: OK` urmat de zerouri:
acest rezultat NU a fost acceptat drept raspuns OBD valid. Proba urmatoare a
setat explicit `ATIB10` si `ATH1`, apoi a primit un raspuns valid. Cauza primei
iesiri nu a fost izolata: nu atribuim diferenta exclusiv setarii antetelor.

Probe verificate ulterior, in aceeasi sesiune:

| Cerere | Raspuns reconstruit din textul fragmentat | Interpretare |
|---|---|---|
| `0100` | `48 6B 12 41 00 BE 1F F8 10 EB` | Lista PID-uri; bitmap BE1FF810 |
| `0105` | `48 6B 12 41 05 00 0B` | Temperatura raportata -40 C |
| `010C` | `48 6B 12 41 0C 00 00 12` | Turatie raportata 0 rpm |

Pentru fiecare cadru, suma octetilor anteriori, modulo 256, coincide cu
ultimul octet. Sunt verificate si adresa sursa `12`, serviciul `41`, PID-ul
asteptat si numarul de bytes. -40 C poate fi compatibil cu lipsa senzorului
pe banc; aceasta este o interpretare, nu o confirmare a cablajului.
VIN-ul/Flash ID nu au fost recitite prin ELM in aceasta investigatie.

## Ce putem stabili pentru cerintele utilizatorului

| Investigatie | Stare confirmata / limita | Ce lipseste |
|---|---|---|
| MCU, arhitectura, Flash, RAM | Neidentificate. Versiunea ELM si MAC-ul Bluetooth nu identifica MCU-ul. | Fotografii lizibile cu toate marcajele cipurilor si placa pe ambele fete. |
| Firmware original ELM | Versiune declarata v1.5; niciun dump realizat. Interfata AT standard nu ofera dump-ul Flash/RAM. | Identificarea MCU, interfetei de citire si starii protectiei; fara stergere/deprotejare distructiva. |
| UART/SWD/JTAG/ICSP | Canalul serial Bluetooth functioneaza; pinii fizici de debug/programare sunt necunoscuti. | Trasee/paduri, MCU si documentatia exacta. Nu se presupune SWD sau JTAG doar din eticheta. |
| Bluetooth | SPP/RFCOMM prin COM7 verificat. BLE doar inregistrat de Windows. | Modelul modulului/cipului si conexiunile UART de pe placa. |
| K-line | Raspunsuri OBD ISO 9141-2 valide; transceiverul fizic nu este identificat. | Marcajul transceiverului sau identificarea etajului discret si a traseelor. |
| Timere / BMW | Initializare OBD raportata cu keywords 08/08 si raspunsuri valide. DS2 BMS46 nu este verificat. | Masurarea semnalelor si verificarea configurarii baud/paritate/framing necesare DS2. |
| Spatiu firmware custom | Necunoscut; nu se deduce din faptul ca raspunde la AT. | MCU exact, capacitate Flash/RAM, firmware existent, maparea memoriei si bootloader/protectii. |
| Alimentare 3.3V / 5V / protectii | Doar indicatia de intrare 12.7V prin ATRV. Rail-urile si protectiile nu au fost masurate. | Fotografii, identificarea regulatoarelor si masuratori cu multimetrul pe puncte identificate. |

## Limita importanta pentru programul BMW Lab

`ATIB96` a raspuns **`KBusBaud=10400 OK`**, la fel ca `ATIB10`.
Prin urmare nu este confirmata trecerea la 9600 baud. Textul firmware-ului
poate fi incorect; o masuratoare fizica ar fi necesara pentru a stabili viteza.
Nu confundam acceptarea unei comenzi cu implementarea ei corecta.

BMW Lab foloseste acum FTDI D2XX si DS2: 9600/8E2, cadre cu adresa/lungime si
XOR. OBD-ul ISO 9141-2 prin ELM foloseste alta incadrare si checksum.
Nu am trimis cadre DS2 brute ca payload OBD si nu am integrat ELM ca inlocuitor
al cablului FTDI pentru identificare BMW/Partial/Full.

Documentatia oficiala Elm arata ca producatorul nu a lansat o versiune v1.5
(pagina 92). Raportarea v1.5 indica o implementare neoficiala/compatibila;
nu permite deducerea MCU-ului sau a memoriei. Documentatia precizeaza si ca
clonele pot imita comenzile fara a reproduce hardware-ul original (pagina 78).
Limitarea de upgrade a cipului ELM original nu stabileste ce bootloader sau
interfata de programare are aceasta clona.

Sursa primara: [ELM327 datasheet oficial, comenzi, versiuni si interfete](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf).
Sectiuni relevante: AT IB, AT PC, AT KW, structura mesajelor, Upgrading Versions,
Version History. Concluziile despre dispozitivul de pe banc sunt bazate pe
jurnalele locale; documentatia generica nu este folosita ca identificare fizica.

## Dovezi si stare finala

- `windows_target_inventory.json`: numai inregistrarile dispozitivului OBDII.
- `adapter_probe_20261115_140030.json` si `.jsonl`: comenzi locale de informare.
- `obd_probe_20261115_140157.json` si `.jsonl`: prima iesire nevalida, pastrata.
- `headers_probe_20261115_140246.json`: proba baud si primul raspuns OBD valid.
- `verified_obd_20261115_140401.json`: cele trei raspunsuri verificate.
- Scripturile Python alaturate pastreaza liste explicite de comenzi permise.

La final s-au trimis `ATPC` si `ATH0`, portul a fost inchis. Protocolul selectat
a ramas 3, iar ultima configurare de baud a fost `ATIB10`. Niciun parametru PP
nu a fost scris si niciun firmware nu a fost modificat. Nu s-a introdus polling
de tensiune in aplicatia BMW Lab; ATRV a fost doar o masurare punctuala aici.

Urmatorul pas: fotografii clare ale carcasei/etichetei si ambelor fete ale
placii, cu marcajele cipurilor. Adaptorul trebuie scos de la alimentare inainte
de deschidere. Dupa identificare se pot determina din datasheet-uri memoria,
timer-ele, interfata de programare si punctele pentru masuratori; backup-ul
firmware-ului ramane conditionat de accesul real la citire si de protectii.
