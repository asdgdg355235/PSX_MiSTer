// The interface clock or native raster can stop. Only UIO_WAIT_VSYNC
// may complete without a running system clock. Data transfers still require
// their ordinary acknowledgement. No logic here clocks or samples pixels.
module native_vs_guard #(parameter TIMEOUT_BITS = 22)
(
    input clk_50,
    input [31:0] gp_out,
    input core_ack,
    output ack
);
    // gp_out is held for the full request/acknowledge handshake. Decode the
    // stable command after the two synchronizer stages, never a data payload.
    (* altera_attribute = "-name SYNCHRONIZER_IDENTIFICATION FORCED_IF_ASYNCHRONOUS" *)
    reg [11:0] meta = 0, sample = 0;
    always @(posedge clk_50) begin
        meta <= {core_ack, gp_out[20:19], gp_out[17], gp_out[7:0]};
        sample <= meta;
    end

    wire selected = sample[10:9] == 2'b10;
    wire strobe = sample[8];
    wire response = sample[11];
    reg seen = 0, waiting = 0, high = 0, low = 0;
    reg [TIMEOUT_BITS-1:0] age = 0;

    // At 50 MHz the normal limit is 83.89 ms, over four PAL fields.
    // Cover both polling loops in fpga_spi, including a stop after ACK rose.
    always @(posedge clk_50) begin
        if (!selected) begin
            seen <= 0;
            waiting <= 0;
        end else if (strobe && !seen) begin
            seen <= 1;
            waiting <= sample[7:0] == 8'h30;
        end
        if (!selected || !waiting || (strobe == response)) age <= 0;
        else if (!(&age)) age <= age + 1'b1;

        if (!selected || !strobe) high <= 0;
        else if (waiting && &age && !response) high <= 1;

        // Suppress a stranded high ACK only until the core sees the low
        // phase. Never acknowledge another command on its behalf.
        if (!response) low <= 0;
        else if (selected && waiting && !strobe && (&age || high)) low <= 1;
    end
    assign ack = high | (core_ack & ~low);
endmodule
