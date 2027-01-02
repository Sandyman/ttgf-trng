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

    // Hold the stages in reset until two ring-clock edges after rst_n rises.
    always_ff @(posedge ring_clk or negedge rst_n) begin
        if (!rst_n) begin
            reset_stage1 <= 1'b1;
            reset_stage2 <= 1'b1;
        end else begin
            reset_stage1 <= 1'b0;
            reset_stage2 <= reset_stage1;
        end
    end

    wire divider_rst_n;

`ifdef SIM
    assign divider_rst_n = ~reset_stage2;
`else
    // The reset release drives all six stages; use the stronger simulated cell.
    (* keep, dont_touch = "true" *)
    gf180mcu_fd_sc_mcu7t5v0__inv_2 u_reset_release (
        .I  (reset_stage2),
        .ZN (divider_rst_n)
    );
`endif

    logic [5:0] divided;
    wire [5:0] divided_next;

    for (genvar stage = 0; stage < 6; stage++) begin : gen_feedback
`ifdef SIM
        assign divided_next[stage] = ~divided[stage];
`else
        // Keep the feedback cell consistent with the transistor timing model.
        (* keep, dont_touch = "true" *)
        gf180mcu_fd_sc_mcu7t5v0__inv_1 u_feedback (
            .I  (divided[stage]),
            .ZN (divided_next[stage])
        );
`endif
    end

    // Presetting every stage keeps the derived clocks high during reset.
    always_ff @(posedge ring_clk or negedge divider_rst_n) begin
        if (!divider_rst_n) begin
            divided[0] <= 1'b1;
        end else begin
            divided[0] <= divided_next[0];
        end
    end

    // Each stage divides the preceding stage's clock by two.
    for (genvar stage = 1; stage < 6; stage++) begin : gen_divide
        always_ff @(posedge divided[stage-1] or negedge divider_rst_n) begin
            if (!divider_rst_n) begin
                divided[stage] <= 1'b1;
            end else begin
                divided[stage] <= divided_next[stage];
            end
        end
    end

    assign out = divided[5];

endmodule

`default_nettype wire
