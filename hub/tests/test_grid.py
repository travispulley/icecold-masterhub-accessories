import pytest

from hub import grid
from hub.fit import EDGE_CLEARANCE, PEG_CLEARANCE, TONGUE_CLEARANCE
from hub.measurements import reset, used


def test_the_fit_clearances():
    assert (PEG_CLEARANCE, EDGE_CLEARANCE, TONGUE_CLEARANCE) == (0.15, 0.2, 0.3)


def test_the_base_is_4_by_6_cells():
    assert grid.base_size()[:2] == (124.0, 186.0)
    assert grid.base_size()[2] == 12.0


def test_row_0_lies_just_below_y_0():
    assert grid.cell_centre(0, 0) == (15.5, -15.5)
    assert grid.cell_centre(3, 5) == (108.5, -170.5)
    assert grid.cell_corner(1, 2) == (31.0, -62.0)


def test_cells_off_the_base_carry_on():
    assert grid.cell_centre(-2, 0) == (-46.5, -15.5)
    assert not grid.on_base(-1, 0)
    assert not grid.on_base(0, 6)
    assert grid.on_base(3, 5)
    assert grid.on_base(0, 0)


def test_twelve_pegs_on_the_base():
    assert sum(grid.has_peg(c, r) for c in range(4) for r in range(6)) == 12


def test_pegs_carry_on_past_the_edge():
    assert grid.has_peg(-1, 0) != grid.has_peg(0, 0)
    assert grid.has_peg(-2, 0) == grid.has_peg(0, 0)


def test_the_top_left_cell_holds_a_peg():
    assert grid.has_peg(0, 0)


def test_a_peg_is_as_measured():
    box = grid.peg().bounding_box()
    assert box.size.X == pytest.approx(6.0, abs=1e-3)
    assert box.size.Y == pytest.approx(6.0, abs=1e-3)
    assert box.size.Z == pytest.approx(2.5, abs=1e-6)
    assert box.min.Z == pytest.approx(0.0, abs=1e-6)
    assert box.center().X == pytest.approx(0.0, abs=1e-6)
    assert box.center().Y == pytest.approx(0.0, abs=1e-6)
    assert grid.peg(0.15).bounding_box().size.X == pytest.approx(5.7, abs=1e-3)


def test_a_peg_narrows_towards_its_top():
    solid = grid.peg()
    top = solid.bounding_box().max.Z
    sliced = [f for f in solid.faces() if abs(f.center().Z - top) < 1e-6]
    assert sliced and sliced[0].bounding_box().size.X == pytest.approx(6.0 - 0.3, abs=1e-3)


def test_a_clearance_that_leaves_no_peg_is_refused():
    """6 mm across at the foot, 0.3 mm narrower at the top: 2.85 mm off the radius leaves no top at all."""
    assert grid.peg_top(0.15) == pytest.approx(6.0 - 0.3 - 0.3)
    assert grid.peg(2.8).is_valid
    with pytest.raises(ValueError) as refused:
        grid.peg(2.85)
    said = str(refused.value)
    assert said.startswith("clearance=2.85: leaves no peg") and "\n" not in said, said


def test_reading_the_grid_records_use():
    reset()
    grid.cell_centre(0, 0)
    assert "cell" in [x.name for x in used()]
