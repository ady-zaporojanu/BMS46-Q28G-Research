"""Reproducible evidence extraction and local report. Offline only."""
from pathlib import Path
import json, hashlib, sys, html
from build_candidate import CAP,STOCK,OUTPUT,BASE
sys.path.insert(0,str(BASE.parent/'patch_audit_20261115'/'deps'))
from capstone import Cs,CS_ARCH_M68K,CS_MODE_BIG_ENDIAN,CS_MODE_M68K_020

def save(name,value):
    (BASE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    source=CAP.read_bytes();stock=STOCK.read_bytes()
    manifest=json.loads((BASE/'candidate_manifest.json').read_text(encoding='utf-8'))
    tests=json.loads((BASE/'test_results.json').read_text(encoding='utf-8'))
    assert tests['all_assertions_passed'] and tests['candidate_sha256']==manifest['sha256']==hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    cs=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020)
    ranges=[(0x31B54,0x31C4A),(0x320CE,0x32170),(0x325A0,0x32740),(0x32740,0x327BC),(0x3285A,0x32930)]
    dis=[]
    for a,b in ranges:
        assert source[a:b]==stock[a:b]
        dis.append(f'\nSOURCE {a:06X}-{b:06X} exclusive; captured bytes equal stock')
        for i in cs.disasm(source[a:b],a):
            dis.append(f'{i.address:06X} {i.bytes.hex(" "):28} {i.mnemonic:9} {i.op_str}')
    (BASE/'native_erase_evidence.txt').write_text('\n'.join(dis),encoding='utf-8')
    table=[]
    for a in range(0x1452C,0x1452C+110,10):
        b=source[a:a+10]
        table.append({'offset':f'{a:06X}','raw':b.hex(),'type':b[0],
            'start':f'{int.from_bytes(b[2:6],"big"):08X}','end_inclusive':f'{int.from_bytes(b[6:10],"big"):08X}'})
    candidates=[]
    for a,b,kind in [(0x14160,0x14200,'program'),(0xB840,0xFFF6,'calibration')]:
        assert source[a:b]==stock[a:b]==bytes([255])*(b-a)
        matches=[]
        for i in range(0,len(source)-3,2):
            t=int.from_bytes(source[i:i+4],'big')
            if a<=t<b:matches.append({'at':f'{i:06X}','value':f'{t:06X}'})
        candidates.append({'start':f'{a:06X}','end_exclusive':f'{b:06X}','bytes':b-a,
            'kind':kind,'all_ff_and_stock_identical':True,'raw_even_aligned_long_matches':matches,
            'approved_for_new_code':False,'warning':'Raw matches are not proof of pointers; absence does not exclude computed/relative/unaligned addressing.'})
    evidence={'source_sha256':hashlib.sha256(source).hexdigest(),'memory_range_table':table,
        'candidates':candidates,'new_flash_bytes_certified':0,'new_ram_bytes_certified':0,
        'erase_observation':{'dispatcher':'031E0E','erase_route':'0320CE','driver_dispatch':'0325A0',
            'loader':'032740','erase_blob_exclusive':'03285A-032930','ram_copy_exclusive':'FF8010-FF80E6',
            'sequence':'word AA@AAAA,55@5554,80@AAAA,AA@AAAA,55@5554,30@(A2)',
            'inference':'Consistent with AMD-compatible NOR sector erase; does not identify actual chip or its sector geometry.',
            'calibration_route':'8010 <= A2 < 10000 passes target address into mode9 driver.',
            'program_route':'A2 >= 10000 routes mode9 to address10000; boot route also uses10000, so do not infer physical geometry from virtual address alone.',
            'command_sent':False},
        'ram_exclusions':[{'range_exclusive':'FF8010-FF80E6','reason':'Programming/erase code copied here by032740; confirmed from native bytes.'},
            {'range_exclusive':'FF83D8-FF83DC','reason':'Already reserved by old patch; reused by R1, not extra RAM.'},
            {'range_exclusive':'FF84FC-FF8500','reason':'Stock indexed word writes; not free.'},
            {'range_exclusive':'FF98FF-FF9E00','reason':'Application stack fill; not free.'}],
        'writer_status':'Local desktop Full/Partial are read paths. No validated actual Full/Partial erase/write capture or physical flash ID in this evidence.',
        'partial_implication':'Do not place persistent code in the calibration candidate until sector geometry, complete image composition, checksums and preservation during Partial are verified.',
        'program_implication':'Small program candidate is not approved until all relevant references, mapping and erase/write preservation are resolved.',
        'manufacturer_comparison_only':'https://www.mouser.com/datasheet/2/196/spansion_inc_am29f200b_eol_21526d7-3004260.pdf'}
    save('space_followup.json',evidence)
    esc=html.escape
    rows=''.join(f'<tr><td>{esc(k)}</td><td>{v:,}</td></tr>' for k,v in tests['counts'].items())
    sequence=next(e['cycles'] for e in tests['examples'] if e['kind']=='on_off_history')
    seqrows=''.join(f'<tr><td>{e["cycle"]}</td><td>{e["active"]}</td><td>{e["closed"]}</td><td>{"da" if e["override"] else "nu"}</td><td>{e["stock_common"]}</td><td>{e["common"]}</td><td>{e["cylinders_and_average"]}</td></tr>' for e in sequence)
    report=f'''<!doctype html><html lang="ro"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Q28G — corecție offline și spațiu pentru extensii</title>
<style>body{{font:16px/1.6 system-ui;background:#101722;color:#e2eaf5;margin:0}}main{{max-width:1050px;margin:auto;padding:36px 24px}}h1,h2{{line-height:1.2}}h1{{font-size:32px}}h2{{margin-top:32px;color:#8bd5ff}}a{{color:#9ad9ff}}code{{overflow-wrap:anywhere}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{padding:9px;text-align:left;border-bottom:1px solid #344253}}.status{{background:#28354b;border-left:4px solid #e9b45c;padding:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}}.card{{background:#1b2839;padding:18px;border-radius:8px}}.card b{{font-size:25px;display:block}}.scroll{{overflow-x:auto}}small{{color:#aebbd0}}</style>
<main><small>BMW Lab · Q28G · 15.11.2026 · analiză și execuție offline</small>
<h1>Corecție pregătită; spațiul suplimentar rămâne în verificare</h1>
<p class="status"><strong>Candidat de laborator, neaprobat pentru scriere în ECU.</strong> Fișierul provine dintr-o citire logică cu 51.008 bytes sintetici. Nu s-a comunicat cu ECU-ul și nu s-a instalat nimic.</p>
<div class="grid"><div class="card"><b>{tests['total_execution_cases']:,}</b>cazuri de execuție trecute</div><div class="card"><b>{manifest['changed_bytes']}</b>bytes modificați față de citirea salvată</div><div class="card"><b>0 / 0</b>bytes Flash / RAM alocați suplimentar</div><div class="card"><b>{manifest['program_crc']}</b>CRC program recalculat</div></div>
<h2>Ce corectează R1</h2>
<p>Patchul anterior modifica avansul comun după calculul valorilor pe cilindri și al parametrilor TPU. R1 introduce cererea înainte de aceste calcule, păstrează corecțiile și limitările originale și salvează separat istoricul original. La ciclul următor restaurează istoricul înaintea filtrului original. Dezactivarea și pierderea condițiilor de activare au revenit la rezultatul stock în același ciclu în scenariile testate.</p>
<p>Factorul de combustibil este selectat local în rutina de calcul. Variabila originală FF84E8 nu mai este suprascrisă. Calculul intern cu factorul4/64 nu reprezintă o promisiune de debit fizic de combustibil. Testele includ și bitul original de tăiere forțată.</p>
<p>R1 reutilizează corpurile de cod deja ocupate de v1.34F și aceiași patru bytes FF83D8..DB. DB păstrează acum avansul original; inițializarea este mutată în bitul7 al D8. Un logger care interpretează DB ca vechiul indicator de inițializare trebuie actualizat. Bitul ACTIVE rămâne D8.bit0.</p>
<h2>Exemplu executat: ON → OFF</h2>
<p>Valori brute, nu grade măsurate. În acest scenariu cererea6 este limitată la7 pentru cilindri. OFF revine la80, identic cu referința stock. Coloana finală conține patru valori pe cilindri și media diagnostică, în hexazecimal.</p>
<div class="scroll"><table><tr><th>Ciclu</th><th>ACTIVE</th><th>Clapetă închisă</th><th>Override</th><th>Stock</th><th>Comun R1</th><th>Cilindri + medie</th></tr>{seqrows}</table></div>
<h2>Verificările efectuate</h2><table><tr><th>Suită</th><th>Cazuri</th></tr>{rows}</table>
<p>{len(tests['branch_targets'])} ramificații locale verificate către începuturi de instrucțiuni; CRC boot/calibrare/program și lista exactă a modificărilor verificate. Zonele sintetice, calibrarea și datele superioare rămân identice cu sursa. Comparațiile folosesc rutinele originale reale, executate în emulator, inclusiv scrierile în memoria parametrilor TPU.</p>
<p>Emulatorul execută subsetul comun M68K folosind modelul M68020. Nu emulează complet CPU32, perifericele TPU, întreruperile, ordinea tuturor sarcinilor sau motorul. Au fost corectate în timpul dezvoltării păstrarea biților superiori ai D0 și invalidarea blocurilor traduse pentru opririle intermediare ale harnessului. Rezultatele de mai sus corespund exclusiv hashului final.</p>
<h2>Mai există loc pentru alte patchuri?</h2>
<table><tr><th>Zonă, capăt exclus</th><th>Dimensiune</th><th>Concluzie</th></tr>
<tr><td>014160–014200, program</td><td>160 bytes</td><td>Candidat FF real citit, identic cu stock; încă neaprobat pentru cod nou.</td></tr>
<tr><td>00B840–00FFF6, calibrare</td><td>18.358 bytes</td><td>Candidat mult mai mare; protecția codului la viitoare scrieri Partial nu este demonstrată.</td></tr>
<tr><td>RAM suplimentară</td><td>0 bytes certificați</td><td>Inițializarea cu zero nu dovedește că memoria este liberă. Driverul de programare ocupă FF8010–FF80E6 în timpul operațiilor sale.</td></tr></table>
<p>Codul nativ032740 copiază rutina de ștergere03285A în RAM. În aceasta se observă secvența AA/55/80/AA/55/30, compatibilă cu ștergerea unui sector NOR. Comparația este cu <a href="{evidence['manufacturer_comparison_only']}">documentația Spansion Am29F200B</a>; nu identifică cipul efectiv montat în ECU și nu stabilește geometria lui. Nu a fost trimisă nicio comandă de ștergere.</p>
<p>Ruta nativă pentru adresele8010–FFFF transmite adresa către driverul de ștergere. Prin urmare, calibrarea trebuie tratată ca posibil afectată de ștergerea sectorului, nu ca spațiu permanent protejat. Nu există aici o captură validată de scriere Full/Partial. Au fost păstrate separat potrivirile brute de pointeri și limitele analizei; absența unei referințe directe nu dovedește absența accesului indirect.</p>
<h2>Ce nu este încă demonstrat</h2>
<p>Marja stivei în prezența întreruperilor și accesările concurente nu sunt validate. Noua cale poate adăuga până la12 bytes de cadre de apel în punctul de inserție. Nu sunt adăugate limite noi proprii de temperatură, turație sau durată. Serviciile diagnostice40/0E rămân eliminate, iar42 rămâne respins, ca în patchul anterior. Nu este demonstrată absența oricărei intrări indirecte în corpurile reutilizate.</p>
<p>Următorul pas tehnic este validarea integrării cu schedulerul/întreruperile și închiderea hărții de memorie și a geometriei de ștergere. Launch control, 2-step și un buffer nou de logare nu sunt implementate. R1 este o corecție experimentală a integrării existente, nu baza deja validată pentru aceste funcții.</p>
<h2>Fișiere și reproducere</h2>
<p><a href="candidate_manifest.json">Manifestul modificărilor</a> · <a href="test_results.json">Rezultate și scenarii</a> · <a href="space_followup.json">Dovezi despre spațiu</a> · <a href="candidate_disassembly.txt">Dezasamblare R1</a> · <a href="native_erase_evidence.txt">Codul original de ștergere</a></p>
<p>Imagine: <code>{esc(OUTPUT.name)}</code><br>SHA256: <code>{manifest['sha256']}</code><br>Sursă: <code>{esc(str(CAP))}</code><br>SHA256 sursă: <code>{manifest['source_sha256']}</code></p>
<p>Reproducere locală, în acest director: <code>python build_candidate.py</code>, apoi <code>python test_candidate.py</code> și <code>python report.py</code>. Dependențele locale sunt în dosarul auditului precedent. Niciunul dintre aceste scripturi nu deschide porturi ECU.</p>
</main></html>'''
    (BASE/'report.html').write_text(report,encoding='utf-8')
    print(json.dumps({'report':str(BASE/'report.html'),'candidate_sha256':manifest['sha256'],
        'candidate_pointer_match_counts':[len(c['raw_even_aligned_long_matches']) for c in candidates],
        'memory_table_entries':len(table),'new_flash_ram_certified':[0,0]}))

if __name__=='__main__':main()
