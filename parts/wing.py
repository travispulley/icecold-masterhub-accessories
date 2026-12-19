"""The Wing: the Base's face carried on past one of its edges, so a Module that hangs over that edge sits on the
Wing as it sits on the Base. Each build makes one Section of it.

    uv run --project tools/part part build parts/wing.py [--set along=6 --set section=2 ...]

It is a Draft while any Measurement it reads is not determined.

Where it lies. In the hub frame (origin at the Base's top left corner on its face, x right, y up the face, z up), a
Wing lies against one edge of the Base, `out` cells deep and `along` cells long from row (left, right) or column (top,
bottom) `start`. Its cells are the Base's grid carried on and are numbered as the Base's are. Everything below is drawn
for the left edge. A right Wing is that drawing turned half round the Base's centre; a top or bottom Wing is it turned a
quarter round the centre and moved straight out to its edge, the Base being longer than it is wide. Turned, never
mirrored.

A Section, drawn for the left edge:
- The body covers its cells, less edge_clearance on the side facing the Base. Its top is the face (z = 0) and its
  foot the desk (z = -(base_thickness + base_foot_height)), so Wing and Base stand level.
- The tongue runs on from the body's foot under the Base, tongue_reach from the body, the Section's length along the
  edge, and from the desk to tongue_clearance short of the Base's underside. The Base stands over it, so the Wing
  cannot rise or tip away from the Base. It stops short of the Base's feet: tongue_reach - edge_clearance, how far it
  reaches under the Base, is less than base_foot_inset.
- The Base's edge is drawn square. The Wing reads base_edge_radius, and so is a Draft until the edge is measured, but
  draws nothing from it yet.
- Pegs (hub.grid.peg at peg_clearance) stand at the centres of the cells where the Base's pattern puts them. They are
  drawn round because the pegs' shape is not known.
- With magnets=true, each cell without a peg has a pocket magnet_d across and magnet_h deep under its face, its roof
  MAGNET_ROOF below the face, open below. The top skin is thick enough to hold a pocket whether one is cut or not, so
  a Wing with magnets differs from one without by its pockets alone. No magnet is ever needed.
- The underside is hollowed from below, one hollow under each cell, leaving walls, a top skin and ribs on the cell
  lines no thinner than WALL.
- The joint. A Wing longer than a bed is cut into Sections of whole cells. Where two meet, the first has a dovetail
  under each of its columns standing past the cell line, and the next a socket for each, edge_clearance / 2 larger all
  round; the next one's end also stands edge_clearance / 2 back from the line. The dovetails are upright: lower the
  first Section's into the next one's sockets from above. No glue, tool or hardware.
- The Clip slot. At the middle of each Section, in the wall that faces the Base (not the outer wall), a slot that is a
  dovetail in plan: SLOT_ALONG along the edge at its mouth in that face, SLOT_BACK at its back SLOT_DEPTH in, through
  the Wing's full height, and the tongue cut away for the mouth's SLOT_ALONG. A Clip (parts/clip.py) round the Base's
  edge has the matching dovetail for its back, lowered into the slot from above, its lower jaw under the Base; the
  slot's back being wider than its mouth, the Wing cannot move away from the Clip. A block of solid around the slot
  keeps it closed to the hollow.

Printing: face up, which is the way its pegs can stand, on the tongue's underside and the feet of its walls and ribs.
Nothing needs support: walls, ribs, dovetails and the Clip slot are upright, the pegs narrow upward, each hollow's roof
is cut back at 45 degrees from its walls to a flat short enough to bridge (notes() says how long), and a magnet
pocket's roof is a bridge magnet_d across.
"""
from __future__ import annotations

from build123d import Axis, Kind, Location, Plane, Polyline, Solid, extrude, make_face, offset

from hub import fit, grid
from hub.measurements import m

NAME = "wing"
OPTIONS = {"edge": "left", "out": 2, "along": 4, "start": 0, "section": 1, "magnets": False, "magnet_d": 6.0,
           "magnet_h": 2.0, "peg_clearance": fit.PEG_CLEARANCE, "edge_clearance": fit.EDGE_CLEARANCE,
           "tongue_clearance": fit.TONGUE_CLEARANCE, "tongue_reach": 20.0}

EDGES = ("left", "right", "top", "bottom")
QUARTER_TURNS = {"left": 0, "bottom": 1, "right": 2, "top": 3}  # from the left edge, counterclockwise seen from above

