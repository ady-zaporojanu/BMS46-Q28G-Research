# Istoricul cercetarii

Cercetare nouă: [evenimentele canalelor și recuperarea care resetează SAP](../research/secondary-air/q28g-channel-events.md). 3.826 de cazuri și 3.834 de apeluri; toate instrucțiunile din1B9C8 și1964E au fost executate. Sunt verificate corecția locală, recuperarea completă, intervalul de fază și condiția de timp repetat. Șapte comentarii noi; temporizarea fizică și execuția completă a întreruperilor rămân deschise.

Etapă anterioară: [publicarea erorilor și recuperarea care resetează SAP](../research/secondary-air/q28g-fault-recovery.md). 5.024 de cazuri și 5.328 de apeluri native de nivel superior. A doua intrare CH0 este declanșată sincron de rutina proprie de erori; o întrerupere externă nu este necesară în cazul verificat. Sunt legate și inițializarea/ștergerea indicatorului de fază și comenzile SAP după erori. Șapte comentarii noi, firmware nemodificat.

Etapă anterioară: [reîncărcarea contoarelor comune și legătura cu resetarea SAP](../research/secondary-air/q28g-watchdog-reload.md). 1.745 de cazuri și 2.807 de apeluri native de nivel superior. Verifică valoarea fixă120, reîncărcarea calculată, deblocarea numărătorii și șapte secvențe până la expirare sau reîncărcare repetată. Șapte comentarii noi; temporizarea întreruperilor pe ECU rămâne deschisă.

Etapă anterioară: [declanșarea resetării SAP și contoarele de supraveghere](../research/secondary-air/q28g-reset-dispatch.md). 3.406 de cazuri și o verificare fără confirmarea perifericului. Rutinele complete confirmă selectarea resetării, apelulN+1 după contorul inițialN și dependența curățării SAP de finalizarea reconfigurării. Șapte comentarii cumulative; timpii fizici și ceilalți apelanți rămân deschiși.

Etapă anterioară: [contorul SAP și starea de pornire](../research/secondary-air/q28g-counter-lifecycle.md). 4.356 de cazuri și 98.674 de apeluri originale. Rutina de stare anulează blocarea injectată în testul precedent; codul de turație foarte mică poate produce altă blocare, dar resetarea de funcționare golește acumulatorul SAP și păstrează contorul. Șapte comentarii noi. Momentul declanșării resetării și comportamentul fizic rămân de verificat.

Etapă anterioară: [accesibilitatea plafonării rampei SAP](../research/secondary-air/q28g-ramp-reachability.md). Verificarea celor65.536 de valori coerente de temperatură exclude plafonarea în modelul cu contor care avansează. Două secvențe sintetice cu contor blocat și oprire/repornire ating ramura pornind din inițializarea originală; blocarea singură nu o atinge în cele două controale. 166.445 de apeluri originale și șapte comentarii noi. Posibilitatea apariției pe motor rămâne nedovedită.

Etapă anterioară: [sursele intrărilor SAP și limitele exacte](../research/secondary-air/q28g-input-links.md), cu 31.256 de cazuri producător–consumator. Verifică legăturile pentru tensiune, temperaturi, lambda și turație; clarifică pragul brut169/170 și efectul rotunjirii turației. Nouă comentarii cumulative; temporizarea reală și calibrarea fizică rămân deschise.

Etapă anterioară: [testul SAP legat de controller și monitor](../research/secondary-air/q28g-controller-sessions.md): 90 de scenarii, 34.738 de apeluri originale și un control fără confirmare simulată. Confirmă revenirea la SAP automat după test, oprirea la apelul următor după timeout și influența comenzilor de diagnoză asupra opririi. Opt comentarii cumulative; verificare offline, cu limitele hardware documentate.

