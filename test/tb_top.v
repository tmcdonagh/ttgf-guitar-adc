`default_nettype none
`timescale 1ns / 1ps

// Top bench (test_top.py): the digital stub top with named signals so the
// shared I2SMaster driver (clk, bclk, lrclk, sdin, sdout) works unchanged.
module tb_top ();
  reg  clk = 1'b0;
  reg  rst_n = 1'b0;
  reg  bclk = 1'b0, lrclk = 1'b0;
  reg  sdin = 1'b0;          // not connected (I2SMaster drives it)
  reg  dbg = 1'b1;           // ui[2], modulator bit on uo[1] and uo[3]
  reg  ext = 1'b0;           // ui[3], external loop bit
  reg  cfg_ext = 1'b1;       // ui[4]
  wire [7:0] uo, uio_out, uio_oe;
  wire sdout = uo[0], fb = uo[1], raw = uo[3], clip = uo[4], mod_clk = uo[5];

  tt_um_tmcdonagh_guitar_adc u_top (
      .ui_in({3'b000, cfg_ext, ext, dbg, lrclk, bclk}), .uo_out(uo),
      .uio_in(8'h00), .uio_out(uio_out), .uio_oe(uio_oe), .ena(1'b1), .clk(clk),
      .rst_n(rst_n));
endmodule
