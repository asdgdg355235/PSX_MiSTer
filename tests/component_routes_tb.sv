`timescale 1ns/1ps
// Exercise the real sys_top routing. The console, PLLs, scaler and YC encoder
// are independent producers here. Their tagged outputs make mux mistakes visible.
module component_routes_tb;
    reg vid=0, sys=0, re=1, vs=0, uio=0, strobe=0;
    reg [15:0] din=0;
    localparam [23:0] source=24'h405080;
    reg [23:0] raw=24'h1040f0;
    reg de=1, hs=0;
    wire [17:0] upper;
    wire [5:0] lower;
    wire [23:0] pins = {upper[17:12],lower[3:2],upper[11:6],lower[5:4],upper[5:0],lower[1:0]};
    sys_top dut(.VGA_R(upper[17:12]),.VGA_G(upper[11:6]),.VGA_B(upper[5:0]),
                .SDIO_CLK(lower[5]),.SDIO_CMD(lower[4]),.SDIO_DAT(lower[3:0]),.VGA_EN(1'b0));
    always #7 vid=~vid;
    always #5 sys=~sys;
    task word(input [15:0] w);
        begin @(negedge sys); uio=1; strobe=1; din=w; @(posedge sys); #1; end
    endtask
    task finish_cmd;
        begin @(negedge sys); uio=0; strobe=0; @(posedge sys); #1; end
    endtask
    task field;
        begin repeat(20) @(negedge vid); vs=1; repeat(12) @(negedge vid); vs=0; repeat(30) @(negedge vid); end
    endtask
    task check_mode(input eligible);
        begin field(); word('h6e);
            if(dut.gp_in[15:8]!==8'hc3 || dut.gp_in[7:6]!=={2{eligible}} || !dut.gp_in[3])
                $fatal(1,"native mode status %h expected %d",dut.gp_in[15:0],eligible);
            finish_cmd();
        end
    endtask
    integer fd, cmd, size, response, w, i, rc;
    reg [2047:0] trace;
    reg [23:0] expected, history[0:13];
    reg [2:0] timing_history[0:13];
    reg [35:0] value;
    reg [3:0] flags;
    integer count=0, k;
    initial begin
`ifdef MISTER_ANALOG_ONLY
        force dut.clk_vid=vid; force dut.clk_sys=sys;
`else
        force dut.clk_vid=vid; force dut.clk_sys=sys; force dut.clk_hdmi=vid; force dut.hdmi_tx_clk=vid;
`endif
        force dut.reset=re; force dut.io_uio=uio; force dut.io_strobe=strobe; force dut.io_din=din;
        force dut.io_dout=0; // System UIO decoder remains connected.
        force dut.mcp_en=1; force dut.sd_cd=0; force dut.csync_en=0;
`ifdef MISTER_ANALOG_ONLY
        force dut.av_dis=0;
`else
        force dut.av_dis=0; force dut.vga_fb=0; force dut.vga_scaler=0;
`endif
        force dut.VGA_DISABLE=0; force dut.ypbpr_en=1; force dut.yc_en=0;
        force dut.component_blank=0; force dut.component_native=1; force dut.component_rgb=raw;
        force dut.r_out=source[23:16]; force dut.g_out=source[15:8]; force dut.b_out=source[7:0];
        force dut.de_emu=de; force dut.scanlines=0; force dut.hs_fix=hs; force dut.vs_fix=vs;
        force dut.vga_osd.osd_de=0; force dut.ce_pix=1;
`ifdef MISTER_ANALOG_ONLY
        force dut.vga_force_scaler=1;
`else
        force dut.direct_video=0; force dut.hdmi_data_osd=24'hf51183; force dut.hdmi_de_osd=1;
`endif
        repeat(8) @(negedge vid); re=0; field();
        if(!$value$plusargs("trace=%s",trace) || !$value$plusargs("expected=%h",expected)) $fatal;
        fd=$fopen(trace,"r"); if(!fd) $fatal;
        while($fscanf(fd,"%d %d %d",cmd,size,response)==3) begin
            word(cmd);
            for(i=0;i<size;i=i+1) begin rc=$fscanf(fd,"%d",w); if(rc!=1) $fatal; word(w); end
            finish_cmd(); if(cmd=='h71 || cmd=='h72) field();
        end
        $fclose(fd);
        check_mode(1);
