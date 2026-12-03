# Investigatie OBD suplimentara — 15 noiembrie 2026

**Actualizare:** comparatia ulterioara prin K+DCAN a obtinut cadrul Mode06
complet si valid, cu un FF lipsa din captura ELM. Vezi `DIRECT_COMPARISON_RESULT.md`.
Parserul non-CAN a fost corectat pentru 11 bytes. Istoricul de mai jos pastreaza
observatiile facute exclusiv prin ELM, inaintea comparatiei directe.

## Rezultat principal

S-a extras **freeze frame-ul 00 asociat P0170**, cu toate cele opt PID-uri
declarate disponibile pentru acest cadru: 02, 03, 04, 05, 06, 07, 0C, 0D.
PID 02 identifica eroarea, iar celelalte sapte descriu starea memorata.
Lista de suport este `7E180000` si nu declara continuarea spre PID 21+.

| Informatie memorata | Valoare |
|---|---|
| Eroare asociata | P0170 |
| Reglaj combustibil sistem 1 | Closed loop |
| Sistem combustibil 2 | Stare neraportata |
| Sarcina calculata | 35.6863% |
| Temperatura lichidului de racire | 78 C |
| Corectie scurta combustibil banca 1 | +20.3125% |
| Corectie lunga combustibil banca 1 | +20.3125% |
| Turatie | 1850.75 rpm |
| Viteza vehiculului | 52 km/h |

Aceste valori sunt istorice, stocate in ECU; nu sunt masuratori ale bancului
in timpul probei. Nu avem o data/ora a evenimentului si nu stabilim cauza
P0170 doar din acest instantaneu. Toate cadrele acceptate au antet, serviciu,
PID, index freeze frame, lungime si checksum valide.

## Restul solicitarilor

| Cerere | Scop | Raspuns / concluzie |
|---|---|---|
| 0500 | Interogare Mode05, teste sonde O2 | NO DATA |
| 050100 | Interogare suport Mode05 in formatul cu doi identificatori | NO DATA |
| 0600 | Lista testelor Mode06 | Cadru primit, checksum invalid in doua sesiuni |
| 0A | Coduri permanente | NO DATA; nu inseamna zero coduri permanente |
| 0902 | VIN, cerere directa | NO DATA |
| 0904 | Calibration ID, cerere directa | NO DATA |
| 0906 | CVN, cerere directa | NO DATA |

Pentru Mode06 s-a primit de doua ori exact:
`48 6B 12 46 00 E4 00 00 00 EE`.
Suma primilor noua bytes, modulo 256, este **EF**, dar ultimul byte primit
este **EE**. Lista nu a fost acceptata, nu a fost corectata artificial si nu
s-au cerut testele deduse dintr-o lista nevalidata. Cauza nu este stabilita;
nu atribuim automat problema ECU-ului, ELM-ului sau transportului Bluetooth.
Nu se afirma ca Mode06 este absent: el a raspuns, dar datele nu trec validarea.

NO DATA inseamna ca proba nu a obtinut date prin aceasta combinatie ECU/ELM;
nu demonstreaza absenta absoluta a informatiei in ECU ori lipsa ei prin DS2.
Nu s-au enumerat alte indecsi freeze frame sau identificatori proprietari.

Tensiune indicata de adaptor: 12.9 V in prima sesiune, 12.8 V in reverificare,
fara calibrare independenta. 0100 a raspuns valid la inceputul ambelor sesiuni.
Doar cereri de citire au fost trimise. Nicio stergere de erori, resetare ECU,
comanda de actuator sau scriere de memorie. Portul a fost inchis normal in ambele sesiuni.

## Dovezi si utilitar

- `extended_20261115_144955_983acab0.json` / `.jsonl`: investigatia completa si freeze frame.
- `extended_20261115_145052_0d234d80.json` / `.jsonl`: unica reverificare Mode06.
- `extended_audit_20261115.json`: revalidare offline a tuturor raspunsurilor si comenzilor.
- `read_extended.py`: utilitar separat, fara modificari in aplicatia BMW Lab.

Pornire: `python evidence\elm327\read_extended.py`.
Reverificare limitata: `python evidence\elm327\read_extended.py --mode06`.
Nu repeta probele automat. Capturile existente sunt suficiente pentru rezultatul de mai sus.

Utilitarul continua cu alte cereri de citire independente dupa un raspuns
complet cu prompt, chiar daca datele acelui raspuns sunt invalide. Nu le foloseste
pentru descoperire ulterioara. Lipsa promptului sau pierderea sincronizarii opresc
sesiunea fara alte comenzi. Fiecare raspuns este salvat imediat; un supraveghetor
limiteaza inclusiv blocajele driverului la 180 s.
`completed` indica terminarea planului, nu validitatea tuturor serviciilor;
campul `responses[comanda].status` pastreaza distinct valid/NO DATA/unvalidated.

Referinte pentru formatele standard:
[Elm](https://www.elmelectronics.com/wp-content/uploads/2017/01/ELM327DS.pdf),
[python-OBD](https://github.com/brendan-w/python-OBD/blob/master/obd/commands.py),
[implementarea PiOBDII pentru cererea 050100](https://github.com/BirchJD/PiOBDII/blob/master/ELM327.py).
Probele locale, nu suportul declarat de o biblioteca, fundamenteaza concluziile despre banc.
