#include "Vdisplay.h"
#include <cstdio>
#include <cstdlib>
#include <cassert>
int main(){
 Vdisplay d;
 d.reset=1; d.clk=d.mem=d.sys=0;
 for(unsigned i=0;i<768;i++){
  d.ctrl=(1<<18)|(i<<8)|((i^(0xa5+17*(i>>8)))&255);
  d.sys=0;d.eval();d.sys=1;d.eval();
 }
 d.ctrl=1<<19;
 const int divs[]={10,8,7,5,4},widths[]={256,320,368,512,640},modes[]={0,1,0,2,3};
 unsigned prev=0,st=0; int sysphase=0,memphase=0; long total=0;
 for(int pal=0;pal<=1;pal++)for(int f=0;f<=1;f++)for(int m=0;m<5;m++){
  d.pal=pal;d.inter=f;d.wide=m==2;d.mode=modes[m];d.depth=(m+pal+f)%2;
  d.dither=m==0||m==2;d.hcrop=m==2;d.vcrop=m%3;d.fix=m%2;d.render=m==3;d.rotate=m==1&&!f&&pal;
  int pixels=0,active=0,vs=0,hs=0,changes=0,reads=0,min=100,interval=0;
  for(int i=0;i<2210001;i++){
   d.reset=(total==0&&i<100);
   d.ctrl=(i&0x40000)?0:(1<<19);
   d.overlay=(i%19317)<75;
   d.clk=0;d.eval();
   auto h=d.hs,v=d.vs,field=d.field,ce=d.ce; unsigned next=d.cap;
   for(int j=0;j<2;j++){
    sysphase+=33868800;
    if(sysphase>=(pal?53203425:53693175)){sysphase-=(pal?53203425:53693175);d.sys=!d.sys;}
    const int frequency=pal?53203425:53693175;
    memphase+=67737600;
    while(memphase>=frequency){memphase-=frequency;d.mem=!d.mem;d.eval();}
    if(!j){d.clk=1;d.eval();}
   }
   if(i>200){
    if(d.legacy!=d.goldout){printf("legacy mismatch %d %x %x\n",i,d.legacy,d.goldout);return 1;}
    hs+=!h&&d.hs;vs+=!v&&d.vs;changes+=field!=d.field;reads+=d.fetch;
    if(ce){
     if(interval<min&&pixels)min=interval;
     if(interval<divs[m]&&pixels)return 2;
     pixels++;active+=((d.legacy>>25)&1);
     unsigned color=prev^(d.ctrl?0xa5b6c7:0);
     if(d.raw!=prev || (d.legacy&0xffffff)!=color){
      printf("gamma mismatch i=%d prev=%06x raw=%06x legacy=%06x exp=%06x\n",i,prev,d.raw,d.legacy&0xffffff,color);return 3;
     }
    } else if(d.raw!=st) return 4;
   }
   if(ce){prev=next;interval=0;} interval++;st=d.raw;
  }
  printf("PAL %d interlace %d width %d minCE %d HS %d VS %d field changes %d fetch samples %d pixels %d active %d depth24 %d dither %d\n",pal,f,d.width,min,hs,vs,changes,reads,pixels,active,d.depth,d.dither);fflush(stdout);
  if(d.width!=widths[m]||min!=divs[m]||hs<600||vs<2||(f&&!changes)||reads<100||active<1000)return 5;
  total+=pixels;
 }
 printf("PASS %ld pixel enables, 20 modes, zero raw or legacy differences\n",total);
}
