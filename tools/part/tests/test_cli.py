"""The Part tool's build: options, Draft, pictures."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest
from build123d import Box, Pos
from matplotlib import image as mpimg

from hub import measurements
from part_tools import gltf_check, picture
from part_tools.cli import build_part, parse_options, stem

PARTS = Path(__file__).parent / "parts"
PLAIN, DRAFTY, STALE = PARTS / "plain.py", PARTS / "drafty.py", PARTS / "stale.py"
DEFAULTS = {"long": 20.0, "holes": False}


def test_stem():
    assert stem("wing", {"along": 20.0, "section": 3}, {"along": 20.0, "section": 3}, False) == "wing"
    assert stem("wing", {"along": 6.0, "section": 2}, {"along": 20.0, "section": 3}, True) == "wing-along+6-section+2-draft"
    assert stem("wing", {"magnets": True}, {"magnets": False}, True) == "wing-magnets-draft"


def test_stem_sorts_by_key_and_trims_floats():
    assert stem("p", {"b": 1.5, "a": 0.25}, {"b": 0.0, "a": 0.0}, False) == "p-a+0.25-b+1.5"


def test_options_take_the_defaults_type():
    assert parse_options(DEFAULTS, ["long=25", "holes=true"]) == {"long": 25.0, "holes": True}
    assert parse_options(DEFAULTS, []) == DEFAULTS


def test_an_unknown_option_stops_the_build(tmp_path):
    with pytest.raises(SystemExit) as stopped:
        build_part(PLAIN, ["wide=3"], tmp_path / "out")
    assert "long" in str(stopped.value) and "holes" in str(stopped.value)
    assert list(tmp_path.iterdir()) == []


def test_a_wrong_typed_value_stops_the_build(tmp_path):
    with pytest.raises(SystemExit) as stopped:
        build_part(PLAIN, ["long=four"], tmp_path / "out")
    assert "long" in str(stopped.value)
    assert list(tmp_path.iterdir()) == []


def test_a_part_that_reads_no_measurement_is_not_a_draft(tmp_path):
    code, report = build_part(PLAIN, [], tmp_path)
    assert code == 0 and report["draft"] == []
    assert (tmp_path / "plain.3mf").exists()


def test_a_part_on_an_undetermined_measurement_is_a_draft(tmp_path, capsys):
    code, report = build_part(DRAFTY, [], tmp_path)
    assert code == 0 and report["draft"] == ["cell"]
    for kind in ("step", "3mf", "glb"):
        assert (tmp_path / f"drafty-draft.{kind}").exists()
    assert not (tmp_path / "drafty.3mf").exists()
    shown = capsys.readouterr().out
    assert "DRAFT: rests on 1 Measurements" in shown
    assert measurements._table["cell"].how in shown
    assert shown.index("DRAFT:") < shown.index("unit in file")


def test_one_build_does_not_make_the_next_a_draft(tmp_path):
    _, first = build_part(DRAFTY, [], tmp_path / "a")
    _, second = build_part(PLAIN, [], tmp_path / "b")
    assert first["draft"] == ["cell"] and second["draft"] == []


def test_expect_follows_the_options(tmp_path, capsys):
    code, report = build_part(PLAIN, ["long=25"], tmp_path / "a")
    assert code == 0 and report["options"] == {"long": 25.0, "holes": False}
    assert "options: long=25" in capsys.readouterr().out
    code, report = build_part(STALE, ["long=25"], tmp_path / "b")
    assert code == 1
    assert any("size" in p for p in report["problems"])
    assert "PROBLEM:" in capsys.readouterr().out


def test_options_name_the_files(tmp_path):
    code, report = build_part(PLAIN, ["long=25", "holes=true"], tmp_path)
    assert code == 0
    assert (tmp_path / "plain-holes-long+25.3mf").exists()


def test_each_build_keeps_its_own_report(tmp_path):
    """Two builds of one Part with different options, in one folder, leave a report each beside their files."""
    build_part(PLAIN, [], tmp_path)
    build_part(PLAIN, ["long=25"], tmp_path)
    assert json.loads((tmp_path / "plain.readback.json").read_text())["options"]["long"] == 20.0
    assert json.loads((tmp_path / "plain-long+25.readback.json").read_text())["options"]["long"] == 25.0
    assert not (tmp_path / "readback.json").exists()


def test_notes_are_given_the_build_s_options(tmp_path, capsys):
    build_part(PLAIN, ["long=25"], tmp_path / "a")
    assert "note: this one is 25 long" in capsys.readouterr().out
    build_part(DRAFTY, [], tmp_path / "b")
    assert "note: a notes() that takes no options" in capsys.readouterr().out


def plate(length_x, length_y, block_x, block_y):
    """A thin plate from the origin with a 10 mm block, 10 mm tall, standing at (block_x, block_y) on it."""
    return (Pos(length_x / 2, length_y / 2, 0.5) * Box(length_x, length_y, 1)
            + Pos(block_x, block_y, 5) * Box(10, 10, 10))


def foreground(png: Path) -> np.ndarray:
    rgb = mpimg.imread(png)[..., :3]
    return (rgb < 0.94).any(axis=2)


def test_pictures_are_written_and_not_blank(tmp_path):
    code, report = build_part(PLAIN, [], tmp_path)
    assert code == 0 and len(report["pictures"]) == 2
    for p in report["pictures"]:
        assert Path(p).name in ("plain-above.png", "plain-below.png")
        pixels = mpimg.imread(p)
        assert pixels.shape[1] >= 1000
        assert len(np.unique(pixels.reshape(-1, pixels.shape[-1]), axis=0)) > 1


def test_the_pictures_are_not_mirrored(tmp_path):
    """The frame is right-handed, z up. From above the front left, +x runs to the right of the picture and
    +y runs away, to the left and up: the mass of a block at the +x end of a plate lies right of the
    picture's middle, that of a block at the +y end left of it and above it. Below, +x is still on the right."""
    along_x = picture.write_pictures(plate(60, 10, 55, 5), tmp_path / "x", "x")
    along_y = picture.write_pictures(plate(10, 60, 5, 55), tmp_path / "y", "y")
    for path in along_x:
        rows, cols = np.nonzero(foreground(path))
        assert cols.mean() > 600 + 20, f"{path}: +x is not on the right"
    rows, cols = np.nonzero(foreground(along_y[0]))
    assert cols.mean() < 600 - 20, "above: +y is not on the left"
    near = picture.write_pictures(plate(10, 60, 5, 5), tmp_path / "n", "n")
    assert rows.mean() < np.nonzero(foreground(near[0]))[0].mean() - 20, "above: +y is not up the picture"


