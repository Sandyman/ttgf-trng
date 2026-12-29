/*
 * Copyright (c) 2026 Sander Huijsen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`timescale 1ns / 1ps

// Inverter that survives synthesis, so chains of any length are preserved.
(* keep_hierarchy *)
module inverter (
    input  wire in,
    (* keep *)
    output wire out
);

`ifdef SIM
    // Behavioral model with a delay, so simulated ring oscillators can toggle.
    assign #1 out = ~in;
`else
    // Direct standard cell instantiation (GF180MCU, 7-track library).
    (* keep, dont_touch = "true" *)
    gf180mcu_fd_sc_mcu7t5v0__inv_1 u_inv (
        .I  (in),
        .ZN (out)
    );
`endif

endmodule

`default_nettype wire
