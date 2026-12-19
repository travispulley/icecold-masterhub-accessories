"""The peg Coupon, the Clip, and the edge Coupon (the smallest Wing), each tried against the Base and the Wing (mm).

    uv run --project tools/part pytest parts/tests
"""
import math
import re
from functools import lru_cache

import pytest
from build123d import Axis, Location, Plane, Solid, extrude

from hub import fit, grid, measurements
from hub.measurements import m
from partfile import load

coupon = load("peg-coupon")
clip = load("clip")
wing = load("wing")
EDGE_COUPON = {"out": 1, "along": 1}
ON = [{}, EDGE_COUPON]  # the Sections a Clip is tried on: the default Wing's, and the edge Coupon
ON_IDS = ["2x4", "edge-coupon"]
NOTCH = 2.0 * 1.0 * 3.0  # a notch: 2 mm along the edge, 1 mm in, through the 3 mm plate


@lru_cache(maxsize=None)
def _section(items):
    return wing.build(**dict(items))


def section(on: dict):
    return _section(tuple(sorted(on.items())))


@lru_cache(maxsize=None)
def _placed(items):
    return clip.placed(dict(items))


def placed(on: dict):
    """The default Clip, where it lies on the left Wing Section built with the options `on`."""
    return _placed(tuple(sorted(on.items())))


def overlap(a, b) -> float:
    common = a.intersect(b)
    return sum(s.volume for s in common) if common else 0.0


def moved(shape, x=0.0, y=0.0, z=0.0):
    return shape.moved(Location((x, y, z)))


def desk() -> float:
    return -(m("base_thickness") + m("base_foot_height"))


def base_box():
    width, length, thickness = grid.base_size()
    return Solid.make_box(width, length, thickness, Plane((0, -length, -thickness)))


def below_face(shape) -> list:
    """The solids of a shape that lie below the face (z < 0)."""
    return list(shape.intersect(Solid.make_box(400, 400, 100, Plane((-200, -200, -100)))) or [])


def above_face(shape) -> list:
    return list(shape.intersect(Solid.make_box(400, 400, 100, Plane((-200, -200, 0)))) or [])


def volume(shapes) -> float:
    return sum(s.volume for s in shapes)


# The peg Coupon

def test_the_peg_coupon_builds_as_a_draft(built):
    code, report = built("peg-coupon")
    assert code == 0 and report["problems"] == []
    assert "peg_diameter" in report["draft"]


def test_its_notches_count_the_clearance():
    """One notch for every 0.05 mm of clearance; each takes 2 by 1 by 3 mm out of the plate."""
    assert [coupon.notches(peg_clearance=c) for c in (0.05, 0.15, 0.25)] == [1, 3, 5]
    plates = [volume(below_face(coupon.build(peg_clearance=c))) for c in (0.05, 0.15, 0.25)]
    assert plates[0] - plates[1] == pytest.approx(2 * NOTCH, rel=0.02)
    assert plates[1] - plates[2] == pytest.approx(2 * NOTCH, rel=0.02)


@pytest.mark.parametrize("bad", [0.12, 0.0, -0.05, 1.0])
def test_a_clearance_no_notches_can_tell_is_refused(bad):
    """Not a whole number of 0.05 steps, no notch at all, or more notches than fit along the edge."""
    for refuse in (coupon.notches, coupon.build, coupon.expect):
        with pytest.raises(SystemExit) as refused:
            refuse(peg_clearance=bad)
        said = str(refused.value)
        assert "\n" not in said and said.startswith(f"peg_clearance={bad}: "), said


def test_a_coupon_whose_clearance_leaves_no_peg_is_refused(tmp_path, fixture_table):
    """On a peg 1 mm across at its foot, narrowing by 0.3 mm, 0.35 mm off its radius leaves nothing."""
    small = re.sub(r"(?m)^(peg_diameter = \{ value = )[\d.]+", r"\g<1>1.0", fixture_table.read_text(encoding="utf-8"))
    (tmp_path / "small.toml").write_text(small, encoding="utf-8")
    measurements.load(tmp_path / "small.toml")
    for refuse in (coupon.notches, coupon.build, coupon.expect):
        with pytest.raises(SystemExit) as refused:
            refuse(peg_clearance=0.35)
        said = str(refused.value)
        assert said.startswith("peg_clearance=0.35: leaves no peg") and "\n" not in said, said


