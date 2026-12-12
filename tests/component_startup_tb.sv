`timescale 1ns/1ps
module component_startup_tb;
    reg clk=0, reset=1, mode=1, de=0, hs=0;
    wire [23:0] rgb;
    wire [3:0] sync;
    wire selected;
    always #5 clk=~clk;
    component_video v(.clk(clk),.wr_clk(clk),.wr(1'b0),.wr_r(5'd0),.wr_g(5'd0),
        .wr_b(5'd0),.wr_value(36'd0),.din(24'hffffff),.uncorrected_rgb(24'hffffff),
        .enable(1'b0),.ypbpr_en(mode),.reset(reset),.hsync(hs),.vsync(1'b0),
        .csync(1'b0),.de(de),.dout(rgb),.hsync_o(sync[3]),.vsync_o(sync[2]),
        .csync_o(sync[1]),.de_o(sync[0]),.selected(selected));
    task black;
        if ({rgb,sync,selected} !== {(mode ? 24'h800080 : 24'd0),5'd0})
            $fatal(1,"startup DAC=%h sync=%b selected=%b",rgb,sync,selected);
    endtask
    initial begin
        #1; black(); repeat(4) @(negedge clk); reset=0;
        de=1'bx; repeat(12) begin @(negedge clk); black(); end
        de=0; repeat(8) begin @(negedge clk); black(); end
        hs=1; repeat(2) @(negedge clk); hs=0;
        repeat(4) @(negedge clk);
        repeat(2) begin @(negedge clk); if(sync!==4'b1000 || rgb!==24'h800080) $fatal(1,"first HSync in blank"); end
        @(negedge clk); black();
        de=1; repeat(7) @(negedge clk);
        if (sync[0]!==1 || rgb!==24'h80ff80) $fatal(1,"first active pixel");
        mode=0; #1;
        if(rgb!==24'd0) $fatal(1,"YPbPr code %h exposed in RGB mode",rgb);
        repeat(4) @(negedge clk); if(rgb!==24'hffffff) $fatal(1,"RGB white");
        mode=1; #1; if(rgb!==24'h800080) $fatal(1,"RGB code exposed in YPbPr mode");
        repeat(4) @(negedge clk); if(rgb!==24'h80ff80) $fatal(1,"YPbPr white");
        reset=1; #1; black(); mode=0; #1; black(); de=0;
        repeat(4) @(negedge clk); reset=0; repeat(10) begin @(negedge clk); black(); end
        $display("PASS reset, first active pixel and core restart");$finish;
    end
endmodule
