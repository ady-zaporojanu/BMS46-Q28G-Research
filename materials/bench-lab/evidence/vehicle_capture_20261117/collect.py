"""Bounded, read-only EDIABAS capture. No write/reset/actuator jobs exposed."""
import ctypes as C
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parent
BIN = Path(r'C:\EDIABAS\Bin')
ECU = Path(r'C:\EDIABAS\Ecu')
META = {'_JOBS', '_JOBCOMMENTS', '_ARGUMENTS', '_RESULTS', '_VERSIONINFO'}
LIVE = {'IDENT', 'IDENT_FUNKTIONAL', 'FS_LESEN', 'FS_LESEN_DETAIL', 'STATUS_UBATT'}

def save(name, data):
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    return path

def baseline():
    out = ROOT / 'baseline'
    out.mkdir(parents=True, exist_ok=True)
    sources = [Path(r'C:\NCSEXPER\WORK'), Path(r'D:\BMW Lab\evidence\gm5_0000002_20261117_152755')]
    records = []
    for folder in sources:
        for p in folder.iterdir():
            if p.is_file():
                target = out / folder.name / p.name
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists(): shutil.copy2(p, target)
                records.append({'source':str(p), 'copy':str(target), 'mtime':dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(), 'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    for p in [BIN/'EDIABAS.INI', BIN/'obd.ini', Path(r'C:\NCSEXPER\BIN\NCSEXPER.INI')]:
        target = out / p.name
        if not target.exists(): shutil.copy2(p,target)
    save('baseline_manifest.json',records)
    print('Baseline saved:',len(records),'files',flush=True)

class Api:
    def __init__(self, metadata=False):
        os.environ['PATH'] = str(BIN) + os.pathsep + os.environ['PATH']
        self.dll_dir = os.add_dll_directory(str(BIN))
        self.dll = C.WinDLL(str(BIN/'api64.dll'))
        self.h = C.c_uint(0)
        u=C.c_uint; w=C.c_ushort; p=C.c_char_p; v=C.c_void_p
        signatures = {
            'Init':([C.POINTER(u)],C.c_int), 'End':([u],None),
            'SetConfig':([u,p,p],C.c_int), 'GetConfig':([u,p,v],C.c_int),
            'Job':([u,p,p,p,p],None), 'State':([u],C.c_int), 'Break':([u],None),
            'ErrorCode':([u],C.c_int), 'ErrorText':([u,v,C.c_int],None),
            'ResultSets':([u,C.POINTER(w)],C.c_int),
            'ResultNumber':([u,C.POINTER(w),w],C.c_int),
            'ResultName':([u,v,w,w],C.c_int),
            'ResultFormat':([u,C.POINTER(C.c_int),p,w],C.c_int),
            'ResultText':([u,v,p,w,p],C.c_int),
            'ResultBinaryExt':([u,v,C.POINTER(C.c_uint32),C.c_uint32,p,w],C.c_int),
            'ResultReal':([u,C.POINTER(C.c_double),p,w],C.c_int),
        }
        for n,(args,restype) in signatures.items():
            f=getattr(self.dll,'__api'+n); f.argtypes=args; f.restype=restype; setattr(self,n,f)
        if not self.Init(C.byref(self.h)):
            raise RuntimeError('EDIABAS apiInit failed: '+self.error())
        self.metadata=metadata
        for key,value in {'EcuPath':str(ECU),'Simulation':'1' if metadata else '0','TracePath':str(ROOT/'traces'),'TraceSize':'16384','ApiTrace':'7','IfhTrace':'3'}.items():
            if not self.SetConfig(self.h,key.encode(),value.encode()): raise RuntimeError('Config failed: '+key)
        config={}
        for key in ['Interface','Simulation','EcuPath','TracePath','ApiTrace','IfhTrace']:
            b=C.create_string_buffer(2048); self.GetConfig(self.h,key.encode(),b); config[key]=b.value.decode('cp1252',errors='replace')
        if config['Simulation'] != ('1' if metadata else '0'): raise RuntimeError('Simulation state mismatch')
        self.config=config

    def error(self):
        b=C.create_string_buffer(2048); self.ErrorText(self.h,b,len(b))
        return str(self.ErrorCode(self.h))+': '+b.value.decode('cp1252',errors='replace')

    def run(self,ecu,job,args=''):
        from plan import PLAN
        if self.metadata:
            allowed=job in META
        else:
            allowed=(job=='IDENT' and args=='') or ((job,args) in PLAN.get(ecu,[]))
        if not allowed: raise ValueError('Not allowlisted: '+ecu+'/'+job+'/'+args)
        started=time.monotonic()
        self.Job(self.h,ecu.encode(),job.encode(),args.encode(),b'')
        state=self.State(self.h)
        while state==0:
            if time.monotonic()-started>20:
                self.Break(self.h); raise TimeoutError('Job timed out: '+ecu+'/'+job)
            time.sleep(.025); state=self.State(self.h)
        error=self.error()
        count=C.c_ushort(); self.ResultSets(self.h,C.byref(count))
        sets=[]
        for s in range(count.value+1):
            n=C.c_ushort(); self.ResultNumber(self.h,C.byref(n),s)
            row={}
            for i in range(1,n.value+1):
                name=C.create_string_buffer(256)
                if not self.ResultName(self.h,name,i,s): continue
                fmt=C.c_int(); self.ResultFormat(self.h,C.byref(fmt),name.value,s)
                if fmt.value==7:
                    buf=C.create_string_buffer(65536); length=C.c_uint32()
                    ok=self.ResultBinaryExt(self.h,buf,C.byref(length),len(buf),name.value,s)
                    value=buf.raw[:length.value].hex() if ok else None
                elif fmt.value==8:
                    num=C.c_double(); ok=self.ResultReal(self.h,C.byref(num),name.value,s); value=num.value if ok else None
                else:
                    buf=C.create_string_buffer(65536); ok=self.ResultText(self.h,buf,name.value,s,b'')
                    value=buf.value.decode('cp1252',errors='replace') if ok else None
                row[name.value.decode('cp1252',errors='replace')]={'type':fmt.value,'value':value}
            sets.append(row)
        return {'time':dt.datetime.now().isoformat(),'ecu':ecu,'job':job,'arguments':args,'state':state,'error':error,'duration_s':round(time.monotonic()-started,3),'config':self.config,'sets':sets}

    def close(self): self.End(self.h)

def main():
    (ROOT/'traces').mkdir(parents=True,exist_ok=True)
    if sys.argv[1]=='baseline': baseline(); return
    mode,ecu,job=sys.argv[1:4]
    args=sys.argv[4] if len(sys.argv)>4 else ''
    api=Api(metadata=mode=='meta')
    try:
        result=api.run(ecu,job,args)
        filename=dt.datetime.now().strftime('%H%M%S_%f')+'_'+ecu+'_'+job+'.json'
        path=save(('metadata' if mode=='meta' else 'live')+'/'+filename,result)
        print('Saved:',path)
        print(json.dumps(result,ensure_ascii=False))
    finally: api.close()

if __name__=='__main__': main()
