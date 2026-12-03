
import sys,json,time
from pathlib import Path
sys.path.insert(0,'D:/BMW Lab/evidence/vehicle_capture_20261117')
import collect,plan
collect.ROOT=Path(sys.argv[1]);(collect.ROOT/'traces').mkdir()
plan.PLAN={'KOMBI46':[('STATUS_IO_LESEN',''),('DIAGNOSE_ENDE','')]}
a=collect.Api(metadata=False)
try:
 for i in range(20):
  r=a.run('KOMBI46','STATUS_IO_LESEN','');collect.save('samples/'+str(i).zfill(2)+'.json',r)
  states={k:v['value'] for s in r['sets'] for k,v in s.items() if 'TASTE' in k or k=='JOB_STATUS'}
  print(i,r['error'],json.dumps(states),flush=True)
  if r['state']!=1:
   end=a.run('KOMBI46','DIAGNOSE_ENDE','');collect.save('recovery_'+str(i)+'.json',end)
   if end['state']!=1:break
  time.sleep(.7)
finally:
 r=a.run('KOMBI46','DIAGNOSE_ENDE','');collect.save('DIAGNOSE_ENDE.json',r)
 a.close()
