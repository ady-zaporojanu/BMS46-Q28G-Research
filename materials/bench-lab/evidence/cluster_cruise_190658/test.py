
import sys,json,time
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1]);(collect.ROOT/'traces').mkdir()
plan.PLAN={'KOMBI46':[('STEUERN_LEUCHTE','0;0;8;0'),('STEUERN_LEUCHTE','0;0;0;0'),('DIAGNOSE_ENDE','')]}
a=collect.Api(metadata=False)
def run(name,job,args):
 r=a.run('KOMBI46',job,args);collect.save(name+'.json',r)
 print(name,json.dumps({'state':r['state'],'error':r['error'],'sets':r['sets'][1:]}),flush=True);return r
def ok(r):return r['state']==1 and any(s.get('JOB_STATUS',{}).get('value')=='OKAY' for s in r['sets'])
try:
 if ok(run('IDENT','IDENT','')):
  try:
   if ok(run('LAMP_ON','STEUERN_LEUCHTE','0;0;8;0')):time.sleep(5)
  finally:
   run('LAMP_OFF','STEUERN_LEUCHTE','0;0;0;0')
   run('DIAGNOSE_ENDE','DIAGNOSE_ENDE','')
finally:a.close()
