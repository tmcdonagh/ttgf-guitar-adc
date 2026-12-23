# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Plan 3 Task 4: the maze router on small cases."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import router as R  # noqa: E402

G, H = R.GRID, R.WIRE // 2


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def pad(ix, iy, m=2, dx=0, dy=0):
    return m, rect(ix * G - H + dx, iy * G - H + dy, ix * G + H + dx, iy * G + H + dy)


def net(*pins, **kw):
    return R.Net([[p] for p in pins], **kw)


def run(nets, shapes=(), n=20, **kw):
    """Route, then check: no short, 0.28 um between nets, every net in one piece."""
    out = R.route((0, 0, n * G, n * G), list(shapes), nets, **kw)
    metal = {k: R.merge([s for s in v if s[0] in (1, 2, 3, 4)]
                        + [p for pin in nets[k].pins for p in pin]) for k, v in out.items()}
    names = list(metal)
    for i, a in enumerate(names):
        for m, poly in shapes:
            assert not R.near(metal[a].get(m, []), [poly], R.SPACE), (a, "obstacle")
        for b in names[i + 1:]:
            for m in (1, 2, 3, 4):
                assert not R.near(metal[a].get(m, []), metal[b].get(m, []), R.SPACE), (a, b, m)
    for k in names:
        assert R.pieces(out[k], nets[k].pins) == 1, k
    return out


def test_two_crossing_nets():
    run({"a": net(pad(2, 10), pad(18, 10)), "b": net(pad(10, 2), pad(10, 18))})


def test_crossing_on_one_layer_is_impossible():
    with pytest.raises(R.Unroutable):
        run({"a": net(pad(0, 10), pad(20, 10)), "b": net(pad(10, 0), pad(10, 20))}, layers=(2,))


def test_blocked_net_raises():
    wall = [(m, rect(8 * G, 0, 9 * G, 20 * G)) for m in (2, 3, 4)]
    with pytest.raises(R.Unroutable, match="a"):
        run({"a": net(pad(2, 10), pad(18, 10))}, wall)


def test_detour():
    wall = [(m, rect(8 * G, 0, 9 * G, 15 * G)) for m in (2, 3, 4)]
    run({"a": net(pad(2, 5), pad(18, 5))}, wall)


def test_negotiation():
    """Eight nets through a gap of four tracks: they have to share it over the layers."""
    wall = [(m, rect(10 * G - H, y0, 10 * G + H, y1)) for m in (2, 3, 4)
            for y0, y1 in ((0, 7 * G), (13 * G, 20 * G))]
    run({f"n{i}": net(pad(2, 2 + 2 * i), pad(18, 2 + 2 * i)) for i in range(8)}, wall)


def test_three_pins_share_wire():
    out = run({"a": net(pad(2, 2), pad(18, 2), pad(10, 18))})
    assert R.length(out["a"]) < 40 * G


@pytest.mark.parametrize("dx,dy", [(330, 0), (-250, 0), (0, 300), (150, -330), (95, 60)])
def test_off_grid_pins(dx, dy):
    """Pins between the tracks, next to another net's pin on the track."""
    run({"a": net(pad(5, 5, 3, dx, dy), pad(15, 12, 2, dy, dx)),
         "b": net(pad(8, 5, 3), pad(12, 12, 2))})


def test_pin_metal_counts_as_wire():
    """A net may leave a long pin anywhere."""
    long_pin = (3, rect(2 * G - H, 2 * G, 2 * G + H, 18 * G))
    out = run({"a": R.Net([[long_pin], [pad(10, 17, 3)]])})
    assert R.length(out["a"]) < 14 * G


def test_quiet_and_noisy_nets_keep_apart():
    nets = {"q": net(pad(2, 10), pad(18, 10), kind="quiet"),
            "n": net(pad(2, 11), pad(18, 11), kind="noisy")}
    out = run(nets)
    side = sum(abs(ya - yb) <= G and ma == mb and abs(xa - xb) < G // 2
               for ma, xa, ya in R.nodes(out["q"]) for mb, xb, yb in R.nodes(out["n"]))
    assert side <= 6


def test_same_input_same_result():
    nets = {f"n{i}": net(pad(1, 1 + 2 * i), pad(19, 19 - 2 * i)) for i in range(8)}
    assert run(nets) == run(nets)


def test_new_vias_keep_away_from_existing_ones():
    """A via already on the pin, 0.1 um beside the place a wire would like best."""
    old = ("v2", (5 * G - 30, 5 * G - 130, 5 * G + 230, 5 * G + 130))
    wide = (2, rect(5 * G - 190, 4 * G, 9 * G, 6 * G))
    out = run({"a": R.Net([[wide], [pad(5, 18, 3)]])}, vias=[old], layers=(2, 3))
    for m, b in out["a"]:
        if m == "v2":
            assert not R.near([rect(*b)], [rect(*old[1])], R.VIA_SPACE)
