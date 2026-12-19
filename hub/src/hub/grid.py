"""The Base's grid of cells, its pegs, in one right-handed frame.

Origin at the Base's top left corner on its face, x right, y up the face (so row 0 lies just
below y = 0 and every row is at negative y), z up from the face. Cells are numbered from the
top left; any integers name a cell, on the Base or off it, so a Part that hangs over an edge
carries the grid and the peg pattern on.
"""

from __future__ import annotations

from build123d import Align, Cone, Solid

from hub.measurements import m

COLUMNS = 4
ROWS = 6


def cell() -> float:
    return m("cell")


def cell_corner(column: int, row: int) -> tuple[float, float]:
    """The top left corner of a cell."""
    c = cell()
    return (column * c, -row * c)


def cell_centre(column: int, row: int) -> tuple[float, float]:
    x, y = cell_corner(column, row)
    return (x + cell() / 2, y - cell() / 2)


def base_size() -> tuple[float, float, float]:
    return (COLUMNS * cell(), ROWS * cell(), m("base_thickness"))


def on_base(column: int, row: int) -> bool:
    return 0 <= column < COLUMNS and 0 <= row < ROWS


def has_peg(column: int, row: int) -> bool:
    """Whether a cell holds a peg: every other cell, like the dark squares of a chessboard."""
    return (column + row) % 2 == m("peg_parity")


def peg_top(clearance: float = 0.0) -> float:
    """A peg's width across its top with `clearance` taken off its radius, to the micron, so that a clearance at the
    limit leaves no peg rather than one too thin to draw. At 0 or less, there is no peg."""
    return round(m("peg_diameter") - 2 * clearance - m("peg_taper"), 6)


def peg(clearance: float = 0.0) -> Solid:
    """One peg standing on z = 0, centred on the origin: a cone frustum, narrower at the top.

    It is drawn round because the peg's shape is not known (see peg_diameter's note). The foot is
    peg_diameter - 2 * clearance across and the top is peg_taper less than the foot. A clearance that leaves no top is
    refused (ValueError)."""
    if peg_top(clearance) <= 0:
        raise ValueError(f"clearance={clearance}: leaves no peg; one {m('peg_diameter'):g} mm across at its foot "
                         f"narrows by {m('peg_taper'):g} mm to its top")
    foot = m("peg_diameter") - 2 * clearance
    top = foot - m("peg_taper")
    return Cone(foot / 2, top / 2, m("peg_height"), align=(Align.CENTER, Align.CENTER, Align.MIN)).solid()