BED = 180.0          # the side of the square print bed every Section fits
BRIDGE = 25.0        # the longest flat roof trusted to bridge
WALL = 2.0           # the thinnest wall, rib or skin
CHAMFER = 6.0        # a hollow's roof is cut back this far from its walls, at 45 degrees
MAGNET_ROOF = 0.6    # from the face down to a magnet pocket's roof
SLOT_ALONG = 12.4    # the Clip slot, along the edge at its mouth
SLOT_BACK = 14.8     # along the edge at its back: a dovetail in plan
SLOT_DEPTH = 3.2     # and into the Wing from the side that faces the Base
TAIL = 6.0           # a dovetail stands this far past the cell line
NECK = 8.0           # its width at the line
FAN = 12.0           # its width at its end


def _refuse(key: str, value, why: str):
    raise SystemExit(f"{key}={value}: {why}")


def _settle(options: dict) -> dict:
    """Every option, with the defaults filled in and each checked. A Wing nobody can make is refused here, in one line
    that names the option, before anything is built or written."""
    unknown = sorted(set(options) - set(OPTIONS))
    if unknown:
        raise SystemExit(f"{unknown[0]}: not an option of the Wing; its options are {', '.join(OPTIONS)}")
    o = {**OPTIONS, **options}
    if o["edge"] not in EDGES:
        _refuse("edge", o["edge"], "a Wing lies against the left, right, top or bottom edge")
    for key in ("edge_clearance", "tongue_clearance", "peg_clearance"):
        if o[key] < 0:
            _refuse(key, o[key], "a clearance is not below 0")
    if o["tongue_reach"] <= 0:
        _refuse("tongue_reach", o["tongue_reach"], "the tongue reaches some way from the Wing under the Base")
    for key in ("out", "along"):
        if o[key] < 1:
            _refuse(key, o[key], f"a Wing is at least one cell {key}")
    if _across(o) > BED:
        _refuse("out", o["out"], f"a Section would be {_across(o):.1f} mm from its outer side to the tongue's end, "
                                 f"more than the {BED:g} mm bed")
    count = len(_spans(o))
    if not 1 <= o["section"] <= count:
        _refuse("section", o["section"], f"a Wing {o['along']} cells along is {count} Section"
                                         f"{'s' if count > 1 else ''}, numbered from 1")
    if o["tongue_clearance"] >= m("base_foot_height"):
        _refuse("tongue_clearance", o["tongue_clearance"],
                f"leaves no tongue under a Base whose feet are {m('base_foot_height'):g} mm high")
    if _under(o) >= m("base_foot_inset"):
        _refuse("tongue_reach", o["tongue_reach"], f"the tongue would reach {_under(o):g} mm under the Base, not short "
                                                   f"of its feet, {m('base_foot_inset'):g} mm in from its edge")
    if grid.peg_top(o["peg_clearance"]) <= 0:
        _refuse("peg_clearance", o["peg_clearance"], f"leaves no peg; one {m('peg_diameter'):g} mm across at its foot "
                                                     f"narrows by {m('peg_taper'):g} mm to its top")
    if o["magnets"]:
        for key in ("magnet_d", "magnet_h"):
            if o[key] <= 0:
                _refuse(key, o[key], "a magnet pocket needs a size")
    depth = m("base_thickness") + m("base_foot_height") - _skin(o)
    if depth <= CHAMFER:
        _refuse("magnet_h", o["magnet_h"], f"under a top skin {_skin(o):g} mm thick the hollows would be {depth:g} mm "
                                           f"deep, too shallow for their {CHAMFER:g} mm roofs")
    for name, gap in _clearances(o).items():
        if gap < 0:
            given = ", ".join(f"{k}={o[k]}" for k in sorted(o) if o[k] != OPTIONS[k]) or "the default options"
            raise SystemExit(f"{given}: the clearance '{name}' would be {gap:.2f} mm, an interference")
    return o


def _across(o: dict) -> float:
    """A Section's size across the edge: its cells, less the clearance at the Base, then the tongue."""
    return o["out"] * m("cell") - o["edge_clearance"] + o["tongue_reach"]


def _under(o: dict) -> float:
    """How far the tongue reaches under the Base, in from its edge."""
    return o["tongue_reach"] - o["edge_clearance"]


