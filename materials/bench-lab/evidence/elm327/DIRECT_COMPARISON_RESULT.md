# Comparatie ELM / K+DCAN — 15 noiembrie 2026

## Concluzie demonstrata

K+DCAN, serial DEMO0001, COM1, a comunicat direct ISO 9141-2 cu acelasi ECU.
Initializarea 5 baud la adresa 33 a primit 55/08/08, apoi F7/CC cu ecou valid.
Cele patru cereri OBD au produs cadre cu checksum corect. Baseline-ul 0100
coincide integral cu cel obtinut prin ELM.

In cele trei raspunsuri problematice, captura ELM este **exact egala cu cadrul
valid primit prin K+DCAN dupa eliminarea octetului FF**. Acest tipar explica
cele doua lungimi prea scurte si checksum-ul aparent gresit la Mode06.

| Cerere | Cadru primit prin ELM | Cadru primit direct prin K+DCAN |
|---|---|---|
| 0100 | 48 6B 12 41 00 BE 1F F8 10 EB | Identic |
| 0111 | 48 6B 12 41 11 16 | 48 6B 12 41 11 **FF** 16 |
| 0115 | 48 6B 12 41 15 5D 77 | 48 6B 12 41 15 5D **FF** 77 |
| 0600 | 48 6B 12 46 00 E4 00 00 00 EE | 48 6B 12 46 00 **FF** E4 00 00 00 EE |

Acestea sunt citiri succesive prin adaptoare diferite, nu o captura simultana
la intrarea/iesirea ELM. Dovezile indica pierderea pe calea ELM, dar nu izoleaza
componenta interna: firmware JL, receptie UART sau etapa de transmitere Bluetooth.
Nu generalizam ca toate valorile ELM sunt gresite sau ca pierderea apare in
absolut fiecare situatie. Nu completam automat FF in alte mesaje: pozitia si
numarul octetilor lipsa nu sunt garantate de un checksum pe 8 biti.

## Informatii noi, citite direct

- PID 11: FF => **100% pozitie clapeta raportata**. Aceasta nu demonstreaza
  pozitia mecanica pe banc; senzorul/cablajul nu au fost verificati aici.
- PID 15: 5D FF => **0.465 V pentru sonda O2 2**; corectia asociata este
  **indisponibila/neutilizata**, nu +99% (FF are semnificatie speciala).
- TID 00 Mode06: FF E4 00 00 00. FF este campul marker al raspunsului non-CAN;
  bitmap-ul E4000000 declara **TID 01, 02, 03 si 06**.
  Valorile acelor teste nu au fost citite in aceasta comparatie.

## Corectie de parser

Parserul initial astepta 10 bytes pentru 0600. Cadrul complet non-CAN primit
are 11 bytes, incluzand FF dupa TID 00. Captura originala pastreaza rezultatul
initial `length_valid=false` si `checksum_valid=true`; nu a fost rescrisa.
`direct_comparison_audit_20261115.json` revalideaza offline acelasi cadru cu
schema corectata si il accepta. Aceasta nu este o noua citire ECU.

Au fost corectate `compare_direct_iso.py` si `read_extended.py`, inclusiv
excluderea markerului FF din bitmap. Capturile ELM raman respinse si dupa
corectie: le lipseste un byte real. Testele includ acum cadrul direct si
varianta ELM incompleta; **23 de cazuri offline au trecut**.

## Probe, limite si reproducere

- `direct_iso_20261115_145851_7a855bcf.json` / `.jsonl`: captura initiala pe K+DCAN.
- `direct_comparison_audit_20261115.json`: comparatie octet cu octet, revalidare,
  decodare si verificarea comenzilor transmise.
- Capturile ELM comparate sunt indicate individual in audit.

Utilitar: `python evidence\elm327\compare_direct_iso.py --serial DEMO0001`.
Varianta `--serial DEMO0002` accepta Galletto cunoscut, dar nu a fost testata
live pentru ISO9141 in aceasta etapa. Cablul trebuie sa fie conectat singur
la mufa bancului, cu programele de diagnoza inchise.

Doar o initializare standard si patru cereri fixe au fost trimise: 0100,
0111, 0115, 0600. Fara stergere erori, reset ECU, actuatori sau programare.
10400 baud, 8N1, DTR activ, RTS inactiv; timpii jurnalizati sunt ai gazdei,
nu masuratori fizice cu osciloscopul. Nu s-a schimbat EEPROM-ul cablului.
Portul s-a inchis normal. Executabilul BMW Lab 0.7 are SHA-256 neschimbat:
`5b9ea8f990462b12f3c3c3d1c9936c654341fe92121beab3ae8209445769a786`.

Referinte primare: [ISO 9141-2:1994](https://law.resource.org/pub/us/cfr/ibr/inc/iso/iso.9142-2.1994.pdf),
[studiul de implementare al Universitatii Tehnice Sofia](https://ecad.tu-sofia.bg/et/2005/pdf/Paper097-P_Dzhelekarski1.pdf),
[Elm, antetele standard ISO](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf).
Formatul Mode06 cu FF la TID00 apare si in documentatia Bosch TC6MOD, pagina
1114 a [Function and Data Sheet ME7.3.1H](https://files.s4wiki.com/docs/ME-7.3.1H-Alfa-2_0L-FunctionAndDataSheet.pdf),
pastrata intr-o copie publica; aceasta explica formatul, nu identifica BMS46
drept acelasi model si nu stabileste semnificatia testelor sale proprietare.
