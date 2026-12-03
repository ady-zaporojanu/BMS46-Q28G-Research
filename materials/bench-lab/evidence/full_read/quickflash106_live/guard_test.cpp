#include "proxy.cpp"
#include <cassert>
int main(){
 for(auto& b:fullPlan){unsigned char p[]={0x12,9,6,0,(unsigned char)(b[0]>>16),(unsigned char)(b[0]>>8),(unsigned char)b[0],(unsigned char)b[1],0};for(int i=0;i<8;i++)p[8]^=p[i];assert(allowed(p,9));p[8]^=1;assert(!allowed(p,9));}
 for(int command=0;command<256;command++){unsigned char p[]={0x12,4,(unsigned char)command,(unsigned char)(0x16^command)};assert(allowed(p,4)==(command==0 || command==13));}
 for(unsigned a: {0x4000,0x7FFF,0x1335E,0x37562,0x40000,0xFFFFFF}){unsigned char p[]={0x12,9,6,0,(unsigned char)(a>>16),(unsigned char)(a>>8),(unsigned char)a,96,0};for(int i=0;i<8;i++)p[8]^=p[i];assert(!allowed(p,9));}
 puts("Full proxy guard checks passed: captured requests, corrupt XOR, command denylist, excluded regions.");return 0;
}
