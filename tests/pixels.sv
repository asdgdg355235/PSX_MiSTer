module pixels(input clk,wr_clk,wr,input [4:0] wr_r,wr_g,wr_b,input [35:0] wr_value,
              input [23:0] rgb,output [35:0] component,output [23:0] pins);
    component_video v(.clk(clk),.wr_clk(wr_clk),.wr(wr),.wr_r(wr_r),.wr_g(wr_g),.wr_b(wr_b),
      .wr_value(wr_value),.din(rgb),.enable(1'b1),.ypbpr_en(1'b1),.de(1'b1),.vsync(1'b0),
      .hsync(1'b0),.csync(1'b0),.uncorrected_rgb(rgb),.reset(1'b0),.dout(pins));
    assign component = v.corrected;
endmodule
