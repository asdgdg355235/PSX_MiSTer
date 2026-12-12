"""Attach assertions to temporary source copies, never to the FPGA project."""
import subprocess
from pathlib import Path
import sys

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)

def prove(name, source, top, mode='prove'):
    (out/(name+'.sv')).write_text(source)
    (out/(name+'.sby')).write_text(f"""[options]
mode {mode}
depth 2
[engines]
{'abc pdr' if mode=='prove' else 'smtbmc z3'}
[script]
read -formal {name}.sv
prep -top {top} -flatten
[files]
{name}.sv
""")
    subprocess.run(['sby','-f',name+'.sby'],cwd=out,check=True)

# Any number of non-CD frames, arbitrary strobe spacing, CD requests and payloads.
cd = Path('rtl/hps_ext.v').read_text()
# Separate unidirectional bus slices for the AIG backend. Keep both output
# drivers and all command logic. Simulations use the unchanged inout port.
cd = cd.replace("inout      [35:0] EXT_BUS,", "input [35:0] drive,")
cd = cd.replace("assign EXT_BUS[15:0]", "wire [35:0] EXT_BUS; assign EXT_BUS[35:33]=drive[35:33]; assign EXT_BUS[31:16]=drive[31:16]; assign EXT_BUS[15:0]")
cd = cd.replace('endmodule','''
reg first=1, header=1;
always @(posedge clk_sys) begin
    if (first) assume(!io_enable);
    first<=0;
    if (!io_enable) header<=1;
    else if (io_strobe) begin
        if (header) assume(io_din!=16'h34 && io_din!=16'h35);
        header<=0;
    end
    if (!first) begin
        assert(!dout_en);
        assert(io_dout==0);
        if (!$past(first)) assert(heartbeat==$past(heartbeat));
    end
end
endmodule''')
prove('cd_isolation',cd,'hps_ext')
# An induction invariant for complete, ordered uploads, independent of data values.
u=Path('sys/component_upload.sv').read_text()
u=u.replace('endmodule', '''
reg past_valid=0;
always @(posedge sys_clk) begin
    past_valid<=1;
    if(past_valid) begin
        assert(!request || !loading);
        assert(!loading || count<=4913);
        if(wr) assert(loading && !request && !ack_sync[1] && count<4913);
        if(valid && !$past(valid)) begin
            assert($past(!selected && !header && cmd==COMMIT && pos==2 && loading && ready));
            assert($past(count)==4913 && $past({crc_hi,crc_lo})==~$past(crc));
        end
        if(request && !$past(request)) assert(valid);
        if(loading && !$past(loading)) assert(count==0);
        if(loading && $past(loading)) begin
            if($past(selected && strobe && header && din==BEGIN_LUT)) assert(count==0);
            else assert(count==$past(count)+$past(wr));
        end
        if($past(!header && selected && strobe && (cmd==8'h34 || cmd==8'h35) && !reset && !sys_reset[1])) begin
            assert(!$past(wr));
            assert(count==$past(count) && valid==$past(valid));
        end
    end
end
endmodule''')
prove('complete',u,'component_upload')
# Prove local configuration exclusions with all status and framebuffer inputs free.
src=Path('PSX.sv').read_text()
policy=src[src.index('wire bob_mode'):src.index('`else',src.index('wire bob_mode'))]
policy+=src[src.index('assign FB_EN'):src.index('assign FB_WIDTH')]
assert '.videoout_on     (~fb_mode)' in src
prove('policy','''module effective(input [127:0] status,input [31:0] joy,input video_fbmode,video_fb24);
wire VGA_DISABLE,FB_EN;wire [4:0] FB_FORMAT;
'''+policy+'''
always @* assert(!FB_EN && !fb_mode && !fb_color && !vram_view && !bob_mode &&
  !force_480p && !sync_hdmi && !fast_forward && !ff_latch && !FFrequest && !VGA_DISABLE);
endmodule''','effective','bmc')

# Check the actual combinational read/write indices against mixed-radix
# arithmetic. Legal coordinates only. Truncation would falsify equality.
lut = Path('sys/component_lut.sv').read_text()
assert lut.count('`ifdef MISTER_COMPONENT_M10K')==1
lut = lut.replace('`ifdef MISTER_COMPONENT_M10K','''
        always @* begin
            assume(wr_r<=16 && wr_g<=16 && wr_b<=16);
            if(wen) begin
                assert(write_address < NR*NG*NB);
                assert(write_address == (wr_r/2)*NG*NB + (wr_g/2)*NB + wr_b/2);
            end
            assert(rr<NR && gg<NG && bb<NB);
            assert(linear(rr,gg,bb,NG==9,NB==9) == rr*NG*NB + gg*NB + bb);
            assert(linear(rr,gg,bb,NG==9,NB==9) < NR*NG*NB);
        end
`ifdef MISTER_COMPONENT_M10K''')
prove('bank_range',lut,'component_lut','bmc')
