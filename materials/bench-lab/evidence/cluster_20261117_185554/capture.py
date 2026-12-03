
import sys,json
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1]); (collect.ROOT/'traces').mkdir(exist_ok=True)
jobs=['IDENT','CODIERDATEN_LESEN','ZCS_LESEN','AIF_FG_NR_LESEN','AIF_SIA_DATEN_LESEN','KALIBRIERFAKTOR_VERBRAUCH_LESEN','TACHO_ENDWERT_LESEN','DIAGNOSE_ENDE']
plan.PLAN={'KOMBI46':[(j,'') for j in jobs]}
a=collect.Api(metadata=False)
try:
 for job in jobs:
  r=a.run('KOMBI46',job,'');collect.save(job+'.json',r)
  print(json.dumps(r,ensure_ascii=False),flush=True)
  if r['state']!=1 or not r['error'].startswith('0:'):break
finally:a.close()
