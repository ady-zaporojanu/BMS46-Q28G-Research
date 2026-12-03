# BMS46 Q28G — motor de scriere parțială, validare offline

**Actualizare 3 decembrie 2026:** integrarea FTDI și prima probă reală cu
calibrarea neschimbată au reușit, inclusiv două recitiri după reset.
Starea curentă este în `BMS46_Q28G_BENCH_WRITER.md` și în
`evidence/own_partial_writer_20261203/RESULT.md`. Secțiunile de mai jos păstrează
documentarea etapei offline din 2 decembrie; lista de pași rămași este istorică.

## Stare la 2 decembrie 2026

Implementarea C# reproduce, din BIN, toate cererile unei sesiuni de scriere
parțială din cele două capturi QuickFlash reușite: 160 schimburi în modul standard
și 162 în modul rapid. Capturile includ ecoul și răspunsul ECU pentru fiecare cerere.
Secvențele selectate sunt cadrele TX 3–162 din captura standard și 12–173 din
captura rapidă; identificările repetate anterior pornirii scrierii sunt excluse.

**Aceasta este verificarea offline a protocolului. Nu este încă un writer calificat
pe hardware.** Nu există adaptor FTDI pentru noul motor, buton de scriere sau comandă
CLI de scriere reală. Cititorul existent și filtrul său de comenzi rămân separate.
Testul nu pornește QuickFlash, nu deschide porturi și nu trimite comenzi ECU.

## Implementare

- `src/PartialWrite.cs`: validarea imaginii, generarea blocurilor, pregătirea
  variabilă, succesiunea operațiilor, confirmările, limitele și raportul rezultat.
- `tests/PartialWriteTests.cs`: comparație cu capturile, erori injectate la fiecare
  pas, verificarea adreselor, CRC, anulare, lipsă ecou și finalizare fără răspuns.
- `src/ProgrammingStream.cs`: asamblarea ecoului complet de până la 255 bytes și
  a răspunsului, cu deadline comun, fără retransmisie; interfață de bytes fără
  adaptor hardware. `tests/ProgrammingStreamTests.cs` injectează fragmentare USB,
  pauze, ecouri lipsă, bytes suplimentari și anulare în timpul recepției.
- `tests/prepare_write_fixtures.py`: reconstruiește datele de test direct din
  PCAP-urile cu SHA-256 fixat; nu derivă răspunsurile așteptate din implementare.
- `tests/fixtures/partial_write`: cele două conversații, BIN-ul capturat și
  recitirea efectuată după reset. Aceste fișiere sunt materiale locale de test;
  nu au fost publicate prin această schimbare.

## Formate acceptate

1. Partial QuickFlash: 32.768 bytes, bază logică `0x8000`.
2. Imagine logică de 262.144 bytes: extragere explicită `[0x8000, 0x10000)`.

Se verifică Flash ID `01119700F000Q28G`, cele trei copii ale identificatorului,
pointerul CRC, marcajul final, antetul și CRC-ul. Nu se corectează automat CRC-ul.
Un full logic acceptat aici validează doar calibrarea extrasă; nu dovedește
integritatea întregului firmware și nici existența unui backup fizic complet.

Formatul Galletto cu baza deplasată `0x8010` nu este convertit implicit.
Acceptarea unei imagini pentru simulare nu autorizează sau validează montarea ei
pe alt ECU cu aceeași etichetă Q28G.

## Protocol reconstruit

| Etapă | Comportament verificat |
|---|---|
| Identificare | IDENT, metadate, VIN; verifică VIN-ul așteptat și numărul BMW `1430940` din captura de referință |
| Pregătire | `A2`, citire `0x2001`, metadate, `90`; valoarea variabilă este calculată din răspunsul IDENT |
| Verificări | Două cereri `07/0F`, adresă `0x8010`, count zero |
| Ștergere | `07/06`, adresă `0x8010`, count zero; verifică răspunsul și identificarea ulterioară |
| Inițializare transfer | `07/02`, 96 bytes `FF` la `0x8010`, păstrată distinct de datele BIN |
| Calibrare | 133 blocuri × 246 bytes, apoi 34 bytes; 32.752 bytes în `[0x8010,0x10000)` |
| Finalizare | Două `07/0F` cu adresă zero, apoi `0A` până la `A0 00`; `A1` permis numai aici, maximum 20 verificări offline |
| Încheiere | Repetarea sondării mediului, `90`, metadate, `07/0F` cu count zero la `0x3FD60` |
| Mod rapid | Două cereri `91` suplimentare, înainte și după transfer; implementate numai în redarea offline |

Primii 16 bytes ai partialului nu sunt incluși în transferul de calibrare.
Nu se retrimite automat o comandă de ștergere sau un bloc după timeout, ecou greșit,
răspuns negativ ori corupt. După intrarea în ștergere, un rezultat ambiguu este
raportat ca `Stopped_ProgrammingOutcomeUnknown`, cu evaluare de recuperare necesară.
Sesiunea nu poate fi reluată pe același obiect.

`FF` nu este tratat drept succes general: este acceptat doar la sondele `A2` și
`9F` observate. Confirmarea blocurilor verifică statusul, subcomanda, adresa,
numărul de bytes și rezultatul `01`, nu numai XOR-ul.

