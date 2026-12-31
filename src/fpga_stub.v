// SPDX-FileCopyrightText: © 2026 Thomas McDonagh
// SPDX-License-Identifier: Apache-2.0
//
// Digital-only stub top of the guitar ADC (cocotb test_top and FPGA,
// src/fpga_stub.v). NOT listed in info.yaml; src/project.v (the mixed-signal
// ASIC top) has the same module name, so never compile the two together.
//
// Pin map (spec Revision 1, ADC only):
//   ui[0] BCLK   ui[1] LRCLK   ui[3] external loop bit
//   ui[2] 1 = modulator bit on uo[1] and uo[3], 0 = both stay 0
//   ui[4] cfg ADC loop 0 = on-chip, 1 = external
//   ui[5..7] analog cfg pins (Plan 3, analog top): unused here
//   uo[0] ADC data   uo[1] ADC feedback bit   uo[2] spare, tied 0
//   uo[3] raw modulator bits   uo[4] clip LED
//   uo[5] mod_clk (clk/4, stub debug tap)   uo[6..7], uio: 0
// The on-chip comparator does not exist here: adc_bit_int = adc_bit_ext.
`default_nettype none

module tt_um_tmcdonagh_guitar_adc (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  wire adc_sd, adc_fb, adc_fb_pin, adc_raw, mod_clk, clip;

  codec_core u_core (
      .clk(clk), .rst_n(rst_n),
      .bclk(ui_in[0]), .lrclk(ui_in[1]),
      .adc_bit_int(ui_in[3]), .adc_bit_ext(ui_in[3]), .cfg_adc_ext(ui_in[4]),
      .cfg_dbg(ui_in[2]),
      .adc_sd(adc_sd), .adc_fb(adc_fb), .adc_fb_pin(adc_fb_pin), .adc_raw(adc_raw),
      .mod_clk(mod_clk), .clip(clip));

  assign uo_out  = {2'b00, mod_clk, clip, adc_raw, 1'b0, adc_fb_pin, adc_sd};
  assign uio_out = 8'h00;
  assign uio_oe  = 8'h00;

  wire _unused = &{1'b0, ena, uio_in, ui_in[7:5], adc_fb};
endmodule
