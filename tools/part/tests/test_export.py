"""The two faults the exports are checked for, a mirrored or swapped axis and a metallic GLB
material, tried on a shape with no symmetry: three bars of different lengths along +x, +y and +z
from one corner, plus a hole near one end. A mirror or a swapped axis in any export moves its
centre of mass and its hole; a metallic GLB material shows in its factor."""
import numpy as np
import pytest
from build123d import Box, Color, Cylinder, Pos, Unit, export_gltf

from part_tools import export, gltf_check, readback

HOLE = (24.0, 3.0)  # x, y of a 2 mm hole through the x bar


def probe():
    shape = (Pos(15, 3, 2) * Box(30, 6, 4) + Pos(3, 10, 2) * Box(6, 20, 4) + Pos(3, 3, 5) * Box(6, 6, 10)
             - Pos(HOLE[0], HOLE[1], 2) * Cylinder(1, 10))
    shape.label = "probe"
    return shape


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    shape = probe()
    return shape, export.export_all(shape, tmp_path_factory.mktemp("probe"), "probe")


def test_the_probe_has_no_symmetry():
    c, box = probe().center(), probe().bounding_box()
    for a, lo, hi in zip(c, box.min, box.max):
        assert abs(a - (lo + hi) / 2) > 1.0  # a flip of any axis moves the centre of mass by more than 2 mm


@pytest.mark.parametrize("kind", ["step", "3mf", "glb"])
def test_export_reads_back_as_the_model(built, kind):
    shape, files = built
    model = readback.describe_model(shape)
    got = readback.READERS[kind](files[kind])
    assert readback.compare(kind, model, got) == []
    assert got["bbox_max"] == pytest.approx([30, 20, 10], abs=0.01)


@pytest.mark.parametrize("kind", ["step", "3mf", "glb"])
def test_hole_is_where_the_model_puts_it(built, kind):
    """Not mirrored: the hole's rim on the floor is at x 24, y 3, not at 6, 17 or anywhere else."""
    v = readback.READERS[kind](built[1][kind])["vertices_mm"]
    rim = v[(np.abs(v[:, 2]) < 1e-3) & (np.hypot(v[:, 0] - HOLE[0], v[:, 1] - HOLE[1]) < 1.5)]
    assert len(rim) >= 1
    assert np.hypot(rim[:, 0] - HOLE[0], rim[:, 1] - HOLE[1]) == pytest.approx(1.0, abs=0.01)


def test_compare_catches_a_mirror(built):
    shape, files = built
    model = readback.describe_model(shape)
    got = readback.read_3mf(files["3mf"])
    for axis in range(3):
        flipped = dict(got)
        lo, hi = list(got["bbox_min"]), list(got["bbox_max"])
        c = list(got["centre_of_mass"])
        c[axis] = lo[axis] + hi[axis] - c[axis]
        flipped["centre_of_mass"] = c
        assert any("centre_of_mass" in p for p in readback.compare("3mf", model, flipped))


def test_glb_material_is_not_metallic(built):
    materials = readback.glb_materials(built[1]["glb"])
    assert materials
    for m in materials:
        assert m["metallic_written"] and m["metallic"] == 0.0
        assert 0.0 < m["roughness"] <= 1.0


@pytest.mark.parametrize("colour", [None, Color(0.85, 0.45, 0.15)])
def test_the_fault_is_still_in_the_library(tmp_path, colour):
    """build123d's own GLB leaves the factor out (and, for a shape with no colour, the whole
    material), which glTF reads as 1.0. When this fails, the library has changed and
    `export.fix_glb` may no longer be needed."""
    raw = tmp_path / "raw.glb"
    shape = probe()
    if colour:
        shape.color = colour
    export_gltf(shape, raw, unit=Unit.MM, binary=True)
    assert [m["metallic"] for m in readback.glb_materials(raw)] == [1.0]
    export.fix_glb(raw)
    assert [m["metallic"] for m in readback.glb_materials(raw)] == [0.0]


def test_units_are_stated(built):
    _, files = built
    assert readback.read_step(files["step"])["unit"] == "millimetre"
    assert readback.read_3mf(files["3mf"])["unit"] == "millimetre"
    glb = readback.read_glb(files["glb"])
    assert glb["unit_written"] and glb["unit"].startswith("metre")


def test_glb_is_a_correct_gltf_and_a_broken_one_is_caught(built, tmp_path):
    """The Khronos validator passes the export and names the fault in a copy whose first accessor
    claims more elements than its buffer holds (skipped where bun is not installed)."""
    import json
    import struct

    glb = built[1]["glb"]
    good = gltf_check.validate(glb)
    if good is None:
        pytest.skip("no bun or no tools/gltf/validate.ts")
    assert good["errors"] == 0 and gltf_check.problems("glb", good) == []

    doc, rest = export.read_glb_chunks(glb)
    doc["accessors"][0]["count"] *= 1000
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + rest
    broken = tmp_path / "broken.glb"
    broken.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)
    bad = gltf_check.validate(broken)
    assert bad["errors"] >= 1
    assert any("ACCESSOR" in line for line in gltf_check.problems("glb", bad))


def test_an_inch_step_is_not_called_millimetre(tmp_path):
    """A STEP in inches defines the inch on top of a millimetre unit; the file is still an inch file.
    The probe's STEP with its length unit rewritten that way reads back 25.4 times the size."""
    import re

    from build123d import Box, export_step

    path = tmp_path / "inch.step"
    export_step(Box(1, 2, 3), path)
    text, n = re.subn(r"(#\d+) = \( LENGTH_UNIT\(\) NAMED_UNIT\(\*\) SI_UNIT\(\.MILLI\.,\.METRE\.\) \);",
                      r"\1 = ( CONVERSION_BASED_UNIT('INCH',#90001) LENGTH_UNIT() NAMED_UNIT(#90002) );\n"
                      r"#90001 = LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(25.4),#90003);\n"
                      r"#90002 = DIMENSIONAL_EXPONENTS(1.,0.,0.,0.,0.,0.,0.);\n"
                      r"#90003 = ( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) );", path.read_text())
    assert n == 1
    path.write_text(text)
    got = readback.read_step(path)
    assert got["unit"] == "inch"
    assert [hi - lo for lo, hi in zip(got["bbox_min"], got["bbox_max"])] == pytest.approx([25.4, 50.8, 76.2], abs=1e-6)
