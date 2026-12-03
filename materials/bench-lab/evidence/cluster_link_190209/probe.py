
import sys,json,time
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1]);(collect.ROOT/'traces').mkdir()
plan.PLAN={'KOMBI46':[('DIAGNOSE_ENDE','')]}
a=collect.Api(metadata=False)
try:
 for i in range(3):
  r=a.run('KOMBI46','IDENT','');collect.save('IDENT_'+str(i)+'.json',r)
  print(json.dumps(r),flush=True)
  if r['state']!=1 or not r['error'].startswith('0:'):break
  time.sleep(1)
 else:
  r=a.run('KOMBI46','DIAGNOSE_ENDE','');collect.save('DIAGNOSE_ENDE.json',r)
finally:a.close()
