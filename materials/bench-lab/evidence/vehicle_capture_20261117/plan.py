PLAN = {
 'ZKE5': [('FS_LESEN',''),('COD_LESEN','0'),('COD_LESEN','1'),('C_FG_LESEN',''),('STATUS_ANALOG',''),('STATUS_DIGITAL',''),('STATUS_KEY_MEMORY','')],
 'BMS46DS1': [(j,'') for j in ['FS_LESEN','AIF_LESEN','STATUS_UBATT','STATUS_KL15_SPANNUNG','STATUS_MOTORDREHZAHL','STATUS_MOTORTEMPERATUR','STATUS_AN_LUFTTEMPERATUR','STATUS_LS_VKAT_SIGNAL_1','STATUS_LS_NKAT_SIGNAL_1','STATUS_LAMBDA_INTEGRATOR_1','STATUS_LAMBDA_MUL_1','STATUS_LAMBDA_ADD_1','STATUS_LMM_MASSE','STATUS_EINSPRITZZEIT','STATUS_DKP_WINKEL','STATUS_LL_ADAPTION','STATUS_DK_ADAPTION','STATUS_TE_ADAPTION','STATUS_DIGITAL']],
 'KOMBI46':[(j,'') for j in ['FS_LESEN','CODIERDATEN_LESEN','ZCS_LESEN','AIF_FG_NR_LESEN','AIF_GWSZ_LESEN','AIF_SIA_DATEN_LESEN','KALIBRIERFAKTOR_VERBRAUCH_LESEN','STATUS_ANALOG_LESEN']],
 'LSZ':[('FS_LESEN',''),('CODIERUNG_LESEN_ALLES','0'),('FG_NR_LESEN',''),('SIA_LESEN',''),('STATUS_LESEN','')],
 'EWS3':[(j,'') for j in ['FS_LESEN','FGNR_LESEN','ZCS_LESEN','COD_LESEN']],
 'MRS3':[(j,'') for j in ['FS_LESEN','AUSSTATTUNG_LESEN','HERSTELLERDATEN_LESEN','TYP_LESEN','STATUS_LESEN','VERRIEGELUNG_LESEN']],
 'IHKA46':[(j,'') for j in ['FS_LESEN','CODIERUNG_LESEN','STATUS_ANALOGEINGAENGE','STATUS_REGLERGROESSEN','STATUS_IO']],
 'ASCMK20':[(j,'') for j in ['FS_LESEN','COD_LESEN','STATUS_IO_LESEN','STATUS_SPANNUNGSWERTE_LESEN']],
 'SHD46':[(j,'') for j in ['FS_LESEN','COD_LESEN','STATUS_ANALOG','STATUS_DIGITAL']],
 'SZM46':[(j,'') for j in ['FS_LESEN','CODIERUNG_LESEN','STATUS_IO']],
}

if __name__=='__main__':
    from collect import Api,save
    api=Api(metadata=True)
    try:
        for ecu, entries in PLAN.items():
            for job,arg in entries:
                for meta in ['_JOBCOMMENTS','_ARGUMENTS','_RESULTS']:
                    r=api.run(ecu,meta,job)
                    save('catalog/'+ecu+'/'+job+meta+'.json',r)
                    if meta!='_RESULTS': print(ecu,job,meta,[{k:v['value'] for k,v in row.items()} for row in r['sets'][1:]],flush=True)
    finally: api.close()
