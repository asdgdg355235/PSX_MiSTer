`timescale 1ns/1ps
module cd;
 reg sys=0,vid=0,sel=0,str=0,rst=1,vs=0,go=1;
 reg [15:0] din;
 always #15 sys=~sys;
 always #9 if(go) vid=~vid;
 wire [45:0] bus;
 wire [35:0] ext;
 assign bus[45:38]={2'd0,sys,vid,4'd0};
 assign bus[35:33]={1'b0,sel,str};
 assign bus[31:16]=din;
 hps_io #(.CONF_STR("PSX;SS3E000000:400000;"),.WIDE(1),.VDNUM(4),.BLKSZ(3))
    io(.clk_sys(sys),.HPS_BUS(bus),.EXT_BUS(ext),.ioctl_wait(1'b0));
 wire hb,wr,en;
 wire [15:0] reply;
 wire [4:0] r,g,b;
 wire [35:0] value;
 hps_ext disc(.clk_sys(sys),.EXT_BUS(ext),.heartbeat(hb));
 component_upload u(sys,vid,rst,sel,str,din,vs,1'b1,reply,en,wr,r,g,b,value,en);
 integer i,j,t,cmd,n,expected,w,fd,total=0,chunks=0,gets=0,writes=0;
 reg old=0,own=0;
 reg [2047:0] trace;
 always @(posedge sys) if(wr) begin
   if(own || r*289+g*17+b!=writes || en) $fatal(1,"write collision");
   writes=writes+1;
 end
 task word(input [15:0] v);
 begin
   @(negedge sys);sel=1;str=1;din=v;@(posedge sys);#2;
   if(hb!==old || ext[32]!==own || bus[15:0]!==0 || (own && reply!==0)) $fatal(1,"ownership %h %h %h %h",v,ext[32],bus[15:0],reply);
   total=total+1;
 end endtask
 task finish_frame(input get);
 begin
   @(negedge sys);sel=0;str=0;@(posedge sys);#2;
   if(get) begin old=~old;gets=gets+1;end
   if(hb!==old || ext[32]!==0)$fatal(1,"heartbeat");own=0;
 end endtask
 task disc_frame(input get);
 reg [19:0] state_snapshot;
 begin
   state_snapshot={u.count,u.valid,u.request,u.loading,u.failed};own=1;
   word(get?'h34:'h35);word('h70);word('h71);word('h6f);word('h72);word('h30);
   finish_frame(get);
   if(state_snapshot!={u.count,u.valid,u.request,u.loading,u.failed}) $fatal(1,"CD changed LUT");
 end endtask
 initial begin
   // Cyclone V powers registers low. Seed the uninitialized heartbeat once.
   disc.heartbeat=0;repeat(6) @(negedge sys);rst=0;repeat(6) @(negedge sys);
   disc_frame(1);disc_frame(0);
   sel=1;str=0;repeat(5) @(negedge sys);finish_frame(0);
   word('h70);for(i=0;i<1200;i=i+1) word(i[0]?'h34:'h35);
   if(disc.byte_cnt!=1023)$fatal;
   finish_frame(0);
   word('h70);for(i=0;i<97;i=i+1)word(i[0]?'h35:'h34);finish_frame(0);
   word('h70);word('h34);finish_frame(0);
   if(!$value$plusargs("trace=%s",trace)) $fatal;fd=$fopen(trace,"r");
   while ($fscanf(fd,"%d %d %d",cmd,n,expected)==3) begin
      disc_frame(1);word(cmd);
      if(cmd=='h6d && reply!=='hc301)$fatal;
      if(cmd=='h70)begin
        chunks=chunks+1;if(chunks<=153 && n!=97) $fatal;
        if(chunks==40) begin @(negedge vid);go=0;end
        if(chunks==50) begin if(en || u.ack_sync[1]) $fatal;go=1;end
      end
      for(j=0;j<n;j=j+1)begin t=$fscanf(fd,"%d",w);if(t!=1)$fatal;word(w);end
      if(cmd=='h71) begin @(negedge vid);go=0;end
      finish_frame(0);disc_frame(0);
      if(cmd=='h71) begin
         repeat(100) @(negedge sys);
         if(!u.request || u.ack_sync[1] || en) $fatal(1,"early ack");
         go=1;repeat(10) @(negedge vid);if(en||u.ack_sync[1])$fatal;
         vs=1;repeat(3) @(negedge vid);vs=0;repeat(10) @(negedge sys);
         if(!en || !u.ack_sync[1])$fatal;
      end
   end
   if(chunks!=154 || !en || writes!=4913)$fatal;
   // Reset a retained-table enable before its raster edge.
   word('h6d);word('h4f46);finish_frame(0);repeat(5) @(negedge vid);vs=1;repeat(3) @(negedge vid);vs=0;
   repeat(12) @(negedge sys);word('h6d);word('h4f4e);finish_frame(0);
   if(!u.request || en)$fatal;
   rst=1;repeat(5) @(negedge sys);rst=0;repeat(8) @(negedge sys);
   if(en || u.valid || u.request || u.ack_sync[1])$fatal;
   $display("PASS %d words %d GET heartbeats %d DATA chunks %d writes, saturation, stopped commit, pending reset",total,gets,chunks,writes);
   $finish;
 end
endmodule
