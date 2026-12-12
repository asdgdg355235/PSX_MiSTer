module guard_formal(input clk);
    // Held selects and command byte model fpga_spi. Arbitrary ordinary
    // transactions, including payload byte 30, cannot acquire an ACK.
    (* anyconst *) reg [7:0] op;
    (* anyconst *) reg [7:0] data;
    (* anyconst *) reg [1:0] sel;
    (* anyseq *) reg response;
    reg [5:0] t = 0;
    always @(posedge clk) if (!(&t)) t <= t + 1;
    wire strobe = (t>=2 && t<21) || (t>=26 && t<50);
    wire [31:0] gp = {11'd0,sel,1'b0,strobe,9'd0,(t<24 ? op : data)};
    wire ack,stalled,stopped_high;
    native_vs_guard #(3) ordinary(clk,gp,response,ack);
    native_vs_guard #(3) missing(clk,gp,1'b0,stalled);
    native_vs_guard #(3) late_stop(clk,gp,t>=15,stopped_high);
    always @(posedge clk) begin
        if (op!=8'h30 || sel!=2'b10) begin
            assert(ack==response);
            assert(!stalled);
        end else begin
            if(t<12) assert(!stalled);
            if(t>=14 && t<21) assert(stalled);
            if(t>=25 && t<26) assert(!stalled);
            if(t>=61) assert(!stopped_high);
        end
    end
endmodule
