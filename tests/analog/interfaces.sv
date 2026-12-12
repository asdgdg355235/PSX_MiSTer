`timescale 1ps/1ps
module cyclonev_clkselect(input [1:0] clkselect,input [3:0] inclk,output outclk);
 assign outclk=inclk[clkselect];
endmodule
module altddio_out #(parameter extend_oe_disable="",intended_device_family="",invert_output="",lpm_hint="",lpm_type="",oe_reg="",power_up_high="",width=1)
(input datain_h,datain_l,outclock,aclr,aset,oe,outclocken,sclr,sset,output dataout);
 assign dataout=oe?(aclr?0:(outclock?datain_h:datain_l)):1'bz;
endmodule
module interfaces;
 reg refclk=0,sys=0,mem=0,run=1,vs=0,field=0,rst=1;
 reg [31:0] gp=0;
 integer period=9312;
 reg vid=0,video_running=1;
 always #(period) if(video_running) vid=~vid;
 always #10000 refclk=~refclk;
 always #14763 if(run) sys=~sys;
 always #7381 mem=~mem;
 sys_top d(.FPGA_CLK2_50(refclk),.SW(4'b0),.VGA_EN(1'b0),.HDMI_TX_INT(1'b0));
 wire [45:0] bus;
 wire [35:0] ext;
 assign d.io_dout=bus[15:0];
 assign bus[45:38]={field,vs,refclk,vid,2'b00,1'b0,vs};
 assign bus[35:33]={d.io_fpga,d.io_uio,d.io_strobe};
 assign bus[31:16]=d.io_din;
 hps_io #(.CONF_STR("PSX;SS3E000000:400000;"),.WIDE(1),.VDNUM(4),.BLKSZ(3)) io(
    .clk_sys(sys),.HPS_BUS(bus),.EXT_BUS(ext),.ioctl_wait(1'b0));
 hps_ext cd(.clk_sys(sys),.EXT_BUS(ext),.heartbeat());
 reg [28:0] addr=0;
 reg [63:0] wr=0;
 reg rd=0,we=0,stall=0,valid=0;
 reg [63:0] resp=0;
 integer i,j,cycles=0;
 task send(input [15:0] data,input [15:0] expect_word);
 begin
    gp[20]=1;gp[15:0]=data; #60000;gp[17]=1;
    wait(d.gp_in[17]===1); #30000;gp[17]=0;
    wait(d.gp_in[17]===0); #30000;
    if(d.gp_in[15:0]!==expect_word) $fatal(1,"reply %h %h",data,d.gp_in[15:0]);
 end endtask
 task deselect;
 begin gp=0;repeat(7) @(negedge sys);end endtask
 task vsync;
 begin
    gp='h120030;
    repeat(50) begin @(negedge sys); if(d.gp_in[17]!==0) $fatal(1,"early ACK"); end
    vs=1;wait(d.gp_in[17]===1);repeat(4) @(negedge sys);
    gp[17]=0;wait(d.gp_in[17]===0);vs=0;deselect();
 end endtask
 reg board=1,dis=0,led=0;
 always @(vid) if(!rst) begin
    #100;
    if(d.LED_USER!==(dis?1'bz:board?~vid:led?1'b0:1'bz)) $fatal(1,"phase/OE %b",d.LED_USER);
    cycles=cycles+1;
 end
 initial begin
    force d.clk_sys=sys;force d.clk_vid=vid;force d.clk_audio=refclk;force d.clk_100m=refclk;
    force d.ram_clk=mem;force d.reset=rst;force d.gp_out=gp;force d.io_wait=0;
    force d.vs_fix=vs;force d.f1=field;force d.mcp_en=board;force d.av_dis=dis;force d.led_user=led;
    force d.vga_force_scaler=0;force d.ram_burstcount=1;force d.ram_address=addr;force d.ram_writedata=wr;
    force d.ram_byteenable=8'h5a;force d.ram_read=rd;force d.ram_write=we;
    force d.sysmem.f2h_ram1_waitrequest=stall;force d.sysmem.f2h_ram1_readdata=resp;
    force d.sysmem.f2h_ram1_readdatavalid=valid;
    d.frame_cnt=0;d.cfg=0;d.rack=0;d.io_ack=0;
`ifndef MISTER_ANALOG_ONLY
    force d.HDMI_TX_VS=vs;
