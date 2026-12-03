
import sys,json,time
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1])
plan.PLAN={'KOMBI46':[('STEUERN_LEUCHTE','0;0;16;0'),('STEUERN_LEUCHTE','0;0;0;0'),('DIAGNOSE_ENDE','')]}
a=collect.Api(metadata=False)
def run(name,job,args):
 r=a.run('KOMBI46',job,args);collect.save(name+'.json',r);print(json.dumps(r),flush=True);return r
try:
 r=run('IDENT','IDENT','')
 if r['state']==1 and r['error'].startswith('0:'):
  try:
   r=run('LAMP_ON','STEUERN_LEUCHTE','0;0;16;0')
   if r['state']==1 and any(s.get('JOB_STATUS',{}).get('value')=='OKAY' for s in r['sets']):time.sleep(5)
  finally:
   run('LAMP_OFF','STEUERN_LEUCHTE','0;0;0;0')
   run('DIAGNOSE_ENDE','DIAGNOSE_ENDE','')
finally:a.close()
