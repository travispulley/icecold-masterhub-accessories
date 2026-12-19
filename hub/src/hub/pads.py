"""The Base's pads: where each is on its face, and which cells a Module of each kind covers from one.

The table is in pads.toml. Frame as in hub.grid: x right, y up the face, so a pad on a cell's
bottom edge is at the cell's lowest y and sits pad_inset above it; top moves down, right moves left.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from hub.grid import cell, cell_corner
from hub.measurements import m

SOURCE = "masterhub's docs/hardware.md, the table 'Where each pad is on the Base's face', at commit b3a658f"

# A Module's footprint in cells (columns, rows), the right way up.
FOOTPRINT = {"key": (4, 3), "fader": (4, 2), "knob": (2, 2), "dial": (2, 2), "roller": (4, 1)}

# Where each kind's contacts are under it, the right way up ("From a pad to the cells a Module covers").
CONTACTS = {
    "key": "bottom right cell, by its bottom edge",
    "fader": "bottom right cell, by its bottom edge",
    "dial": "bottom right cell, by its bottom edge",
    "knob": "a corner cell as the Dial's are, as reported; which way up it then stands is not checked",
    "roller": "an end cell, by its end edge",
}


@dataclass(frozen=True)
class Pad:
    port: str
    column: int
    row: int
    edge: str
    x: float  # the middle of the pad's contacts
    y: float


def _place(port: str, column: int, row: int, edge: str) -> Pad:
    c, inset = cell(), m("pad_inset")
    x0, y0 = cell_corner(column, row)  # top left
    mid_x, mid_y = x0 + c / 2, y0 - c / 2
    if edge == "bottom":
        x, y = mid_x, y0 - c + inset
    elif edge == "top":
        x, y = mid_x, y0 - inset
    elif edge == "right":
        x, y = x0 + c - inset, mid_y
    else:
        raise ValueError(f"pad {port}: no pad lies by a {edge!r} edge")
    return Pad(port, column, row, edge, x, y)


def pads() -> dict[str, Pad]:
    with open(Path(__file__).with_name("pads.toml"), "rb") as f:
        raw = tomllib.load(f)
    return {port: _place(port, *entry) for port, entry in raw.items()}


def pad(port: str) -> Pad:
    return pads()[port]