@pytest.mark.parametrize("clearance", [0.05, 0.15, 0.25])
def test_its_two_pegs_are_a_wing_s_pegs(clearance):
    """Above the plate stand two pegs, each hub.grid.peg at the Coupon's clearance, where a Wing puts its pegs: on the
    default Wing's first two rows, in the cells the Base's pattern gives a peg."""
    pegs = above_face(coupon.build(peg_clearance=clearance))
    assert len(pegs) == 2
    size = grid.peg(clearance).bounding_box().size
    cells = [cell for cell in wing.sections()[0] if cell[1] < 2 and grid.has_peg(*cell)]
    assert len(cells) == 2
    centres = sorted((round(p.bounding_box().center().X, 6), round(p.bounding_box().center().Y, 6)) for p in pegs)
    assert centres == sorted((round(x, 6), round(y, 6)) for x, y in (grid.cell_centre(*cell) for cell in cells))
    for peg in pegs:
        assert tuple(peg.bounding_box().size) == pytest.approx(tuple(size), abs=1e-6)
    wings = above_face(wing.build(peg_clearance=clearance))
    assert sum(overlap(p, w) for p in pegs for w in wings) == pytest.approx(volume(pegs), rel=1e-6)


# The Clip

def test_the_clip_builds_as_a_draft(built):
    code, report = built("clip")
    assert code == 0 and report["problems"] == []
    assert {"base_thickness", "base_edge_radius"} <= set(report["draft"])


def test_the_clip_opens_to_the_base_s_thickness():
    """A box base_thickness tall slides between the jaws, up to the spine; one clip_clearance thicker each side
    does not."""
    shape, cc = placed({}), clip.OPTIONS["clip_clearance"]
    box = shape.bounding_box()
    reach, wide = clip.OPTIONS["jaw"] + 5.0, box.size.Y + 10.0

    def edge(thickness, gap):
        return Solid.make_box(reach, wide, thickness, Plane((-gap, box.min.Y - 5.0, -m("base_thickness") / 2
                                                             - thickness / 2)))

    assert overlap(shape, edge(m("base_thickness"), 0.0)) == pytest.approx(0, abs=1e-6)
    assert overlap(shape, edge(m("base_thickness") + 2 * cc - 1e-3, cc - 1e-3)) == pytest.approx(0, abs=1e-6)
    assert overlap(shape, edge(m("base_thickness") + 2 * cc + 0.1, 0.0)) > 0.1
    assert overlap(shape, edge(m("base_thickness"), cc + 0.1)) > 0.1  # the spine stands cc from the edge


def test_the_clip_never_reaches_a_pad():
    gaps = clip.clearances()
    assert gaps["top jaw to the nearest pad"] == pytest.approx(m("pad_inset") - clip.OPTIONS["jaw"])
    assert gaps["top jaw to the nearest pad"] > 0
    assert placed({}).bounding_box().max.X == pytest.approx(clip.OPTIONS["jaw"], abs=1e-6)
    with pytest.raises(SystemExit) as refused:
        clip.build(jaw=6.0)
    assert str(refused.value).startswith("jaw=6.0: ")


def test_the_clip_fits_the_wing_s_slot():
    assert clip.clearances()["clip in its slot"] == pytest.approx(0.2)
    assert clip.OPTIONS["width"] + 2 * clip.clearances()["clip in its slot"] == pytest.approx(wing.SLOT_ALONG)


