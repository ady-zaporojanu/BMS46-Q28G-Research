"""Offline-only packaging; never loads EDIABAS or opens a vehicle connection."""
from pathlib import Path
from datetime import datetime
import csv
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'offline'
OUT.mkdir(exist_ok=True)

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def flatten(doc):
    return {k: v['value'] for s in doc.get('sets', [])[1:] for k, v in s.items()}

records = []
issues = []
for path in sorted((ROOT / 'live').glob('*.json')):
    doc = read(path)
    statuses = [s['JOB_STATUS']['value'] for s in doc.get('sets', []) if 'JOB_STATUS' in s]
    success = doc['state'] == 1 and bool(statuses) and all(v == 'OKAY' for v in statuses)
    result = {k: doc[k] for k in ('time', 'ecu', 'job', 'arguments', 'state', 'error', 'duration_s')}
    result.update(source=path.relative_to(ROOT).as_posix(), job_statuses=statuses, success=success)
    result['sets'] = []
    result['excluded_fields'] = []
    metadata = ROOT / 'catalog' / doc['ecu'] / (doc['job'] + '_RESULTS.json')
    definitions = {}
    if metadata.exists():
        for row in read(metadata).get('sets', [])[1:]:
            if 'RESULT' in row:
                definitions[row['RESULT']['value']] = {k: v['value'] for k, v in row.items()}
    for index, row in enumerate(doc.get('sets', [])):
        cleaned = {}
        for key, value in row.items():
            reason = None
            if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', key):
                reason = 'Malformed result name; preserve only in raw evidence'
            elif 'nicht verwenden' in ' '.join(str(v) for v in definitions.get(key, {}).values()).lower():
                reason = 'Local result documentation says not to use this dummy field'
            if reason:
                result['excluded_fields'].append({'set': index, 'name': key, 'reason': reason})
            else:
                cleaned[key] = value
        result['sets'].append(cleaned)
    if not success:
        issues.append({k: result[k] for k in ('source', 'ecu', 'job', 'arguments', 'state', 'error', 'job_statuses')})
    assert doc['config']['Simulation'] == '0', path
    records.append(result)

latest = {(r['ecu'], r['job'], r['arguments']): r for r in records}
labels = {'ZKE5':'GM5 / modul general', 'BMS46DS1':'DME / motor M43 BMS46',
          'KOMBI46':'KMB / instrumente', 'LSZ':'LSZ / lumini', 'EWS3':'EWS',
          'MRS3':'MRS / airbag', 'IHKA46':'IHKA / climatizare',
          'ASCMK20':'ASC', 'SHD46':'SHD / trapa', 'SZM46':'SZM / consola centrala'}
modules = []
faults = []
for ecu, label in labels.items():
    ident = latest[(ecu, 'IDENT', '')]
    assert ident['success'], ecu
    fields = flatten(ident)
    modules.append({'ecu':ecu, 'label':label, 'source':ident['source'],
                    'bmw_part':fields.get('ID_BMW_NR'), 'hardware':fields.get('ID_HW_NR'),
                    'software':fields.get('ID_SW_NR'), 'coding_index':fields.get('ID_COD_INDEX'),
                    'identification':fields})
    fs = latest[(ecu, 'FS_LESEN', '')]
    assert fs['success'], ecu
    faults.append({'ecu':ecu, 'source':fs['source'], 'time':fs['time'],
                   'faults':[{k:v['value'] for k,v in row.items()} for row in fs['sets'][1:] if 'F_ORT_NR' in row]})

