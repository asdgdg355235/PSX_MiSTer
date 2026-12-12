// Arbitrary clocks, stalls and resets. A stream without a COMMIT header can
// contain any number of valid or malformed data frames and may never activate.
module upload_formal(input sys, vid, reset, selected, strobe, vs, eligible, input [15:0] data);
    wire enabled, wr;
    wire [4:0] r,g,b;
    wire [35:0] value;
    wire [15:0] reply;
    component_upload dut(sys,vid,reset,selected,strobe,data,vs,eligible,reply,
                         enabled,wr,r,g,b,value,enabled);
    // Exclude COMMIT only at a transaction boundary. Payload 0x0071 is allowed.
    reg header=1;
    // Mirror reset release on the system side, including while chip select is held.
    reg [1:0] release_pipe=3;
    always @(posedge sys or posedge reset)
        if(reset) release_pipe<=3; else release_pipe<={release_pipe[0],1'b0};
    always @(posedge sys) begin
        if(reset || release_pipe[1] || !selected) header<=1;
        else if(strobe) begin
            if(header) assume(data != 16'h0071);
            header<=0;
        end
    end
    always @* begin
        assert(!enabled);
        if(wr) assert(!reset && selected && strobe && data[15:12]==0);
    end
endmodule
