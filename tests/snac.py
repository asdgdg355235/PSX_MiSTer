"""Measure encoder lag before verifying the GunCon tap at asynchronous phases."""
from pathlib import Path as P
import os, subprocess as sp
o=P(os.environ['OUT'])
def signals(kind):
    return [line.split()[2] for line in (o/(kind+'.samples')).read_text().splitlines()]
a,b=signals('stock'),signals('on')
for yc in (False,True):
    samples=[i for i in range(64,len(a)) if (i+32)%311>12 and (i+32)%512>30 and ((i+32)%4096>=3072)==yc]
    for shift in (0,4):
        mismatches=sum(a[i-shift]!=b[i] for i in samples)
        edges=sum(a[i-shift]!=a[i-shift-1] for i in samples)
        print('YC',yc,'shift',shift,'clocks',len(samples),'samples',edges,'edges',mismatches,'mismatches')
        assert (mismatches==0)==(shift==(0 if yc else 4))
s=P('PSX.sv').read_text()
tap=s[s.index('// GunCon samples'):s.index('wire MCtransfer;')]
block=s[s.index('if ((pad1ID =='):s.index("\n\tend\n\telse begin",s.index('if ((pad1ID =='))]
tb=r'''
`timescale 1ps/1ps
module sync_check;
reg CLK_VIDEO=0,clk_1x=0,VGA_HS=0,VGA_VS=0,COMPONENT_YC=0;
reg [7:0] pad1ID='h63,pad2ID=0;
reg [6:0] USER_OUT;
reg irq10Snac,USER_IN6_2=0;
integer half=9312, i, n=0;
always #(half) CLK_VIDEO=~CLK_VIDEO;
initial begin #713;forever #14763 clk_1x=~clk_1x;end
@TAP@
always @(posedge clk_1x) begin
  @BLOCK@
end
reg [3:0] history;
reg last,expected;
always @(posedge CLK_VIDEO) history<={history[2:0],VGA_HS^VGA_VS};
always @(posedge clk_1x) begin
    expected=~last;
    last=(COMPONENT_YC || !DELAYED)?VGA_HS^VGA_VS:history[3];
    #2;
    if(i>16 && pad1ID=='h63) begin
      if(USER_OUT[6]!==expected || irq10Snac!==0)$fatal;
      n=n+1;
    end
end
initial begin
  for(i=0;i<80000;i=i+1) begin
    @(negedge CLK_VIDEO);
    half=i<40000?9312:9398; COMPONENT_YC=i[13];
    VGA_HS=(i%97)<10;VGA_VS=(i%1789)<171;
  end
  @(negedge clk_1x);pad1ID='h31;
  repeat(5) @(negedge clk_1x);
  if(USER_OUT[6]!==1 || irq10Snac!==1)$fatal;
  $display("PASS %d GunCon samples, Justifier IRQ, delayed=%d",n,DELAYED);$finish;
end
endmodule
'''.replace('@TAP@',tap).replace('@BLOCK@',block)
for enabled in (0,1):
    path=o/f'snac{enabled}.sv'
    path.write_text(tb.replace('DELAYED',str(enabled)))
    sp.run(['iverilog','-g2012',*(['-DPSX_COMPONENT_ACTIVE'] if enabled else []),'-o',o/'sync',path],check=True)
    sp.run(['vvp',o/'sync'],check=True)
