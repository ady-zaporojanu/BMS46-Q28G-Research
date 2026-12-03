
import sys,json
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1])
jobs=['IDENT','STATUS_IO_LESEN','STATUS_ANALOG_LESEN','STATUS_TANKINHALT_LESEN','STATUS_AUSSENTEMP_LESEN','STATUS_CAN_MOTORDREHZAHL_LESEN','STATUS_CAN_KUEHLMITTELTEMP_LESEN','STATUS_CAN_GETRIEBEINFO_LESEN','STATUS_CAN_EINSPRITZMENGE_LESEN','STATUS_CAN_SIGNALE_LESEN','STATUS_TOENS_IO','STATUS_TOENS_SG','DIAGNOSE_ENDE']
plan.PLAN={'KOMBI46':[(j,'') for j in jobs]}
a=collect.Api(metadata=False)
try:
 for job in jobs:
  r=a.run('KOMBI46',job,'');collect.save('live/'+job+'.json',r)
  print(job,json.dumps({'state':r['state'],'error':r['error'],'sets':r['sets'][1:]},ensure_ascii=False),flush=True)
  if r['state']!=1 or not r['error'].startswith('0:'):break
finally:a.close()
