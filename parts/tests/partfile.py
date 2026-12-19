"""Load a Part's source by its path. A module of its own, with a name no other test folder uses: a test that
imported this from `conftest` would get whichever conftest pytest loaded last."""
import importlib.util
from pathlib import Path

PARTS = Path(__file__).resolve().parents[1]


def load(name: str):
    """The module of parts/<name>.py, imported by its path (a Part's file name need not be a Python name)."""
    spec = importlib.util.spec_from_file_location(f"part_{name.replace('-', '_')}", PARTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