Etapă anterioară: [cererile integrate ale testului de sistem SAP](../research/secondary-air/q28g-system-test-chain.md), cu 75.584 de verificări native/model și un control fără confirmare simulată. Pornirea, oprirea și citirea rezultatului rulează cu resetarea, inițializarea și funcțiile de ieșire originale. Nouă note și trei denumiri noi cu aliasuri. Evoluția controllerului după cerere rămâne de verificat.

Etapă anterioară: [lanțul SAP de la cererea internă la ieșire](../research/secondary-air/q28g-actuation-chain.md), cu 26.632 de verificări native/model și o verificare fără confirmare simulată. Dispatcherul, comenzile pompei/supapei și funcțiile de ieșire rulează împreună, fără apeluri înlocuite. Opt note și un nume nou cu aliasul păstrat. [Situația completă a cercetării SAP și întrebările deschise](../research/secondary-air/q28g-coverage-and-open-items.md).

Etapă anterioară: [reconstruirea canalelor și buclele centrale de recuperare](../research/mixture/output-recovery-loops.md), cu 12.544 de verificări native/model. Trei rutine complete și cele două bucle centrale execută funcțiile originale. Confirmă păstrarea condiționată a bitului4000 și cele opt apeluri de reconstruire. Nouă note și două nume noi cu aliasuri. Confirmarea perifericului este modelată; rutina părinte și timpii fizici nu sunt încă verificate integral.

Etapă anterioară: [blocarea ieșirilor și confirmarea perifericului](../research/mixture/output-inhibit-transitions.md), cu 79.680 de cazuri native/model și două verificări fără confirmare simulată. Patru rutine complete, 160 de instrucțiuni: biții 4000 și 8000 au căi distincte de setare și ștergere. Zece note și trei nume noi cu aliasurile păstrate. Confirmarea perifericului este modelată explicit; recuperarea completă și timpii fizici rămân de verificat.

Etapă anterioară: [fanioanele canalelor și scrierile reperului](../research/mixture/output-flags-and-reference.md), cu 265.256 cazuri native/model. Cele trei funcții anterior opace setează sau șterg măști în RAM; sunt verificate și secvențe de scriere în FFFF1A. 1.000 de scenarii execută câte trei apeluri originale succesive, fără funcții înlocuite. Zece note și trei denumiri noi, cu aliasurile păstrate. Sincronizarea completă și ciclul biților superiori de blocare rămân de analizat.

Etapă anterioară: [calculul ciclic al poziției și condițiile de scriere pe canal](../research/mixture/output-phase-and-gates.md), cu 136.528 cazuri native/model. Toate cele 67 de instrucțiuni din 19F96 sunt atinse; 2.000 de teste integrate execută producătorul, interpolările și această rutină fără apeluri înlocuite. Include cele patru baze, calculul modulo, pragul strict și prioritatea argumentului de forțare. Nouă note și o denumire nouă, cu aliasul păstrat. Unitățile fizice și comportamentul TPU rămân neverificate.

Etapă anterioară: [sursele factorului, corecției de tensiune, țintei și perioadei](../research/mixture/output-parameter-sources.md), cu 396.501 cazuri native/model. Include opt definiții de calibrare, cele patru selecții ale factorului, calculul țintei și curba corecției bazate pe tensiunea bateriei. Producătorul complet și interpolările originale au patru excluderi explicate; din producătorul perioadei sunt verificate doar secvențe aritmetice. Zece note și o denumire nouă, cu aliasul păstrat. Unitățile fizice și sincronizarea completă rămân deschise.

Etapă anterioară: [limitarea ieșirilor și apropierea treptată de țintă](../research/mixture/output-driver-and-slew.md), cu 136.917 cazuri native/model. Toate cele 123 de instrucțiuni din 1A250 și 1A05E sunt atinse; 2.000 de cazuri integrate execută ambele rutine reale. Include limitele dinamice, blocarea scrierii pe canal, acumularea și copierea imediată a țintei la anumite fanioane. Nouă note și două denumiri noi, cu aliasurile păstrate. Temporizarea TPU și unitățile fizice rămân neverificate.

