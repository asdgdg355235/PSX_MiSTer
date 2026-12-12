#include "Vsound.h"
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
int main(int argc,char** argv){
    const bool analog=std::atoi(argv[1]);
    for(int rate=0;rate<2;rate++){
        Vsound d;
        uint64_t digest=1469598103934665603ULL;
        int prev=0, last=-1, words=0, bits=0, active=0, data=0, lr=1;
        int left=0,right=0;
        uint32_t s=0x53435041;
        for(int t=0;t<5500000;t++){
            d.audio_96k=rate; d.reset=t<64;
            if(!(t%512)){s=s*1664525u+1013904223u; d.audio_l=s; d.audio_r=s>>16;}
            d.mcp_en=(t>>15)&1; d.SW=2+((t>>16)&1);
            d.audio_mix=(t>>17)&3; d.vol_att=(t>>14)%8;
            d.clk_audio=0;d.eval();
            int pl=d.l,pr=d.r;
            d.clk_audio=1;d.eval();
            int expected=(d.mcp_en||(d.SW&1))?d.serial:d.dac;
            assert(d.pins==expected && d.usb==d.serial);
            assert(d.hdmi==(analog?0:(8|d.serial)));
            if(!d.reset && !(prev&4) && (d.serial&4)){
                if(last!=-1) assert(t-last==(16>>rate));
                last=t;
                data=((data<<1)|(d.serial&1))&65535;
                bits++;
                if(lr!=((d.serial>>1)&1)){
                    if(words>1){
                        assert(bits==16 && data==(lr?right:left));
                        if(data)active++;
                    }
                    if(lr){left=pl;right=pr;}
                    lr^=1;bits=0;words++;
                }
            }
            prev=d.serial;
            digest=(digest^((uint64_t(d.l)<<32)|(uint64_t(d.r)<<16)|(d.serial<<9)|(d.dac<<6)|(d.pins<<3)|d.usb))*1099511628211ULL;
        }
        assert(active>500);
        printf("PASS %d kHz cycles 5500000 words %d nonzero %d digest %016llx\n",48<<rate,words,active,(unsigned long long)digest);
    }
}
