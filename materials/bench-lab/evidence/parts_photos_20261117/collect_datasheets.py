import concurrent.futures, hashlib, json
from pathlib import Path
import requests
import fitz

ROOT = Path(__file__).parent / 'datasheets'
ROOT.mkdir(exist_ok=True)
DOCS = [
 ('MC68336_376_manual', 'https://www.nxp.com/docs/en/user-guide/MC68336376UM.pdf', 'Manual Motorola/NXP; familie candidata, nu echivalenta confirmata a codului ZC.'),
 ('AM29F200B', 'https://www.mouser.com/datasheet/2/196/spansion_inc_am29f200b_eol_21526d7-3004260.pdf', 'Document AMD/Spansion gazduit de Mouser; verificati varianta bottom boot BB.'),
 ('TLE4267', 'https://www.infineon.com/assets/row/public/documents/10/49/infineon-tle4267-datasheet-en.pdf', 'Infineon; comparati varianta G si capsula cu placa veche.'),
 ('VND05BSP', 'https://media.digikey.com/pdf/Data%20Sheets/ST%20Microelectronics%20PDFS/VND05BSP.pdf', 'Document ST gazduit de DigiKey.'),
 ('LM293_family', 'https://www.ti.com/lit/ds/symlink/lm293.pdf', 'TI; folositi sectiunile LM293, nu specificatiile variantelor B moderne.'),
 ('BMW_Z3_2000_ETM_BMS46', 'https://porterbility.co.uk/Files/PDF/e36z3_00_AG.pdf', 'Manual BMW AG, oglinda publica; Z3 RHD 2000, NU schema confirmata E46 1999. Sectiunea BMS46 este pentru comparatie.'),
]

def fetch(row):
    name, url, scope = row
    result = dict(name=name, source=url, scope=scope)
    try:
        r = requests.get(url, timeout=45)
        r.raise_for_status()
        if not r.content.startswith(b'%PDF'):
            raise ValueError('Response is not PDF')
        doc = fitz.open(stream=r.content, filetype='pdf')
        texts = [p.get_text() for p in doc]
        result.update(pages=len(doc), bytes=len(r.content), sha256=hashlib.sha256(r.content).hexdigest(), status='verified_pdf')
        (ROOT / (name+'.pdf')).write_bytes(r.content)
        (ROOT / (name+'.txt')).write_text('\n'.join('=== PDF PAGE %d ===\n%s' % (i+1,t) for i,t in enumerate(texts)), encoding='utf-8')
        page = next((i for i,t in enumerate(texts) if name.startswith('BMW') and '1210.24-01' in t), 0)
        doc[page].get_pixmap(matrix=fitz.Matrix(0.8,0.8)).save(str(ROOT / (name+'_preview.png')))
        if name.startswith('BMW'):
            result['bms46_pdf_pages']=[i+1 for i,t in enumerate(texts) if '1210.24-' in t]
        print(name, result['status'], len(doc), flush=True)
    except Exception as exc:
        result.update(status='failed', error=str(exc))
        print(name, 'FAILED', str(exc), flush=True)
    return result

if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(fetch,DOCS))
    (ROOT/'manifest.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