codings = []
for folder in sorted((ROOT / 'ncs').iterdir()):
    manifest = read(folder / 'manifest.json')
    for entry in manifest['files']:
        assert sha(folder / entry['name']) == entry['sha256'], folder
    entries = []
    for line in (folder / 'FSW_PSW.TRC').read_text(encoding='cp1252').splitlines():
        if not line.strip():
            continue
        if line[0].isspace():
            assert entries, folder
            entries[-1]['values'].append(line.strip())
        else:
            entries.append({'function':line.strip(), 'values':[]})
    assert all(e['values'] for e in entries), folder
    codings.append({'module':manifest['module'], 'variant':manifest['variant'],
                    'source':(folder / 'FSW_PSW.TRC').relative_to(ROOT).as_posix(),
                    'netto_source':(folder / 'NETTODAT.TRC').relative_to(ROOT).as_posix(),
                    'count':len(entries), 'functions':entries})
assert len(modules) == 10 and len(codings) == 8

# Copy only matching installed definitions, without executing them.
references = []
sources = [(Path(r'C:\EDIABAS\ECU') / (ecu + '.PRG'), 'ecu') for ecu in labels]
sources += [(Path(r'C:\NCSEXPER\DATEN\E46') / c['variant'], 'daten/E46') for c in codings]
sources += [(Path(r'C:\EDIABAS\Api\WIN64') / name, 'api_headers') for name in ('Api.h','Apidll.h')]
for source, category in sources:
    if not source.exists():
        references.append({'source':str(source), 'missing':True})
        continue
    destination = ROOT / 'references' / category / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copy2(source, destination)
    assert sha(source) == sha(destination)
    references.append({'source':str(source), 'copy':destination.relative_to(ROOT).as_posix(), 'sha256':sha(destination)})

config_checks = []
for source in (Path(r'C:\EDIABAS\Bin\EDIABAS.INI'), Path(r'C:\EDIABAS\Bin\obd.ini')):
    original = ROOT / 'baseline' / source.name
    config_checks.append({'source':str(source), 'unchanged':sha(source) == sha(original)})
gm5_unchanged = sha(ROOT/'ncs/GM5/FSW_PSW.TRC') == sha(ROOT/'baseline/WORK/FSW_PSW.TRC')
assert gm5_unchanged
assert all(c['unchanged'] for c in config_checks)

limits = [
    'Snapshot with ignition on and engine stopped; not a driving or engine-running recording.',
    'These are diagnostics and coding traces, not complete ECU flash/EEPROM backups.',
    'Read-only collection: no coding writes, resets, fault clearing or actuator tests in this collection.',
    'Coverage is this vehicle and these module versions only; no claim of complete ISTA replacement.',
    'Radio not captured; NCS native exports cover 8 modules, direct diagnostics cover 10.',
    'API completion is not ECU success: use success and job_statuses, including the negative cases.',
    'Malformed and documented dummy result fields are excluded from offline results; raw JSON is untouched.',
    'Auxiliary SYSDATEN/ASW traces may be stale; do not infer vehicle identity from them.',
    'Battery voltage is ECU-reported, not an independently measured supply voltage.',
    'Catalog metadata was inspected offline with Simulation=1; actual live JSON has Simulation=0.',
    'Captured coding can support offline tooling; write and recovery paths still require separate validation.',
]
dataset = {'schema_version':1, 'captured_date':'2026-11-17', 'timezone':'Europe/Bucharest',
           'vin':'WBA00000000000002', 'chassis':'E46',
           'identity_sources':[latest[('EWS3','FGNR_LESEN','')]['source'],latest[('EWS3','ZCS_LESEN','')]['source'],latest[('KOMBI46','ZCS_LESEN','')]['source']],
           'zcs':{'GM':'65310000Y', 'SA':'0000380001280000Y', 'VN':'0000400620R'},
           'modules':modules, 'codings':codings, 'fault_memories':faults,
           'recordings':records, 'limitations':limits}
write('vehicle_fixture.json', dataset)
write('inventory.json', modules)
write('coding_parameters.json', codings)
write('faults.json', faults)
write('references.json', references)
audit = {'live_records':len(records), 'successful_records':sum(r['success'] for r in records),
         'negative_or_unconfirmed':issues, 'excluded_result_field_count':sum(len(r['excluded_fields']) for r in records),
         'diagnostic_modules':len(modules), 'native_coding_modules':len(codings),
         'coding_functions':sum(c['count'] for c in codings),
         'gm5_matches_collection_baseline':gm5_unchanged, 'persistent_ediabas_config':config_checks,
         'missing_reference_files':[r for r in references if r.get('missing')]}
