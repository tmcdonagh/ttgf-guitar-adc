// SPDX-FileCopyrightText: © 2026 Thomas McDonagh
// SPDX-License-Identifier: Apache-2.0
//
// codec_mult: shared serial multiplier of the codec decimator.
//
// SOURCE: B7 (tt26d-guitar-pedal) src/mult.v, module `mult`, at commit
// 1d9c5b8 (file unchanged since e7a93ec): a 17 x 12 signed-by-unsigned
// shift-add multiplier, 12 iterations. CHANGES for the codec (ruling R2/R16):
//   - module renamed `codec_mult` (B7's `mult` is compiled alongside in
//     co-sim tests);
//   - widths parameterised: AW-bit signed multiplicand a, BW-bit UNSIGNED
//     multiplier b, BW iterations. The codec uses AW = 16 (decimator data,
//     int16) and BW = 15: the half-band coefficient MAGNITUDES are all
//     <= 16384 (HB1 261/1781/9712, HB2 87/368/1069/2757/10161, centre
//     16384 = 2^14), and decim.v applies the coefficient sign itself
//     (one's-complement of a plus an accumulator-init correction), so a
//     signed b is not needed;
//   - p has no reset (loaded on start before any use; area), and a is not
//     captured: the caller holds a and neg until done (area).
//   - radix 4 (2026-12-23): B7's took one bit of b per clk (15 clk); the core's
//     clock now skips one clk in four (codec_core.v), so this one takes two
//     bits per clk, Booth recoded (digits -2..2: no 3a term), 8 iterations.
//     neg = 1 gives -a * b (the digits' signs flip).
// start (one clk) captures b into the low part of p, then NIT
// iterations, one per clk, consume b two bits at a time, LSB first:
//   d   = +- Booth digit of {p[1:0], q}          (q = the bit shifted out last)
//   sum = H + d * a                              ((AW+2)-bit signed)
//   {H, low} <= {sum, low} >>> 2
// so after i iterations H = floor(a * (b's first i digits) / 4^i). After the
// last, {H, low} = +-a * b exactly and done pulses for one clk (p then holds
// until the next start).
// Latency: start sampled at edge E0 -> done = 1 (and p final) after edge
// E(NIT); the consumer registers p at E(NIT+1), and may issue the next start
// in the same cycle (start has priority over iterating).
// Bounds: |d * a| <= 2^AW and |H| <= 2^(AW-1), so sum fits AW+2 bits. b is
// unsigned and zero-extended, so its top digit is never negative (BW odd).

`default_nettype none

module codec_mult #(
    parameter AW = 16,
    parameter BW = 15
) (
    input  wire                     clk,
    input  wire                     rst_n,
    input  wire                     start,
    input  wire signed [AW-1:0]     a,       // hold until done
    input  wire                     neg,     // hold until done
    input  wire        [BW-1:0]     b,
    output wire signed [AW+BW-1:0]  p,
    output reg                      done
);
  localparam NIT = (BW + 1) / 2;           // iterations; BW odd: the top digit is 0 or 1
  localparam LW = 2 * NIT;                 // low part
  localparam CW = $clog2(NIT + 1);         // iteration counter width

  reg signed [AW-1:0] h;     // high part
  reg        [LW-1:0] lo;    // low part, b shifting out at the bottom
  reg                 q;     // the bit of b shifted out last
  reg        [CW-1:0] cnt;   // iterations left (0 = idle)

  wire        sub  = neg ^ (lo[1] & ~(lo[0] & q));         // digit -2, -1
  wire        one  = lo[0] ^ q;                            // digit +-1
  wire        two  = (lo[1] & ~lo[0] & ~q) | (~lo[1] & lo[0] & q);   // digit +-2
  wire [AW+1:0] mag = ({(AW+2){one}} & {{2{a[AW-1]}}, a}) |
                      ({(AW+2){two}} & {a[AW-1], a, 1'b0});
  wire [AW+1:0] sum = {{2{h[AW-1]}}, h} + (mag ^ {(AW+2){sub}}) + {{(AW+1){1'b0}}, sub};

  always @(posedge clk) begin
    if (start) begin
      h  <= {AW{1'b0}};
      lo <= {{(LW-BW){1'b0}}, b};
      q  <= 1'b0;
    end else if (cnt != {CW{1'b0}}) begin
      h  <= sum[AW+1:2];
      lo <= {sum[1:0], lo[LW-1:2]};
      q  <= lo[1];
    end
  end
  assign p = {h[AW+BW-LW-1:0], lo};

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      cnt  <= {CW{1'b0}};
      done <= 1'b0;
    end else begin
      done <= 1'b0;
      if (start)
        cnt <= NIT[CW-1:0];
      else if (cnt != {CW{1'b0}}) begin
        cnt  <= cnt - 1'b1;
        done <= (cnt == {{(CW-1){1'b0}}, 1'b1});
      end
    end
  end

endmodule

`default_nettype wire
