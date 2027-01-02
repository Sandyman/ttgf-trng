/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module sampler(
    input  wire clk,
    input  wire rst_n,
    input  wire [3:0] rings,
    input  wire lfsr,
    input  wire [2:0] source_sel,
    input  wire [1:0] rate_div,
    output wire [7:0] sample,
    output wire valid
);

  logic xored_rings;
  assign xored_rings = ^rings;

  logic selected_source;
  always_comb begin
    case (source_sel)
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
    if (!rst_n) begin
      sample_stage1 <= 1'b0;
      sample_stage2 <= 1'b0;
    end else begin
      sample_stage1 <= selected_source;
      sample_stage2 <= sample_stage1;
    end
  end

  logic [15:0] sample_rate_counter;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      sample_rate_counter <= 16'b0;
    end else begin
      sample_rate_counter <= sample_rate_counter + 1;
    end
  end

  logic sample_enable;

  always_comb begin
    sample_enable = 1'b0;
    case (rate_div)
      2'b00: begin
        if (sample_rate_counter[3:0] == 4'b1111)
          sample_enable = 1'b1;
      end
      2'b01: begin
        if (sample_rate_counter[7:0] == 8'b11111111)
          sample_enable = 1'b1;
      end
      2'b10: begin
        if (sample_rate_counter[11:0] == 12'b111111111111)
          sample_enable = 1'b1;
      end
      2'b11: begin
        if (sample_rate_counter[15:0] == 16'b1111111111111111)
          sample_enable = 1'b1;
      end
      default: /* do nothing */ ;
    endcase
  end

  logic [2:0] sample_counter;
  logic [7:0] sampled_bits;
  logic [7:0] completed_sample;
  logic sample_valid;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      sampled_bits <= 8'b0;
      sample_counter <= 3'b0;
      sample_valid <= 1'b0;
      completed_sample <= 8'b0;
    end else if (sample_enable) begin
      sampled_bits <= {sampled_bits[6:0], sample_stage2};
      sample_counter <= sample_counter + 1;
      if (sample_counter == 3'h7) begin
        completed_sample <= {sampled_bits[6:0], sample_stage2};
        sample_valid <= !sample_valid;
      end
    end
  end

  assign valid = sample_valid;
  assign sample = completed_sample;

endmodule
