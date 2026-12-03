# Citire OBD pe banc — 15 noiembrie 2026

**Continuare:** `EXTENDED_RESULT.md` documenteaza freeze frame-ul extras ulterior,
cererile directe VIN/Calibration ID/CVN si probele Mode05/06/0A. Precizarile de
mai jos despre cereri directe netrimise descriu numai aceasta prima etapa.

S-au citit parametrii si codurile de eroare prin ELM Bluetooth COM7.
Nu s-au trimis comenzi de stergere erori, reset ECU, actuatori sau programare.
Toate cele trei sesiuni au inchis normal portul. Aplicatia BMW Lab a ramas neschimbata.

## Valori validate

| Parametru | Valoare raportata |
|---|---|
| Tensiune adaptor, ATRV | 12.7 V, necalibrata independent |
| MIL / Check Engine comandat | ON; nu este verificare vizuala a unui bec |
| Numar erori memorate, PID 01 | 3 |
| Turatie | 0 rpm |
| Viteza vehiculului | 0 km/h |
| Sarcina calculata | 0% |
| Temperatura lichid racire | -40 C |
| Temperatura aer admisie | -40 C |
| Debit aer | 0 g/s |
| Corectie combustibil scurta, banca 1 | 0% |
| Corectie combustibil lunga, banca 1 | +20.3125% |
| Avans raportat | -22.5 grade |
| Sonda O2 banca 1/senzor 1, PID 14 | 0.465 V; corectie asociata 0% |
| Stare combustibil sistem 1 | Open loop, motiv raportat temperatura insuficienta |

Valori brute suplimentare validate: PID 12 = 04, PID 13 = 03, PID 1C = 06.
Acestea sunt enumerari/bitmap-uri, nu masuratori analogice.

Valorile sunt raportate de ECU pe banc, cu motorul oprit. Nu demonstreaza
temperatura ambientala, amestecul efectiv sau defectarea senzorilor. Senzori
neconectati pot explica unele valori/erori, dar cablajul nu a fost verificat aici.

## Erori

Raspuns Mode 03 cu checksum valid:
`48 6B 12 43 01 70 01 70 01 30 1B`.

Trei pozitii: **P0170, P0170, P0130**. Sunt doua coduri distincte;
dublura P0170 este prezenta efectiv in raspuns, nu o eroare de afisare.
Nu stabilim cauza pentru care ECU a returnat codul duplicat.

Raspuns Mode 07 cu checksum valid:
`48 6B 12 47 01 35 01 20 01 11 75`.

Coduri in asteptare: **P0135, P0120, P0111**.

| Cod | Descriere generica OBD |
|---|---|
| P0170 | Reglaj/corectie combustibil, banca 1 |
| P0130 | Circuit sonda oxigen, banca 1, senzor 1 |
| P0135 | Circuit incalzire sonda oxigen, banca 1, senzor 1 |
| P0120 | Circuit senzor/comutator pozitie clapeta/pedala A |
| P0111 | Domeniu/functionare senzor temperatura aer admisie |

Descrieri generice verificate in [catalogul producatorului Astemo](https://www.aftermarket.astemo.com/japan/ja/customerdownload/general-purpose-code-list.html).
Aceste descrieri nu inlocuiesc diagnoza BMW specifica si nu constituie o
concluzie ca ECU sau componentele enumerate sunt defecte.

## Valori respinse si informatii neobtinute

- PID 11, clapeta: `48 6B 12 41 11 16`, 6 bytes in loc de 7.
- PID 15, sonda O2 2: `48 6B 12 41 15 5D 77`, 7 bytes in loc de 8.

Sesiunile respective au fost oprite dupa aceste raspunsuri, apoi s-a continuat
cu cererile inca neexecutate in sesiuni separate. Nu s-au completat artificial
octetii lipsa si nu s-au prezentat valori partiale drept masuratori valide.
Cauza este necunoscuta; fara captura K-line nu atribuim pierderea ECU-ului,
firmware-ului ELM sau transportului Bluetooth.

`0900` (lista de informatii vehicul disponibile) a returnat **NO DATA**.
VIN, Calibration ID si CVN nu au fost obtinute. Cererile directe 0902/0904/0906
nu au fost trimise deoarece lista de suport nu a fost obtinuta; aceasta proba
nu demonstreaza imposibilitatea absoluta a acelor cereri pe acest ECU.

## Fisiere si reproducere

- `diagnostics_20261115_143641_2e67eedf.json` si `.jsonl`: PID 01 pana la raspunsul respins 11.
- `diagnostics_20261115_143722_1ae4d416.json` si `.jsonl`: PID 12 pana la raspunsul respins 15.
- `diagnostics_20261115_143741_35cd3899.json` si `.jsonl`: PID 1C, Mode 03, Mode 07, Mode 09 suport.
- `diagnostics_audit_20261115.json`: verificare offline a cadrelor si comenzilor efectiv trimise.

`python evidence\elm327\read_diagnostics.py` incepe citirea completa limitata.
`--remaining` incepe de la PID 12; `--codes` citeste PID 1C, erori si suport Mode 09.
Toate variantele revalideaza identitatea adaptorului si lista PID 00.
Un cadru invalid opreste sesiunea; nu exista retransmisie automata.

Testele offline: `python -m unittest discover -s evidence\elm327 -p 'test_*.py' -v`.
10 cazuri trecute, inclusiv respingerea celor doua cadre reale prea scurte.
Formulele PID urmeaza [referinta CSS Electronics](https://www.csselectronics.com/pages/obd2-pid-table-on-board-diagnostics-j1979),
iar incadrarea si decodarea Mode 03/09 sunt descrise in
[documentatia Elm](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf).
