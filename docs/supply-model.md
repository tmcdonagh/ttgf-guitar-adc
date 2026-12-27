# Supply path of a Tiny Tapeout GF180 analog tile

The digital core draws its current in pulses, so the resistance and inductance between the
board and the tile set how far the supply bounces. Tiny Tapeout gives no figure for them. This
page derives them from public files. **Nothing here is measured.** The loop simulation uses the
values in `analog/sim/top_loop.py::supply_net()`.

| Part | Value used | Where it comes from |
|---|---|---|
| Bond wires and board capacitors | 1.9 nH (VDPWR), 1.7 nH (VGND), 0.15 Ω each | two wires per rail, below |
| Chip supply grid | 1.7 Ω (VDPWR), 1.5 Ω (VGND) | mesh of the drawn Metal5 stripes and Metal4 ring |
| Power switch `tt_pg_3v3_hp_2`, VDPWR only | 1.32 Ω typical, 0.98 Ω ff -40 °C, 1.93 Ω ss 125 °C | PMOS W = 3357.5 µm, L = 0.28 µm, simulated at 10 mA |
| Always-on decoupling | 500 pF, 0.3 Ω | fill capacitors in the 11 `tt_mux` blocks |

- **Bond wires.** The TTBOAT26 die has two VDPWR and two core VGND pads, at opposite corners, wired
  straight to the board. The spans are 3.6-3.8 mm. A 25 µm gold wire that long has about 4.8 nH;
  each VDPWR wire runs next to a VGND wire (about 1.9 nH mutual), and the two pairs are in parallel:
  1.4-1.5 nH per rail. The rest is an allowance for the 1 µF capacitors next to the die. The eight
  I/O ground wires are ignored.
- **Grid.** Per rail one 14.5 µm Metal5 stripe every 82.3 µm between two Metal4 ring legs, at 40 and
  90 mΩ per square. Seen from a 2x2 tile it gives 0.4-2.1 Ω, depending on where the tile sits.
- **Decoupling.** 21,300 µm² of thick-oxide gate per multiplexer, at about 2.3 fF/µm².

Sources: [tt-multiplexer](https://github.com/TinyTapeout/tt-multiplexer) (power switch, grid),
[breakout-pcb](https://github.com/TinyTapeout/breakout-pcb) (`breakout-gf-cob`),
[ttboat26-3d-viewer](https://github.com/TinyTapeout/ttboat26-3d-viewer) (pads, wire map; the map is
derived there, not taken from a bonding diagram) and the final TTBOAT26 layout. The analog
[factory test tile](https://github.com/smunaut/ttgf_analog_factory_test) can measure the supply's
voltage drop; no results are published yet.

How much it matters, for the current design (staircase test as in
[analog-blocks](analog-blocks.md#noise-from-the-digital-core), harmonics 2 to 5 together):

| Change | typical, 27 °C | ff, -40 °C, 3.3 V |
|---|---|---|
| values above | -94.0 dBc | -86.3 dBc |
| 3.5 nH per rail | -93.9 dBc | -85.9 dBc |
| grid 0.4 Ω | - | -86.9 dBc |
| grid 2.5 Ω | -93.6 dBc | - |
| decoupling 200 pF | - | -84.0 dBc |