Etapă anterioară: [calculul complet al corecțiilor și trimiterea către ieșiri](../research/mixture/output-correction-chain.md), cu 76.239 de cazuri native/model. Toate cele 206 instrucțiuni din 1C346 sunt atinse: ordinea factorilor, măștile de eroare, limitarea, conversia și cele patru canale. Include 12 note și o denumire clarificată, cu aliasul păstrat. Șase excluderi din interpolare și apelurile simulate sunt documentate; temporizarea electrică și unitățile fizice rămân neverificate.

Etapă anterioară: [factorul de pornire și contorul de evenimente](../research/mixture/start-factor-event-counter.md), cu 70.042 de cazuri native. Confirmă factorul FF84A4/256 și incrementarea contorului FF8270 din anumite evenimente CH1. Toate cele 103 instrucțiuni selectate sunt atinse; consumatorul este verificat doar până la 1C390. Include 12 note și două denumiri clarificate. Unitățile ieșirii finale și temporizarea hardware rămân deschise.

Etapă anterioară: [stările de pornire și legătura cu salvarea la oprire](../research/mixture/start-state-lifecycle.md), cu 42.328 de cazuri native. Include producătorul stării care influențează adaptarea clapetei, zece curbe și condițiile din cod pentru apelarea opririi. Adaugă 14 note Ghidra și trei denumiri cu aliasuri păstrate. Durata contoarelor și oprirea fizică rămân neverificate.

Etapă anterioară: [salvarea referinței clapetei, CRC și recuperarea datelor](../research/mixture/throttle-retention.md), cu 64 de cazuri native. Confirmă păstrarea ambilor octeți, restaurarea întregului bloc, recuperarea din înregistrarea precedentă și revenirea la 12800 când ambele blocuri sunt invalide. Include 12 note Ghidra și trei denumiri clarificate cu aliasurile păstrate. Programarea flash este simulată; comportamentul electric și momentul salvării pe mașină rămân neverificate.

Etapă anterioară: [învățarea referinței clapetei, pragurile și inițializarea](../research/mixture/throttle-reference-learning.md), cu 216.484 de cazuri native. Include cele două surse ale pragurilor, limitele învățării, creșterea separată fără plafonare și resetarea selectată la 12800. Proiectul Ghidra primește 16 note și trei denumiri clarificate, cu aliasurile vechi păstrate. Nouă instrucțiuni excluse de configurația canonică sunt explicate.

Etapă anterioară: [temperatura aerului admis și semnalele clapetei](../research/mixture/intake-throttle-signals.md), cu 348.760 de cazuri native și toate cele 240 de instrucțiuni ale celor două rutine atinse. Temperatura de control poate fi filtrată sau înlocuită cu 51 °C; valoarea internă a clapetei nu este procentul afișat în diagnoză. Include 17 note Ghidra, două redenumiri cu aliasuri păstrate și trei excluderi explicate din funcțiile auxiliare.

Etapă anterioară: [sursele parametrilor sarcinii și estimarea din tabel](../research/mixture/airload-parameter-sources.md), cu 335.233 de cazuri native. Include opt surse de calibrare, verificarea debitmetrului la turație zero și corectarea denumirii vechi `handle_Lambda2`. Toate cele 93 de instrucțiuni ale celor trei rutine și 36 ale filtrului au fost atinse; patru excluderi din interpolare sunt explicate. Proiectul cumulativ păstrează ROM-ul original.

Etapă anterioară: [acumularea debitului și calculul complet al sarcinii](../research/mixture/airload-producer.md), cu 145.975 de cazuri native și trei verificări separate ale împărțirii la zero în stări sintetice invalide. Include medierea semnalului cu semn, corecția, filtrarea și valorile de înlocuire. Trunchierea unor valori compacte și patru instrucțiuni excluse prin limite numerice sunt documentate. Analiza anterioară și ROM-ul sunt păstrate în proiectul cumulativ Ghidra.

