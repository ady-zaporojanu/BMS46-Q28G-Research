# Captură USB pentru scrierea parțială BMS46

## Stare reală

**Actualizare ulterioară:** după redeschiderea manuală a QuickFlash, două probe au raportat succes și au fost capturate complet la nivel DS2: Fast write și standard. Datele de calibrare transmise corespund exact BIN-ului. Recitirea după resetarea ultimei probe a fost verificată: CRC E868 valid, identică cu recitirea anterioară și cu ambele payload-uri capturate de la offsetul 0x10. Față de BIN-ul de intrare diferă doar primii 4 octeți: FF FF FF FF → AA 55 AA 55. Vezi `SUCCESSFUL_WRITE_CAPTURES.md` și `../quickflash107_live_write_20261202/POST_USB_STANDARD_WRITE_VERIFY/verification.json`. Secțiunile despre E1 de mai jos descriu probele precedente, nu rezultatul final al întregii sesiuni.

**Writer-ul propriu nu este încă validat.** Două scrieri din QuickFlash original au raportat succes; recitirile ulterioare coincid între ele și au CRC E868 valid. Captura interpusă a reprodus E1, însă după restart E1 a apărut și cu QuickFlash original și FTD2XX.DLL din Windows. Cauza exactă nu este stabilită; nu este demonstrat că proxy-ul provoacă E1. Nu folosim o captură nereușită ca protocol de scriere.

Proba fără observator .NET a reprodus E1 și 256 repetări ale cererii `12 09 07 0F 00 00 00 00 13`, fiecare cu răspuns `12 04 A2 B4`, apoi a citit complet partialul în 02:08. Rezultatul reconstruit coincide cu recitirea verificată. Nu a fost apăsat Flash Tune în acea probă. Vezi `../quickflash107_capture_noobserver_20261202/audit.json`.

## Ce este pregătit

- `USBPcapSetup-1.5.4.0.exe`: instalator oficial, semnătură Authenticode validă la verificare, semnatar Tomasz Moń. SHA-256: `87a7edf9bbbcf07b5f4373d9a192a6770d2ff3add7aa1e276e82e38582ccb622`.
- `Start-Capture.ps1`: pornește captură doar pentru adresa USB selectată, fără schimbări în QuickFlash. Nu suprascrie capturi existente și cere administrator. Driverul este acum instalat și activ după restart.
- `decode_usbpcap.py`: analizor offline pentru PCAP USBPcap, FTDI status bytes, fluxuri TX/RX, cadre DS2 cu XOR, cereri de control USB și erori. Nu transmite comenzi către ECU.
- `test_decode_usbpcap.py`: 6 teste sintetice trecute. Nu reprezintă validare pe o captură USB reală.
- `audit_usb_read.py` + `decoded_probe3/summary.json`: validare pe captură USB reală. 604 cereri, ecou și răspunsuri complete, zero erori USB; 32768 octeți reconstruiți identici cu BIN-ul salvat de QuickFlash. Endpoint-urile 0x81/0x02 și pachetele de 64 de octeți sunt confirmate din descriptori.
- `audit_write4.py` + `decoded_write4/audit.json`: Flash Tune standard, Fast write și Patch EWS debifate, declarație acceptată personal de utilizator. QuickFlash a afișat E1 / Error preparing ECU. Captura arată doar identificarea inițială și repetarea ei la pregătire: 6 cereri și 6 răspunsuri pozitive, fără comenzi de ștergere/programare. Nu este o scriere reușită.
- `USBPcap.h` și `usbpcap_cmd_reference.c`: referințe upstream BSD-2-Clause, păstrate cu antetul de licență și copyright.

## Pasul necesar în Windows

USBPcap 1.5.4.0 este instalat și activ după restart. Recorderul necesită administrator, iar utilizatorul a acceptat manual cererile UAC. Nu reporni Windows în timpul unei operațiuni ECU.

La enumerarea din 2026-12-02, adaptorul este pe USBPcap2, adresa 2. Atenție: USBPcapCMD este un executabil Windows GUI; apelurile PowerShell directe pot reveni înainte de încheiere, iar ieșirile mai multor procese se pot intercala. Enumerarea se face cu `Start-Process -Wait -RedirectStandardOutput` separat pentru fiecare hub. Prima atribuire către USBPcap3 a fost incorectă; capturile `read_probe_2320.pcap` și `read_probe2.pcap` conțin doar antetul și NU sunt dovezi de trafic.

