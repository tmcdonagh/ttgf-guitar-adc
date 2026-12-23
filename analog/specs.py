# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Block specs for the analog front end (Plan 2 Task 3).

    from specs import load          # analog/ on sys.path (tests do this)
    s = load()
    s["ota1.settle_ns_max"]         # -> 66.0

analog/specs.yaml is the single source of every numeric limit a block test
asserts (Plan 2 global constraint); docs/analog-arch.md says where each
number comes from. load() flattens the YAML's `block: {name: value}` into
dotted keys `block.name` and returns every value as a float; anything that
is not a number is an error (notes belong in YAML comments).
"""
import os

import yaml

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "specs.yaml")


def _flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ValueError(f"{PATH}: {key} = {v!r} is not a number")
        else:
            out[key] = float(v)
    return out


def load(path=PATH):
    """Flat dict of dotted keys -> float."""
    with open(path) as f:
        return _flatten(yaml.safe_load(f))