Etapă anterioară: [temperatura de control și unitățile sarcinii](../research/mixture/coolant-load-scaling.md), cu 221.344 de cazuri. Include filtrarea, temperatura de înlocuire, două axe de temperatură și conversiile din diagnoză pentru sarcină/debit. Rutinele principale sunt acoperite integral; trei instrucțiuni auxiliare excluse sunt explicate.

Etapă anterioară: [conversia turației și semnalul de variație](../research/mixture/rpm-signal-scaling.md), cu 204.776 de cazuri și 187/187 instrucțiuni ale producătorilor atinse. Conversia de diagnoză este 0,15625 rpm/unitate, iar axa compactă are pas nominal de 40 rpm, cu rotunjire documentată. Trei axe de intrare au acum conversie nominală în rpm susținută de cod.

Etapă anterioară: [pragurile de decelerare și legătura cu ASC](../research/mixture/overrun-calibration-asc.md), cu 348.421 de cazuri și 315/315 instrucțiuni atinse. Include șapte curbe brute, selecția pragurilor și comportamentul la mesaje acceptate, respinse sau absente. Scările fizice rămân de verificat.

Etapă anterioară: [semnalul de întrerupere a injecției la decelerare și legătura cu lambda](../research/mixture/overrun-trigger.md), cu 92.232 de cazuri ale rutinei, 1.024 de verificări ale răspunsului de diagnoză și limitele testelor documentate.

Etapă anterioară: [sursele stărilor lambda secundare și programarea apelurilor](../research/mixture/secondary-lambda-producers.md), cu 209.262 de cazuri, verificarea inițializării și a legăturii cu cererile de diagnostic.

Etapă anterioară: [activarea și oprirea contribuției lambda secundare](../research/mixture/secondary-bias-state.md), cu 23.628 de verificări și arhivă Ghidra cumulativă verificată prin reimport.

Etapă anterioară: [tabelele parametrilor lambda și contribuția secundară](../research/mixture/lambda-parameter-sources.md), cu 141.612 cazuri și catalog de valori brute.

Etapă anterioară: [activarea și monitorizarea reglajului lambda Q28G](../research/mixture/lambda-readiness-permission.md), cu 24.960 de cazuri și verificare cumulativă Ghidra.

Etapă anterioară: [reglajul lambda frontal Q28G](../research/mixture/front-lambda-controller.md), verificat prin 34.223 de cazuri de execuție și adăugat în proiectul Ghidra cumulativ.

Etapă anterioară: [adaptările amestecului și legătura cu diagnoza](../research/mixture/diagnostic-adaptation-chain.md), cu verificări native și export Ghidra cumulativ.


## Prezentarea anterioară

## Actualizare — 3 decembrie 2026

Am publicat cercetarile pentru amestec, SAP, termostat/VMAX, proiectele Ghidra cumulative, XDF-uri si dovezile de citire/scriere. Vezi [situatia completa](UPDATE_2026-12-03.md), [materialele de banc](../materials/bench-lab/README.md) si [istoricul](RESEARCH_HISTORY.ro.md). Datele personale din noile dovezi sunt inlocuite cu identificatori sintetici. Scrierile full capturate nu au inca recitire independenta.

# BMS46 Q28G — proiect Ghidra pentru colaborare

**Continuare amestec:** [inventarul dovezilor și contextul erorii 8D](../research/mixture/README.md) separă analiza existentă de legăturile neconfirmate. Proiectul Ghidra cumulativ include zece comentarii noi și o denumire clarificată, cu 8.982 de cazuri native și firmware neschimbat.

Acest repository conține cercetarea pentru firmware-ul **01119700F000Q28G**:
756 de funcții, 4.523 de comentarii, 3.259 de etichete globale, structuri de date,
sursele extensiei CPU32 și instrumentele pentru reconstruirea proiectului.

Se bazează și pe munca comunității, inclusiv Bartek0x00/BMS46-Wiki. Nu revendicăm
autorul exclusiv al cercetării inițiale sau al extensiei Ghidra.

