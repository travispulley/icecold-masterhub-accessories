"""The Measurements: the packaged table, and how any table is read. Every test here but those about the packaged table
runs on the tests' own table (tests/measurements.toml), whatever has been recorded in the packaged one."""
import re
from pathlib import Path

import pytest

from hub import doc
from hub.measurements import PACKAGED, drafts, load, m, reset, used

NAMES = [
    "cell", "base_thickness", "base_edge_radius", "base_foot_height", "base_foot_inset", "peg_diameter",
    "peg_height", "peg_taper", "peg_parity", "pad_inset", "module_thickness", "socket_width", "socket_depth",
]
DOC = Path(__file__).resolve().parents[2] / "docs" / "measurements.md"


def write(tmp_path, text):
    p = tmp_path / "m.toml"
    p.write_text(text)
    return p


def test_the_packaged_table_loads():
    assert load(PACKAGED)


def test_every_packaged_measurement_is_whole():
    for x in load(PACKAGED).values():
        assert x.basis.strip(), x
        assert x.determined or (x.how and x.how.strip()), x


def test_the_packaged_names_are_the_expected_set():
    assert list(load(PACKAGED)) == NAMES


def test_each_owed_how_says_first_what_to_note():
    for x in load(PACKAGED).values():
        assert x.determined or x.how.startswith("Note "), x


def test_the_tests_own_table_names_the_same(fixture_table):
    """A Part built in a test reads its Measurements from the tests' table, so it must hold every one, in order."""
    assert list(load(fixture_table)) == NAMES


def test_m_returns_the_value_and_records_it():
    assert m("cell") == 31.0
    assert [x.name for x in used()] == ["cell"]


def test_used_lists_each_once_in_order():
    m("cell")
    m("peg_height")
    m("cell")
    assert [x.name for x in used()] == ["cell", "peg_height"]


def test_reset_forgets():
    m("cell")
    reset()
    assert used() == []
    assert drafts() == []


def test_drafts_are_the_undetermined_used(tmp_path):
    p = write(tmp_path, """
[a]
value = 1.0
determined = true
basis = "calipers"
[b]
value = 2.0
determined = false
basis = "guess"
how = "Measure it."
""")
    load(p)
    m("a")
    m("b")
    assert [x.name for x in used()] == ["a", "b"]
    assert [x.name for x in drafts()] == ["b"]


def test_a_missing_how_is_refused(tmp_path):
    p = write(tmp_path, """
[lonely]
value = 1.0
determined = false
basis = "guess"
""")
    with pytest.raises(ValueError, match="lonely"):
        load(p)


def test_an_empty_basis_is_refused(tmp_path):
    p = write(tmp_path, """
[bare]
value = 1.0
determined = true
basis = ""
""")
    with pytest.raises(ValueError, match="bare"):
        load(p)


WHOLE = {"value": "1.0", "determined": "false", "basis": '"guess"', "how": '"Measure it."'}


@pytest.mark.parametrize("field, wrong", [
    ("determined", '"false"'), ("determined", "0"), ("value", '"1.0"'), ("value", "true"), ("basis", "3"),
    ("how", "3"), ("note", "false"), ("colour", '"red"'),
], ids=["determined-string", "determined-number", "value-string", "value-bool", "basis", "how", "note", "unknown"])
def test_a_field_of_the_wrong_kind_is_refused(tmp_path, field, wrong):
    """A hand edit that quotes `false`, or adds a field nobody reads, is refused in one line naming the Measurement and
    the field: read as written, `determined = "false"` would make a Draft look determined."""
    fields = {**WHOLE, field: wrong}
    p = write(tmp_path, "[odd]\n" + "".join(f"{k} = {v}\n" for k, v in fields.items()))
    with pytest.raises(ValueError) as refused:
        load(p)
    said = str(refused.value)
    assert said.startswith(f"Measurement odd: {field} ") and "\n" not in said, said


def test_a_whole_measurement_of_each_kind_loads(tmp_path):
    p = write(tmp_path, '[a]\nvalue = 0\ndetermined = false\nbasis = "guess"\nhow = "Count them."\nnote = "n"\n'
                        '[b]\nvalue = 2.5\ndetermined = true\nbasis = "calipers, 2026-12-14"\n')
    table = load(p)
    assert (table["a"].value, table["a"].determined, table["a"].note) == (0, False, "n")
    assert (table["b"].value, table["b"].determined, table["b"].how) == (2.5, True, None)


def test_a_taken_measurement_says_how_it_was_taken(tmp_path):
    """Set determined = true and the basis must change too: a basis that still says "drawn for the eye" is refused."""
    p = write(tmp_path, '[cell]\nvalue = 31.6\ndetermined = true\nbasis = "Drawn for the eye"\n')
    with pytest.raises(ValueError) as refused:
        load(p)
    said = str(refused.value)
    assert said.startswith("Measurement cell: basis ") and "\n" not in said, said


def test_a_name_twice_is_refused(tmp_path):
    entry = 'value = 1.0\ndetermined = true\nbasis = "calipers"\n'
    p = write(tmp_path, f"[twice]\n{entry}\n[twice]\n{entry}")
    with pytest.raises(ValueError, match="twice"):
        load(p)


def test_a_refused_file_leaves_the_table_alone(tmp_path):
    p = write(tmp_path, '[x]\nvalue = 1.0\ndetermined = false\nbasis = "g"\n')
    with pytest.raises(ValueError):
        load(p)
    assert m("cell") == 31.0


def test_an_unknown_name_is_refused():
    with pytest.raises(KeyError, match="nope"):
        m("nope")


def test_each_owed_entry_renders_as_lines_of_its_own():
    """A line that continues a list item joins its paragraph in Markdown. So after each entry's how, every line is a
    bullet nested under that item, indented to its text, and the how, the name and the note each show on their own."""
    owed = doc.render().split("## Owed")[1].split("## Taken")[0]
    width, bullets = None, 0
    for line in owed.strip().split("\n"):
        item = re.match(r"\d+\. ", line)
        if item:
            width = len(item[0])
        elif line:
            assert re.match(" " * width + r"- \S", line), line
            bullets += 1
    assert bullets >= sum(1 for line in owed.split("\n") if re.match(r"\d+\. ", line))


def test_the_doc_is_current():
    assert doc.render() == DOC.read_text(encoding="utf-8"), (
        "docs/measurements.md is not what hub/src/hub/measurements.toml renders; regenerate it from the repo root with "
        "uv run --project tools/part python -m hub.doc > docs/measurements.md")
