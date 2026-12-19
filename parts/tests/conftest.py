"""The Parts' tests build through the Part tool; partfile.py loads a Part's source."""
import pytest

from part_tools.cli import build_part
from partfile import PARTS


@pytest.fixture(scope="session")
def built(tmp_path_factory):
    """built(name, sets): the exit code and report of `part build parts/<name>.py --set ...`, built once a session."""
    done = {}

    def build(name: str, sets: list[str] = ()):
        key = (name, tuple(sets))
        if key not in done:
            done[key] = build_part(PARTS / f"{name}.py", list(sets), tmp_path_factory.mktemp(name))
        return done[key]

    return build
