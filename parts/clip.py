"""The Clip: a C round the Base's edge, its back a dovetail standing in a Wing's Clip slot. It ties itself to the
Wing, and its top jaw stops the Wing tipping its outer side up about the edge of the Base's face. It does not grip the
Base. One Part.

    uv run --project tools/part part build parts/clip.py [--set clip_clearance=0.15 ...]

It is drawn for the eye, and is a Draft while any Measurement it reads is not determined; its form is settled only
when they are taken.

Drawn where it lies (placed()): on the Base's left edge in the hub frame, at the middle of a left Wing Section.
- The jaws go round the Base's edge and clear it: the opening between them is base_thickness + 2 * clip_clearance
  tall, and its back, the spine's face, stands clip_clearance out from the edge, so nothing presses on the Base. Both
  jaws reach `jaw` in from the edge. The top jaw, TOP_JAW thick, lies clip_clearance over the face and never reaches
  a pad: a pad's middle lies pad_inset in from its cell's edge, so jaw < pad_inset. The lower jaw lies on the desk
  under the Base, where the Wing's tongue is cut away for the slot, base_foot_height - clip_clearance thick.
- The Base's edge is drawn square, and the jaws go round it so. The Clip reads base_edge_radius, and so is a Draft
  until the edge is measured, but draws nothing from it yet.
- The spine joins the jaws outside the Base's edge and stands in the Wing's Clip slot, from the desk to the top of the
  top jaw. Its back is the slot's dovetail (parts/wing.py: SLOT_ALONG along the edge at the mouth, SLOT_BACK at the
  back, SLOT_DEPTH deep, for a Wing at its default edge_clearance) narrowed along the edge to `width` at the mouth:
  (SLOT_ALONG - width) / 2 lies between Clip and slot on each side and at the back, and between the lower jaw, which
  is `width` wide like the top one, and the tongue on each side of it.

Fitting: lower the Clip's back into the Wing's slot from above, then slide the Wing to the Base: its tongue goes under
the Base and the Clip's jaws round the edge together.

What it does:
- It ties itself to the Wing: the slot's mouth is narrower than the Clip's back, so the Wing moves neither away from
  the Clip nor along the edge without it. The Wing can still lift off the Clip; the tongue stops it rising under the
  Base.
- Its top jaw, standing on the face, stops the Wing tipping its outer side up about the edge of the Base's face,
  after a few degrees of play (the dovetail's, then the top jaw's clip_clearance over the face). The Wing alone tips
  that way freely, its tongue swinging down away from the Base; on a desk only the desk stops it.
- It does not hold Wing and Clip to the Base against sliding off the edge or along it: they slide as freely as the
  Wing alone. What will (a lip, a groove, a foot to catch) waits on the Measurements of the Base's edge and underside.

Where it goes: the top jaw stands on the Base's face, so a Clip goes only where no Module lies across that edge. Under
a Module that hangs over the edge there is no room for one, and the Wing's tongue keeps the Wing down. The design
means the Clip for a Base stood up or carried; as drawn, it does not yet hold a Wing on such a Base.

Printing: lying on its back, the face that bears on the slot's back, with its jaws upward; build() gives it so. Every
face then stands upright or looks up: no supports. Its layers then run across the jaws, so a jaw is weakest at its
root.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

from build123d import Plane, Polyline, Solid, Vector, extrude, make_face

from hub import fit, grid
from hub.measurements import m

NAME = "clip"
OPTIONS = {"clip_clearance": fit.CLIP_CLEARANCE, "width": 12.0, "jaw": 3.0}

TOP_JAW = 2.0  # the top jaw's thickness, over the face


def _part(name: str):
    """Another Part's module, loaded by its path beside this one (a Part's file name need not be a Python name)."""
    spec = importlib.util.spec_from_file_location(f"part_{name}", Path(__file__).with_name(f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wing = _part("wing")  # the Clip is drawn to its slot


def _refuse(key: str, value, why: str):
    raise SystemExit(f"{key}={value}: {why}")


def _settle(options: dict) -> dict:
    """Every option, with the defaults filled in and each checked. A Clip nobody can make is refused here, in one line
    that names the option, before anything is built or written."""
    unknown = sorted(set(options) - set(OPTIONS))
    if unknown:
        raise SystemExit(f"{unknown[0]}: not an option of the Clip; its options are {', '.join(OPTIONS)}")
    o = {**OPTIONS, **options}
    if not 0 < o["jaw"] < m("pad_inset"):
        _refuse("jaw", o["jaw"], f"a jaw reaches onto the face and stops short of a pad, which lies "
                                 f"{m('pad_inset'):g} mm in from its cell's edge")
    if o["width"] > wing.SLOT_ALONG:
        _refuse("width", o["width"], f"wider than the Wing's Clip slot, {wing.SLOT_ALONG:g} mm at its mouth")
    if _catch(o) <= 0:
        _refuse("width", o["width"], f"the Clip's back would be no wider than the slot's {wing.SLOT_ALONG:g} mm "
                                     f"mouth, and the Wing would pull away from it")
    if o["clip_clearance"] < 0:
        _refuse("clip_clearance", o["clip_clearance"], "a clearance is not below 0")
    if o["clip_clearance"] >= m("base_foot_height"):
        _refuse("clip_clearance", o["clip_clearance"], f"leaves no lower jaw to pass under a Base whose feet are "
                                                       f"{m('base_foot_height'):g} mm high")
    for name, gap in _clearances(o).items():
        if gap < 0:
            given = ", ".join(f"{k}={o[k]}" for k in sorted(o) if o[k] != OPTIONS[k]) or "the default options"
            raise SystemExit(f"{given}: the clearance '{name}' would be {gap:.2f} mm, an interference")
    return o


def _slope() -> float:
    """How far the slot's sides, and the Clip's, run out along the edge for each mm in from the slot's mouth."""
    return (wing.SLOT_BACK - wing.SLOT_ALONG) / 2 / wing.SLOT_DEPTH


