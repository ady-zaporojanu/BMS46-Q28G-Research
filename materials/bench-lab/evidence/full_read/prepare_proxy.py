"""Build input for the isolated QuickFlash Full capture; never edits installed files."""
from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[2]
target=Path(__file__).parent/'quickflash106_live'
target.mkdir(exist_ok=False)
source=(root/'evidence/quickflash106/control_20261115/proxy.cpp').read_text()
plan=[(int(a,16),int(n)) for a,n in (line.split() for line in (root/'tests/fixtures/q28g_full_plan.txt').read_text().splitlines())]
assert len(plan)==2202 and sum(n for a,n in plan)==211136
array=',\n'.join('{0x%06X,%d}'%(a,n) for a,n in plan)
guard='''static const unsigned fullPlan[][2]={
%s
};
static bool allowed(const unsigned char* p,DWORD n){
 if(!p || n<4 || n>9 || p[0]!=0x12 || p[1]!=n)return false;
 unsigned char x=0;for(DWORD i=0;i<n;i++)x^=p[i];if(x)return false;
 if(n==4 && (p[2]==0 || p[2]==0x0D))return true;
 if(n==9 && p[2]==6 && p[3]==0){
  unsigned a=(p[4]<<16)|(p[5]<<8)|p[6];
  if(a==0x3FD60 && p[7]==13)return true;
  for(auto& b:fullPlan)if(a==b[0] && p[7]==b[1])return true;
 }
 return false;
}
'''%array
start=source.index('static bool allowed(')
end=source.index('extern "C" BOOL WINAPI DllMain',start)
source=source[:start]+guard+source[end:]
source=source.replace('"DEMO0001"','"DEMO0002"')
start=source.index('extern "C" __declspec(dllexport) S WINAPI FT_Open(int')
end=source.index('\n',start)
source=source[:start]+'''extern "C" __declspec(dllexport) S WINAPI FT_Open(int,H*){log("BLOCKED index open; serial selection required");return 17;}'''+source[end:]
(target/'proxy.cpp').write_text(source)
for name in ['BMS46 Quickflash.exe','Quickflash.Runtime.dll','proxy.def']:
 shutil.copy2(root/'evidence/quickflash106/control_20261115'/name,target/name)
(target/'guard_test.cpp').write_text('''#include "proxy.cpp"
#include <cassert>
int main(){
 for(auto& b:fullPlan){unsigned char p[]={0x12,9,6,0,(unsigned char)(b[0]>>16),(unsigned char)(b[0]>>8),(unsigned char)b[0],(unsigned char)b[1],0};for(int i=0;i<8;i++)p[8]^=p[i];assert(allowed(p,9));p[8]^=1;assert(!allowed(p,9));}
 for(int command=0;command<256;command++){unsigned char p[]={0x12,4,(unsigned char)command,(unsigned char)(0x16^command)};assert(allowed(p,4)==(command==0 || command==13));}
 for(unsigned a: {0x4000,0x7FFF,0x1335E,0x37562,0x40000,0xFFFFFF}){unsigned char p[]={0x12,9,6,0,(unsigned char)(a>>16),(unsigned char)(a>>8),(unsigned char)a,96,0};for(int i=0;i<8;i++)p[8]^=p[i];assert(!allowed(p,9));}
 puts("Full proxy guard checks passed: captured requests, corrupt XOR, command denylist, excluded regions.");return 0;
}
''')
print(target)