`else
    #1; if({d.HDMI_TX_D,d.HDMI_TX_VS,d.HDMI_TX_HS,d.HDMI_TX_CLK,d.HDMI_TX_DE}!==0) $fatal;
`endif
    repeat(20) @(negedge sys); rst=0;
    deselect();
    send(1,0);send('h20,0);deselect();
    for(i=0;i<4;i=i+1) begin
        period=i[0]?9398:9312;
        field=i[0];vsync();
        if(d.frame_cnt!==i+1) $fatal(1,"frame count");
        send('h42,16'h101+i);deselect();
        for(j=0;j<1024;j=j+1) begin
            @(negedge mem);
            addr=addr+29'h41213;wr={addr,addr,6'd7};rd=j[0];we=!rd;stall=j%7==0;resp=~wr;valid=j%3==1;
            #200;
            if({d.sysmem.f2h_ram1_read,d.sysmem.f2h_ram1_write,d.sysmem.f2h_ram1_byteenable,d.sysmem.f2h_ram1_address,d.sysmem.f2h_ram1_writedata,
                d.ram_waitrequest,d.ram_readdata,d.ram_readdatavalid}!=={rd,we,8'h5a,addr,wr,stall,resp,valid}) $fatal(1,"DDR %d",j);
`ifdef MISTER_ANALOG_ONLY
            if({d.sysmem.f2h_vbuf_read,d.sysmem.f2h_vbuf_write,d.sysmem.f2h_ram2_read,d.sysmem.f2h_ram2_write}!==0) $fatal(1,"stray request");
`endif
        end
        rd=0;we=0;
        @(negedge sys);#200;board=0;repeat(6) @(negedge sys);#200;led=1;
        repeat(6) @(negedge sys);#200;dis=1;repeat(6) @(negedge sys);#200;dis=0;board=1;led=0;
    end
    $display("PASS 4096 DDR cycles, four field settings, four VS, %d DAC edges",cycles);
`ifdef MISTER_ANALOG_ONLY
    test_analog();
`endif
    $finish;
 end
 initial begin #1000000000; $fatal(1,"hung");end
`ifdef MISTER_ANALOG_ONLY
 // Shorten the timeout for the integration test. The hardware uses 22 bits.
 defparam d.vs_guard.TIMEOUT_BITS=9;
 task unsupported(input [7:0] code);
 begin
    send(code,0);
    for(j=0;j<20;j=j+1) send(j==0?'h30:'hffff-j,0);
    deselect();
    if(d.vs_wait!==0 || d.vga_fb!==0 || d.vga_scaler!==0 || d.cfg!=='h1424) $fatal(1,"side effect %h",code);
 end endtask
 integer fd,n,data,rc,total;
 reg [2047:0] trace;
 task test_analog;
 begin
    if(d.gp_in[20]!==0 || d.f2h_irq[0]!==0) $fatal;
    send(1,0);send('h1424,0);deselect();
    unsupported('h20);unsupported('h27);unsupported('h2a);unsupported('h2b);
    unsupported('h2f);unsupported('h37);unsupported('h3a);unsupported('h3e);
    unsupported('h40);unsupported('h44);
    if(!$value$plusargs("requests=%s",trace)) $fatal;
    fd=$fopen(trace,"r"); if(!fd) $fatal;
    total=0;
    while($fscanf(fd,"%d %d",data,n)==2) begin
        send(data,0);
        for(j=0;j<n;j=j+1) begin
            if($fscanf(fd,"%d",data)!=1) $fatal;
            send(data,0);if(ext[32]!==0)$fatal(1,"CD response collision");
        end
        total=total+1;deselect();
    end
    $fclose(fd);
    if(total!=32)$fatal(1,"trace length %d",total);
    $display("PASS %d Main transactions, full framework + hps_io + CD reply bus",total);
    send('h26,0);send(7,0);deselect();if(d.vol_att!==7) $fatal;
    send('h39,3);deselect();
    // Abort, then reset a second active transaction.
    gp='h120030;repeat(20) @(negedge sys);deselect();
    if(d.vs_wait!==0 || d.gp_in[17]!==0) $fatal;
    gp='h120030;repeat(20) @(negedge sys);rst=1;
    wait(d.gp_in[17]===1);gp=0;repeat(8) @(negedge sys);rst=0;
    vsync();
    // PLL stops before the command, mid-wait, or after ACK rose.
    for(i=0;i<3;i=i+1) begin
        @(negedge sys);
        if(i==0) run=0;
        gp='h120030;
        if(i>0) repeat(14) @(negedge sys);
        if(i==2) begin vs=1;wait(d.gp_in[17]===1);@(negedge sys);end
        run=0;
        if(i!=2) begin
            repeat(420) begin @(negedge refclk);if(d.gp_in[17]!==0)$fatal(1,"short wait");end
            wait(d.gp_in[17]===1);
        end
        gp[17]=0; wait(d.gp_in[17]===0);gp=0;vs=0;
        repeat(8) @(negedge refclk);run=1;deselect();vsync();
    end
    // A short outage must resume at the next edge, not at clock restart.
    gp='h120030;repeat(10) @(negedge sys);run=0;repeat(100) @(negedge refclk);
    run=1;repeat(40) @(negedge sys);if(d.gp_in[17]!==0) $fatal;
    vs=1;#1;if(d.f2h_irq[0]!==1) $fatal;
    wait(d.gp_in[17]===1);gp=0;vs=0;deselect();
    // A data word matching WAIT_VSYNC must not complete with sys stopped.
    send('h35,0);@(negedge sys);run=0;gp[15:0]='h30;gp[17]=1;
    repeat(620) begin @(negedge refclk);if(d.gp_in[17]!==0)$fatal(1,"false data ACK");end
    run=1;wait(d.gp_in[17]===1);gp[17]=0;wait(d.gp_in[17]===0);deselect();
    for(i=0;i<3;i=i+1) begin
       @(negedge sys);run=0;
       case(i) 0:gp='h120070;1:gp='h120034;2:gp='h120035;endcase
       repeat(620) begin @(negedge refclk);if(d.gp_in[17]!==0)$fatal(1,"false command ACK");end
       run=1;wait(d.gp_in[17]===1);gp[17]=0;wait(d.gp_in[17]===0);deselect();
    end
    // Video missing while system clock continues.
    @(negedge vid);video_running=0;
    send('h30,0);deselect();
    if(d.vs_wait!==0) $fatal;
    send('h44,0);deselect();video_running=1;vsync();
    $display("PASS unavailable commands, IRQ, reset, abort, loss of VS, PLL stop before/during/after wait, short interruption and restart");
 end endtask
`endif
endmodule