## Corelare cu firmware-ul

Sursa de disassembly: `evidence/quickflash106/diagnostic_auth.asm` și `command07.asm`.
Tabela de salt a fost verificată și în full-ul logic recitit de pe banc:
`reads/WBA00000000000001_BMS46_20261202_192807_514_29a15b9e_full_logical.bin`.

- Handler `90`: `0x12CF6`. Secvența `0x12DC2..0x12EBA` construiește cei patru
  bytes ai răspunsului așteptat folosind cadrul IDENT de 46 bytes.
- Pentru octetul `i` din răspuns, unde `i=0..3`:
  `(IDENT[(nonce+i) % 46] + IDENT[18+i] + IDENT[41+i]) & 0xFF`.
  Indexarea include antetul și checksum-ul cadrului. Formula reproduce ambele
  sesiuni independente; valorile capturate nu sunt introduse ca chei constante.
- Handler `07`: `0x31E0E`; tabela relativă are baza `0x31F02`.
  Subcomanda `02` ajunge la `0x31F32`, `06` la `0x320CE`, `0F` la `0x32190`.
- `02` apelează primitiva flash `0x325A0` cu modul intern `2`.
- `06`, pentru adresa calibrării, apelează aceeași primitivă cu modul intern `9`.
- `0F` nu trebuie numită generic „citire”: cu lungime nenulă poate ajunge la
  programare. **În aceste capturi count este zero**, deci ramificația ajunge la
  verificările structurale din `0x32218`. Generatorul nostru permite exclusiv
  combinațiile cu count zero observate.
- Verificările structurale compară copii ale identificatorilor și marcaje;
  nu înlocuiesc compararea completă a calibrării recitite.

## Dovezi și recitire

| Material | SHA-256 |
|---|---|
| Captura rapidă `read_write5.pcap` | `b768af33378a46d0454c6edaad57de84847d7cf12814db5fcee884c4ede45e58` |
| Captura standard `read_write6.pcap` | `9a27207e91fd2f437423a1d925932925914d4f57329791bda4646ccb526057d7` |
| Partial sursă | `9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a` |
| Partial recitit după reset | `cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f` |

Recitirea existentă aparține scrierii făcute cu **QuickFlash**, nu motorului nou.
Calibrarea este identică; doar bytes `0..3` trec de la `FF FF FF FF` la
`AA 55 AA 55`. Comparatorul păstrează această diferență separat și validează
CRC-ul înainte de comparație. Testul include și un BIN diferit cu CRC recalculat:
acesta trebuie să fie respins ca rezultat neidentic, chiar dacă CRC-ul este valid.

## Rulare

Compilare și toate testele offline:

```powershell
& 'D:\BMW Lab\build.ps1'
```

Regenerarea fișierelor de test din capturi (necesită Python, doar pentru dezvoltare):

```powershell
python 'D:\BMW Lab\tests\prepare_write_fixtures.py'
```

Simulare explicită; directorul raportului trebuie să existe, fișierul nu trebuie
să existe deja:

```powershell
$simulationArgs = @(
  '--simulate-partial-write',
  '"D:\BMW Lab\tests\fixtures\partial_write\reference_partial.bin"',
  '"D:\BMW Lab\tests\fixtures\partial_write\standard.json"',
  '"D:\BMW Lab\tests\partial-write-simulation.json"'
)
$simulationProcess = Start-Process -FilePath 'D:\BMW Lab\BMW Lab Identifier.exe' -ArgumentList $simulationArgs -WindowStyle Hidden -Wait -PassThru
$simulationProcess.ExitCode
```

Raportul precizează `OfflineOnly=true` și `LiveWriteValidated=false` chiar când
întreaga captură se potrivește. Simulatorul nu modelează electric memoria flash
și nu verifică timpii reali, baud rate-ul sau comportamentul după pierderea alimentării.

## Ce rămâne pentru prima scriere cu motorul propriu

1. Legarea transportului de programare la un adaptor FTDI separat și validarea
   temporizărilor reale. Asamblarea cadrelor de până la 255 bytes este testată
   offline. Cititorul actual are o limită de 128 bytes în `ExactReadBuffer`;
   nu este reutilizat implicit. Baud rate-ul rapid trebuie aplicat pe ambele
   capete și verificat separat; redarea unei cereri `91` nu face această schimbare.
2. Preflight live: identitate recitită, backup curent și arhivat, legătura dintre
   BIN și ECU, exclusivitatea cablului, condițiile de alimentare pentru probă.
3. Verificarea comportamentului de reset și a recuperării după întrerupere.
   Instrucțiunea `reset` din disassembly nu dovedește singură echivalența cu
   oprirea și repornirea alimentării bancului.
4. O probă controlată **standard**, cu aceeași calibrare nemodificată, captură
   independentă și recitire completă după reset. Abia aceasta validează writerul.
5. Modul rapid și alte variante ECU primesc validare separată; nu sunt activate
   pe baza succesului simulării.

Nu există în acest stadiu o promisiune de scriere fără posibilitate de întrerupere
sau de recuperare universală.
