`timescale 1ps/1ps
module native_tb;
    reg clk=0,rst=1;
    reg [23:0] rgb=0;
    reg [1:0] scan=0;
    reg sog=0;
    reg de=0,hs=0,vs=0,ypbpr=0,yc=0,blank=0,cs=0;
    integer period=9312;
    always #(period) clk=~clk;
    sys_top d(.VGA_EN(1'b0),.SW(4'd0));
    wire [23:0] pixel={d.VGA_R,d.SDIO_DAT[3:2],d.VGA_G,d.SDIO_CLK,d.SDIO_CMD,d.VGA_B,d.SDIO_DAT[1:0]};
    assign {d.r_out,d.g_out,d.b_out}=rgb;
    integer i;
    initial begin
        force d.clk_vid=clk;force d.clk_sys=clk;force d.mcp_en=1;force d.mcp_mode=0;
        force d.io_uio=0;force d.io_strobe=0;force d.reset=rst;
        // RGB is driven continuously at the console boundary.
        force d.hs_fix=hs;force d.vs_fix=vs;force d.ce_pix=1;force d.de_emu=de;
        force d.vga_osd.osd_de=0;force d.scanlines=scan;force d.VGA_DISABLE=blank;
        force d.sog=sog;force d.csync_en=cs;force d.subcarrier=0;force d.ypbpr_en=ypbpr;
        force d.yc_en=yc;force d.yc_o=rgb;force d.yc_hs=hs;force d.yc_vs=vs;force d.yc_cs=hs;
        force d.yc_de=de;force d.vga_force_scaler=0;
`ifdef MISTER_COMPONENT_LUT
        force d.component_blank=0; force d.component_native=1;force d.component_rgb=rgb;
`endif
`ifndef MISTER_ANALOG_ONLY
        force d.clk_hdmi=clk;force d.hdmi_tx_clk=clk;
`endif
        d.cfg=0;
        repeat(10) @(negedge clk);rst=0;
        for(i=0;i<32768;i=i+1) begin
            @(negedge clk);
            case(i/8192) 0:period=9312;1:period=9398;2:period=9312;3:period=9398;endcase
            if(i%8192==0) #200000;
            rgb={8'(i),8'(i*5),8'(i*17)};
            vs=i%1024<63;hs=i%97<11;de=!hs&&!vs&&(i%97<88);
            ypbpr=i[9];yc=i[11]&&i[10];blank=(i%311)<4;cs=0;scan=i[14:13];
            @(posedge clk);#100;
            if(i>=32) begin
                if(^{pixel,d.VGA_HS,d.VGA_VS,d.de1}===1'bx)$fatal(1,"unknown %d %h",i,pixel);
                $display("%d %h %b",i,pixel,{d.VGA_HS,d.VGA_VS,d.de1});
            end
        end
        // Exercise both SOG destinations, alternate composite/separate sync.
        yc=0; blank=0; scan=0; ypbpr=1; vs=0;
        for(i=0;i<4096;i=i+1) begin
            @(negedge clk);
            hs=i%64<7; vs=i%1024<128;
            cs=i[8];sog=i[9];
            @(posedge clk);#100;
            if(i>=256) begin
                if((^d.cs1)===1'bx || d.LED_HDD!==(sog && !d.cs1)) $fatal(1,"SOG %d",i);
                if(d.VGA_HS!==(cs ? !d.cs1 : !d.vga_hs) || d.VGA_VS!==(cs || !d.vga_vs)) $fatal(1,"composite %d",i);
                force d.mcp_en=0; #100;
                if(d.SD_SPI_CS!==(sog && !d.cs1 ? 1'b1 : 1'bz)) $fatal(1,"SD SOG %d",i);
                force d.mcp_en=1;
            end
        end
        $display("PASS 3840 composite and separate sync, SOG on both routes");
        $finish;
    end
endmodule