def _spans(o: dict) -> list[range]:
    """Each Section as the rows (left, right) or columns (top, bottom) it covers: the fewest Sections of whole cells,
    as even as can be, none longer than the bed with a dovetail standing past its end."""
    c = m("cell")
    most = max(1, int((BED - TAIL) // c))  # cells in a Section with a dovetail past its end
    count = 1 if o["along"] * c <= BED else -(-o["along"] // most)
    size, extra = divmod(o["along"], count)
    spans, first = [], o["start"]
    for i in range(count):
        spans.append(range(first, first + size + (i < extra)))
        first = spans[-1].stop
    return spans


def _cell(edge: str, a: int, k: int) -> tuple[int, int]:
    """The cell at `a` along the edge (a row of the left or right edge, a column of the top or bottom) and k out."""
    return {"left": (-k, a), "right": (grid.COLUMNS - 1 + k, a),
            "top": (a, -k), "bottom": (a, grid.ROWS - 1 + k)}[edge]


def wing_cells(**options) -> list[tuple[int, int]]:
    """Every cell of the whole Wing, as (column, row) in the Base's grid."""
    return [cell for section in sections(**options) for cell in section]


def sections(**options) -> list[list[tuple[int, int]]]:
    """The Wing's cells, Section by Section, from the one at `start`."""
    o = _settle(options)
    return [[_cell(o["edge"], a, k) for a in span for k in range(1, o["out"] + 1)] for span in _spans(o)]


def _cells(o: dict) -> list[tuple[int, int]]:
    """The cells of the Section numbered `section`."""
    return [_cell(o["edge"], a, k) for a in _spans(o)[o["section"] - 1] for k in range(1, o["out"] + 1)]


def _turn(edge: str):
    """The Base's centre, the cosine and sine of the turn from the left edge to `edge`, and the move straight out
    that follows it: the top and bottom edges lie farther from the centre than the left one does."""
    width, length, _ = grid.base_size()
    turns = QUARTER_TURNS[edge]
    cos, sin = ((1, 0), (0, 1), (-1, 0), (0, -1))[turns]
    farther = (length - width) / 2 if turns % 2 else 0.0
    return (width / 2, -length / 2), cos, sin, (-cos * farther, -sin * farther)  # outward (-1, 0), turned


def place(edge: str, x: float, y: float) -> tuple[float, float]:
    """Where a point of the left edge's drawing lies for a Wing on `edge`."""
    (cx, cy), cos, sin, (sx, sy) = _turn(edge)
    dx, dy = x - cx, y - cy
    return cx + cos * dx - sin * dy + sx, cy + sin * dx + cos * dy + sy


def _unplace(edge: str, x: float, y: float) -> tuple[float, float]:
    (cx, cy), cos, sin, (sx, sy) = _turn(edge)
    dx, dy = x - sx - cx, y - sy - cy
    return cx + cos * dx + sin * dy, cy - sin * dx + cos * dy


def _drawn_row(edge: str, a: int) -> int:
    """The row of the left edge's drawing that becomes `a` along `edge`."""
    _, y = _unplace(edge, *grid.cell_centre(*_cell(edge, a, 1)))
    return round(-y / m("cell") - 0.5)


def _ends(o: dict) -> tuple[str | None, str | None]:
    """What the Section has at the top and the bottom of its drawing: a dovetail towards the next Section, a socket
    towards the one before, or neither."""
    spans, i = _spans(o), o["section"] - 1
    before = "socket" if i > 0 else None
    after = "tail" if i < len(spans) - 1 else None
    downward = _drawn_row(o["edge"], 1) > _drawn_row(o["edge"], 0)  # the next Section lies lower in the drawing
    return (before, after) if downward else (after, before)


def _skin(o: dict) -> float:
    """The top skin: no thinner than a wall, and deep enough for a magnet's pocket under its roof."""
    return max(WALL, MAGNET_ROOF + o["magnet_h"])


def _box(edge: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Solid:
    """A box of the left edge's drawing, made where it lies for `edge`."""
    (ax, ay), (bx, by) = place(edge, x0, y0), place(edge, x1, y1)
    return Solid.make_box(abs(bx - ax), abs(by - ay), z1 - z0, Plane((min(ax, bx), min(ay, by), z0)))


def _dovetail(edge: str, x: float, line: float, d: int, grow: float, z0: float, z1: float):
    """An upright dovetail of the drawing, centred on x, standing on the cell line y = line and pointing d (+1 up the
    drawing, -1 down), grown by `grow` all round, made where it lies for `edge`. Its root runs WALL back from the
    line, into the Section it belongs to."""
    n, f = NECK / 2, FAN / 2
    outline = [(x - n, line - d * WALL), (x + n, line - d * WALL), (x + n, line), (x + f, line + d * TAIL),
               (x - f, line + d * TAIL), (x - n, line)]
    face = make_face(Polyline(*[(*place(edge, px, py), z0) for px, py in outline], close=True))
    if grow:
        face = offset(face, grow, kind=Kind.INTERSECTION)
    return extrude(face, amount=z1 - z0)


def _slot(edge: str, inner: float, middle: float, end: float, z0: float, z1: float):
    """The Clip slot of the drawing, centred on y = middle: a dovetail from its mouth in the side that faces the Base
    (x = inner) back SLOT_DEPTH, then on through the tongue to x = end as wide as the mouth; made where it lies for
    `edge`."""
    a, b, back = SLOT_ALONG / 2, SLOT_BACK / 2, inner - SLOT_DEPTH
    outline = [(back, middle - b), (inner, middle - a), (end, middle - a), (end, middle + a), (inner, middle + a),
               (back, middle + b)]
    face = make_face(Polyline(*[(*place(edge, px, py), z0) for px, py in outline], close=True))
    return extrude(face, amount=z1 - z0)


def build(**options) -> Solid:
    """The Section numbered `section`, in the hub frame, where it lies against the Base."""
    o = _settle(options)
    edge, c, ec = o["edge"], m("cell"), o["edge_clearance"]
    gap, skin = ec / 2, _skin(o)
    desk = -(m("base_thickness") + m("base_foot_height"))
    tongue_top = desk + m("base_foot_height") - o["tongue_clearance"]

    rows = sorted(_drawn_row(edge, a) for a in _spans(o)[o["section"] - 1])
    near, far = _ends(o)
    near_line, far_line = -rows[0] * c, -(rows[-1] + 1) * c  # the cell lines at its two ends
    top = near_line - (gap if near == "socket" else 0.0)
    bottom = far_line + (gap if far == "socket" else 0.0)
    outer, inner = -o["out"] * c, -ec  # its outer side, and the side that faces the Base
    m("base_edge_radius")  # read, not drawn: the Wing is drawn to a square edge, so it rests on the edge's shape
    middle = (near_line + far_line) / 2
    columns = [outer + (k + 0.5) * c for k in range(o["out"])]
    ends = [(kind, line, face, inward) for kind, line, face, inward in
            ((near, near_line, top, -1), (far, far_line, bottom, 1)) if kind]

    def box(x0, x1, y0, y1, z0, z1):
        return _box(edge, x0, x1, y0, y1, z0, z1)

    body = box(outer, inner, bottom, top, desk, 0.0)
    tongue = box(inner - WALL, inner + o["tongue_reach"], bottom, top, desk, tongue_top)
    tails = [_dovetail(edge, x, line, -inward, 0.0, desk, 0.0)
             for kind, line, _, inward in ends if kind == "tail" for x in columns]

    hollows = []
    for k in range(o["out"]):
        for r in rows:
            x0, x1 = max(outer + k * c + WALL / 2, outer + WALL), min(outer + (k + 1) * c - WALL / 2, inner - WALL)
            y0, y1 = max(-(r + 1) * c + WALL / 2, bottom + WALL), min(-r * c - WALL / 2, top - WALL)
            hollow = box(x0, x1, y0, y1, desk - 1.0, -skin)
            hollows.append(hollow.chamfer(CHAMFER, None, hollow.edges().group_by(Axis.Z)[-1]))

    blocks = [box(inner - SLOT_DEPTH - WALL, inner, middle - SLOT_BACK / 2 - WALL, middle + SLOT_BACK / 2 + WALL,
                  desk, 0.0)]
    half = FAN / 2 + gap + WALL
    for _, _, face, inward in ends:
        deep = face + inward * (TAIL + WALL)
        blocks += [box(x - half, x + half, min(face, deep), max(face, deep), desk, 0.0) for x in columns]

    slot = _slot(edge, inner, middle, inner + o["tongue_reach"] + 1.0, desk - 1.0, 1.0)
    sockets = [_dovetail(edge, x, line, inward, gap, desk - 1.0, 1.0)
               for kind, line, _, inward in ends if kind == "socket" for x in columns]

    shape = body.fuse(tongue, *tails).cut(*hollows).fuse(*blocks).cut(slot, *sockets)

    cells = _cells(o)
    pegs = [grid.peg(o["peg_clearance"]).moved(Location((*grid.cell_centre(*cell), 0.0)))
            for cell in cells if grid.has_peg(*cell)]
    if pegs:
        shape = shape.fuse(*pegs)
    if o["magnets"]:
        pockets = [Solid.make_cylinder(o["magnet_d"] / 2, skin + 1.0 - MAGNET_ROOF,
                                       Plane((*grid.cell_centre(*cell), -skin - 1.0)))
                   for cell in cells if not grid.has_peg(*cell)]
        shape = shape.cut(*pockets)
    return shape.clean()


def expect(**options) -> dict:
    """The Section's size, from its cells and the Measurements. Across the edge: its cells, less the clearance at the
    Base, then the tongue. Along it: its cells, and what the joint adds past the cell lines at its ends. Up: desk to
    face, and the pegs on it."""
    return _size(_settle(options))


def _size(o: dict) -> dict:
    cells = _cells(o)
    along = len(cells) // o["out"] * m("cell")
    joint = sum({"tail": TAIL, "socket": -o["edge_clearance"] / 2, None: 0.0}[end] for end in _ends(o))
    pegs = m("peg_height") if any(grid.has_peg(*cell) for cell in cells) else 0.0
    up = m("base_thickness") + m("base_foot_height") + pegs
    across = _across(o)
    return {"size": (across, along + joint, up) if o["edge"] in ("left", "right") else (along + joint, across, up)}


def clearances(**options) -> dict:
    """Gaps between features that the drawing puts close together (mm); a negative one is an interference, and a build
    that would have one is refused."""
    return _clearances(_settle(options))


def _clearances(o: dict) -> dict:
    c, ec = m("cell"), o["edge_clearance"]
    gap, size = ec / 2, _size(o)["size"]
    along = size[1] if o["edge"] in ("left", "right") else size[0]
    cells_along = len(_cells(o)) // o["out"]
    peg_r, pocket_r = m("peg_diameter") / 2 - o["peg_clearance"], o["magnet_d"] / 2
    block = FAN / 2 + gap + WALL  # half the width of the solid a dovetail or a socket stands in
    end = max(TAIL + WALL + gap if kind else WALL for kind in _ends(o))  # how far the solid at an end reaches in
    widest = c - WALL  # a hollow between two ribs
    depth = m("base_thickness") + m("base_foot_height") - _skin(o)
    return {
        "Wing to the Base's edge": ec,
        "tongue to the Base's underside": o["tongue_clearance"],
        "tongue's end to the Base's feet": m("base_foot_inset") - _under(o),
        "Section to Section, all round the joint": gap,
        "peg foot to a socket": c / 2 - peg_r - (TAIL + gap),
        "magnet pocket to a dovetail's block": c / 2 - pocket_r - (TAIL + WALL + gap),
        "magnet pocket to the Clip slot's block": c / 2 - pocket_r - (ec + SLOT_DEPTH + WALL),
        "magnet pocket inside its roof's flat": c / 2 - (ec + WALL) - CHAMFER - pocket_r,
        "dovetail blocks, to each other and to the Wing's sides": min(c - 2 * block, c / 2 - block - ec),
        "Clip slot's block to the Section's end": cells_along * c / 2 - (SLOT_BACK / 2 + WALL) - end,
        "roof's chamfer inside the hollow": depth - CHAMFER,
        "longest roof, short of a 25 mm bridge": BRIDGE - (widest - 2 * CHAMFER),
        "Section across the edge, inside the bed": BED - _across(o),
        "Section along the edge, inside the bed": BED - along,
    }


def notes(**options) -> list[str]:
    """What to know before printing this build, and its clearances."""
    o = _settle(options)
    flat = m("cell") - WALL - 2 * CHAMFER
    return [
        "print face up, on the tongue's underside and the feet of the walls; no supports",
        f"bridges: each cell's hollow is roofed at 45 degrees, {CHAMFER:g} mm in from its walls, to a flat at most "
        f"{flat:.1f} mm across; a magnet pocket's roof is {o['magnet_d']:g} mm across",
        "a Wing of two or more Sections: lower the dovetails of each into the sockets of the next",
        "pegs: drawn round, narrowing upward, because the Base's pegs' shape is not known",
        *(f"clearance, {k}: {v:.2f} mm" for k, v in _clearances(o).items()),
    ]
