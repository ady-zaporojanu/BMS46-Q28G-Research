"""Prepare an identity-only physical transport capture. Does not access hardware."""
from pathlib import Path
import shutil,hashlib
root=Path(__file__).resolve().parent
previous=root.parent/'quickflash_partial_write_20261202'
source=(root.parent/'quickflash106/proxy.cpp').read_text()
start=source.index('static bool allowed(');end=source.index('extern "C" BOOL WINAPI DllMain',start)
source=source[:start]+'''static bool allowed(const unsigned char* p,DWORD n) {
 if(!p||n<4||p[0]!=0x12||p[1]!=n)return false;
 unsigned char x=0;for(DWORD i=0;i<n;++i)x^=p[i];if(x)return false;
 if(n==4&&(p[2]==0||p[2]==0x0D))return true;
 const unsigned char vin[]={0x12,9,6,0,3,0xFD,0x60,13,0x8E};
 return n==9&&!memcmp(p,vin,9);
}
'''+source[end:]
# This preflight cannot authenticate, erase, program or read calibration.
(root/'proxy.cpp').write_text(source)
shutil.copy2(root.parent/'quickflash106/proxy.def',root/'proxy.def')
for name in ['BMS46 Quickflash.exe','Quickflash.Runtime.dll','ExceptionObserver.dll','BMS46 Quickflash.exe.config']:
    shutil.copy2(previous/'run07'/name,root/name)
assert hashlib.sha256((root/'BMS46 Quickflash.exe').read_bytes()).hexdigest()=='c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb'
print('Prepared identity-only preflight; no hardware accessed.')
