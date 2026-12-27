# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
# Constraints of codec_core: LibreLane's generic ones, plus two of its own.
source $::env(SCRIPTS_DIR)/base.sdc

# mod_clk starts the analog loop's sample. It is launched on a falling clk edge, and the sample
# must be taken before the core's next rising edge shakes the supply, 20.3 ns later. The clock
# generator needs up to 11.5 ns of that (ss 125 C), so mod_clk may take 8.6 ns at most
# (with 0.25 ns of clock uncertainty).
set_output_delay 11.5 -clock [get_clocks $::clock_port] [get_ports mod_clk]

# No delay buffers in front of the few flops on the ungated clock. The clock tree would match
# their latency to that of the gated clock; the RTL needs no such match (half a clk of margin
# between the two), the buffers would delay mod_clk, and their current would fall into the quiet
# cycle. LibreLane has no variable for this OpenROAD option.
if { [info commands ::clock_tree_synthesis] ne "" && [info commands ::cts_matching_latency] eq "" } {
    rename ::clock_tree_synthesis ::cts_matching_latency
    proc ::clock_tree_synthesis { args } { ::cts_matching_latency {*}$args -no_insertion_delay }
}
