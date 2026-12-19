"""The Wing: its cells and Sections in the Base's grid, and the solid of each Section where it lies (mm).

    uv run --project tools/part pytest parts/tests
"""
import math
import re
from functools import lru_cache

import pytest
from build123d import Axis, Location, Plane, Solid

from hub import grid, measurements
from hub.measurements import m
from part_tools.cli import build_part
from partfile import PARTS, load

wing = load("wing")
EDGES = ["left", "right", "top", "bottom"]
SIX = {"along": 6, "section": 2}  # the second Section of a 2 by 6
SLOT_ALONG, SLOT_BACK, SLOT_DEPTH = 12.4, 14.8, 3.2  # the Clip slot, which the Clip is drawn to


@lru_cache(maxsize=None)
def _solid(items):
    return wing.build(**dict(items))


def solid(**options):
    """A Section, built once however many tests ask for it."""
    return _solid(tuple(sorted(options.items())))


def section_cells(**options):
    return wing.sections(**options)[options.get("section", 1) - 1]


def overlap(a, b) -> float:
    common = a.intersect(b)
    return sum(s.volume for s in common) if common else 0.0


def extent(shapes, axis: int) -> tuple[float, float]:
    boxes = [s.bounding_box() for s in shapes]
    return min(tuple(b.min)[axis] for b in boxes), max(tuple(b.max)[axis] for b in boxes)


def desk() -> float:
    return -(m("base_thickness") + m("base_foot_height"))


def base_box():
    width, length, thickness = grid.base_size()
    return Solid.make_box(width, length, thickness, Plane((0, -length, -thickness)))


def at(edge, along, inward, z):
    """A point in the hub frame, given by where it is along an edge, how far in from that edge (negative: out on
    the Wing's side) and its height."""
    width, length, _ = grid.base_size()
    return {"left": (inward, along, z), "right": (width - inward, along, z),
            "top": (along, -inward, z), "bottom": (along, -length + inward, z)}[edge]


def along_axis(edge) -> int:
    """Left and right Wings run along y; top and bottom ones along x."""
    return 1 if edge in ("left", "right") else 0


def test_travis_s_wing_lies_under_his_overhang():
    assert len(wing.wing_cells()) == 8
    assert set(wing.wing_cells()) == {(c, r) for r in range(4) for c in (-2, -1)}


@pytest.mark.parametrize("edge", EDGES)
def test_a_wing_adjoins_the_base_and_never_overlaps_it(edge):
    cells = wing.wing_cells(edge=edge)
    out, along = wing.OPTIONS["out"], wing.OPTIONS["along"]

    def away(c, r):  # how many cells off the Base
        return max(-c, c - (grid.COLUMNS - 1), -r, r - (grid.ROWS - 1), 0)

    assert not any(grid.on_base(*cell) for cell in cells)
    assert all(1 <= away(*cell) <= out for cell in cells)
    assert sum(away(*cell) == 1 for cell in cells) == along
    assert set(cells) == {"left": {(c, r) for r in range(along) for c in (-2, -1)},
                          "right": {(c, r) for r in range(along) for c in (4, 5)},
                          "top": {(c, r) for c in range(along) for r in (-1, -2)},
                          "bottom": {(c, r) for c in range(along) for r in (6, 7)}}[edge]


def test_2_by_4_is_one_section_and_2_by_6_is_two():
    assert [len(s) for s in wing.sections(along=4)] == [8]
    assert [len(s) for s in wing.sections(along=6)] == [6, 6]
    first, second = wing.sections(along=6)
    assert {r for _, r in first} == {0, 1, 2} and {r for _, r in second} == {3, 4, 5}
    assert sorted(first + second) == sorted(wing.wing_cells(along=6))


