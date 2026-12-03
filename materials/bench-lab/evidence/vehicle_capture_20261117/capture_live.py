from collect import Api,ROOT,save
from plan import PLAN
from datetime import datetime
import json

api=Api()
summary=[]
try:
    for ecu,entries in PLAN.items():
        for job,args in entries:
            r=api.run(ecu,job,args)
            path=save('live/'+datetime.now().strftime('%H%M%S_%f')+'_'+ecu+'_'+job+'.json',r)
            row={'ecu':ecu,'job':job,'args':args,'state':r['state'],'error':r['error'],'file':str(path),'sets':len(r['sets'])}
            summary.append(row)
            print(json.dumps(row),flush=True)
            save('capture_summary.json',summary)
            if r['state']!=1:
                print('Stopping remaining jobs for module after error.',flush=True)
                break
finally: api.close()
