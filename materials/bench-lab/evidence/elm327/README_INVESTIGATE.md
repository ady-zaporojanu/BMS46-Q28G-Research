# Utilitar ELM — investigatie limitata, COM7

Pornire din `D:\BMW Lab`, cu Python si pyserial instalate:

```powershell
python evidence\elm327\investigate.py --mode info
python evidence\elm327\investigate.py --mode compare
python evidence\elm327\investigate.py --mode reset
```

`info` interogheaza doar adaptorul. `compare` cere protocolul deja selectat 3,
activeaza antetele si citeste PID 00 o data pentru fiecare configurare ceruta:
10400, 9600, 10400. `reset` compara informatiile AT inainte/dupa ATZ; ATZ este
resetarea adaptorului. Nu se trimite o cerere de resetare ECU.
Se foloseste numai COM7 asociat MAC-ului 00:00:00:00:00:00, fara scanarea altor porturi.
Adaptorul trebuie reasamblat, alimentat si liber de alte aplicatii.

Fiecare executie salveaza fisiere unice JSONL si JSON in acest director.
JSONL contine intentia TX, confirmarea scrierii in driver, fiecare fragment RX
in hex, ora UTC, timpul monoton si raspunsul reconstituit. Confirmarea driverului
nu dovedeste transmiterea fizica pe K-line. Timpii RX sunt ai livrarii catre PC,
incluzand Bluetooth si firmware; nu reprezinta durata bitilor.
JSON rezuma rezultatele si validarea cadrului: lungime, antet, sursa, PID, checksum.
`success` indica executarea planului; la comparatie trebuie verificate separat
campurile `samples[].valid`. Un raspuns complet nevalid ramane in raport.

Nu exista comenzi arbitrare, scrieri ECU, stergeri DTC, firmware dump/programare,
comenzi PP sau cadre DS2. Nu se retransmite automat o cerere. Dupa lipsa promptului
ori pierderea sincronizarii se inchide portul fara alte comenzi. In acest caz
setarile temporare ale adaptorului pot ramane ne-restaurate; jurnalul arata unde
s-a oprit. In mod normal, compare incheie cu ATPC, ATIB10, ATH0.
Procesul supraveghetor limiteaza la 100 s inclusiv blocajele driverului Bluetooth;
la depasire salveaza `.aborted.json`. Starea adaptorului ramane atunci necunoscuta.

Verificari offline (nu deschid COM):

```powershell
python -m unittest discover -s evidence\elm327 -p test_investigate.py -v
```

Nu trimite `12040016` ca text OBD: incadrarea ISO a ELM nu este incadrarea DS2.
Chiar si 9600 real nu ar demonstra paritate, stop biti, XOR si framing DS2 corecte.

Rezultatele live si fotografiile sunt explicate in `HARDWARE_AND_BAUD.md`.

Citirea ulterioara a parametrilor si erorilor OBD este in `DIAGNOSIS_RESULT.md`.
Utilitar separat: `python evidence\elm327\read_diagnostics.py`.
Nu sterge erori si nu acceseaza DS2. Doua PID-uri au avut raspunsuri prea scurte
la proba reala; citirea se opreste la primul cadru invalid. Raportul explica
continuarile limitate cu `--remaining` si `--codes`.

Investigatia serviciilor ramase: `EXTENDED_RESULT.md` si `read_extended.py`.
Freeze frame 00 extras valid; Mode05/0A/09 nu au dat date la cererile testate;
Mode06 a dat de doua ori acelasi cadru cu checksum gresit. Nu este declarat absent.

Comparatia prin K+DCAN a identificat FF lipsa din trei raspunsuri ELM:
`DIRECT_COMPARISON_RESULT.md`. Utilitar separat `compare_direct_iso.py`;
schema Mode06 non-CAN a fost corectata si verificata pe captura directa.

Verificari suplimentare pe ELM reconectat: `FF_BEHAVIOR_RESULT.md`.
FF lipsa in 12/12 raspunsuri vizate ATH1; ATH0 produce numai zerouri in 8/8
probe. Problemele persista dupa ATZ. Utilitar: `check_ff_behavior.py`.
