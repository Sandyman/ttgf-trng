/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module sampler(
    input  wire clk,
    input  wire rst_n,
    input  wire ring_en,
    input  wire [3:0] rings,
    input  wire lfsr,
    input  wire [2:0] source_sel,
    input  wire [1:0] rate_div,
    output wire [7:0] sample,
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

    (* ASYNC_REG = "true" *) logic [2:0] sel_stage1, sel_stage2;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            sel_stage1 <= 3'b000;
            sel_stage2 <= 3'b000;
        end else begin
            sel_stage1 <= source_sel;
            sel_stage2 <= sel_stage1;
        end
    end

    (* ASYNC_REG = "true" *) logic [1:0] rate_stage1, rate_stage2;
    always_ff @(posedge clk or negedge reset_stage2) begin
        if (!reset_stage2) begin
            rate_stage1 <= 2'b00;
            rate_stage2 <= 2'b00;
        end else begin
            rate_stage1 <= rate_div;
            rate_stage2 <= rate_stage1;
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

    logic xored_rings;
    assign xored_rings = ^rings;

    logic selected_source;
    always_comb begin
        case (sel_stage2)
        3'b000: selected_source = rings[0];
        3'b001: selected_source = rings[1];
        3'b010: selected_source = rings[2];
        3'b011: selected_source = rings[3];
        3'b100: selected_source = xored_rings;
        3'b101: selected_source = lfsr;
        3'b110: selected_source = 1'b0;
        3'b111: selected_source = 1'b1;
        default: selected_source = 1'b0;
        endcase
    end

    (* ASYNC_REG = "true" *) logic sample_stage1, sample_stage2;
    always_ff @(posedge clk) begin
        if (!reset_stage2) begin
            sample_stage1 <= 1'b0;
            sample_stage2 <= 1'b0;
        end else begin
            sample_stage1 <= selected_source;
            sample_stage2 <= sample_stage1;
        end
    end

    logic [1:0] prev_rate_stage2;
    logic [2:0] prev_sel_stage2;
    logic prev_ring_en_stage2;

    logic settings_changed;
    assign settings_changed =   prev_rate_stage2 != rate_stage2 ||
                                prev_ring_en_stage2 != ring_en_stage2 ||
                                prev_sel_stage2 != sel_stage2;

    logic [15:0] sample_rate_counter;
    always_ff @(posedge clk) begin
        if (!reset_stage2) begin
            sample_rate_counter <= 16'b0;
        end else if (settings_changed) begin
            sample_rate_counter <= 16'b0;
        end else begin
            sample_rate_counter <= sample_rate_counter + 1;
        end
    end

    logic sample_enable;
    always_comb begin
        sample_enable = 1'b0;
        case (rate_stage2)
        2'b00: begin
            if (sample_rate_counter[3:0] == 4'b1111) begin
                sample_enable = 1'b1;
            end
        end
        2'b01: begin
            if (sample_rate_counter[7:0] == 8'b11111111) begin
                sample_enable = 1'b1;
            end
        end
        2'b10: begin
            if (sample_rate_counter[11:0] == 12'b111111111111) begin
                sample_enable = 1'b1;
            end
        end
        2'b11: begin
            if (sample_rate_counter[15:0] == 16'b1111111111111111) begin
                sample_enable = 1'b1;
            end
        end
        default: /* do nothing */ ;
        endcase
    end

    logic [2:0] sample_counter;
    logic [7:0] sampled_bits;
    logic [7:0] completed_sample;
    logic sample_valid;

    always_ff @(posedge clk) begin
        if (!reset_stage2) begin
            prev_rate_stage2 <= 2'b0;
            prev_ring_en_stage2 <= 1'b0;
            prev_sel_stage2 <= 3'b0;
            sampled_bits <= 8'b0;
            sample_counter <= 3'b0;
            sample_valid <= 1'b0;
            completed_sample <= 8'b0;
        end else begin
            if (settings_changed) begin
                sample_counter <= 3'b0;
            end else if (sample_enable) begin
                sampled_bits <= {sampled_bits[6:0], sample_stage2};
                sample_counter <= sample_counter + 1;
                if (sample_counter == 3'h7) begin
                    completed_sample <= {sampled_bits[6:0], sample_stage2};
                    sample_valid <= !sample_valid;
                end
            end

            prev_rate_stage2 <= rate_stage2;
            prev_ring_en_stage2 <= ring_en_stage2;
            prev_sel_stage2 <= sel_stage2;
        end
    end

    assign valid = sample_valid;
    assign sample = completed_sample;

endmodule
