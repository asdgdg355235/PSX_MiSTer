`timescale 1ns/1ps
module stopped;
    reg sys=0,run=1,vid=0,rst=1,sel=0,strobe=0,vs=0;
    always #15 if(run)sys=~sys;
    always #9 vid=~vid;
    reg [15:0] din=0;
    wire wr,en,active;
    wire [15:0] reply;
    wire [4:0] r,g,b;
    wire [35:0] value;
    wire [23:0] pixels;
    component_upload u(sys,vid,rst,sel,strobe,din,vs,1'b1,reply,en,wr,r,g,b,value,active);
    component_video pipeline(vid,sys,wr,en,1'b1,r,g,b,value,1'b0,vs,1'b0,1'b1,
                              24'h102030,pixels,,,,,24'h102030,rst,active);
    integer fd,n,i,cmd,rc,exp,word_in,count=0;
    reg [2047:0] trace;
    always @(posedge sys) if(wr)count=count+1;
    task send(input [15:0] d);
        begin @(negedge sys);sel=1;strobe=1;din=d;@(posedge sys);#1;end
    endtask
    initial begin
        repeat(6) @(negedge sys);rst=0;repeat(6) @(negedge sys);
        if(!$value$plusargs("trace=%s",trace))$fatal;fd=$fopen(trace,"r");
        while($fscanf(fd,"%d %d %d",cmd,n,exp)==3)begin
            send(cmd);
            for(i=0;i<n;i=i+1)begin rc=$fscanf(fd,"%d",word_in);if(rc!=1)$fatal;send(word_in);end
            @(negedge sys);sel=0;strobe=0;@(posedge sys);#1;
            if(cmd==113)begin
                if(!u.request || !u.valid || en || count!=4913)$fatal;
                @(negedge sys);run=0;rst=1;
                repeat(5) @(negedge vid);rst=0;
                repeat(16) @(negedge vid);vs=1;repeat(4) @(negedge vid);vs=0;
                repeat(18) @(negedge vid);
                $display("After reset while sys stopped: writes=%d request=%b valid=%b applied=%b enabled=%b selected=%b",count,u.request,u.valid,u.applied,en,active);
                if(en || u.applied || active || u.acknowledged)$fatal(1,"stale activation while sys stopped");
                run=1;repeat(12) @(negedge sys);
                if(u.valid || u.request || u.ack_sync[1])$fatal;
                send(111);if(!u.loading)$fatal;
                $display("PASS stopped interface reset, full commit, cleared status and new BEGIN");
                $finish;
            end
        end
        $fatal(1,"missing commit");
    end
endmodule
