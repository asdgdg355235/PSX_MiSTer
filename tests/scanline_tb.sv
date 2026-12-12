`timescale 1ns/1ps
// Check the two real scanline stages under all four intensities.
module scanline_tb;
    bit clk,hs,vs,de;
    bit [1:0] strength_sel;
    localparam [23:0] raw=24'hdb7123, legacy=24'h2765ab;
    always #5 clk=~clk;
    sys_top dut();
    function automatic [23:0] attenuate(input [23:0] code,input [1:0] mode);
        bit [23:0] half,quarter;
        begin
            half=(code>>1)&24'h7f7f7f;
            quarter=(code>>2)&24'h3f3f3f;
            case(mode)
                1:attenuate=half+quarter;
                2:attenuate=half;
                3:attenuate=quarter;
                default:attenuate=code;
            endcase
        end
    endfunction
    task automatic check(input [1:0] expected);
        repeat(9) @(negedge clk);
        if(dut.component_osd!==(de?attenuate(raw,expected):0) ||
           dut.vga_data_osd!==(de?attenuate(legacy,expected):0) || dut.vga_de_osd!==de)
            $fatal(1,"lane mismatch %d raw %h RGB %h",expected,dut.component_osd,dut.vga_data_osd);
    endtask
    initial begin
        force dut.clk_vid=clk;force dut.clk_sys=clk;
        force dut.scanlines=strength_sel;
        force dut.component_rgb=raw;force dut.component_blank=0; force dut.component_native=1;
        force dut.r_out=legacy[23:16];force dut.g_out=legacy[15:8];force dut.b_out=legacy[7:0];
        force dut.hs_fix=hs;force dut.vs_fix=vs;force dut.de_emu=de;
        force dut.ce_pix=1;force dut.vga_osd.osd_de=0;
        for(integer i=0;i<4;i++) begin
            strength_sel=i;vs=1;@(negedge clk);vs=0;de=1;check(0);
            hs=1;@(negedge clk);hs=0;check(i);
            de=0;check(i);de=1;check(i);
            hs=1;@(negedge clk);hs=0;check(0);
        end
        $display("PASS scanline 0/25/50/75 percent, DE and alternating rows on both OSD lanes");
        $finish;
    end
endmodule
