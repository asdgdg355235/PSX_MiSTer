"""Use actual effective options, video PLL writes and FF logic in each variant."""
from pathlib import Path as P
import subprocess as sp,os
out=P(os.environ['OUT'])
s=P('PSX.sv').read_text()
def cut(a,b):return s[s.index(a):s.index(b,s.index(a))]
logic=cut('// Ignore saved HDMI options','assign ADC_BUS')+cut('assign FB_BASE','assign FB_FORCE_BLANK')+cut('`ifndef MISTER_ANALOG_ONLY\nwire FFrequest','wire reset_or')
assert 'assign VGA_F1   =  fb_mode ?' in s and '.videoout_on     (~fb_mode)' in s
assert '.syncInterlace(sync_hdmi)' in s and '.interlaced480pHack(force_480p)' in s
assert '.ditherOff(status[22])' in s and '.dither24(status[73])' in s
tb="""`timescale 1ns/1ps
module settings;
reg [127:0] status=0;
reg [31:0] joy=0;
reg video_fbmode=0,video_fb24=0;
reg isPal=0,CLK_50M=0,clk_1x=0,cfg_waitrequest=0;
wire HDMI_FREEZE,HDMI_BOB_DEINT,VGA_DISABLE,FB_EN,COMPONENT_NATIVE,COMPONENT_BLANK;
wire [4:0] FB_FORMAT;
wire [31:0] FB_BASE;
wire [11:0] FB_WIDTH,FB_HEIGHT;
wire [13:0] FB_STRIDE;
wire [9:0] DisplayOffsetX=0;
wire [8:0] DisplayOffsetY=0;
wire [11:0] DisplayWidth=256,DisplayHeight=240;
wire [3:0] frameindex=0;
reg cfg_write=0;
reg [5:0] cfg_address;
reg [31:0] cfg_data;
reg FB_LL=0,DIRECT_VIDEO=0;
always #10 CLK_50M=~CLK_50M;
always #14.763 clk_1x=~clk_1x;
@LOGIC@
integer i,n=0;
always @(negedge CLK_50M) if(cfg_write) begin
`ifdef MISTER_ANALOG_ONLY
 `ifdef PSX_COMPONENT_ACTIVE
 if(COMPONENT_BLANK!==1)$fatal;
 `endif
 case(n%4)
  0:if(cfg_address!==0 || cfg_data!==0)$fatal;
  1:if(cfg_address!==5 || cfg_data!==1028)$fatal;
  2:if(cfg_address!==7 || cfg_data!==(isPal?32'd2201376898:32'd2537930535))$fatal;
  3:if(cfg_address!==2 || cfg_data!==0)$fatal;
 endcase
 n=n+1;
`endif
end
initial begin
 for(i=0;i<1024;i=i+1)begin
  {joy[17],video_fbmode,video_fb24,FB_LL,status[14],status[10],status[11],status[89],status[60],status[41]}=i;
  #3;
`ifdef MISTER_ANALOG_ONLY
  if({VGA_DISABLE,FFrequest,fast_forward,ff_latch,FB_EN,fb_mode,fb_color,vram_view,force_480p,sync_hdmi,HDMI_BOB_DEINT,display_24}!==0)$fatal;
`else
  if(FB_EN!==(status[14]|video_fbmode) || FFrequest!==(joy[17]&!FB_LL) || display_24!==(status[10]|video_fb24)
      || {vram_view,force_480p,sync_hdmi,HDMI_BOB_DEINT}!=={status[11],status[89],status[60],status[41]})$fatal;
`endif
 end
`ifdef MISTER_ANALOG_ONLY
 for(i=0;i<16;i=i+1) begin
    @(negedge CLK_50M);#1;isPal=!isPal;
    repeat(5) @(negedge CLK_50M);#1;cfg_waitrequest=1;
    repeat(4) @(negedge CLK_50M);#1;cfg_waitrequest=0;
    repeat(24) @(negedge CLK_50M);
    if(n!=4*(i+1))$fatal;
 `ifdef PSX_COMPONENT_ACTIVE
    if(COMPONENT_BLANK!==0 || COMPONENT_NATIVE!==1)$fatal;
 `endif
 end
`endif
 $display("PASS 1024 saved/display combinations, %d PLL writes",n);$finish;
end
endmodule
""".replace('@LOGIC@',logic)
(out/'settings.sv').write_text(tb)
for opts in ([],['-DMISTER_ANALOG_ONLY'],['-DMISTER_ANALOG_ONLY','-DPSX_COMPONENT_ACTIVE']):
    sp.run(['iverilog','-g2012',*opts,'-o',out/'settings',out/'settings.sv'],check=True)
    sp.run(['vvp',out/'settings'],check=True)