def _room(o: dict) -> float:
    """What lies between Clip and slot along the edge, on each side and at the back."""
    return (wing.SLOT_ALONG - o["width"]) / 2


def _catch(o: dict) -> float:
    """How much wider the Clip's back is than the slot's mouth, on each side: what keeps the Wing from leaving it."""
    return o["width"] / 2 + _slope() * (wing.SLOT_DEPTH - _room(o)) - wing.SLOT_ALONG / 2


def _bounds(o: dict) -> tuple[float, float, float, float]:
    """In the drawing: the Clip's back (x), half its widest (y, at the back), its foot and its top (z)."""
    deep = wing.SLOT_DEPTH - _room(o)
    back = -wing.OPTIONS["edge_clearance"] - deep
    return (back, o["width"] / 2 + _slope() * deep, -(m("base_thickness") + m("base_foot_height")),
            o["clip_clearance"] + TOP_JAW)


def _draw(o: dict, to) -> Solid:
    """The Clip in the drawing (x in from the Base's left edge, y along it from the slot's middle, z up from the
    face), each point made where `to` takes it: the plan of spine and jaws, from the desk to the top, less the
    opening."""
    cc, half, jaw = o["clip_clearance"], o["width"] / 2, o["jaw"]
    m("base_edge_radius")  # read, not drawn: the jaws are drawn round a square edge, so the Clip rests on its shape
    mouth = -wing.OPTIONS["edge_clearance"]
    back, flare, foot, top = _bounds(o)
    outline = [(back, -flare), (mouth, -half), (jaw, -half), (jaw, half), (mouth, half), (back, flare)]
    plan = make_face(Polyline(*[to(x, y, foot) for x, y in outline], close=True))
    up = Vector(*to(0, 0, 1)) - Vector(*to(0, 0, 0))
    whole = extrude(plan, amount=top - foot, dir=up)
    a, b = to(-cc, -flare - 1.0, -(m("base_thickness") + cc)), to(jaw + 1.0, flare + 1.0, cc)
    opening = Solid.make_box(*(abs(p - q) for p, q in zip(a, b)), Plane(tuple(min(p, q) for p, q in zip(a, b))))
    return whole.cut(opening).solid().clean()