def test_sections_are_as_even_as_can_be():
    for along in range(1, 13):
        lengths = [len(s) // wing.OPTIONS["out"] for s in wing.sections(along=along)]
        assert sum(lengths) == along and max(lengths) - min(lengths) <= 1, (along, lengths)


def test_a_wing_that_fits_the_bed_is_one_section(tmp_path, fixture_table):
    """With 35 mm cells, five make 175 mm and fit the bed whole; split, each Section would need room for a dovetail."""
    table = fixture_table.read_text(encoding="utf-8")
    larger, found = re.subn(r"(?m)^(cell = \{ value = )[\d.]+", r"\g<1>35.0", table)
    assert found == 1
    (tmp_path / "measurements.toml").write_text(larger, encoding="utf-8")
    measurements.load(tmp_path / "measurements.toml")
    assert [len(s) for s in wing.sections(along=5)] == [10]
    assert [len(s) for s in wing.sections(along=6)] == [6, 6]


def test_no_section_is_longer_than_the_bed():
    for along in range(1, 13):
        for section in range(1, len(wing.sections(along=along)) + 1):
            box = solid(along=along, section=section).bounding_box()
            assert box.size.X <= 180.0 and box.size.Y <= 180.0, (along, section, box.size)


@pytest.mark.parametrize("sets", [[], ["along=6"], ["along=6", "section=2"], ["edge=top", "magnets=true"]])
def test_it_builds_as_a_draft(built, sets):
    code, report = built("wing", sets)
    assert code == 0 and report["problems"] == []
    assert {"cell", "base_thickness", "base_foot_height", "base_foot_inset", "base_edge_radius",
            "peg_diameter"} <= set(report["draft"])


def test_its_top_is_the_face_and_its_foot_the_desk(built):
    _, report = built("wing", [])
    assert report["model"]["bbox_min"][2] == pytest.approx(desk(), abs=1e-6)
    assert report["model"]["bbox_max"][2] == pytest.approx(m("peg_height"), abs=1e-6)


@pytest.mark.parametrize("edge", EDGES)
@pytest.mark.parametrize("options", [{}, {"along": 6, "section": 1}, SIX], ids=["2x4", "2x6-1", "2x6-2"])
def test_it_never_enters_the_base(edge, options):
    assert overlap(solid(edge=edge, **options), base_box()) == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("edge", EDGES)
def test_each_edge_s_wing_lies_along_that_edge(edge):
    """Its cells, out from the edge; on the Base's side the tongue, reaching tongue_reach from the Wing."""
    width, length, _ = grid.base_size()
    out, along = 2 * m("cell"), 4 * m("cell")
    tongue = wing.OPTIONS["tongue_reach"] - wing.OPTIONS["edge_clearance"]  # past the Base's edge
    expected = {"left": ((-out, tongue), (-along, 0)),
                "right": ((width - tongue, width + out), (-along, 0)),
                "top": ((0, along), (-tongue, out)),
                "bottom": ((0, along), (-length - out, -length + tongue))}[edge]
    box = solid(edge=edge).bounding_box()
    assert (box.min.X, box.max.X) == pytest.approx(expected[0], abs=1e-6)
    assert (box.min.Y, box.max.Y) == pytest.approx(expected[1], abs=1e-6)


@pytest.mark.parametrize("edge", EDGES)
def test_the_tongue_lies_under_the_base(edge):
    """What of a Section lies under the Base's footprint is its tongue: on the desk, tongue_clearance short of the
    Base's underside, reaching tongue_reach - edge_clearance in from the edge, and cut away by the Clip slot."""
    o = wing.OPTIONS
    width, length, _ = grid.base_size()
    under = Solid.make_box(width, length, m("base_foot_height"), Plane((0, -length, desk())))
    tongue = solid(edge=edge).intersect(under)
    assert tongue
    thick = m("base_foot_height") - o["tongue_clearance"]
    assert extent(tongue, 2) == pytest.approx((desk(), desk() + thick), abs=1e-6)
    reach = o["tongue_reach"] - o["edge_clearance"]
    lo, hi = extent(tongue, 0 if edge in ("left", "right") else 1)
    inward = {"left": hi, "right": width - lo, "top": -lo, "bottom": hi + length}[edge]
    assert inward == pytest.approx(reach, abs=1e-6)
    volume = reach * (o["along"] * m("cell") - SLOT_ALONG) * thick
    assert sum(s.volume for s in tongue) == pytest.approx(volume, rel=1e-6)


@pytest.mark.parametrize("edge", ["right", "top", "bottom"])
def test_every_edge_s_wing_is_the_left_one_turned(edge):
    """A right Wing is the left one turned half round the Base's centre; a top or bottom one, turned a quarter and
    moved out to its edge, as the Base is longer than it is wide. The two coincide wholly. Turned, never mirrored: a
    mirror would put the pegs on the other squares of the chessboard, and they would not coincide."""
    width, length, _ = grid.base_size()
    centre = Axis((width / 2, -length / 2, 0), (0, 0, 1))
    shift = (length - width) / 2
    start, angle, move = {"right": (2, 180, 0), "top": (1, -90, shift), "bottom": (1, 90, -shift)}[edge]
    turned = solid(start=start).rotate(centre, angle).moved(Location((0, move, 0)))
    placed = solid(edge=edge)
    assert placed.volume == pytest.approx(turned.volume, rel=1e-9)
    assert overlap(placed, turned) == pytest.approx(placed.volume, rel=1e-9)


@pytest.mark.parametrize("edge", EDGES)
def test_placing_is_a_turn_never_a_mirror(edge):
    (ax, ay), (bx, by), (cx, cy) = (wing.place(edge, x, y) for x, y in ((0, 0), (1, 0), (0, 1)))
    assert (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) == pytest.approx(1)
    assert math.hypot(bx - ax, by - ay) == pytest.approx(1)


@pytest.mark.parametrize("edge", EDGES)
@pytest.mark.parametrize("options", [{}, SIX], ids=["2x4", "2x6-2"])
def test_pegs_stand_where_the_pattern_puts_them(edge, options):
    shape = solid(edge=edge, **options)
    for cell in section_cells(edge=edge, **options):
        x, y = grid.cell_centre(*cell)
        assert shape.is_inside((x, y, m("peg_height") / 2)) == grid.has_peg(*cell), cell


def test_no_pocket_without_magnets_and_one_per_pegless_cell_with():
    plain, magnets = solid(), solid(magnets=True)
    pegless = [cell for cell in section_cells() if not grid.has_peg(*cell)]
    d, h = wing.OPTIONS["magnet_d"], wing.OPTIONS["magnet_h"]
    assert len(pegless) == 4
    assert plain.volume - magnets.volume == pytest.approx(len(pegless) * math.pi * (d / 2) ** 2 * h, rel=0.01)
    for cell in pegless:
        x, y = grid.cell_centre(*cell)
        pocket = (x, y, -0.6 - h / 2)  # its roof 0.6 mm under the face
        assert plain.is_inside(pocket) and not magnets.is_inside(pocket)
        assert magnets.is_inside((x, y, -0.3))
        assert not magnets.is_inside((x, y, -0.6 - h - 0.1))  # open below, to the hollow


def test_the_underside_is_hollow_with_ribs_on_the_cell_lines():
    shape, c, low = solid(), m("cell"), desk() + 1.0
    for cell in section_cells():
        x, y = grid.cell_centre(*cell)
        assert not shape.is_inside((x, y, low)), cell
        assert shape.is_inside((x, y, -1.0)), cell  # the top skin
    left, right = grid.cell_centre(-2, 0)[0], grid.cell_centre(-1, 0)[0]
    for row in (1, 2, 3):
        assert shape.is_inside((left, -row * c, low)) and shape.is_inside((right, -row * c, low))
    assert all(shape.is_inside((-c, grid.cell_centre(0, row)[1], low)) for row in range(4))


@pytest.mark.parametrize("options", [{}, {"along": 6, "section": 1}, SIX, {"magnets": True}, {"edge": "top"},
                                     {"out": 1, "along": 1}])
def test_it_prints_face_up_without_supports(options):
    """Above the desk, every face that looks down is either a slope at 45 degrees or steeper, or a flat roof no more
    than 25 mm across, which bridges."""
    shape, steepest = solid(**options), -math.cos(math.radians(45)) - 1e-6
    roofs = [f for f in shape.faces() if f.center().Z > desk() + 1e-6 and f.normal_at().Z < steepest]
    assert roofs
    for roof in roofs:
        size = roof.bounding_box().size
        assert roof.normal_at().Z == pytest.approx(-1) and min(size.X, size.Y) <= 25.0, (roof.center(), size)


@pytest.mark.parametrize("edge", EDGES)
@pytest.mark.parametrize("options", [{}, SIX], ids=["2x4", "2x6-2"])
def test_the_clip_slot_is_in_the_base_facing_wall_at_the_middle(edge, options):
    """A dovetail in plan: 12.4 mm along the edge at its mouth in the Wing's Base-facing side, 14.8 mm at its back
    3.2 mm in, through the Wing's full height, with the tongue cut away beside it. A Clip on the Base's edge passes
    down between the Base and the Wing, and its back, wider than the mouth, keeps the Wing from leaving it."""
    shape = solid(edge=edge, **options)
    cells = section_cells(edge=edge, **options)
    middle = sum(grid.cell_centre(*cell)[along_axis(edge)] for cell in cells) / len(cells)
    side, half, back = -wing.OPTIONS["edge_clearance"], SLOT_ALONG / 2, SLOT_BACK / 2
    for z in (desk() + 0.5, desk() / 2, -0.5):
        assert not shape.is_inside(at(edge, middle, side - SLOT_DEPTH + 0.1, z))
        assert not shape.is_inside(at(edge, middle + half - 0.1, side - 0.1, z))
        assert not shape.is_inside(at(edge, middle - half + 0.1, side - 0.1, z))
        assert not shape.is_inside(at(edge, middle + back - 0.1, side - SLOT_DEPTH + 0.1, z))
        assert not shape.is_inside(at(edge, middle - back + 0.1, side - SLOT_DEPTH + 0.1, z))
        assert shape.is_inside(at(edge, middle, side - SLOT_DEPTH - 0.1, z))
        assert shape.is_inside(at(edge, middle + half + 0.1, side - 0.1, z))
        assert shape.is_inside(at(edge, middle - half - 0.1, side - 0.1, z))
        assert shape.is_inside(at(edge, middle + back + 0.1, side - SLOT_DEPTH + 0.1, z))
        assert shape.is_inside(at(edge, middle - back - 0.1, side - SLOT_DEPTH + 0.1, z))
    tongue = desk() + 0.5
    assert not shape.is_inside(at(edge, middle, 5.0, tongue))
    assert shape.is_inside(at(edge, middle + half + 0.1, 5.0, tongue))


@pytest.mark.parametrize("edge", EDGES)
def test_the_two_sections_of_a_2_by_6_mate(edge):
    first, second = solid(edge=edge, along=6, section=1), solid(edge=edge, **SIX)
    assert overlap(first, second) == pytest.approx(0, abs=1e-6)
    lo, hi = extent([first, second], along_axis(edge))
    assert hi - lo == pytest.approx(6 * m("cell"), abs=1e-6)
    assert first.distance_to(second) == pytest.approx(wing.OPTIONS["edge_clearance"] / 2, abs=1e-6)


@pytest.mark.parametrize("edge", EDGES)
def test_the_joint_holds_along_and_across_the_edge_and_lifts_apart(edge):
    """Moved 1 mm any way on the desk, one Section of a 2 by 6 runs into the other; lifted, it comes away."""
    first, second = solid(edge=edge, along=6, section=1), solid(edge=edge, **SIX)
    for step in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        assert overlap(first.moved(Location(step)), second) > 1.0, step
    assert overlap(first.moved(Location((0, 0, 1))), second) == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("options", [{}, {"along": 6, "section": 1}, SIX, {"out": 1, "along": 1}])
def test_clearances_show_no_interference(options):
    gaps = wing.clearances(**options)
    assert gaps and all(v >= 0 for v in gaps.values()), gaps


def test_the_smallest_wing_is_one_cell():
    shape = solid(out=1, along=1)
    assert len(shape.solids()) == 1 and shape.is_valid
    size = shape.bounding_box().size
    assert max(size.X, size.Y) < 60


def test_the_tongue_stops_short_of_the_base_s_feet():
    """It reaches tongue_reach - edge_clearance under the Base, and the nearest foot is base_foot_inset in."""
    o = wing.OPTIONS
    gap = m("base_foot_inset") - (o["tongue_reach"] - o["edge_clearance"])
    assert wing.clearances()["tongue's end to the Base's feet"] == pytest.approx(gap)
    assert gap > 0


def test_its_notes_say_the_peg_is_drawn_round_and_why():
    assert any("drawn round" in line and "shape is not known" in line for line in wing.notes())


@pytest.mark.parametrize("bad", [{"out": 0}, {"along": 0}, {"section": 2}, {"edge": "front"},
                                 {"along": 6, "section": 3}, {"out": 6}, {"magnet_h": 12.0},
                                 {"tongue_reach": 25.2}, {"tongue_reach": 30.0}, {"tongue_reach": 0.0},
                                 {"tongue_reach": -5.0}, {"edge_clearance": -0.1}, {"tongue_clearance": -0.1},
                                 {"peg_clearance": -0.1}, {"peg_clearance": 3.0}, {"magnet_d": 20.0}])
def test_a_wing_nobody_can_make_is_refused(bad):
    wrong = "section" if "section" in bad else next(iter(bad))
    for refuse in (wing.build, wing.expect):
        with pytest.raises((ValueError, SystemExit)) as refused:
            refuse(**{**wing.OPTIONS, **bad})
        said = str(refused.value)
        assert "\n" not in said and said.startswith(f"{wrong}={bad[wrong]}: "), said


def test_a_wing_whose_own_clearances_interfere_is_refused():
    """A build whose clearances() would hold a negative gap is refused in one line that names the options it was given
    and the clearance; with only the defaults, it says so."""
    for refuse in (wing.build, wing.expect, wing.clearances, wing.notes):
        with pytest.raises(SystemExit) as refused:
            refuse(magnets=True, magnet_d=20.0)
        said = str(refused.value)
        assert said.startswith("magnet_d=20.0, magnets=True: ") and "\n" not in said, said
        assert "magnet pocket to a dovetail's block" in said and "-2.60 mm" in said, said


def test_a_peg_clearance_that_leaves_no_peg_is_refused(tmp_path, fixture_table):
    """On a peg 1 mm across at its foot, narrowing by 0.3 mm, 0.35 mm off its radius leaves nothing."""
    small = re.sub(r"(?m)^(peg_diameter = \{ value = )[\d.]+", r"\g<1>1.0", fixture_table.read_text(encoding="utf-8"))
    (tmp_path / "small.toml").write_text(small, encoding="utf-8")
    measurements.load(tmp_path / "small.toml")
    for refuse in (wing.build, wing.expect):
        with pytest.raises(SystemExit) as refused:
            refuse(peg_clearance=0.35)
        assert str(refused.value).startswith("peg_clearance=0.35: leaves no peg"), refused.value
    assert wing.build(peg_clearance=0.3).is_valid


def test_its_notes_give_this_build_s_clearances():
    lines = wing.notes(**SIX)
    assert wing.clearances(**SIX) != wing.clearances()
    for name, gap in wing.clearances(**SIX).items():
        assert f"clearance, {name}: {gap:.2f} mm" in lines
    assert not any("default" in line for line in lines)


def test_an_option_it_does_not_have_is_refused():
    with pytest.raises(SystemExit) as refused:
        wing.sections(colour="red")
    assert str(refused.value).startswith("colour: not an option of the Wing")


def test_a_refused_wing_writes_nothing(tmp_path):
    with pytest.raises(SystemExit) as refused:
        build_part(PARTS / "wing.py", ["edge=front"], tmp_path / "out")
    assert str(refused.value).startswith("edge=front: ")
    assert list(tmp_path.iterdir()) == []