Repository-ul text este însoțit acum de **colecția completă de materiale**:
proiectul Ghidra original, gata de deschis, arhiva programului `.gzf`, BIN-uri
full/parțiale, definiții XDF/XML pentru TunerPro, map-pack-uri și cercetarea istorică.
[Deschide materialele din repository](../materials/README.md) sau descarcă
[colecția completă din Releases](https://github.com/ady-zaporojanu/BMS46-Q28G-Research/releases/tag/v0.2.0). Vezi [MATERIALS.md](MATERIALS.md);
licența codului nu se aplică automat firmware-urilor și documentelor terțe.

Pentru reconstruirea din repository-ul text, fiecare contributor folosește propria
copie de firmware; scripturile verifică dimensiunea și SHA-256.
Nu trebuie conectat cablul la mașină sau la banc pentru a lucra aici.

**Cercetarea SAP pentru Q28G:** [index și rezultate](../research/secondary-air/README.md).
Include comanda pompei și valvei, monitorizarea lambda, erorile, readiness și păstrarea
datelor între inițializări. [Ultimul proiect Ghidra](../materials/ghidra/Q28G_SAP_links_annotated.gzf)
păstrează cele 757 de funcții din analiza anterioară și adaugă un candidat de 28 de
octeți fără apelant identificat. Firmware-ul este neschimbat; constatările și limitele
testelor sunt documentate, fără a declara o dezactivare permanentă validată pe ECU.
[Ultima analiză](../research/secondary-air/q28g-links-and-recovery.md) completează
apelurile indirecte, traseele de diagnoză, planificarea periodică și recuperarea
scorului/readiness SAP după salvări întrerupte sau blocuri corupte, în emulator.

**Continuare termostat:** [fazele regulatorului și cazurile de tranziție](../research/thermostat-vmax/controller-transitions.md).
[Noul proiect cumulativ](../materials/ghidra/Q28G_thermal_transitions_annotated.gzf)
păstrează și analiza SAP; adaugă 15 comentarii și 68.858 de cazuri/pași verificați offline.

1. Citește [README în engleză](../README.md) și [instrucțiunile de pornire](QUICKSTART.md).
2. Rulează `python tools/validate.py` pentru verificările fără firmware.
3. Instalează extensia în Ghidra 12.1.2 și construiește un proiect nou.
4. Lucrează într-un branch; schimbările se trimit prin pull request, în fișiere text.

Testele ventilatorului acoperă 74.049 de cazuri în simulare limitată. Nu reprezintă
o validare electrică pe ECU. Funcțiile necunoscute și unitățile nemăsurate sunt
păstrate ca atare; numărul de funcții denumite nu înseamnă procent de firmware descifrat.

În importul din fișiere text, semnăturile și variabilele locale sunt doar referință.
**Proiectul complet `.gzf` le păstrează**, inclusiv toate cele 23 de semnături
definite manual. Detalii: [reconstrucție](RECONSTRUCTION.md).

BIN-urile full și parțiale, definițiile și programul Ghidra `.gzf` sunt în `materials/`.
Arhiva din Releases include și proiectul `.gpr` împreună cu baza `.rep` și istoricul cercetării.

**Harta sistemului termic:** [senzori, ventilator, diagnoză electrică și adaptări](../research/thermostat-vmax/thermal-system-map.md).
Adaugă 88.722 de cazuri/pași verificați offline. [Proiectul Ghidra cumulativ actual](../materials/ghidra/Q28G_thermal_system_annotated.gzf)
păstrează cele 758 de funcții și toate comentariile anterioare; include 15 note noi.
Sunt diferențiate valorile afișate la diagnoză de intrările filtrate ale regulatorului,
influența vitezei asupra ventilatorului și păstrarea detectării A/C între inițializări.
Validarea fizică și corespondența exactă cu firmware-ul 7510883 rămân deschise.
