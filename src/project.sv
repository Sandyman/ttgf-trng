/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

module tt_um_sandyman_trng (
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  logic [7:0] view_data;

  // All output pins must be assigned. If not used, assign to 0.
  assign uio_out[7:2] = '0;
  assign uio_oe[7:2]  = '0;

  assign uio_oe[1:0] = 2'b11;

  logic [2:0] source_sel;
  assign source_sel = ui_in[2:0];

  logic [1:0] rate_div;
  assign rate_div = ui_in[6:5];

  logic [1:0] view_sel;
  assign view_sel = ui_in[4:3];

  // List all unused inputs to prevent warnings
  logic _unused;
  assign _unused = &{ena, clk, rst_n, 1'b0, uio_in, ui_in[4:3], source_sel, rate_div};

  logic enable;
  assign enable = ui_in[7];

  logic [3:0] out;
  for (genvar r = 0; r < 4; r++) begin : gen_ring_osc
      ring_osc #(
        .STAGES((4 << r) + 1) // 5, 9, 17, 33
      ) u_ro (
          .enable (enable),
          .out    (out[r])
      );
  end

  logic [3:0] div;
  for (genvar r = 0; r < 4; r++) begin : gen_divider
    divider u_div(
      .rst_n      (rst_n),
      .ring_clk   (out[r]),
      .out        (div[r])
    );
  end

  logic [7:0] frequency_count;
  logic frequency_valid;

  counter fc(
    .clk(clk),
    .rst_n(rst_n),
    .ring_en(enable),
    .ro(div),
    .sel(source_sel[1:0]),
    .count(frequency_count),
    .valid(frequency_valid)
  );

  logic [12:0] lfsr;

  logic xored_rings;
  assign xored_rings = ^out;

  logic selected_source;
  always_comb begin
    case (source_sel)
      3'b000: selected_source = out[0];
      3'b001: selected_source = out[1];
      3'b010: selected_source = out[2];
      3'b011: selected_source = out[3];
      3'b100: selected_source = xored_rings;
      3'b101: selected_source = lfsr[0];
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

  assign uio_out[0] = sample_valid;
  assign uio_out[1] = frequency_valid;

  logic [3:0] divider;

  always_comb begin
    case (view_sel)
      2'b00: view_data = completed_sample;
      2'b01: view_data = frequency_count;
      default: view_data = '0;
    endcase
  end

  assign uo_out = view_data;  // DATA

  logic [3:0] taps;
  logic tap_dst;

  assign taps = {lfsr[0], lfsr[1], lfsr[3], lfsr[4]};
  assign tap_dst = ^taps;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      lfsr <= 13'h1;
    end else begin
      lfsr <= {tap_dst, lfsr[12:1]};
    end
  end

endmodule

`default_nettype wire
