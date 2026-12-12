#include "Vnative_vs_guard.h"
#include <cstdio>
#include <cstdlib>
int main() {
    Vnative_vs_guard d;
    auto tick = [&]{
        d.clk_50=0; d.eval();
        d.clk_50=1; d.eval();
        return int(d.ack);
    };
    // Two input flops, one initial opcode decode on rising only. The
    // registered response uses the all-ones count from the preceding edge.
    constexpr int cycles=1<<22;
    constexpr int select=1<<20, strobe=1<<17;
    d.gp_out=0; d.core_ack=0;
    for(int i=0;i<10;i++) tick();
    d.gp_out=select|strobe|0x30;
    int high=1;
    while(!tick() && high<=cycles+6) ++high;
    if(high!=cycles+3) {printf("rising wait %d\n",high); return 1;}
    d.gp_out=0;
    for(int i=0;i<10;i++) tick();
    d.gp_out=select|strobe|0x30; d.core_ack=1;
    for(int i=0;i<10;i++) if(!tick()) return 2;
    d.gp_out=select|0x30;
    int low=1;
    while(tick() && low<=cycles+6) ++low;
    if(low!=cycles+2) {printf("falling wait %d\n",low); return 3;}
    d.gp_out=0; d.core_ack=0;
    for(int i=0;i<10;i++) tick();
    d.gp_out=select|strobe|0x70;
    for(int i=0;i<cycles+10;i++) if(tick()) return 4;
    d.core_ack=1;
    if(!tick()) return 5;
    d.gp_out=select|0x70;d.core_ack=0;
    for(int i=0;i<10;i++) if(tick()) return 6;
    d.gp_out=select|strobe|0x30;
    for(int i=0;i<cycles+10;i++) if(tick()) return 7;
    printf("PASS guard, 50 MHz edges rising=%d falling=%d, no synthetic ACK on DATA or its 0x30 payload\n",high,low);
}
