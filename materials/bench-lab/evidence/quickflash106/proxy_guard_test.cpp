#include "proxy.cpp"
#include <cassert>
int main(){
 unsigned char p[]={0x12,9,6,0,0,0x80,0,96,0};
 auto fix=[&](){p[8]=0;for(int i=0;i<8;i++)p[8]^=p[i];};
 int tests=0;
 for(unsigned a=0x8000;a<0x10000;a+=96){p[4]=a>>16;p[5]=a>>8;p[6]=a;p[7]=(0x10000-a<96)?0x10000-a:96;fix();assert(allowed(p,9));tests++;}
 for(int cmd=0;cmd<256;cmd++){p[2]=cmd;p[3]=0;p[4]=0;p[5]=0x80;p[6]=0;p[7]=96;fix();assert(allowed(p,9)==(cmd==6));tests++;}
 p[2]=6;p[3]=1;fix();assert(!allowed(p,9));tests++;
 p[3]=0;p[5]=0x7f;fix();assert(!allowed(p,9));tests++;
 p[5]=0xff;p[6]=0xf0;fix();assert(!allowed(p,9));tests++;
 unsigned char probe[]={0x12,9,7,15,0,0,0,0,0x13};assert(allowed(probe,9));tests++;
 probe[7]=1;probe[8]^=1;assert(!allowed(probe,9));tests++;
 unsigned char probeA2[]={0x12,4,0xA2,0xB4};assert(allowed(probeA2,4));tests++;
 unsigned char auth[]={0x12,8,0x90,0x42,0x4D,0x57,0x18,0xCA};assert(allowed(auth,8));tests++;
 printf("PASS proxy guard %d checks; no hardware accessed\n",tests);return 0;
}
