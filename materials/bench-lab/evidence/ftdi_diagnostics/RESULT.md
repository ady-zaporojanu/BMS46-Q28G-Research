# Diagnostic FTDI si verificarea citirii partiale

15 noiembrie 2026. Adaptor EOBD2 / Galletto, seria DEMO0002, FT232R.

**Rezultat:** diagnosticul este implementat si verificat. Sapte citiri ale
versiunii noi si trei ale versiunii anterioare sunt corecte. Defectul istoric
cu bytes lipsa/corupti nu s-a reprodus; cauza NU este declarata rezolvata.

## Modificarea aplicatiei

`../../src/Ftdi.cs` inregistreaza acum:

- `FT_GetModemStatus` dupa apelurile native de receptie: valoare bruta si
  indicatii UART OVERRUN, PARITY, FRAMING, BREAK;
- `FT_GetStatus` la deschidere, la receptie incompleta/eroare si la inchidere:
  lungimile cozilor si starea evenimentelor;
- `FT_GetLatencyTimer` si `FT_GetDriverVersion` la initializare;
- durata, rezultatul si lungimea efectiva pentru transmisie;
- rezultatul FT_Close si sumarul indicatiilor de eroare observate.

Aceste apeluri nu trimit cereri de diagnoza catre ECU si nu programeaza
adaptorul. Nu au fost schimbate baud rate, paritatea, latenta, DTR/RTS,
pachetele ECU, pauzele, timeout-urile, limitele de retry sau politica CRC.
Nu au fost adaugate reset, purge, EEPROM, monitorizare de tensiune sau auth.
Un status UART fara eroare este doar o observatie la momentul apelului:
nu exclude o eroare tranzitorie nesurprinsa intre esantioane.

Referinte API: [FTDI GetModemStatus](https://ftdichip.com/Support/Knowledgebase/ft_getmodemstatus.htm),
[FTDI GetStatus](https://www.ftdichip.com/Support/Knowledgebase/ft_getstatus.htm),
[D2XX Programmer's Guide](https://ftdichip.com/wp-content/uploads/2025/06/D2XX_Programmers_Guide.pdf).

Executabil nou SHA256:
`4bb2c047329e261920014386c41cca42af1ebf97f60a5997e163eea4f3cf0bac`.
Versiunea precedenta este pastrata integral in
`../../backups/v0.6_before_ftdi_diagnostics`.

## Probe BMW Lab

| Varianta / serie | Citiri corecte | Durate totale, secunde |
|---|---:|---|
| Diagnostic, seria A | 3 | 61.664 / 61.731 / 61.674 |
| Diagnostic, seria B | 3 | 61.719 / 61.926 / 61.328 |
| Executabil anterior, control | 3 | 62.211 / 61.937 / 61.807 |
| Diagnostic, dupa inchiderea QuickFlash | 1 | 61.865 |

Toate cele zece BIN-uri: 32768 bytes, identice cu referinta QuickFlash,
CRC calculat/stocat E868, zero retransmisii si zero segmente native incomplete.
SHA256 BIN comun:
`9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a`.

Cele sapte citiri cu diagnosticul nou au 7280 esantioane de status, zero
erori raportate de API si zero indicatii UART de eroare. Inchiderile FT_Close
au status 0. Latenta citita este 16 ms; nu a fost modificata. Costul fiecarui
apel GetModemStatus a fost sub rezolutia de 1 ms a masurarii raportate.

In fiecare serie, acelasi proces executa citiri separate, inchizand si
redeschizand conexiunea; pauza intre operatii este o secunda. Nu au fost
solicitate interventii USB/alimentare in aceste probe. Nu exista o masurare
electrica independenta a alimentarii sau K-line.

Auditurile independente verifica toate cererile, ecourile, lungimile, XOR,
CRC, continutul BIN si planul de 342 de blocuri fata de QuickFlash:

- `../galletto1260/diagnostic_series_20261115_a/audit_summary.json`
- `../galletto1260/diagnostic_series_20261115_b/audit_summary.json`
- `baseline_series_20261115/audit_summary.json`
- `after_quickflash_closed/audit_summary.json`

Sumar agregat: `summary.json`. Auditul pentru executabilul anterior foloseste
explicit copia sa izolata; nu atribuie rezultatele unui alt hash.
761 verificari offline trecute, inclusiv sapte verificari noi pentru
interpretarea corecta a bitilor UART; `../../tests/results.txt`.

## Probe QuickFlash si limita comparatiei

Au fost folosite copii izolate ale aceluiasi EXE/runtime ca instalarea de
pe Desktop (hash-uri comparate). Proxy-ul de capturare anterior a fost adaptat
numai la seria DEMO0002; filtrele pentru comenzi au ramas. Originalul instalat
nu a fost modificat. Guard-ul nu a blocat niciuna dintre cele doua probe.

1. `quickflash_handoff`: Read Tune direct. Identificarea a raspuns, apoi
   QuickFlash a repetat 156 probe 07/0F de lungime zero, cu raspuns A2.
   UI: E1, progres 0. Am inchis fereastra. Nu a inceput transferul memoriei.
2. `quickflash_identify_then_read`: Identify explicit a reusit; Read Tune
   a repetat 117 probe identice si a afisat E1. Am inchis fereastra.
   Nici aici nu a inceput transferul memoriei. Nu s-a salvat BIN.

In aceste doua capturi nu apare secventa 90 de autentificare observata in
captura QuickFlash istorica reusita. Nu deducem cauza omisiunii si nu copiem
acest comportament in BMW Lab. Probele instrumentate nu inlocuiesc o proba
reusita cu QuickFlash original si nu explica erorile istorice de transfer.

La pornirea imediata a BMW Lab dupa inchiderea ferestrei QuickFlash, procesul
QuickFlash inca exista. Protectia a blocat deschiderea portului, fara TX ECU:
`after_quickflash/series.log`. Dupa disparitia procesului, citirea a reusit
in 61.865 s. Aceasta este o proba dupa o operatie QuickFlash esuata in
pregatire, NU dupa o citire QuickFlash completa.

## Concluzie si utilizare

Viteza si corectitudinea celor zece citiri sunt confirmate. Faptul ca si
executabilul anterior a trecut controlul nu permite atribuirea recuperarii
modificarilor de diagnostic. Nu exista inca o corectie demonstrata a cauzei.

Versiunea noua ramane marcata in testare si pastreaza oprirea stricta fara
BIN la date incomplete sau CRC invalid. Daca defectul reapare, logul va
contine si observatiile adaptorului. Nu este justificata acum modificarea
arbitrara a timeout-urilor, ignorarea bytes lipsa sau corectarea BIN-urilor.
Urmatoarea localizare a unei erori nesurprinse de adaptor poate necesita
captura USB/K-line ori comparatie cu alt PC; acestea nu au fost efectuate.

La final nu exista procese BMW Lab/QuickFlash/Ronin active, iar enumerarea
FTDI arata adaptor liber (Flags=0). Nicio memorie ECU nu a fost programata.
