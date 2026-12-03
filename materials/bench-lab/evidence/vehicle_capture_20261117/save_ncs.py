from pathlib import Path
from datetime import datetime
import sys, shutil, json, hashlib
from collect import ROOT

module,variant=sys.argv[1:3]
dest=ROOT/'ncs'/module
dest.mkdir(parents=True,exist_ok=True)
rows=[]
for name in ['FSW_PSW.TRC','NETTODAT.TRC','SYSDATEN.TRC','ASW.TRC','ASW1.TRC','ASW2.TRC','ABLAUF.TRC']:
    p=Path(r'C:\NCSEXPER\WORK')/name
    if not p.exists(): continue
    q=dest/name
    if q.exists(): raise RuntimeError('Refusing to overwrite '+str(q))
    shutil.copy2(p,q)
    rows.append({'name':name,'mtime':datetime.fromtimestamp(p.stat().st_mtime).isoformat(),'size':p.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()})
(dest/'manifest.json').write_text(json.dumps({'module':module,'variant':variant,'observed_job':'CODIERDATEN_LESEN','observed_result':'Coding ended','files':rows,'note':'Auxiliary traces can be stale; use individual mtimes. FSW_PSW/NETTODAT captured immediately after this module read.'},indent=2),encoding='utf-8')
print(module,variant,rows[:2])