write('validation.json', audit)
with (OUT/'inventory.csv').open('w', newline='', encoding='utf-8-sig') as f:
    columns = ['ecu','label','bmw_part','hardware','software','coding_index','source']
    w = csv.DictWriter(f, fieldnames=columns, extrasaction='ignore')
    w.writeheader()
    w.writerows(modules)

report = '''COLECTARE BMW E46 - 17 noiembrie 2026

Conexiunea cu masina a fost inchisa dupa ultimul export NCS.
Date salvate local: 10 module identificate, 8 exporturi native NCS FSW/PSW
si NETTODAT, VIN/ZCS, memorii de erori, valori cu contact pus si motor oprit,
raspunsuri brute si urme de comunicatie EDIABAS.

Pentru dezvoltare offline:
  offline/vehicle_fixture.json - setul complet pentru reluarea raspunsurilor in aplicatie
  offline/coding_parameters.json - parametrii cititi din cele 8 module
  offline/inventory.csv - inventar usor de consultat
  offline/faults.json - erorile cu descrierile si starile originale
  offline/validation.json - verificari si citiri nereusite
  live/ - raspunsurile originale, nemodificate
  ncs/ - exporturi originale per modul, cu variante si amprente SHA256
  references/ - definitiile instalate corespunzatoare, pentru analiza locala
  catalog/ - lista si descrierea comenzilor, obtinute offline
  traces/ - jurnale API/IFH; pot contine identificatori ai masinii
  manifest_sha256.json - inventarul de integritate al pachetului

Au fost efectuate doar citiri in aceasta colectare. Nu am schimbat codari,
sters erori, resetat adaptari sau comandat actuatoare. Configuratia GM5
citita acum este identica cu cea salvata la inceputul colectarii.

Limite importante pentru implementare:
- Avem un punct de pornire real pentru diagnoza, interfata de codare si teste
  offline. Nu este un backup complet de firmware si nici o clona completa ISTA.
- Testele cu motorul pornit, in mers, precum si validarea scrierii/codarii
  necesita sesiuni separate. Nu mai este necesar contact pus acum.
- Autodetectia d_motor a esuat; identificarea directa BMS46DS1 a reusit.
- ZKE5 COD_LESEN bloc 1 a returnat ERROR_ECU_PARAMETER. Nu se considera
  succes doar fiindca API a terminat comanda. Exportul nativ GM5 este salvat.
- Unele rezultate DME au nume corupte sau sunt marcate Dummy in definitii;
  acestea raman in original, dar sunt excluse din setul normalizat.
- SYSDATEN si alte urme auxiliare pot fi vechi; VIN/ZCS se iau din citirile
  directe EWS/KOMBI, nu din aceste fisiere auxiliare.
- Lipsa erorilor DME la acest moment nu demonstreaza repararea unei defectiuni.

Erori memorate in aceasta captura: GM 7 (STDWA), MRS 9 (ITS fata stanga)
si MRS 26/0x1A (SBE1). Detaliile originale sunt in offline/faults.json.
'''
(ROOT/'RAPORT.txt').write_text(report, encoding='utf-8-sig')
manifest = []
for p in sorted(ROOT.rglob('*')):
    if p.is_file() and '__pycache__' not in p.parts and p.name != 'manifest_sha256.json':
        manifest.append({'file':p.relative_to(ROOT).as_posix(), 'bytes':p.stat().st_size, 'sha256':sha(p)})
(ROOT/'manifest_sha256.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps(audit, ensure_ascii=True, indent=2))
print('Manifest files:', len(manifest), 'bytes:', sum(r['bytes'] for r in manifest))
