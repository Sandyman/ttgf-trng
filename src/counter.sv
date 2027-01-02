/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module counter(
    input  wire clk,
    input  wire rst_n,
    input  wire ring_en,
    input  wire [3:0] ro,
    input  wire [1:0] sel,
    output wire [7:0] count,
    output wire valid
);

    (* ASYNC_REG = "true" *) logic reset_stage1, reset_stage2;
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            reset_stage1 <= 1'b0;
            reset_stage2 <= 1'b0;
        end else begin
            reset_stage1 <= 1'b1;
            reset_stage2 <= reset_stage1;
        end
    end

    (* ASYNC_REG = "true" *) logic [3:0] ro_stage1, ro_stage2;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            ro_stage1 <= '0;
            ro_stage2 <= '0;
        end else begin
            ro_stage1 <= ro;
            ro_stage2 <= ro_stage1;
        end
    end

    (* ASYNC_REG = "true" *) logic [1:0] sel_stage1, sel_stage2;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            sel_stage1 <= 2'b00;
            sel_stage2 <= 2'b00;
        end else begin
            sel_stage1 <= sel;
            sel_stage2 <= sel_stage1;
        end
    end

    (* ASYNC_REG = "true" *) logic ring_en_stage1, ring_en_stage2;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            ring_en_stage1 <= 1'b0;
            ring_en_stage2 <= 1'b0;
        end else begin
            ring_en_stage1 <= ring_en;
            ring_en_stage2 <= ring_en_stage1;
        end
    end

    logic [1:0] startup_counter;
    logic [7:0] window_counter;
    logic [7:0] edge_counter;
    logic [7:0] completed_count;
    logic [1:0] prev_sel_stage2;
    logic prev_ring_en_stage2;

    logic selected_source, prev_source;
    assign selected_source = ro_stage2[sel_stage2];

    logic pos_edge;
    assign pos_edge = selected_source & !prev_source;

    logic frequency_valid;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            prev_ring_en_stage2 <= 1'b0;
            prev_sel_stage2 <= 2'b0;
            startup_counter <= 2'b0;
            prev_source <= 1'b0;
            window_counter <= '0;
            edge_counter <= '0;
            completed_count <= '0;
            frequency_valid <= 1'b0;
        end else begin
            if (prev_sel_stage2 != sel_stage2 || prev_ring_en_stage2 != ring_en_stage2) begin
                frequency_valid <= 1'b0;
                window_counter <= '0;
                edge_counter <= '0;
                prev_source <= selected_source;
            end else begin
                if (startup_counter < 2'b11) begin
                    startup_counter <= startup_counter + 1'b1;
                    if (startup_counter == 2'b10) begin
                        prev_source <= selected_source;
                    end
                end else begin
                    if (window_counter == 8'b11111111) begin
                        completed_count <= edge_counter + pos_edge;
                        edge_counter <= '0;
                        frequency_valid <= 1'b1;
                    end else if (pos_edge) begin
                        edge_counter <= edge_counter + 1'b1;
                    end
                    window_counter <= window_counter + 1'b1;
                    prev_source <= selected_source;
                end
            end
            prev_ring_en_stage2 <= ring_en_stage2;
            prev_sel_stage2 <= sel_stage2;
        end
    end

    assign count = completed_count;
    assign valid = frequency_valid;

endmodule

`default_nettype wire
