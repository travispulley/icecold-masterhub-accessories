"""Every test runs on the tests' own Measurements, tests/measurements.toml, and not on the packaged table, so recording
a real Measurement changes no test's expectation. A test about the packaged table loads it itself."""
from pathlib import Path

import pytest

from hub import measurements

TABLE = Path(__file__).resolve().parent / "tests" / "measurements.toml"


@pytest.fixture(autouse=True)
def fixture_table() -> Path:
    """Each test starts on the tests' table with nothing read, and ends with the packaged table loaded again and
    nothing read. Gives the table's path, to a test that writes a variant of it."""
    measurements.load(TABLE)
    measurements.reset()
    yield TABLE
    measurements.load()
    measurements.reset()
