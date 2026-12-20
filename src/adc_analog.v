// SPDX-FileCopyrightText: © 2026 Thomas McDonagh
// SPDX-License-Identifier: Apache-2.0
//
// adc_analog: on-chip analog macro (guitar input buffer, bypass mux, VCM
// reference, probe buffer, 2nd-order switched-capacitor delta-sigma modulator).
//
// Empty black box for synthesis and top-level LVS. Under `ifdef SIM_ANALOG, a
// real-valued behavioural 2nd-order 1-bit CIFB modulator (input gain 1/4,
// feedback gains 1/4 and 1/8, feedback from adc_fb where 1 = +full scale,
// comparator updated shortly after mod_clk rises). Set u_analog.vin in
// [-1.0, +1.0] hierarchically from the testbench.

`default_nettype none
`ifdef SIM_ANALOG
`timescale 1ns / 1ps
`endif

module adc_analog (
    inout  wire VDPWR,
    inout  wire VGND,
    inout  wire ua0,
    inout  wire ua1,
    inout  wire ua2,
    inout  wire ua3,
    input  wire sel_ext,
    input  wire probe_en,
    input  wire mod_clk,
    input  wire adc_fb,
    output wire adc_bit
);
`ifdef SIM_ANALOG
  localparam real V_CLIP = 1.0;

  real vin = 0.0;
  real v1  = 0.0;
  real v2  = 0.0;
  real fb, v1_nx, v2_nx;

  reg bit_r = 1'b0;
  assign adc_bit = bit_r;

  always @(posedge mod_clk) begin
    #1;
    fb    = (adc_fb === 1'b1) ? 1.0 : -1.0;
    v1_nx = v1 + 0.25 * (vin - fb);
    v2_nx = v2 + 0.25 * v1 - 0.125 * fb;
    if (v1_nx >  V_CLIP) v1_nx =  V_CLIP;
    if (v1_nx < -V_CLIP) v1_nx = -V_CLIP;
    if (v2_nx >  V_CLIP) v2_nx =  V_CLIP;
    if (v2_nx < -V_CLIP) v2_nx = -V_CLIP;
    v1    = v1_nx;
    v2    = v2_nx;
    bit_r <= (v2 >= 0.0);
  end
`endif
endmodule
