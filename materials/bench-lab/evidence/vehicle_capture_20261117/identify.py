from collect import Api,save
from datetime import datetime

api=Api()
try:
    for ecu in ['ZKE5','BMS46DS1','KOMBI46','LSZ','EWS3','MRS3','IHKA46','ASCMK20','SHD46','SZM46']:
        r=api.run(ecu,'IDENT')
        save('live/'+datetime.now().strftime('%H%M%S_%f')+'_'+ecu+'_IDENT.json',r)
        print(ecu,r['state'],r['error'],[{k:v['value'] for k,v in row.items() if k.startswith('ID_') or 'STATUS' in k} for row in r['sets'][1:]],flush=True)
finally: api.close()
