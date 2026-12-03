from collect import Api, ROOT, save
import sys

modules=sys.argv[1:] or ['ZKE5','BMS46DS0','BMS46DS1','KOMBI46','LSZ','EWS3','MRS2','MRS3','IHKA46','IHKR46','ASCMK20','ASC5','SHD46','SZM46','C_GM5','C_KMB46','C_LSZ','C_EWS3','C_IHK','C_SHD','C_MRS3']
selected={'IDENT','FS_LESEN','FS_LESEN_DETAIL','COD_LESEN','C_C_LESEN','C_CI_LESEN','C_FG_LESEN','STATUS_ANALOG','STATUS_DIGITAL','STATUS_KEY_MEMORY','HERSTELLDATEN_LESEN','STATUS_LESEN','FGNR_LESEN','ZCS_LESEN','CODIERDATEN_LESEN'}
api=Api(metadata=True)
try:
    for ecu in modules:
        result=api.run(ecu,'_JOBS')
        jobs=[r['JOBNAME']['value'] for r in result['sets'][1:] if 'JOBNAME' in r]
        save('catalog/'+ecu+'/jobs.json',result)
        print(ecu,', '.join(jobs),flush=True)
        for job in jobs:
            if job in selected or (job.startswith('STATUS_') and any(x in job for x in ['BAT','SPANN','ADAPT','MOTOR','ANALOG'])):
                for meta in ['_JOBCOMMENTS','_ARGUMENTS','_RESULTS']:
                    save('catalog/'+ecu+'/'+job+meta+'.json',api.run(ecu,meta,job))
finally: api.close()