Citirea `../quickflash107_live_write_20261202/POST_USB_PROBE_READ/WBA00000000000001_BMS46_1430940_partial.bin` s-a terminat în 02:08 după E1 și coincide exact cu recitirea post-scriere: SHA-256 `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f`.

A doua citire, cu recorderul pe hubul corect, a fost salvată în `../quickflash107_live_write_20261202/USB_CAPTURE_VALIDATION_READ/` și are același SHA-256; QuickFlash a afișat 02:09. `read_probe3.pcap` are SHA-256 `ad71dc1789d1875bf32fc3c22b1c43cdbb7175e258b7da91280c09f8de0db615`. Proba de scriere oprită la pregătire este `read_write4.pcap`, SHA-256 `1e1d40812cd303c2869635d9876a1ae2dc262e2290e759ccf76b4560b4d1ce4d`. Prefixul `read_` al numelui este moștenit din supervisor; conținutul și auditul stabilesc proba, nu numele fișierului.

La finalul acestei probe recorderul a fost oprit și QuickFlash este inactiv, cu comenzile disponibile. Nicio nouă scriere nu a fost făcută după restart. Următorul blocaj este pregătirea QuickFlash/E1; nu se implementează writer-ul pe baza acestei secvențe de identificare și nu se schimbă răspunsurile ECU pentru a forța compatibilitatea.

Nu dezactiva protecțiile Windows sau verificarea semnăturilor pentru această instalare. Nu folosi variantele de dezvoltare care cer TESTSIGNING. Instalatorul pregătit provine din release-ul oficial semnat.

## Următoarea sesiune

1. Verifică instalarea și enumeră interfețele USBPcap. Identifică exact hub-ul, adresa și endpoint-urile adaptorului FT232R (VID 0403/PID 6001, serial DEMO0001). Adresa se poate schimba la reconectare; nu reutiliza o valoare veche fără verificare.
2. Selectează doar adaptorul, nu toate dispozitivele USB. Pornește captura înainte de QuickFlash. Nu întrerupe/reconecta USB în timpul scrierii.
3. Rulează mai întâi Identify și Read Tune cu QuickFlash original și driverul original. Verifică pachetele, eliminarea statusurilor FTDI, ecoul și rezultatul citit. O captură reală de citire este obligatorie înainte de a interpreta o scriere.
4. Dacă proba de captură funcționează, pregătește Flash Tune cu același partial nemodificat, Fast write debifat și Patch EWS debifat. Utilizatorul acceptă personal declarația juridică QuickFlash. Captura este observatorul; nu transmite și nu blochează comenzi ECU.
5. Așteaptă finalizarea, oprește recorderul, apoi verifică post-scriere după resetarea cerută de aplicație. Nu repeta automat scrierea la timeout sau eroare de captură.
6. Din captura reușită, documentează pregătirea, ștergerea, intervalele programate, confirmările, temporizările, finalizarea și readback-ul. Corelează cu handler-ele din firmware. Abia apoi se implementează și testează writer-ul propriu în simulare și pe banc.

Exemplu de analiză (înlocuiește BUS, DEVICE, IN_EP și OUT_EP cu valori verificate):

```text
python decode_usbpcap.py capture.pcap --bus BUS --device DEVICE --in-endpoint IN_EP --out-endpoint OUT_EP --packet-size 64 --out decoded_capture
```

Folderul de ieșire trebuie să nu existe. PCAPNG este respins explicit; capturile USBPcapCMD sunt classic PCAP. Mărimea 64 este pentru FT232R și trebuie confirmată în descriptor. Capturile trunchiate sunt respinse; erorile USB, octeții neîncadrați și cadrele incomplete sunt păstrate ca probleme, nu ignorate. `TX` înseamnă trimitere USB solicitată, nu dovadă că memoria ECU a fost programată. RX include și ecoul cablului.

## Surse

- Release oficial: https://github.com/desowin/usbpcap/releases/tag/1.5.4.0
- Instalare/captură: https://desowin.org/usbpcap/tour.html
- Format PCAP: https://github.com/desowin/usbpcap/blob/1.5.4.0/USBPcapDriver/include/USBPcap.h
- Opțiuni CLI: https://github.com/desowin/usbpcap/blob/1.5.4.0/USBPcapCMD/cmd.c
- FTDI status bytes: https://ftdichip.com/Support/Knowledgebase/an232b_04smalldataend.htm