def test_the_camera_is_right_handed():
    from matplotlib import pyplot
    from mpl_toolkits.mplot3d import proj3d

    fig = pyplot.figure()
    ax = fig.add_subplot(projection="3d")
    ax.view_init(elev=picture.ELEVATION, azim=picture.AZIMUTH)
    ax.set_xlim(0, 1), ax.set_ylim(0, 1), ax.set_zlim(0, 1)
    ax.figure.canvas.draw()
    ox, oy = proj3d.proj_transform(0, 0, 0, ax.get_proj())[:2]
    x = proj3d.proj_transform(1, 0, 0, ax.get_proj())[:2]
    y = proj3d.proj_transform(0, 1, 0, ax.get_proj())[:2]
    z = proj3d.proj_transform(0, 0, 1, ax.get_proj())[:2]
    pyplot.close(fig)
    assert x[0] > ox and y[0] < ox and z[1] > oy and z[0] == pytest.approx(ox, abs=1e-6)


def test_without_bun_the_gltf_check_says_so(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gltf_check.shutil, "which", lambda *a, **k: None)
    code, report = build_part(PLAIN, [], tmp_path)
    assert code == 0
    assert report["exports"]["glb"]["gltf_validator"] is None
    shown = capsys.readouterr().out
    assert "did not run" in shown and "glb as glTF 2.0: 0 errors" not in shown


def test_a_validator_that_could_not_install_says_it_did_not_run(tmp_path, monkeypatch, capsys):
    """bun is here but could not install the validator's packages (no network): validate.ts exits 2. The build says the
    validator did not run, as it does without bun, and goes on."""
    real = subprocess.run

    def run(command, *args, **kwargs):
        if any(str(part).endswith("validate.ts") for part in command):
            return subprocess.CompletedProcess(command, 2, stdout="",
                                               stderr="PROBLEM: could not install gltf-validator (bun install failed)")
        return real(command, *args, **kwargs)

    monkeypatch.setattr(gltf_check.shutil, "which", lambda *a, **k: "bun")
    monkeypatch.setattr(gltf_check.subprocess, "run", run)
    assert gltf_check.validate(tmp_path / "any.glb") is None
    code, report = build_part(PLAIN, [], tmp_path)
    assert code == 0 and report["exports"]["glb"]["gltf_validator"] is None
    shown = capsys.readouterr().out
    assert "glb as glTF 2.0: the validator did not run" in shown and "NOT checked" in shown