def placed(on: dict | None = None, **options) -> Solid:
    """The Clip where it lies in the hub frame: its back in the Clip slot of the left Wing Section built with the Wing
    options `on` (by default the default Wing's), its jaws round the Base's left edge."""
    o, on = _settle(options), on or {}
    if on.get("edge", "left") != "left":
        raise ValueError(f"edge={on['edge']}: the Clip is drawn on a left Wing; on another edge it is the same Clip, "
                         f"turned")
    cells = wing.sections(**on)[on.get("section", 1) - 1]
    middle = sum(grid.cell_centre(*cell)[1] for cell in cells) / len(cells)
    return _draw(o, lambda x, y, z: (x, y + middle, z))


def build(**options) -> Solid:
    """The Clip as it prints: placed() turned a quarter about y so that it lies on its back, jaws up, its back on the
    bed at z = 0, centred on the origin."""
    o = _settle(options)
    back, _, foot, top = _bounds(o)
    return _draw(o, lambda x, y, z: ((foot + top) / 2 - z, y, x - back))


def expect(**options) -> dict:
    """As it prints: across, the Clip's height from the desk to its top; along, its back's width; up, from its back to
    the tips of its jaws."""
    o = _settle(options)
    back, flare, foot, top = _bounds(o)
    return {"size": (top - foot, 2 * flare, o["jaw"] - back)}


def clearances(**options) -> dict:
    """Gaps between the Clip and what it meets (mm); a negative one is an interference, and a build that would have
    one is refused."""
    return _clearances(_settle(options))


def _clearances(o: dict) -> dict:
    return {
        "top jaw to the nearest pad": m("pad_inset") - o["jaw"],
        "clip in its slot": _room(o),
        "clip's flared sides to the slot's, square to them": _room(o) / math.hypot(1.0, _slope()),
        "Wing away from the Clip before its dovetail catches": _room(o) / _slope(),
        "jaws and spine to the Base": o["clip_clearance"],
    }


def _tip(o: dict) -> float:
    """About how far, in degrees, a Wing with a Clip tips its outer side up about the edge of the Base's face before
    the Clip stops it: the dovetail's play at the slot's foot, then the top jaw's clearance over the face."""
    height = m("base_thickness") + m("base_foot_height")
    return math.degrees(math.atan(_room(o) / _slope() / height) + math.atan(o["clip_clearance"] / o["jaw"]))


def notes(**options) -> list[str]:
    """What to know before printing this build, and its clearances."""
    o = _settle(options)
    lower = m("base_foot_height") - o["clip_clearance"]
    return [
        "print lying on its back (the face that bears on the slot's back), jaws up, as built; no supports; "
        "its layers run across the jaws, so do not pry a jaw open",
        "fit: lower its back into the Wing's Clip slot from above, then slide the Wing to the Base: the tongue goes "
        "under the Base and the jaws round its edge",
        "the top jaw stands on the Base's face: a Clip goes only where no Module lies across that edge",
        f"it ties itself to the Wing, its back {_catch(o):.2f} mm wider each side than the slot's mouth, and its top "
        f"jaw stops the Wing tipping its outer side up about the edge of the Base's face, after about "
        f"{_tip(o):.0f} degrees of play",
        "its jaws clear the Base and grip nothing: nothing drawn holds Wing and Clip to the Base against sliding off "
        "the edge or along it; what will (a lip, a groove, a foot to catch) waits on the Measurements of the Base's "
        "edge and underside",
        f"the lower jaw is {lower:.1f} mm thick, under a Base on {m('base_foot_height'):g} mm feet; it needs no foot "
        f"within {o['jaw']:g} mm of the edge",
        "drawn for the eye: its form is settled only when the Measurements are taken",
        *(f"clearance, {k}: {v:.2f} mm" for k, v in _clearances(o).items()),
    ]
