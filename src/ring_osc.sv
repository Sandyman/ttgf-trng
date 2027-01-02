/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module ring_osc #(
    parameter int STAGES = 5    // must be odd
) (
    input logic     enable,
    output logic    out
);

logic [STAGES:0] chain;

assign chain[0] = chain[STAGES] & enable;

for (genvar i = 0; i < STAGES; i++) begin : gen_stage
    inverter u_inv (
        .in  (chain[i]),
        .out (chain[i+1])
    );
end

assign out = chain[STAGES];

endmodule

`default_nettype wire
