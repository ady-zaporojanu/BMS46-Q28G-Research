# Verificari ELM: repetabilitate, antete si reset — 15 noiembrie 2026

## Rezultate

Utilizatorul a reconectat ELM la banc. COM7 a fost verificat prin asocierea
MAC 00:00:00:00:00:00. Referinta este captura reala K+DCAN din
`direct_comparison_audit_20261115.json`, nu date simulate.

| Proba | Rezultat observat |
|---|---|
| ATH1, cererile 0111 / 0115 / 0600 | 12 din 12 raspunsuri egale cu referinta dupa eliminarea FF |
| ATH1, cererea de control 0100 | 4 raspunsuri valide identice cu referinta |
| ATH0, aceleasi 4 cereri | 8 din 8 raspunsuri compuse exclusiv din bytes 00 |
| Revenire ATH0 -> ATH1 inainte de reset | 0100 revine valid; FF continua sa lipseasca in celelalte trei |
| Reset adaptor ATZ, reluare imediata | 0100: BUS INIT: ERROR; sesiunea s-a oprit |
| ATZ urmat de pauza 6 s | Initializare reusita; cele doua probleme persista |
| ATPPS, interogare locala adaptor | Textul ASCII FF apare corect in raspuns |

Prima sesiune a executat doua treceri ATH1, o trecere ATH0 si o revenire ATH1.
Apoi a incercat resetarea si reluarea. Eroarea BUS INIT a fost salvata, dar
raportul initial contine KeyError 'validation' din tratarea incompleta a
raspunsului non-hex in utilitar. Sesiunea s-a inchis normal. Tratarea a fost
corectata si testata; captura originala nu a fost modificata.

A doua sesiune a verificat doar partea dupa reset, cu pauza explicita de 6 s,
apoi cate o trecere ATH1 si ATH0. Nu a fost necesara oprirea alimentarii ECU.
Pauza este compatibila cu expirarea sesiunii ISO anterioare, dar o singura
reusita nu demonstreaza cauza esecului imediat si nici obligativitatea
resetarii/pauzei dupa fiecare citire.

Total: **25 cereri OBD** in doua sesiuni: 4 baseline valide, 12 raspunsuri cu
FF lipsa, 8 raspunsuri zero si un BUS INIT ERROR. Nicio retransmisie dupa
timeout; nu au existat timeout-uri de prompt. Repetitiile au fost planificate.

## Interpretare

Pierderea FF este reproductibila in aceste probe, inclusiv dupa resetarea
adaptorului. Comutarea antetelor nu o rezolva. ATH0 este inutilizabil in
conditiile testate: nu produce nici macar identificatorii serviciului/PID,
ci zerouri. Aceste zerouri nu sunt valori reale de senzor si nu sunt salvate
ca parametri decodati.

ATPPS demonstreaza ca legatura cu PC poate transmite textul "FF". Nu este
un test al transportului unui byte binar FF prin Bluetooth: ELM livreaza
date OBD in forma text. Faptul ca rezultatul se modifica sistematic cu ATH0
si ca raspunsurile locale contin FF indica mai degraba prelucrarea/formatarea
OBD din adaptor. Aceasta este o inferenta, nu identificarea unei functii
defecte din firmware. Nu avem captura simultana pe K-line si intern in JL.

Nu s-a instalat alta aplicatie si nu s-a pretins verificare independenta prin
alta aplicatie. Nici firmware-ul adaptorului, nici firmware-ul ECU nu au fost
citite/programate in aceasta etapa. Nu se completeaza artificial bytes lipsa.

## Dovezi si stare finala

- `ff_behavior_20261115_150611_a1b15bd4.json` / `.jsonl`: prima matrice, inclusiv eroarea de initializare.
- `ff_behavior_20261115_150702_de31c937.json` / `.jsonl`: probele dupa ATZ si pauza 6 s.
- `ff_behavior_audit_20261115.json`: revalidare offline, numaratoare si verificare TX.
- `check_ff_behavior.py`, `test_ff_behavior.py`: utilitarul si testele.

Toate sesiunile au inchis normal portul; cleanup ATPC si ATH0 a primit OK.
ATH0 ramane ultima setare ceruta, pentru consecventa cu inchiderea probelor
anterioare; viitoarele citiri validate trebuie sa seteze explicit ATH1.
ATZ a resetat numai adaptorul. Cereri ECU limitate la 0100/0111/0115/0600.
Nicio stergere erori, scriere memorie sau comanda de actuator.
Tensiunea indicata a fost 12.8 V, apoi 12.7 V, fara calibrare independenta.
Aplicatia BMW Lab 0.7 a ramas nemodificata. **28 teste offline trecute**.

Reproducere numai cand se doreste o noua proba pe banc:
`python evidence\elm327\check_ff_behavior.py` sau
`python evidence\elm327\check_ff_behavior.py --after-reset-idle`.
Jurnalele existente sunt suficiente pentru concluziile de mai sus.
