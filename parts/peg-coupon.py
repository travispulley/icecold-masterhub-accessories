"""The peg Coupon: two cells by two of a Wing's face with its two pegs, printed at several peg_clearance values and
pressed under a Module, to settle which clearance fits. docs/fit.md says how.

    uv run --project tools/part part build parts/peg-coupon.py --set peg_clearance=0.05   (then 0.15, then 0.25)

It is a Draft while any Measurement it reads is not determined, and a Coupon cut from a Draft tries the drawing, not
the fit.

A plate PLATE thick, its top at the face (z = 0), over the default Wing's first two rows (columns -2 and -1, rows 0
and 1 of the Base's grid carried on), so its pegs stand where a Wing's do: hub.grid.peg at peg_clearance, on the two
cells the Base's pattern gives a peg. Along its outer edge (x = -2 cells), from the corner at y = 0, one notch for
every NOTCH_STEP of clearance, NOTCH_WIDTH along the edge, NOTCH_DEPTH in and through the plate, with NOTCH_WIDTH of
solid before each: a printed Coupon says which it is.

Printing: face up, on the plate's underside. The pegs narrow upward and the notches are upright: no supports.
"""
from __future__ import annotations

from build123d import Location, Plane, Solid

from hub import fit, grid
from hub.measurements import m

NAME = "peg-coupon"
OPTIONS = {"peg_clearance": fit.PEG_CLEARANCE}

PLATE = 3.0        # the plate's thickness, under the face
NOTCH_STEP = 0.05  # the clearance one notch stands for
NOTCH_WIDTH = 2.0  # a notch, along the edge; and the solid before each
NOTCH_DEPTH = 1.0  # and in from the edge
CELLS = [(column, row) for row in (0, 1) for column in (-2, -1)]  # the default Wing's first two rows


def _refuse(key: str, value, why: str):
    raise SystemExit(f"{key}={value}: {why}")


def _most() -> int:
    """The most notches the edge holds, with NOTCH_WIDTH of solid before each and after the last."""
    return int((2 * m("cell") - NOTCH_WIDTH) // (2 * NOTCH_WIDTH))


def _settle(options: dict) -> dict:
    """Every option, with the defaults filled in and checked: a clearance the notches cannot say, or one that leaves no
    peg, is refused, in one line that names it, before anything is built or written."""
    unknown = sorted(set(options) - set(OPTIONS))
    if unknown:
        raise SystemExit(f"{unknown[0]}: not an option of the peg Coupon; its options are {', '.join(OPTIONS)}")
    o = {**OPTIONS, **options}
    clearance = o["peg_clearance"]
    steps = clearance / NOTCH_STEP
    if abs(steps - round(steps)) > 1e-6:
        _refuse("peg_clearance", clearance, f"not a whole number of {NOTCH_STEP:g} mm steps, which the notches count")
    if round(steps) < 1:
        _refuse("peg_clearance", clearance, f"less than one {NOTCH_STEP:g} mm step: no notch would say it")
    if round(steps) > _most():
        _refuse("peg_clearance", clearance, f"{round(steps)} notches, more than the {_most()} that fit along the "
                                            f"Coupon's edge")
    if grid.peg_top(clearance) <= 0:
        _refuse("peg_clearance", clearance, f"leaves no peg; one {m('peg_diameter'):g} mm across at its foot narrows "
                                            f"by {m('peg_taper'):g} mm to its top")
    return o


def notches(**options) -> int:
    """How many notches the Coupon has: its clearance in NOTCH_STEP steps."""
    return round(_settle(options)["peg_clearance"] / NOTCH_STEP)


def build(**options) -> Solid:
    """The Coupon where it lies in the hub frame, on the default Wing's first two rows."""
    o = _settle(options)
    c = m("cell")
    outer = -2 * c
    plate = Solid.make_box(2 * c, 2 * c, PLATE, Plane((outer, -2 * c, -PLATE)))
    cuts = [Solid.make_box(NOTCH_DEPTH + 1.0, NOTCH_WIDTH, PLATE + 2.0,
                           Plane((outer - 1.0, -(2 * i + 2) * NOTCH_WIDTH, -PLATE - 1.0)))
            for i in range(notches(**o))]
    pegs = [grid.peg(o["peg_clearance"]).moved(Location((*grid.cell_centre(*cell), 0.0)))
            for cell in CELLS if grid.has_peg(*cell)]
    return plate.cut(*cuts).fuse(*pegs).clean()


def expect(**options) -> dict:
    """Two cells by two, and up from the plate's underside to the pegs' tops."""
    _settle(options)
    return {"size": (2 * m("cell"), 2 * m("cell"), PLATE + m("peg_height"))}


def notes() -> list[str]:
    return [
        "print face up, on the plate's underside; no supports",
        f"print three, with --set peg_clearance=0.05, 0.15 and 0.25: the outer edge has one notch for every "
        f"{NOTCH_STEP:g} mm",
        "press each under a Module's overhanging corner and keep the tightest that seats fully and lifts off without "
        "force (docs/fit.md)",
    ]
