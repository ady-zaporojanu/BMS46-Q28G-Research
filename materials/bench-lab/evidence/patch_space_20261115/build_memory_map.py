"""Reproducible, offline memory/diagnostic inventory of the saved Q28G capture.
No serial/network dependencies, firmware output, patch generation or ECU commands.
"""
from pathlib import Path
import csv
import hashlib
import html
import json
import re
import zipfile
from collections import Counter, defaultdict

OUT = Path(__file__).resolve().parent
ROOT = Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER')
CAP = Path(r'D:\BMW Lab\reads\WBA00000000000001_BMS46_20261115_134500_342_951d1518_full_logical.json')
ASM = ROOT/'ghidra_exports/BMS46_Q28G_CURRENT_ANNOTATED.asm'
STOCK = ROOT/'firmware/01119700F000Q28G_CANONICAL.bin'
BEST = Path(r'D:\BMS46_LAB\06_LOGS_DATA\596f29ae54e8bba6_BMS46DS1.best2.json')
BESTASM = Path(r'D:\BMS46_LAB\07_SOURCE_SCRIPTS\242dbd93727c1ed8_BMS46DS1.asm')
PRG = Path(r'C:\EDIABAS\ECU\BMS46DS1.prg')
LINKS = Path(r'D:\BMS46\work\catalogs\diagnostic_runtime_links.csv')
REPEAT = Path(r'D:\BMW Lab\reads\WBA00000000000001_BMS46_20261115_133549_355_c5ce2439_full_logical.json')
ZIP = Path(r'D:\BMS46_LAB\02_COLLECTED\d1c8cb74601c490b_BMS46_Q28G_LIVE_CONTROL_v1.34F_DOUBLE_PRESS_FUEL_6P25.zip')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def write_json(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def write_csv(name, rows):
    if not rows:
        return
    with (OUT/name).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def fmt(a):
    return f'{a:06X}'


def crc(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ (0xA001 if c & 1 else 0)
    return c


def main():
    meta = json.loads(CAP.read_bytes())
    live = CAP.with_suffix('.bin').read_bytes()
    stock = STOCK.read_bytes()
    inv = json.loads((OUT/'inventory.json').read_bytes())
    assert len(live) == len(stock) == 262144
    assert digest(live) == meta['Sha256'] == inv['sha256']
    assert digest(stock) == 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    best = json.loads(BEST.read_bytes())
    assert best['source_sha256'] == digest(PRG.read_bytes())
    with zipfile.ZipFile(ZIP) as z:
        ref = z.read(next(n for n in z.namelist() if n.endswith('.bin')))
    assert digest(ref) == '9597575332d796ca9eb6da144d5fbccb0c736fad685fc0f8e0e90101a73e072f'
    read = [tuple(int(x,16) for x in s.split('-')) for s in meta['ReadRangesExclusive']]
    coverage = bytearray(len(live))
    for a,b in read:
        assert not any(coverage[a:b])
        coverage[a:b] = b'\1'*(b-a)
    assert sum(coverage) == meta['ReadBytesPerPass']
    repeat_meta = json.loads(REPEAT.read_bytes())
    repeat_image = REPEAT.with_suffix('.bin').read_bytes()
    assert digest(repeat_image) == repeat_meta['Sha256']
    assert repeat_image == live and repeat_meta['ReadRangesExclusive'] == meta['ReadRangesExclusive']

    # Attach references to actual source instructions and functions. DATA annotations
    # are not automatically memory reads: Ghidra also annotates scalar constants.
    instructions = []
    function, pending = '', []
    for line_number,line in enumerate(ASM.read_text(encoding='utf-8-sig').splitlines(),1):
        m = re.match(r'; FUNCTION ([0-9a-fA-F]+) (\S+)',line)
        if m:
            function = m[1]+' '+m[2]
        if line.startswith('; END FUNCTION'):
            function = ''
        if 'XREF OUT:' in line:
            pending.extend(re.findall(r'([A-Z_]+) to ([0-9a-fA-F]{8})\b',line))
        m = re.match(r'^([0-9A-F]{8})  ((?:[0-9A-F]{2} )*[0-9A-F]{2})\s{2,}(.*)$',line)
        if m:
            a, raw = int(m[1],16),bytes.fromhex(m[2])
            assert stock[a:a+len(raw)] == raw, f'Assembly/source mismatch at {a:X}'
            instructions.append({'address':a,'end':a+len(raw),'text':m[3],
                'function':function,'line':line_number,'refs':[(k,int(v,16)) for k,v in pending]})
            pending=[]
    assert len(instructions)>40000
    def excerpt(a,b):
        return [i for i in instructions if a<=i['address']<b]
    def refs(a,b):
        return [{'source':fmt(i['address']),'source_line':i['line'],'function':i['function'],
                 'kind':kind,'target':fmt(target),'instruction':i['text']}
                for i in instructions for kind,target in i['refs'] if a<=target<b]

    # Account for every changed byte in actually read areas; no attribution based on CRC alone.
    owners = [
        (0x3F64,0x3F70,'Persistent/security-related data; reserved; attribution not established'),
        (0x8000,0x8004,'Calibration header; reserved'),
        (0x10BA2,0x10BA8,'Existing v1.34F fuel scheduler hook'),
        (0x10BF2,0x10BF8,'Existing v1.34F ignition scheduler hook'),
        (0x14454,0x144D0,'Application identification/programming metadata; CRC-excluded'),
        (0x15280,0x15281,'Existing v1.34F removal of service 40 lookup entry'),
        (0x15292,0x15293,'Existing v1.34F removal of service 0E lookup entry'),
        (0x28E27,0x28E28,'Matches inherited QuickFlash EWS-associated signature'),
        (0x2905B,0x2905C,'Matches inherited QuickFlash EWS-associated signature'),
        (0x2965E,0x2965F,'Matches inherited QuickFlash EWS-associated signature'),
        (0x2968A,0x2968C,'Matches inherited QuickFlash EWS-associated signature'),
        (0x2DF0A,0x2DF3C,'Existing v1.34F fuel wrapper; replaces service 40 body'),
        (0x2E010,0x2E020,'Existing v1.34F rejection path for service 42'),
        (0x2E020,0x2E084,'Existing v1.34F A/C double-press state machine'),
        (0x2E09A,0x2E0C4,'Existing v1.34F ignition code; replaces service 0E body'),
        (0x37560,0x37562,'Program CRC'),
        (0x3FCB0,0x40000,'Upper identification/configuration area; reserved; not patch attribution')]
    changes=[]
    for run in inv['comparisons'][0]['runs']:
        a,b=int(run['start'],16),int(run['end_exclusive'],16)
        owners_found=[name for x,y,name in owners if x<b and a<y]
        assert all(any(x<=address<y for x,y,_ in owners) for address in range(a,b))
        changes.append({'start':fmt(a),'end_exclusive':fmt(b),'bytes':b-a,
            'classification':'; '.join(owners_found) or 'UNRESOLVED',
            'stock_hex':stock[a:b].hex(' '),'capture_hex':live[a:b].hex(' '),
            'same_as_archived_v134f':live[a:b]==ref[a:b]})
    assert sum(x['bytes'] for x in changes)==276
    assert all(x['classification']!='UNRESOLVED' for x in changes)
    write_csv('changed_regions.csv',changes)

    # Priority is for research only; zero bytes are approved for allocation.
    decisions={0x375A:('EXCLUDED_BOOT','Boot recovery area; no first-stage patch allocation.'),
        0xB840:('CANDIDATE_CALIBRATION','Largest visible candidate. Partial updates may replace it. Needs complete access and erase/write analysis; keep separate from code until resolved.'),
        0x14160:('CANDIDATE_APPLICATION','160 bytes following identification strings and preceding checksum metadata. In program CRC; first small Flash candidate to investigate.'),
        0x3F000:('RESERVED_UPPER_FLASH','Same upper area as identification/configuration and end-marker references. Erase granularity unresolved.'),
        0x3FD8E:('RESERVED_UPPER_FLASH','Immediately before end marker at 03FFFC. Do not allocate based on FF appearance.')}
    candidates=[]
    for c in inv['candidates']:
        a,b=int(c['start'],16),int(c['end_exclusive'],16)
        linked=refs(a,b)
        effective=[r for r in linked if r['kind']!='DATA']
        candidates.append({**c,'decision':decisions[a][0],'reason':decisions[a][1],
            'reference_review':linked,'resolved_access_or_control_annotations':effective,
            'approved_bytes':0})
    write_json('candidate_review.json',candidates)
    write_csv('candidate_reference_review.csv',[r for c in candidates for r in c['reference_review']])

    # Fixed DS2 dispatcher: first match wins among 27 six-byte entries.
    table=[]
    assert live[0x126A8:0x1276C]==stock[0x126A8:0x1276C]
    for offset in range(0x1520E,0x1520E+27*6,6):
        old,new=stock[offset:offset+6],live[offset:offset+6]
        handler=int.from_bytes(new[2:6],'big')
        first=next(j for j in range(27) if live[0x1520E+j*6]==new[0])
        note='Entry unchanged; this does not prove handler semantics unchanged.'
        if old[0] in (0x40,0x0E): note='Command replaced by 00; shadowed by first identification entry. Original command has no matching table entry.'
        if old[0]==0x42: note='Entry retained, handler prefix replaced with immediate B0 rejection path and zero payload length.'
        table.append({'entry':fmt(offset),'original_command':f'{old[0]:02X}',
            'capture_command':f'{new[0]:02X}','handler':fmt(handler),
            'reachable_via_this_entry':first==(offset-0x1520E)//6,'note':note})
    write_csv('diagnostic_dispatch.csv',table)

    ram_regions=[
        (0xFF8000,0xFF98FD,'APPLICATION_ZERO_INIT','Writes at 010554..010578; initialization is not a free-space test.'),
        (0xFF98FD,0xFF98FF,'RESERVED_BOUNDARY','Two bytes between observed clear and stack fill; no allocation.'),
        (0xFF98FF,0xFF9E00,'APPLICATION_STACK','Filled AA at 010580..010594; initial SP=FF9DFE at 010598/01059E.'),
        (0xFF8236,0xFF8C00,'BOOT_ZERO_INIT','Boot-path initialization; not a complete application memory map.'),
        (0xFF8C00,0xFF9000,'BOOT_STACK','Boot AA fill and SP=FF8FFE; overlaps application address space in a different operating mode.'),
        (0xFF83D8,0xFF83DC,'EXISTING_PATCH','Four bytes used by matched v1.34F code. Must not be reassigned.'),
        (0xFF84FC,0xFF8500,'STOCK_DATA_COLLISION','Word writes at 01D49A/01D49E and 01DB80 etc. Withdrawn v1.35 free-space claim invalid.')]
    write_csv('ram_regions.csv',[{'start':fmt(a),'end_exclusive':fmt(b),'bytes':b-a,'status':s,'evidence':e} for a,b,s,e in ram_regions])
    ram_refs=refs(0xFF8000,0xFF9E00)
    write_csv('ram_references.csv',ram_refs)
    # Record observed access footprints, deliberately not a free-gap allocator.
    access_coverage=set()
    for i in instructions:
        m=re.match(r'\S+\.(b|w|l)\b',i['text'])
        width={'b':1,'w':2,'l':4}.get(m[1] if m else '',4)
        for kind,target in i['refs']:
            if kind in ('READ','WRITE','READ_WRITE') and 0xFF8000<=target<0xFF9E00:
                access_coverage.update(range(target,min(target+width,0xFF9E00)))

    # EDIABAS definitions: list only fixed status requests, preserve source units and comments.
    blocks={m[1]:m[2] for m in re.finditer(r'; JOB (\S+) [^\n]*\n(.*?)(?=; JOB |\Z)',BESTASM.read_text(),re.S)}
    logger=[]
    for j in best['jobs']:
        if not j['name'].startswith('STATUS_'):
            continue
        block=blocks[j['name']]
        packets=[]
        for raw in re.findall(r'xsend\s+[^,]+,\{([^}]+)\}',block):
            packet=bytes(int(x,16) for x in re.findall(r'\$([0-9A-Fa-f]{2})\.B',raw))
            if packet:
                packets.append(packet)
        unique=list(dict.fromkeys(packets))
        if not unique:
            continue
        # Restrict this catalog to the known data-response command, not arbitrary STATUS labels.
        if not all(len(p)>=4 and p[2]==0x0B for p in unique):
            continue
        for packet in unique:
            xor=0
            for value in packet: xor^=value
            assert packet[1]==len(packet)+1
            logger.append({'job':j['name'],'description_original':j.get('comment',''),
                'group':packet[2:].hex(' ').upper(),
                'ediabas_request_without_checksum':packet.hex(' ').upper(),
                'derived_ds2_frame_for_documentation':(packet+bytes([xor])).hex(' ').upper(),
                'results':'; '.join(r['name'] for r in j['results'] if r['name']!='JOB_STATUS'),
                'status':'Definition confirmed offline; per-field conversion and live support not newly validated.'})
    write_csv('logger_catalog.csv',logger)
    write_json('logger_job_definitions.json',[j for j in best['jobs'] if j['name'] in {x['job'] for x in logger}])
    write_json('digital_bit_definitions.json',[t for t in best['tables'] if t['name'] in ('BITS','OBD_BITS')])
    group_counts=Counter(r['group'] for r in logger)
    # Inherited decoder research is included as reference, not silently promoted to
    # a new conversion validation or an assertion about physical actuator outputs.
    with LINKS.open(encoding='utf-8-sig') as f:
        prior_links=[r for r in csv.DictReader(f) if r['program'].lower()=='bms46ds1'
                     and r['job_name'] in {x['job'] for x in logger}]
    for r in prior_links:
        assert r['source_prg_sha256']==digest(PRG.read_bytes())
        assert r['source_q28g_sha256']==digest(stock)
    decoder_refs=[{**{k:r[k] for k in ['job_name','response_byte_positions','forward_formula','unit','runtime_address','signedness']},
                   'review':'Inherited catalog matched by source hashes; signedness, scaling and physical interpretation require per-field review.'}
                  for r in prior_links]
    write_csv('logger_decoder_reference.csv',decoder_refs)

    checks=[]
    for name,intervals,at in [('boot',[(0,0x3F46)],0x3F46),
                             ('calibration',[(0x8040,0xFFFA)],0xFFFA),
                             ('program',[(0x10000,0x14454),(0x144D0,0x37560)],0x37560)]:
        computed=crc(b''.join(live[a:b] for a,b in intervals))
        stored=int.from_bytes(live[at:at+2],'big')
        checks.append({'region':name,'computed':f'{computed:04X}','stored':f'{stored:04X}',
            'matches':computed==stored,'includes_synthetic_fill':any(not all(coverage[a:b]) for a,b in intervals)})
    assert all(c['matches'] for c in checks)
    # Save source excerpts instead of relying on inherited semantic labels.
    windows=[(0x4FA,0x57A),(0x10550,0x105A6),(0x126A8,0x1276C),
             (0x1D468,0x1D4AA),(0x1DB70,0x1DB94),(0x140F0,0x14210),
             (0x2DFFA,0x2E09A),(0x27B0,0x27DA),(0x24830,0x24EA0)]
    native=[]
    for a,b in windows:
        native.append(f'\n[{fmt(a)}..{fmt(b)} exclusive] canonical assembly, not patched disassembly')
        native.extend(f"{fmt(i['address'])} line {i['line']} {i['text']}" for i in excerpt(a,b))
    (OUT/'native_evidence.txt').write_text('\n'.join(native),encoding='utf-8')
    sources=[CAP,CAP.with_suffix('.bin'),REPEAT,REPEAT.with_suffix('.bin'),STOCK,ASM,BEST,BESTASM,PRG,ZIP,LINKS,OUT/'inventory.json',Path(__file__)]
    manifest=[{'path':str(p),'bytes':p.stat().st_size,'sha256':digest(p.read_bytes())} for p in sources]
    summary={'scope':'Static saved-file analysis only; no ECU access, patch generation or firmware changes.',
        'all_ranges':'Start inclusive, end exclusive; full-image addresses unless RAM.',
        'capture_sha256':digest(live),'canonical_sha256':digest(stock),
        'read_bytes':sum(coverage),'synthetic_bytes':len(live)-sum(coverage),
        'changed_read_bytes_vs_stock':276,'changed_runs':len(changes),
        'two_saved_logical_reads_identical':True,
        'v134f_signatures_match':all(s['v134f_match'] for s in inv['existing_patch_signatures']),
        'candidate_flash_bytes_approved':0,'new_ram_bytes_approved':0,
        'assembly_records_byte_checked_against_stock':len(instructions),
        'ram_reference_annotations':len(ram_refs),'conservative_observed_ram_access_bytes':len(access_coverage),
        'ram_coverage_limit':'Static resolved access footprints only. No assertion of completeness; unseen bytes are not free.',
        'logger_status_definitions':len(logger),'logger_groups':dict(group_counts),
        'checksums':checks,'sources':manifest,
        'next_work':'Review 014160..014200 and calibration-space lifetime/write behavior; resolve indirect RAM accesses before allocating buffer; implement grouped DS2 decoder offline before live test.',
        'limitations':['Current vehicle firmware not freshly read.',
            'Canonical assembly does not describe inserted patch instructions; those checked by byte signature against archived v1.34F.',
            'Physical flash sector layout and erase/program preservation not certified.',
            'No worst-case stack bound or whole-program indirect-memory proof.',
            'ELM support for BMW DS2 not demonstrated; catalog targets a validated DS2 transport such as K+DCAN.',
            'CRC agreement does not authenticate safety or prove unread regions.']}
    write_json('memory_map.json',summary)
    render(summary,candidates,ram_regions,changes,logger,table,decoder_refs)
    print(json.dumps({k:summary[k] for k in ['changed_runs','v134f_signatures_match','assembly_records_byte_checked_against_stock','logger_status_definitions','logger_groups','candidate_flash_bytes_approved','new_ram_bytes_approved']}))


def render(summary,candidates,ram_regions,changes,logger,dispatch,decoder_refs):
    def esc(x):return html.escape(str(x))
    def table(headers,rows):
        return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(x)+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(v)+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    parts=['<!doctype html><html lang="ro"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>BMS46 — harta memoriei</title>',
        '<style>body{font:16px/1.6 system-ui;background:#101820;color:#e3edf5;max-width:1180px;margin:40px auto;padding:0 24px}h1,h2{color:#78dfca}h2{margin-top:44px}a{color:#8bc9ff}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #34434e;padding:10px;text-align:left;vertical-align:top}th{background:#1e2c37}.scroll{overflow:auto}.notice{padding:16px;border-left:4px solid #eabb68;background:#202d36}code{color:#a8e3ff}li{margin:8px 0}</style>',
        '<h1>BMS46 Q28G — harta memoriei și diagnozei</h1><p>Analiză offline • 15 noiembrie 2026 • citirea salvată, nu o nouă sesiune pe ECU.</p>',
        '<p class="notice"><b>Nicio zonă nouă aprobată pentru scriere.</b> Inventarul distinge datele citite, umplerea artificială FF, patchul existent și candidații care necesită verificări. Nu este un BIN de instalat.</p>',
        '<h2>Rezultatul verificării</h2><ul><li>Două citiri logice salvate sunt identice octet cu octet și au aceeași acoperire.</li><li>211.136 bytes citiți; 51.008 bytes sintetizați de cititor și excluși din căutare.</li><li>276 bytes diferiți de original în 37 intervale efectiv citite. Toate intervalele sunt inventariate; atribuirea exactă a unor date persistente rămâne necunoscută.</li><li>Opt zone ale patchului coincid cu v1.34F. Fișierul complet nu coincide cu arhiva.</li><li>CRC boot 3B15, calibrare E868 și program 8294 se recalculează corect pe imaginea logică. CRC-ul programului include și umplere sintetică.</li></ul>',
        '<h2>Flash: ce păstrăm și ce investigăm</h2><p>Adrese hexazecimale din imaginea completă; capătul de sus este exclus. Zero referințe rezolvate nu demonstrează absența acceselor indirecte. Anotările DATA pot reprezenta constante numerice, nu pointeri.</p>',
        table(['Început','Sfârșit exclus','Bytes','Decizie','Motiv','Accese/control rezolvate'],[[c['start'],c['end_exclusive'],c['bytes'],c['decision'],c['reason'],len(c['resolved_access_or_control_annotations'])] for c in candidates]),
        '<p>Prioritate: candidatul mic 014160–014200 pentru analiza unui modul minim; zona 00B840–00FFF6 doar după verificarea tabelelor, CRC-ului și a efectelor unei viitoare scrieri Partial. Bootul și zona superioară cu date de identificare rămân rezervate.</p>',
        '<h2>RAM: proprietate și limite</h2>',
        table(['Început','Sfârșit exclus','Rol','Dovadă / limită'],[[fmt(a),fmt(b),s,e] for a,b,s,e in ram_regions]),
        '<p>Corecție față de vechiul preflight v1.35: absența octeților adresei FF84FC în BIN nu dovedea că zona era liberă. Instrucțiunile cu bază A2 și deplasament +6/+8 o scriu. Această zonă este exclusă. Umplerea cu zero la pornire nu conferă proprietatea memoriei unui patch.</p>',
        '<h2>Patch existent și efecte asupra diagnozei</h2><p>Starea dublului click ocupă FF83D8–FF83DB. Codul ocupă 02DF0A–02DF3C, 02E010–02E084 și 02E09A–02E0C4, cu apeluri modificate la 010BA2 și 010BF2. Aceste intervale sunt rezervate împreună cu intrările modificate ale dispecerului.</p><p>Serviciile 40 și 0E nu mai au intrările originale. Înlocuirea lor cu 00 nu le face servicii noi: primul 00 din tabel câștigă. Serviciul 42 păstrează intrarea, dar ajunge la răspunsul de respingere B0. Serviciul 41 rămâne o scriere și nu este folosit pentru logger.</p>',
        table(['Intrare','Comandă originală','Comandă în citire','Handler','Observație'],[[x['entry'],x['original_command'],x['capture_command'],x['handler'],x['note']] for x in dispatch if x['original_command'] in ['06','0B','40','41','42','0E']]),
        '<h2>Logger: funcții disponibile fără patch nou</h2><p>Catalogul de mai jos este extras din BMS46DS1, cu hash identic fișierului EDIABAS instalat. Definiția unei citiri nu este o probă nouă pe mașină. Cererile comune pot furniza mai mulți parametri: decodăm un singur răspuns pentru grup, în loc să repetăm cererea pentru fiecare valoare. Conversiile fiecărui câmp și lungimile trebuie verificate înainte de integrare. DS2 prin ELM nu este confirmat.</p>',
        table(['Grup DS2','Număr definiții STATUS'],summary['logger_groups'].items()),
        table(['Job','Descriere din EDIABAS','Grup'],[[r['job'],r['description_original'],r['group']] for r in logger]),
        '<p class="notice">Avansul raportat prin diagnoză provine din FF8476, iar patchul existent intervine asupra FF8418. Nu le tratăm drept aceeași variabilă. Corecția aditivă BMW are altă unitate decât LTFT-ul OBD în procente. Catalogul moștenit al conversiilor este păstrat separat, cu hashurile surselor verificate.</p>',
        table(['Parametru','Poziții în răspuns, conform catalogului','RAM / registru','Unitate din catalog'],[[r['job_name'],r['response_byte_positions'],r['runtime_address'],r['unit']] for r in decoder_refs if r['job_name'] in ['STATUS_MOTORDREHZAHL','STATUS_ZUENDWINKEL','STATUS_EINSPRITZZEIT','STATUS_LAMBDA_INTEGRATOR_1','STATUS_LAMBDA_MUL_1','STATUS_LAMBDA_ADD_1']]),
        '<p>Pentru starea patchului și fuel-cut sunt necesare citiri RAM țintite, cu adrese și conversii validate separat. Nu este necesar să scriem un patch doar pentru a citi starea deja existentă. Un buffer circular în ECU rămâne amânat până avem RAM alocat justificat.</p>',
        '<h2>Ordinea implementării</h2><ol><li>Decodor offline al grupurilor DS2, cu lungime, status, checksum și teste pe capturi; definiții BMW și valori brute păstrate împreună.</li><li>Logger pe transportul K+DCAN verificat, o cerere la un moment dat; starea patchului prin citiri RAM limitate. Fără promisiune de frecvență înainte de măsurare.</li><li>Doar dacă grupurile existente nu acoperă necesarul: proiect de snapshot/buffer custom, după verificarea RAM, stivei și bugetului de execuție.</li><li>Funcțiile de control se proiectează ulterior cu prioritate față de funcțiile existente, condiții de activare și revenire. Raportul nu generează launch-control sau alt patch.</li></ol>',
        '<h2>Diferențele față de original</h2>',
        table(['Început','Sfârșit exclus','Bytes','Clasificare'],[[x['start'],x['end_exclusive'],x['bytes'],x['classification']] for x in changes]),
        '<h2>Dovezi și reproducere</h2><p><a href="memory_map.json">Manifest și rezultate</a> · <a href="native_evidence.txt">Instrucțiuni relevante</a> · <a href="candidate_review.json">Analiza candidaților</a> · <a href="ram_references.csv">Referințe RAM</a> · <a href="logger_catalog.csv">Catalog logger</a> · <a href="logger_decoder_reference.csv">Conversii moștenite, pentru verificare</a> · <a href="changed_regions.csv">Diferențe complete</a></p><p>Reproducere: <code>python build_memory_map.py</code>, cu sursele locale existente. Fișierele de intrare sunt doar citite; nu se deschide portul ECU.</p>',
        table(['Sursă','SHA-256'],[[s['path'],s['sha256']] for s in summary['sources']]),'</html>']
    (OUT/'memory_map.html').write_text('\n'.join(parts),encoding='utf-8')


if __name__=='__main__':
    main()
