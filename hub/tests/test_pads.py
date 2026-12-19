import re
from pathlib import Path

import pytest

from hub import grid, pads

HARDWARE = Path(__file__).resolve().parents[3] / "masterhub" / "docs" / "hardware.md"


def test_27_pads():
    assert len(pads.pads()) == 27
    assert "1.4.4" not in pads.pads()


def test_no_pad_by_a_left_edge():
    assert {p.edge for p in pads.pads().values()} <= {"top", "bottom", "right"}


def test_every_pad_lies_in_its_cell():
    for p in pads.pads().values():
        x0, y1 = grid.cell_corner(p.column, p.row)
        c = grid.cell()
        assert x0 < p.x < x0 + c, p
        assert y1 - c < p.y < y1, p


def test_a_pad_is_inset_from_its_edge():
    p = pads.pad("1.1.3")
    assert (p.column, p.row, p.edge) == (3, 1, "bottom")
    assert (p.x, p.y) == pytest.approx((108.5, -62.0 + 5.2))


def test_each_edge_moves_into_the_cell():
    x0, y0 = grid.cell_corner(2, 0)
    c = grid.cell()
    assert (pads.pad("1.3.1").x, pads.pad("1.3.1").y) == pytest.approx((x0 + c / 2, y0 - 5.2))  # top
    assert (pads.pad("1.3.2").x, pads.pad("1.3.2").y) == pytest.approx((x0 + c - 5.2, y0 - c / 2))  # right


@pytest.mark.skipif(not HARDWARE.exists(), reason="the sibling masterhub checkout is not beside this repo")
def test_the_table_is_the_one_in_hardware_md():
    text = HARDWARE.read_text(encoding="utf-8")  # not the locale's: writing a 3MF file leaves it at C
    section = text.split("### Where each pad is on the Base's face")[1].split("**From a pad")[0]
    found = {}
    for line in section.splitlines():
        row = re.match(r"\|\s*`([\d.]+)`\s*\|(.*)\|\s*$", line)
        if not row:
            continue
        for number, cell in enumerate(row.group(2).split("|"), start=1):
            entry = re.match(r"\s*(\d+), (\d+), (top|bottom|right)\s*$", cell)
            if entry:
                found[f"{row.group(1)}.{number}"] = (int(entry[1]), int(entry[2]), entry[3])
    assert len(found) == 27
    ours = {k: (p.column, p.row, p.edge) for k, p in pads.pads().items()}
    assert ours == found


def test_footprints():
    assert pads.FOOTPRINT["key"] == (4, 3)
    assert pads.FOOTPRINT["roller"] == (4, 1)
    assert set(pads.CONTACTS) == set(pads.FOOTPRINT) == {"key", "fader", "knob", "dial", "roller"}
    assert "reported" in pads.CONTACTS["knob"]


def test_the_source_is_named_without_a_path():
    assert "docs/hardware.md" in pads.SOURCE
    assert "/home" not in pads.SOURCE