`ifdef MISTER_ANALOG_ONLY
        if(pins!==expected || dut.HDMI_TX_D!==0) $fatal(1,"component output");
`else
        if(pins!==expected || dut.HDMI_TX_D!==24'hf51183 || dut.dv_data_osd!==source)
            $fatal(1,"native/HDMI %h expected %h, HDMI %h direct %h",pins,expected,dut.HDMI_TX_D,dut.dv_data_osd);
`endif
        // A PLL write invalidates the raster, while the table remains loaded.
        force dut.component_blank=1; #1;
        if(pins!==24'h800080) $fatal(1,"PLL reconfiguration blank");
        repeat(12) @(negedge vid);
        force dut.component_blank=0; check_mode(1);
        if(pins!==expected) $fatal(1,"PLL table retention");
        force dut.mcp_en=0; force dut.sd_cd=1; #1;
        if(pins!==expected) $fatal(1,"card detect DAC route");
        force dut.sd_cd=0; force dut.SD_CLK=1; force dut.SD_MOSI=0; force dut.SD_CS=1; #1;
        if(lower!==6'b101zzz) $fatal(1,"SD storage ownership");
        force dut.mcp_en=1; force dut.VGA_DISABLE=1; check_mode(0);
        if(pins!==0) $fatal(1,"VGA_DISABLE");
        force dut.VGA_DISABLE=0; check_mode(1);
        if(!$value$plusargs("vectors=%s",trace)) $fatal;
        fd=$fopen(trace,"r"); if(!fd) $fatal;
        while ($fscanf(fd,"%h %h %h",w,flags,value)==3) begin
            @(negedge vid); raw=w; de=flags[0]; hs=flags[3]; vs=flags[2];
            for(k=13;k>0;k=k-1) begin history[k]=history[k-1]; timing_history[k]=timing_history[k-1]; end
            history[0]=de ? {value[11:4],value[35:28],value[23:16]} : 24'h800080;
            timing_history[0]={~hs,~vs,de};
            @(posedge vid); #1;
            if(count>=13 && (pins!==history[13] || {dut.VGA_HS,dut.VGA_VS,dut.de1}!==timing_history[13]))
                $fatal(1,"sample %d DAC %h expected %h sync %b expected %b",count,pins,history[13],{dut.VGA_HS,dut.VGA_VS,dut.de1},timing_history[13]);
            count=count+1;
        end
        $fclose(fd);
        @(negedge vid); raw=24'h1040f0; de=1;hs=0;vs=0;
        force dut.sog=1; force dut.csync_en=1; repeat(20) @(negedge vid);
        if(dut.LED_HDD!==( ~dut.vga_cs) || dut.VGA_HS!==~dut.vga_cs || dut.VGA_VS!==1'b1) $fatal(1,"composite sync routing");
        force dut.csync_en=0;
`ifdef MISTER_ANALOG_ONLY
        if(dut.HDMI_TX_D!==0 || pins!==expected) $fatal(1,"native pins");
`else
        force dut.direct_video=1; repeat(12) @(negedge vid);
        if(dut.HDMI_TX_D!==source || pins!==expected) $fatal(1,"direct HDMI with component active");
        force dut.direct_video=0;
`endif
        force dut.vga_osd.osd_pixel=1; force dut.vga_osd.osd_de=7; repeat(9) @(negedge vid);
        if(dut.component_osd!=={3'b111,raw[23:19],3'b110,raw[15:11],3'b110,raw[7:3]} ||
           dut.vga_data_osd!=={3'b111,source[23:19],3'b110,source[15:11],3'b110,source[7:3]}) $fatal(1,"OSD split");
        force dut.vga_osd.osd_de=0;
        force dut.ypbpr_en=0; check_mode(0); if(pins!==source) $fatal(1,"RGB");
`ifdef MISTER_ANALOG_ONLY
        force dut.ypbpr_en=1;
        word(1); word('h1424); finish_cmd(); check_mode(1);
        if(dut.vga_fb || dut.vga_scaler || pins!==expected) $fatal(1,"scaled request stole native path");
        force dut.yc_en=1; force dut.yc_o=24'h5aba7e; check_mode(0);
        if(pins!==24'h5aba7e) $fatal(1,"analog-only YC");
`else
        force dut.ypbpr_en=1; force dut.vga_scaler=1; check_mode(0);
        if(pins!==dut.vgas_o || (^pins)===1'bx) $fatal(1,"scaler");
        force dut.vga_scaler=0; force dut.vga_fb=1; check_mode(0);
        if(pins!==dut.vgas_o) $fatal(1,"framebuffer");
        force dut.vga_fb=0; force dut.yc_en=1; force dut.yc_o=24'h5aba7e; check_mode(0);
        if(pins!==24'h5aba7e || dut.dv_data_osd!==24'h5aba7e) $fatal(1,"YC");
`endif
        force dut.yc_en=0; force dut.component_blank=0; force dut.component_native=0; check_mode(0);
        force dut.component_blank=0; force dut.component_native=1; force dut.av_dis=1; check_mode(0); if(pins!==24'bz) $fatal(1,"analog disabled");
        force dut.av_dis=0; check_mode(1); if(pins!==expected) $fatal(1,"return to component");
`ifdef MISTER_ANALOG_ONLY
        $display("PASS %0d analog-only DAC samples, OSD, RGB, YC, rejected scaling and transitions",count-13); $finish;
`else
        $display("PASS %0d native DAC samples, OSD, RGB, HDMI, scaled, YC and mode transitions",count-13); $finish;
`endif
    end
endmodule
