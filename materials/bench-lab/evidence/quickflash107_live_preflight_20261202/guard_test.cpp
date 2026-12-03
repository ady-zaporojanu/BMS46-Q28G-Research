#include "proxy.cpp"
#include <cassert>
int main() {
 unsigned char p[]={0x12,4,0,0x16};
 for(int cmd=0;cmd<256;++cmd){p[2]=cmd;p[3]=p[0]^p[1]^p[2];assert(allowed(p,4)==(cmd==0||cmd==0x0D));}
 unsigned char v[]={0x12,9,6,0,3,0xFD,0x60,13,0x8E};assert(allowed(v,9));
 for(int cmd=0;cmd<256;++cmd){v[2]=cmd;v[8]=0;for(int i=0;i<8;++i)v[8]^=v[i];assert(allowed(v,9)==(cmd==6));}
 unsigned char auth[]={0x12,8,0x90,0x42,0x4D,0x57,0x18,0xCA};assert(!allowed(auth,8));
 unsigned char probe[]={0x12,9,7,15,0,0,0,0,0x13};assert(!allowed(probe,9));
 puts("PASS 515 identity-only guard checks; no device accessed");
}
