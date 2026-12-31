/*
 * Copyright (c) 2026 Thomas McDonagh
 * SPDX-License-Identifier: Apache-2.0
 *
 * Top level of the mixed-signal guitar ADC. The layout is assembled by
 * scripts/assemble_top.py (Magic): the hardened digital macro (codec_core) and
 * the analog macro (adc_analog) are placed in the TT analog 2x2 DEF and wired
 * to the pins and supply stripes. This file is the matching structural netlist
 * (used for top-level LVS, TT precheck power-pin / syntax checks, and
 * chip-level simulation with -DSIM_ANALOG).
 */

`default_nettype none

module tt_um_tmcdonagh_guitar_adc (
    input  wire       VGND,
    input  wire       VDPWR,    // 3.3v core power supply
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    inout  wire [7:0] ua,       // Analog pins, only ua[5:0] can be used
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire adc_bit_int;
  wire adc_fb;
  wire mod_clk;

  codec_core u_core (
`ifndef SIM_ANALOG
      .VDPWR      (VDPWR),
      .VGND       (VGND),
`elsif USE_POWER_PINS
      .VDPWR      (VDPWR),
      .VGND       (VGND),
`endif
      .clk        (clk),
      .rst_n      (rst_n),
      .bclk       (ui_in[0]),
      .lrclk      (ui_in[1]),
      .adc_bit_int(adc_bit_int),
      .adc_bit_ext(ui_in[3]),
      .cfg_adc_ext(ui_in[4]),
      .cfg_dbg    (ui_in[2]),
      .adc_sd     (uo_out[0]),
      .adc_fb     (adc_fb),
      .adc_fb_pin (uo_out[1]),
      .adc_raw    (uo_out[3]),
      .mod_clk    (mod_clk),
      .clip       (uo_out[4])
  );

  adc_analog u_analog (
      .VDPWR   (VDPWR),
      .VGND    (VGND),
      .ua0     (ua[0]),
      .ua1     (ua[1]),
      .ua2     (ua[2]),
      .ua3     (ua[3]),
      .sel_ext (ui_in[5]),
      .probe_en(ui_in[6]),
      .mod_clk (mod_clk),
      .adc_fb  (adc_fb),
      .adc_bit (adc_bit_int)
  );

  assign uo_out[5] = mod_clk;

  // Unused digital outputs shorted to VGND in top-level metal (no tie cells)
  assign uo_out[2]   = VGND;
  assign uo_out[7:6] = {2{VGND}};
  assign uio_out     = {8{VGND}};
  assign uio_oe      = {8{VGND}};

endmodule
