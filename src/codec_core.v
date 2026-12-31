// SPDX-FileCopyrightText: © 2026 Thomas McDonagh
// SPDX-License-Identifier: Apache-2.0
//
// codec_core: the digital macro of the mono I2S codec, ADC only (spec
// Revision 1: the DAC moves to a later project; src/dac_dsm.v stays in the
// repo, but is not instantiated here).
//
//   ADC: comparator bit (adc_bit_int from the on-chip loop, or adc_bit_ext
//        from the fallback pin, chosen by cfg_adc_ext) is registered on
//        mod_ce; that register is THE modulator bitstream: it drives
//        adc_fb (feedback to the on-chip loop) and `decim`, and with
//        cfg_dbg = 1 also the pins adc_fb_pin (feedback to an external
//        loop) and adc_raw (debug tap).
//        The decimator's newest sample (it holds until the next one) is
//        what the I2S slave latches at each LRCLK fall (mono: both slots).
//   I2S: transmit only. The slave's receive side has no data input (sdin
//        tied 0) and its outputs are unused, so synthesis removes it.
//
// Clocking: a free-running clk/4 divider (reset by rst_n) makes mod_clk (50 %
// duty; the analog loop's clock) and the clock gate. Everything except the
// divider, mod_clk and the modulator bit register runs on gclk, which is clk
// with one cycle in four skipped: the one in which the analog loop takes its
// input sample (below). gclk has 384 cycles per output frame.
//
// clip: any decimator clip (R17: per sample) loads a counter of 1920 output
// frames (= 40 ms at 48 kHz, counted in frames not clk to stay small);
// clip stays high while it is non-zero, so every clipping sample gives
// >= 40 ms on the LED.
//
// The decimator, and with it the clip LED, runs only while the I2S slave is locked. The
// modulator (adc_fb, mod_clk) always runs.
//
// cfg_dbg = 0 (normal use) holds adc_fb_pin and adc_raw at 0: they would switch
// 20 ns before the loop's input sample, and a pin's driver moves far more
// charge than the gates in here. The external loop needs cfg_dbg = 1.
//
// cfg_adc_ext and cfg_dbg cross from pins: 2-FF synchronizers.
//
// Analog-facing timing contract (Plans 2/3 design the loop against this;
// edges are clk rising edges, div = the clk/4 counter):
//   - adc_bit_int / adc_bit_ext are sampled on the clk edge half a clk
//     BEFORE mod_clk falls (div 3 -> 0); adc_fb (and adc_fb_pin, adc_raw)
//     change on that same edge. The comparator must be settled before it, i.e.
//     1.5 clk after mod_clk rises.
//   - The quiet cycle. The loop takes its input sample where mod_clk falls,
//     and every edge of the core's clock shakes the supplies. gclk has no
//     pulse in the clk cycle that starts at div 3 -> 0: neither at that rising
//     edge nor at the falling edge, half a clk later, that launches mod_clk's
//     fall. The last gclk edge is then one clk before mod_clk falls and the
//     next one half a clk after. Only the few flops on clk itself switch.
//   - mod_clk changes on FALLING clk edges (it also hands the phase to gclk
//     with half a clk of margin on both sides, see `mod_ce`).
//   - mod_clk is held low in reset (div = 0).
//   - Polarity everywhere: 1 = +full-scale feedback, 0 = -full-scale.
//   - The comparator inputs are deliberately NOT synchronized: a 2-FF
//     synchronizer would add 0.5 T of excess loop delay, breaking the
//     bench loop (d = 0.36, docs/bench-fallback.md) and the SC phase plan.
//     The analog side must instead meet setup/hold to the sampling edge.
//   - uo[5] = mod_clk in the stub is needed by the FPGA/bench to decimate
//     the raw stream on uo[3] (FR-8, with cfg_dbg = 1); keep a mod_clk tap in the real top.
//   - The decimator rings (24 x 16 non-reset flops) rotate on every gclk,
//     even at idle: a continuous substrate/supply aggressor next
//     to the loop (plan guard rings / separate straps / differential loop).
`default_nettype none

// Glitch-free clock gate: gclk = clk while en, sampled before clk rises.
// CODEC_ICG (set by the macro's harden config) uses the library's cell.
module codec_clkgate (
    input  wire clk,
    input  wire en,
    output wire gclk
);
`ifdef CODEC_ICG
  gf180mcu_fd_sc_mcu7t5v0__icgtp_4 u_icg (.CLK(clk), .E(en), .TE(1'b0), .Q(gclk));
`else
  reg en_q;                         // changes only while clk is low
  always @(negedge clk) en_q <= en;
  assign gclk = clk & en_q;
`endif
endmodule

module codec_core (
    input  wire clk,
    input  wire rst_n,
    input  wire bclk,
    input  wire lrclk,
    input  wire adc_bit_int,    // comparator, on-chip loop
    input  wire adc_bit_ext,    // comparator, external (pin threshold)
    input  wire cfg_adc_ext,    // 0 = on-chip loop, 1 = external
    input  wire cfg_dbg,        // 1 = modulator bit on adc_fb_pin and adc_raw
    output wire adc_sd,         // I2S data to the master (ADC)
    output wire adc_fb,         // modulator bit = loop feedback (1 = +FS)
    output wire adc_fb_pin,     // the same for an external loop, 0 unless cfg_dbg
    output wire adc_raw,        // modulator bitstream (debug), 0 unless cfg_dbg
    output reg  mod_clk,        // clk/4, 50 % duty, on falling clk edges
    output reg  clip            // clip LED (stretched, registered)
);
  // ---------------- reset: starts at once, ends on a clk edge ----------------
  // A glitch on the pin that is long enough to reset these two flops becomes a reset of
  // at least one clk, so it cannot reset only a part of the state machines. Reset ends on a
  // falling edge: half a clk away from the edges of clk and gclk, whatever their skew.
  reg [1:0] rst_s;
  always @(negedge clk or negedge rst_n)
    if (!rst_n) rst_s <= 2'b00;
    else        rst_s <= {rst_s[0], 1'b1};
  wire core_rst_n = rst_s[1];

  // ---------------- on clk: clk/4, mod_clk, modulator bit, clock gate ----------------
  reg [1:0] div;
  reg       mbit;
  reg [1:0] cfg_s, dbg_s;           // on gclk
  always @(posedge clk or negedge core_rst_n)
    if (!core_rst_n) begin
      div  <= 2'd0;
      mbit <= 1'b0;
    end else begin
      div <= div + 2'd1;
      if (div == 2'd3) mbit <= cfg_s[1] ? adc_bit_ext : adc_bit_int;
    end
  always @(negedge clk or negedge core_rst_n)
    if (!core_rst_n) mod_clk <= 1'b0;
    else        mod_clk <= div[1];
  assign adc_fb     = mbit;
  assign adc_fb_pin = mbit & dbg_s[1];
  assign adc_raw    = mbit & dbg_s[1];

  wire gclk;
  codec_clkgate u_gate (.clk(clk), .en(div != 2'd3), .gclk(gclk));

  // ---------------- on gclk from here ----------------
  // mod_ce: the first gclk edge after mbit changed. mod_clk is high at the
  // last gclk edge of a period and low at the first; it moves on falling clk
  // edges, so neither setup nor hold depends on the skew between the clocks.
  reg mod_d;
  always @(posedge gclk or negedge core_rst_n)
    if (!core_rst_n) begin
      cfg_s <= 2'b00;
      dbg_s <= 2'b00;
      mod_d <= 1'b0;
    end else begin
      cfg_s <= {cfg_s[0], cfg_adc_ext};
      dbg_s <= {dbg_s[0], cfg_dbg};
      mod_d <= mod_clk;
    end
  wire mod_ce = mod_d & ~mod_clk;

  // ---------------- ADC decimator ----------------
  // It starts at the first LRCLK fall after the I2S slave has locked. Its sample then comes
  // 217-230 gclk after an LRCLK fall (it moves inside that window from frame to frame), more
  // than 150 away from the next one, where the I2S slave takes it. Started at any other time
  // the two could meet, and samples would be sent twice or not at all.
  reg         aligned;
  wire        frame_start, locked;
  always @(posedge gclk or negedge core_rst_n)
    if (!core_rst_n)      aligned <= 1'b0;
    else if (!locked)     aligned <= 1'b0;
    else if (frame_start) aligned <= 1'b1;
  wire [15:0] adc_sample;
  wire        adc_valid, adc_clip;
  decim u_decim (.clk(gclk), .rst_n(aligned), .mod_ce(mod_ce), .bit_in(mbit),
                 .sample(adc_sample), .sample_valid(adc_valid), .clip(adc_clip));

  // ---------------- I2S ----------------
  wire [15:0] rx_sample;
  wire        rx_valid;
  i2s_slave u_i2s (.clk(gclk), .rst_n(core_rst_n), .bclk(bclk), .lrclk(lrclk),
                   .sdin(1'b0), .sdout(adc_sd), .tx_sample(adc_sample),
                   .rx_sample(rx_sample), .rx_valid(rx_valid),
                   .frame_start(frame_start), .locked(locked));

  // ---------------- clip stretcher (frames) ----------------
  // clip is registered (1 clk after the counter) so the output pad path
  // starts at a flop
  reg [10:0] clip_cnt;
  always @(posedge gclk or negedge core_rst_n)
    if (!core_rst_n) begin
      clip_cnt <= 11'd0;
      clip     <= 1'b0;
    end else begin
      clip <= (clip_cnt != 11'd0);
      if (adc_valid) begin
        if (adc_clip)             clip_cnt <= 11'd1920;
        else if (clip_cnt != 0)   clip_cnt <= clip_cnt - 11'd1;
      end
    end

  wire _unused = &{1'b0, rx_valid, rx_sample};
endmodule