def test_clip_clearances_show_no_interference():
    gaps = clip.clearances()
    assert gaps and all(v > 0 for v in gaps.values()), gaps


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_clip_section_and_base_do_not_intersect(on):
    shape, wing_section, base = placed(on), section(on), base_box()
    assert overlap(shape, wing_section) == pytest.approx(0, abs=1e-6)
    assert overlap(shape, base) == pytest.approx(0, abs=1e-6)
    assert overlap(wing_section, base) == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_the_clip_ties_itself_to_the_wing(on):
    """The Clip's back is a dovetail in the Wing's slot: with the Clip where it lies, the Wing moved 1 mm away from the
    Base, or 1 mm along its edge, runs into it. Away from the Base it is free for the dovetail's play first."""
    shape, wing_section = placed(on), section(on)
    for step in ((-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        assert overlap(moved(wing_section, *step), shape) > 1.0, step
    play = clip.clearances()["Wing away from the Clip before its dovetail catches"]
    assert overlap(moved(wing_section, x=-(play - 0.05)), shape) == pytest.approx(0, abs=1e-6)
    assert overlap(moved(wing_section, x=-(play + 0.05)), shape) > 0.01


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_nothing_holds_wing_and_clip_against_sliding_off_the_base(on):
    """The jaws clear the Base and grip nothing: Wing and Clip together, moved 1 mm off the Base's edge or 1 mm along
    it, run into nothing. What will hold them waits on the Measurements of the Base's edge and underside."""
    for step in ((-1, 0, 0), (0, 1, 0), (0, -1, 0)):
        shape, wing_section, base = moved(placed(on), *step), moved(section(on), *step), base_box()
        assert overlap(shape, base) == pytest.approx(0, abs=1e-6), step
        assert overlap(wing_section, base) == pytest.approx(0, abs=1e-6), step
        assert overlap(shape, wing_section) == pytest.approx(0, abs=1e-6), step


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_the_tongue_stops_the_wing_rising_or_tipping_its_outer_side_down(on):
    """Without a Clip, the Wing lifted 1 mm, or tipped about the edge of the Base's face with its outer side going
    down, runs its tongue into the Base's underside."""
    hinge = Axis((0, 0, 0), (0, 1, 0))
    wing_section, base = section(on), base_box()
    assert overlap(moved(wing_section, z=1), base) > 1.0
    assert overlap(wing_section.rotate(hinge, -8.0), base) > 1.0


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_the_clip_stops_the_wing_tipping_up_about_the_base_s_edge(on):
    """Tipped about the edge of the Base's face, its outer side lifting, the Wing alone meets nothing of the Base: its
    tongue swings down, away from it. With the Clip where it lies, the Wing meets the Clip once past the dovetail's
    play at the slot's foot; tipped with the Wing, the Clip's top jaw meets the face once past clip_clearance."""
    hinge = Axis((0, 0, 0), (0, 1, 0))  # the edge of the Base's face; turning about +y lifts the outer side (-x)
    shape, wing_section, base = placed(on), section(on), base_box()
    play = clip.clearances()["Wing away from the Clip before its dovetail catches"]
    dovetail = math.degrees(math.atan(play / -desk()))  # the slot's foot is the desk, -desk() below the hinge
    jaw = math.degrees(math.atan(clip.OPTIONS["clip_clearance"] / clip.OPTIONS["jaw"]))
    assert overlap(wing_section.rotate(hinge, 8.0), base) == pytest.approx(0, abs=1e-6)
    assert overlap(wing_section.rotate(hinge, 0.9 * dovetail), shape) == pytest.approx(0, abs=1e-6)
    assert overlap(wing_section.rotate(hinge, 1.2 * dovetail), shape) > 0.01
    assert overlap(shape.rotate(hinge, 0.9 * jaw), base) == pytest.approx(0, abs=1e-6)
    assert overlap(shape.rotate(hinge, 8.0), base) > 1.0


@pytest.mark.parametrize("on", ON, ids=ON_IDS)
def test_the_clip_lifts_out_of_the_slot_before_the_base_is_there(on):
    """Nothing of the Wing lies over any part of the Clip, so it comes up out of the slot; on the Base, its lower jaw
    meets the Base's underside."""
    shape = placed(on)
    floor = [f for f in shape.faces() if f.normal_at().Z < -0.999 and abs(f.center().Z - desk()) < 1e-6]
    assert len(floor) == 1
    column = extrude(floor[0], amount=-desk() + 20.0, dir=(0, 0, 1))  # its floor, carried up past the face
    assert overlap(column, shape) == pytest.approx(shape.volume, rel=1e-6)  # the whole Clip stands over its floor
    assert overlap(column, section(on)) == pytest.approx(0, abs=1e-6)
    assert overlap(moved(shape, z=1), base_box()) > 1.0


def test_the_printed_clip_is_the_placed_one_turned():
    """It is built lying on its back, jaws up: the placed Clip turned a quarter about y, never mirrored."""
    printed, shape = clip.build(), placed({})
    turned = shape.rotate(Axis.Y, -90)
    a, b = printed.bounding_box(), turned.bounding_box()
    turned = moved(turned, *(a.min - b.min))
    assert printed.volume == pytest.approx(shape.volume, rel=1e-9)
    assert overlap(printed, turned) == pytest.approx(printed.volume, rel=1e-9)


@pytest.mark.parametrize("name", ["clip", "peg-coupon"])
def test_it_prints_without_supports(name):
    """Built as it prints, on the bed at its lowest z: every face that looks down lies on the bed, and the bed holds
    it on a face of its own."""
    shape = load(name).build()
    bed, steepest = shape.bounding_box().min.Z, -math.cos(math.radians(45)) - 1e-6
    down = [f for f in shape.faces() if f.normal_at().Z < steepest]
    hanging = [f.center() for f in down if f.center().Z > bed + 1e-6]
    assert not hanging
    assert sum(f.area for f in down) > 100.0


def test_the_clip_prints_on_its_back():
    """The face on the bed is the one that bears on the slot's back: the Clip's full height by its widest."""
    shape = clip.build()
    bed = shape.bounding_box().min.Z
    on_bed = [f for f in shape.faces() if f.normal_at().Z < -0.999 and f.center().Z == pytest.approx(bed, abs=1e-6)]
    assert len(on_bed) == 1
    size = on_bed[0].bounding_box().size
    height = m("base_thickness") + m("base_foot_height") + clip.OPTIONS["clip_clearance"] + clip.TOP_JAW
    assert (size.X, size.Y) == pytest.approx((height, shape.bounding_box().size.Y), abs=1e-6)
    assert on_bed[0].area == pytest.approx(size.X * size.Y, rel=1e-9)


@pytest.mark.parametrize("bad", [{"jaw": 6.0}, {"jaw": 0.0}, {"width": 13.0}, {"width": 10.0},
                                 {"clip_clearance": -0.1}, {"clip_clearance": 1.5}])
def test_a_clip_nobody_can_make_is_refused(bad):
    key = next(iter(bad))
    for refuse in (clip.build, clip.placed, clip.expect, clip.clearances):
        with pytest.raises(SystemExit) as refused:
            refuse(**bad)
        said = str(refused.value)
        assert "\n" not in said and said.startswith(f"{key}={bad[key]}: "), said


def test_a_clip_whose_own_clearances_interfere_is_refused(monkeypatch):
    """Its other refusals keep every clearance of the Clip at 0 or more today; should one ever go negative, the build
    is refused in one line naming the options and the clearance."""
    real = clip._clearances
    monkeypatch.setattr(clip, "_clearances", lambda o: {**real(o), "jaw to something new": o["jaw"] - 3.5})
    assert clip.build(jaw=4.0).is_valid
    for refuse in (clip.build, clip.placed, clip.expect, clip.clearances, clip.notes):
        with pytest.raises(SystemExit) as refused:
            refuse(jaw=2.5)
        said = str(refused.value)
        assert said == "jaw=2.5: the clearance 'jaw to something new' would be -1.00 mm, an interference", said


def test_its_notes_give_this_build_s_clearances():
    lines = clip.notes(width=11.0)
    assert "clearance, clip in its slot: 0.70 mm" in lines
    assert not any("default" in line for line in lines)


def test_a_clip_with_an_option_it_does_not_have_is_refused():
    with pytest.raises(SystemExit) as refused:
        clip.build(colour="red")
    assert str(refused.value).startswith("colour: not an option of the Clip")


def test_the_clip_is_drawn_to_the_default_clearances():
    assert clip.OPTIONS["clip_clearance"] == fit.CLIP_CLEARANCE


# The edge Coupon: the Wing at its smallest

def test_the_edge_coupon_is_a_small_wing(built):
    code, report = built("wing", ["out=1", "along=1"])
    assert code == 0 and report["problems"] == []
    low, high = report["model"]["bbox_min"], report["model"]["bbox_max"]
    assert all(hi - lo <= 60.0 for lo, hi in zip(low, high))
