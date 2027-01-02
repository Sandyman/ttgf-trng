/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module divider (
    input  wire rst_n,
    input  wire ring_clk,
    output wire out
);

    (* ASYNC_REG = "true" *) logic reset_stage1, reset_stage2;

    always_ff @(posedge ring_clk or negedge rst_n) begin
        if (!rst_n) begin
            reset_stage1 <= 1'b0;
            reset_stage2 <= 1'b0;
        end else begin
            reset_stage1 <= 1'b1;
            reset_stage2 <= reset_stage1;
        end
    end

    logic [3:0] counter;

    assign out = counter[3];

    always_ff @(posedge ring_clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            counter <= '0;
        end else begin
            counter <= counter + 1'b1;
        end
    end

endmodule

`default_nettype wire
