// A 2x2 network-on-chip: four copies of the OpenPiton router (dynamic_node, Princeton
// University, BSD licence, source inside the ORFS image) and the wires between them.
//
//        x=0        x=1
//   y=0  router 0 - router 1        router number = 2*y + x
//           |          |            east = larger x, south = larger y
//   y=1  router 2 - router 3
//
// Each router has a local port for the circuit next to it. One 64-bit word (a "flit") moves
// when valid is 1. The receiver gives the slot back with a one-cycle pulse on yummy.
// First flit of a message: [63:50] chip, [49:42] x, [41:34] y, [32:30] 0, [29:22] number of
// flits that follow.
module noc2x2 (
    input  wire         clk,
    input  wire         reset_in,       // active high
    input  wire [255:0] local_in_data,  // 64 bits per router, router 0 in the low bits
    input  wire [3:0]   local_in_valid,
    output wire [3:0]   local_in_yummy,
    output wire [255:0] local_out_data,
    output wire [3:0]   local_out_valid,
    input  wire [3:0]   local_out_yummy
);
    // Wires leaving each router. An edge without a neighbour receives zeros.
    wire [255:0] n_data, e_data, s_data, w_data;  // 64 bits per router, like the local ports
    wire [3:0] n_valid, e_valid, s_valid, w_valid;
    wire [3:0] n_yummy, e_yummy, s_yummy, w_yummy;

    dynamic_node_top_wrap r0 (
        .clk(clk), .reset_in(reset_in), .myLocX(8'd0), .myLocY(8'd0), .myChipID(14'd0),
        .dataIn_N(64'd0), .validIn_N(1'b0), .yummyIn_N(1'b0),
        .dataIn_W(64'd0), .validIn_W(1'b0), .yummyIn_W(1'b0),
        .dataIn_E(w_data[127:64]), .validIn_E(w_valid[1]), .yummyIn_E(w_yummy[1]),
        .dataIn_S(n_data[191:128]), .validIn_S(n_valid[2]), .yummyIn_S(n_yummy[2]),
        .dataIn_P(local_in_data[63:0]), .validIn_P(local_in_valid[0]), .yummyIn_P(local_out_yummy[0]),
        .dataOut_N(n_data[63:0]), .validOut_N(n_valid[0]), .yummyOut_N(n_yummy[0]),
        .dataOut_E(e_data[63:0]), .validOut_E(e_valid[0]), .yummyOut_E(e_yummy[0]),
        .dataOut_S(s_data[63:0]), .validOut_S(s_valid[0]), .yummyOut_S(s_yummy[0]),
        .dataOut_W(w_data[63:0]), .validOut_W(w_valid[0]), .yummyOut_W(w_yummy[0]),
        .dataOut_P(local_out_data[63:0]), .validOut_P(local_out_valid[0]), .yummyOut_P(local_in_yummy[0]),
        .thanksIn_P());

    dynamic_node_top_wrap r1 (
        .clk(clk), .reset_in(reset_in), .myLocX(8'd1), .myLocY(8'd0), .myChipID(14'd0),
        .dataIn_N(64'd0), .validIn_N(1'b0), .yummyIn_N(1'b0),
        .dataIn_E(64'd0), .validIn_E(1'b0), .yummyIn_E(1'b0),
        .dataIn_W(e_data[63:0]), .validIn_W(e_valid[0]), .yummyIn_W(e_yummy[0]),
        .dataIn_S(n_data[255:192]), .validIn_S(n_valid[3]), .yummyIn_S(n_yummy[3]),
        .dataIn_P(local_in_data[127:64]), .validIn_P(local_in_valid[1]), .yummyIn_P(local_out_yummy[1]),
        .dataOut_N(n_data[127:64]), .validOut_N(n_valid[1]), .yummyOut_N(n_yummy[1]),
        .dataOut_E(e_data[127:64]), .validOut_E(e_valid[1]), .yummyOut_E(e_yummy[1]),
        .dataOut_S(s_data[127:64]), .validOut_S(s_valid[1]), .yummyOut_S(s_yummy[1]),
        .dataOut_W(w_data[127:64]), .validOut_W(w_valid[1]), .yummyOut_W(w_yummy[1]),
        .dataOut_P(local_out_data[127:64]), .validOut_P(local_out_valid[1]), .yummyOut_P(local_in_yummy[1]),
        .thanksIn_P());

    dynamic_node_top_wrap r2 (
        .clk(clk), .reset_in(reset_in), .myLocX(8'd0), .myLocY(8'd1), .myChipID(14'd0),
        .dataIn_S(64'd0), .validIn_S(1'b0), .yummyIn_S(1'b0),
        .dataIn_W(64'd0), .validIn_W(1'b0), .yummyIn_W(1'b0),
        .dataIn_E(w_data[255:192]), .validIn_E(w_valid[3]), .yummyIn_E(w_yummy[3]),
        .dataIn_N(s_data[63:0]), .validIn_N(s_valid[0]), .yummyIn_N(s_yummy[0]),
        .dataIn_P(local_in_data[191:128]), .validIn_P(local_in_valid[2]), .yummyIn_P(local_out_yummy[2]),
        .dataOut_N(n_data[191:128]), .validOut_N(n_valid[2]), .yummyOut_N(n_yummy[2]),
        .dataOut_E(e_data[191:128]), .validOut_E(e_valid[2]), .yummyOut_E(e_yummy[2]),
        .dataOut_S(s_data[191:128]), .validOut_S(s_valid[2]), .yummyOut_S(s_yummy[2]),
        .dataOut_W(w_data[191:128]), .validOut_W(w_valid[2]), .yummyOut_W(w_yummy[2]),
        .dataOut_P(local_out_data[191:128]), .validOut_P(local_out_valid[2]), .yummyOut_P(local_in_yummy[2]),
        .thanksIn_P());

    dynamic_node_top_wrap r3 (
        .clk(clk), .reset_in(reset_in), .myLocX(8'd1), .myLocY(8'd1), .myChipID(14'd0),
        .dataIn_S(64'd0), .validIn_S(1'b0), .yummyIn_S(1'b0),
        .dataIn_E(64'd0), .validIn_E(1'b0), .yummyIn_E(1'b0),
        .dataIn_W(e_data[191:128]), .validIn_W(e_valid[2]), .yummyIn_W(e_yummy[2]),
        .dataIn_N(s_data[127:64]), .validIn_N(s_valid[1]), .yummyIn_N(s_yummy[1]),
        .dataIn_P(local_in_data[255:192]), .validIn_P(local_in_valid[3]), .yummyIn_P(local_out_yummy[3]),
        .dataOut_N(n_data[255:192]), .validOut_N(n_valid[3]), .yummyOut_N(n_yummy[3]),
        .dataOut_E(e_data[255:192]), .validOut_E(e_valid[3]), .yummyOut_E(e_yummy[3]),
        .dataOut_S(s_data[255:192]), .validOut_S(s_valid[3]), .yummyOut_S(s_yummy[3]),
        .dataOut_W(w_data[255:192]), .validOut_W(w_valid[3]), .yummyOut_W(w_yummy[3]),
        .dataOut_P(local_out_data[255:192]), .validOut_P(local_out_valid[3]), .yummyOut_P(local_in_yummy[3]),
        .thanksIn_P());
endmodule
