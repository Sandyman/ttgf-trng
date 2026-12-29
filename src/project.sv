/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none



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

  // All output pins must be assigned. If not used, assign to 0.
  assign uio_out = 0;
  assign uio_oe  = 0;

  logic [2:0] source_sel;
  assign source_sel = ui_in[2:0];

  logic [1:0] rate_div;
  assign rate_div = ui_in[6:5];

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

  assign uo_out[3:0] = out;
  assign uo_out[7:5] = '0;

  logic selected_ring;

  always_comb begin
    case (source_sel)
      3'b000: selected_ring = out[0];
      3'b001: selected_ring = out[1];
      3'b010: selected_ring = out[2];
      3'b011: selected_ring = out[3];
      default: selected_ring = 1'b0;
    endcase
  end

  (* ASYNC_REG = "true" *) logic sample_stage1, sample_stage2;

  always_ff @(posedge clk) begin
    if (!rst_n) begin
      sample_stage1 <= 1'b0;
      sample_stage2 <= 1'b0;
    end else begin
      sample_stage1 <= selected_ring;
      sample_stage2 <= sample_stage1;
    end
  end

  assign uo_out[4] = sample_stage2;

endmodule

`default_nettype wire
