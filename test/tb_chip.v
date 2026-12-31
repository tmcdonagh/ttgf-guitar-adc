`default_nettype none
`timescale 1ns / 1ps

// Chip-level bench (test_chip.py): the real mixed-signal top (src/project.v)
// with codec_core + behavioural adc_analog (-DSIM_ANALOG).
module tb_chip ();
  reg  clk = 1'b0;
  reg  rst_n = 1'b0;
  reg  bclk = 1'b0, lrclk = 1'b0;
  reg  sdin = 1'b0;          // not connected (I2SMaster drives it)
  reg  dbg = 1'b1;           // ui[2], modulator bit on uo[1] and uo[3]
  reg  ext = 1'b0;           // ui[3], external loop bit
  reg  cfg_ext = 1'b0;       // ui[4], 0 = on-chip analog loop
  reg  sel_ext = 1'b0;       // ui[5], analog input mux select
  reg  probe_en = 1'b0;      // ui[6], analog probe buffer enable
  reg  ui7 = 1'b0;           // ui[7], spare
  wire [7:0] uo, uio_out, uio_oe;
  wire [7:0] ua;
  wire sdout = uo[0], fb = uo[1], raw = uo[3], clip = uo[4], mod_clk = uo[5];

  tt_um_tmcdonagh_guitar_adc u_top (
      .VGND   (1'b0),
      .VDPWR  (1'b1),
      .ui_in  ({ui7, probe_en, sel_ext, cfg_ext, ext, dbg, lrclk, bclk}),
      .uo_out (uo),
      .uio_in (8'h00),
      .uio_out(uio_out),
      .uio_oe (uio_oe),
      .ua     (ua),
      .ena    (1'b1),
      .clk    (clk),
      .rst_n  (rst_n)
  );
endmodule
