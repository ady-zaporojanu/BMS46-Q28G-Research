from pathlib import Path
import json, html, re, hashlib

BASE=Path(__file__).resolve().parent
assessment=json.loads((BASE/'assessment.json').read_text(encoding='utf-8'))
result=json.loads((BASE/'audit_results.json').read_text(encoding='utf-8'))
cases=json.loads((BASE/'execution_cases.json').read_text(encoding='utf-8'))
asm_path=Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER\ghidra_exports\BMS46_Q28G_CURRENT_ANNOTATED.asm')
asm=asm_path.read_text(encoding='utf-8-sig')
extract=[]
for address in [0x108C2,0x10B6E,0x17314,0x194CC,0x2034E,0x2093C,0x21114,0x1C80A,0x1CC7E,0x1C346,0x126A8,0x2DF0A,0x2DF60,0x2DFFA,0x2E09A]:
    match=re.search(r'; FUNCTION '+f'{address:08x}'+r' .*?; END FUNCTION[^\n]*',asm,re.S|re.I)
    assert match,address
    extract.append(match[0])
(BASE/'stock_native_evidence.asm').write_text('\n\n'.join(extract),encoding='utf-8')
def e(s):return html.escape(str(s))
def ul(items):return '<ul>'+''.join('<li>'+e(x)+'</li>' for x in items)+'</ul>'
def table(headers,rows):
    return '<div class="scroll"><table><tr>'+''.join('<th>'+e(x)+'</th>' for x in headers)+'</tr>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</table></div>'
parts=['<!doctype html><html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Audit patch BMS46 v1.34F</title>',
 '<style>body{font:16px/1.65 system-ui;color:#e2eaf1;background:#111923;max-width:1100px;margin:40px auto;padding:0 22px}h1,h2{color:#81ddcc}h2{margin-top:36px}a{color:#a3d0ff}.verdict{background:#2e2830;border-left:4px solid #eeaa77;padding:18px}.finding{background:#1a2633;padding:18px 22px;margin:22px 0;border-radius:8px}li{margin:8px 0}.label{color:#f2c381}td,th{padding:10px;border-bottom:1px solid #384453;text-align:left;vertical-align:top;font-size:14px}.scroll{overflow:auto}code{color:#b7deff}small{color:#b6c2ce}</style></head><body>',
 '<h1>'+e(assessment['title'])+'</h1><p>15 noiembrie 2026 · audit offline al citirii salvate</p>',
 '<p class="verdict">'+e(assessment['verdict'])+'</p><p>'+e(assessment['scope'])+'</p>',
 '<h2>Problema principală: ordinea execuției</h2><ol><li>Rutina originală calculează avansul pe cilindri și scrie parametrii TPU.</li><li>Patchul schimbă ulterior FF8418 în 06.</li><li>Continuarea originală nu retransmite acea valoare la ieșiri în același ciclu.</li><li>La următoarea actualizare, codul original poate folosi, limita sau înlocui valoarea. Efectul nu este garantat prin simpla scriere 06.</li></ol>',
 '<p>Exemplele de mai jos execută instrucțiunile originale și patchul în emulator, cu stări RAM construite. Valorile sunt brute, nu măsurători pe motor. TPU este reprezentat prin memoria de parametri, fără simularea aprinderii electrice.</p>',
 table(['FF84A2 / intrare','FF8418 înainte','Cilindri înainte','FF8418 după patch','Cilindri după patch','Cilindri la următoarea rutină originală'],[
 [f"{c['input_84A2']} / {c['input_base_advance']}",c['after_stock_output']['common_8418'],c['after_stock_output']['cylinder_and_diagnostic_8472_8476'][:8],c['after_patch_and_real_2034E']['common_8418'],c['after_patch_and_real_2034E']['cylinder_and_diagnostic_8472_8476'][:8],c['after_next_stock_output']['cylinder_and_diagnostic_8472_8476'][:8]]
 for c in cases['output_sequences'] if c['input_base_advance']==80]),
 '<p>În toate cele opt scenarii, parametrii TPU sunt identici imediat înainte și după patch. Acest rezultat susține problema de ordine a execuției; nu demonstrează că funcția nu poate produce vreodată un efect fizic.</p>',
 '<h2>Constatări</h2>']
for finding in assessment['findings']:
    parts.extend(['<section class="finding"><p class="label">'+e(finding['id']+' · Prioritate '+finding['priority'])+'</p><h3>'+e(finding['title'])+'</h3>',
                  '<p><b>Stare:</b> '+e(finding['status'])+'</p>',ul(finding['evidence']),
                  '<p><b>Implicație:</b> '+e(finding['impact'])+'</p><p><b>Recomandare:</b> '+e(finding['recommendation'])+'</p></section>'])
parts.extend(['<h2>Ce a trecut verificările</h2>',ul(assessment['passed']),
 table(['Suită','Cazuri'],result['counts'].items()),
 '<p>Aceste verificări confirmă proprietăți limitate ale codului. Numărul de cazuri nu este o certificare de siguranță și nu acoperă toate stările motorului.</p>',
 '<h2>Legătura cu lambda și erorile existente</h2><p>'+e(assessment['lambda_assessment'])+'</p>',
 '<h2>Ce nu este demonstrat</h2>',ul(assessment['not_proven']),
 '<h2>Recomandare</h2><p>'+e(assessment['next_action'])+'</p>',
 '<h2>Dovezi și reproducere</h2><p><a href="assessment.json">Evaluare structurată</a> · <a href="audit_results.json">Rezultate și hashuri</a> · <a href="execution_cases.json">Scenarii detaliate</a> · <a href="patch_disassembly.txt">Patch dezasamblat</a> · <a href="stock_native_evidence.asm">Codul original relevant</a> · <a href="original_reused_region_references.json">Referințe în zonele reutilizate</a></p>',
 '<p>Reproducere locală: <code>python audit_patch.py</code>, apoi <code>python render_report.py</code>. Dependențele sunt izolate în subfolderul deps: Unicorn 2.1.4 și Capstone 5.0.6. Harnessul nu are transport serial și ROM-ul din emulator este protejat la scriere.</p>',
 '<p>Model M68020 pentru subsetul comun de instrucțiuni; CPU32, perifericele TPU, întreruperile și schedulerul complet nu sunt emulate. Adresarea scurtă are aliasurile de memorie modelate explicit. Detalii despre instrumente: <a href="https://github.com/unicorn-engine/unicorn">Unicorn</a> și <a href="https://github.com/capstone-engine/capstone">Capstone</a>.</p>',
 '<p><small>SHA-256 citire: '+e(result['capture_sha256'])+'</small></p></body></html>'])
(BASE/'audit_report.html').write_text('\n'.join(parts),encoding='utf-8')
print('Saved',BASE/'audit_report.html')
