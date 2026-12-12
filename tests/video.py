"""Join GHDL synthesis of native PSX video to both actual PSX aspect/gamma stages."""
import os, re, subprocess as sp
from pathlib import Path as P
out=P(os.environ['OUT'])/'mixed'
out.mkdir(exist_ok=True)
def run(*cmd):sp.run(cmd,cwd=out,check=True)
root=P.cwd()
script=(root/'tests/gpu.sh').read_text().split('# Model an asserted')[0].replace('OUT/raster','OUT/mixed')
sp.run(['bash','-c',script],check=True)
run('ghdl','-a','--std=08','-frelaxed','--work=mem',root/'rtl/SyncRam.vhd')
run('ghdl','-a','--std=08','model.vhd',root/'rtl/pGPU.vhd',root/'rtl/gpu_dither.vhd',root/'rtl/gpu_videoout_async.vhd')
with (out/'gpu.v').open('w') as f:
    sp.run(['ghdl','synth','--std=08','--out=verilog','gpu_videoout_async'],cwd=out,stdout=f,check=True)
body=''
for name,tree in [('gold',P(os.environ['STOCK'])),('newlane',root)]:
    s=(tree/'PSX.sv').read_text()
    src=s[s.index('typedef struct {',s.index('assign CLK_VIDEO')):s.index('wire [1:0] ar =',s.index('assign CLK_VIDEO'))]
    src+=s[s.index('localparam reg [23:0] aspect_ratio_lut_ntsc'):s.index('////////////////////////////  CODES')]
    src=src.replace('gamma_corr gamma(',name+'_gamma gamma(')
    if name=='gold':
        body+=(tree/'sys/gamma_corr.sv').read_text().split('module gamma_fast')[0].replace('module gamma_corr','module gold_gamma')
        src+='assign COMPONENT_RGB=0;\n'
    else:
        body+=(tree/'sys/gamma_corr.sv').read_text().split('module gamma_fast')[0].replace('module gamma_corr','module newlane_gamma')
        src+='assign VGA_DISABLE=0;\n'
    body+=f'''module {name}(input CLK_VIDEO,ce_pix,hs,vs,hbl,vbl,video_interlace,video_isPal,
      input [7:0] r,g,b,input [2:0] video_hResMode,input [20:0] controls,input [127:0] status,
      output [23:0] COMPONENT_RGB,output [27:0] legacy,output [23:0] captured);
      wire [21:0] gamma_bus;
      assign gamma_bus[20:0]=controls;
      wire CE_PIXEL,VGA_HS,VGA_VS,VGA_DE,VGA_F1;
      wire [1:0] VGA_SL;
      wire [7:0] VGA_R,VGA_G,VGA_B;
      logic VGA_DISABLE;
      wire fast_forward=0, hack_480p=0,fb_mode=0;
      {src}
      assign legacy={{VGA_HS,VGA_VS,VGA_DE,VGA_F1,VGA_R,VGA_G,VGA_B}};
      assign captured={{video_aspect.red,video_aspect.green,video_aspect.blue}};
    endmodule
    '''
body+='''
module display(input clk,sys,mem,reset,pal,inter,wide,depth,dither,render,rotate,hcrop,fix,overlay,
    input [1:0] mode,vcrop,input [19:0] ctrl,
    output [10:0] width,output ce,hs,vs,field,fetch,output [27:0] legacy,goldout,output [23:0] raw,cap);
    wire [10:0] addr;
    reg [15:0] p,q;
    always @(posedge clk) begin p<=(addr*37)^16'h7c1f; q<=(addr*67)^16'h1c56; end
    wire [7:0] r,g,b;
    wire hb,vb,region;
    wire [2:0] hr;
    gpu_videoout_async gpu(.clk1x(sys),.clk2x(mem),.clkvid(clk),.ce_1x(1'b1),.reset_1x(reset),
      .softReset_1x(1'b0),.savestate_pause_1x(1'b0),.system_paused_1x(1'b0),
      .videoout_settings_1x_GPUSTAT_VerRes(inter),.videoout_settings_1x_GPUSTAT_PalVideoMode(pal),
      .videoout_settings_1x_GPUSTAT_VertInterlace(inter),.videoout_settings_1x_GPUSTAT_HorRes2(wide),
      .videoout_settings_1x_GPUSTAT_HorRes1(mode),.videoout_settings_1x_GPUSTAT_ColorDepth24(depth),
      .videoout_settings_1x_GPUSTAT_DisplayDisable(1'b0),.videoout_settings_1x_vramRange(0),
      .videoout_settings_1x_hDisplayRange(24'hc00200),.videoout_settings_1x_vDisplayRange(20'h40010),
      .videoout_settings_1x_pal60(0),.videoout_settings_1x_syncInterlace(0),
      .videoout_settings_1x_rotate180(rotate),.videoout_settings_1x_fixedVBlank(0),
      .videoout_settings_1x_vCrop(vcrop),.videoout_settings_1x_hCrop(hcrop),
      .videoout_settings_1x_dither24(dither),.videoout_settings_1x_render24(render),
      .videoout_pixelRead(p),.videoout_pixelRead2(q),.overlay_data(24'hffa033),.overlay_ena(overlay),
      .videoout_ss_in_interlacedDisplayField(0),.videoout_ss_in_nextHCount(512),.videoout_ss_in_vpos(0),
      .videoout_ss_in_vdisp(0),.videoout_ss_in_inVsync(1),.videoout_ss_in_activeLineLSB(0),
      .videoout_ss_in_GPUSTAT_InterlaceField(0),.videoout_ss_in_GPUSTAT_DrawingOddline(0),
      .videoout_request_2x_fetch(fetch),.videoout_readAddr(addr),.videoout_out_ce(ce),
      .videoout_out_r(r),.videoout_out_g(g),.videoout_out_b(b),.videoout_out_DisplayWidth(width),
      .videoout_out_hResMode(hr),.videoout_out_isPal(region),.videoout_out_interlace(field),
      .videoout_out_hsync(hs),.videoout_out_vsync(vs),.videoout_out_hblank(hb),.videoout_out_vblank(vb));
    wire [127:0] st={65'd0,fix,62'd0};
    gold a(clk,ce,hs,vs,hb,vb,field,region,r,g,b,hr,{sys,ctrl},st,,goldout,);
    newlane b1(clk,ce,hs,vs,hb,vb,field,region,r,g,b,hr,{sys,ctrl},st,raw,legacy,cap);
endmodule
'''
(out/'display.sv').write_text(body)
run('verilator','--cc','--exe','--build','--top-module','display','--Mdir',out/'obj','-Wno-fatal','-I'+str(root),'-DMISTER_ANALOG_ONLY','-DMISTER_COMPONENT_LUT','gpu.v','display.sv',root/'tests/video.cpp')
run(out/'obj/Vdisplay')
