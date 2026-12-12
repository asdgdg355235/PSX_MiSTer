// Compare every RGB888 code on the compiled RTL against an independent simplex walk.
#include "Vpixels.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>

using Vertex = std::array<int, 3>;
static uint64_t pack(const Vertex &v) {
    return (uint64_t(v[0]) << 24) | (uint64_t(v[1]) << 12) | uint64_t(v[2]);
}

static uint64_t interpolate(const std::vector<Vertex> &cube, unsigned rgb) {
    int pos = 0, weight[3];
    const int stride[] = {289,17,1};
    for (int axis=0; axis<3; ++axis) {
        const unsigned x = (rgb >> (16 - 8*axis)) & 255;
        const unsigned cell = x / 16, width = cell==15 ? 15 : 16;
        pos += cell * stride[axis];
        weight[axis] = ((x % 16) * 256 + width/2) / width;
    }
    std::array<int,3> order={0,1,2};
    std::sort(order.begin(), order.end(), [&](int a, int b){
        return weight[a]==weight[b] ? a<b : weight[a]>weight[b];
    });
    Vertex sum = cube[pos];
    for (int &v : sum) v *= 256;
    for(int axis : order) {
        const Vertex &old = cube[pos];
        pos += stride[axis];
        for(int c=0;c<3;++c) sum[c] += weight[axis]*(cube[pos][c]-old[c]);
    }
    for (int &v : sum) v = (v+128)/256;
    return pack(sum);
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    std::ifstream file(argv[1],std::ios::binary);
    std::vector<unsigned char> bytes((std::istreambuf_iterator<char>(file)),{});
    if(bytes.size()!=29494) return 2;
    std::vector<Vertex> cube(4913);
    Vpixels lut;
    lut.clk=0;
    lut.wr=1;
    for(unsigned n=0; n<cube.size(); ++n) {
        for(int c=0;c<3;++c) {
            const auto i=16+n*6+c*2;
            cube[n][c]=bytes[i] | (bytes[i+1]<<8);
            if(cube[n][c]>4095) return 2;
        }
        lut.wr_r=n/289; lut.wr_g=n/17%17; lut.wr_b=n%17;
        lut.wr_value=pack(cube[n]); lut.wr_clk=0; lut.eval(); lut.wr_clk=1; lut.eval();
    }
    lut.wr=0;
    for(int i=0;i<12;++i){lut.clk=0;lut.eval();lut.clk=1;lut.eval();}
    constexpr unsigned pixels = 1U << 24;
    std::array<uint64_t,7> expected{};
    for(unsigned n=0;n<pixels+6;++n) {
        lut.rgb=n%pixels;
        expected[n%7]=interpolate(cube, lut.rgb);
        if(n<pixels) {
            uint16_t ref[3];
            if(std::fread(ref,sizeof(uint16_t),3,stdin)!=3) return 3;
            if(pack({ref[0],ref[1],ref[2]})!=expected[n%7]) {
                std::fprintf(stderr,"Converter vs simplex mismatch at RGB %06x\n",n);
                return 4;
            }
        }
        lut.clk=0;lut.eval();lut.clk=1;lut.eval();
        if(n>=6) {
            auto c=expected[(n-6)%7];
            unsigned dac=((c>>4)&255)*65536+((c>>28)&255)*256+((c>>16)&255);
            if(lut.pins!=dac) { std::fprintf(stderr,"DAC mismatch RGB %06x %06x vs %06x\n",n-6,lut.pins,dac);return 1; }
        }
        if(n>=6 && lut.component!=expected[(n-6)%7]) {
            std::fprintf(stderr,"RGB %06x RTL %09llx expected %09llx\n",n-6,
                (unsigned long long)lut.component,(unsigned long long)expected[(n-6)%7]);
            return 1;
        }
    }
    std::printf("PASS %s: %u RTL pixels, %u channels, zero converter, 36-bit or DAC mismatches\n",argv[1],pixels,3*pixels);
    return 0;
}
