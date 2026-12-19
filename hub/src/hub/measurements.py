"""Every Measurement of the real MasterHub, loaded from measurements.toml.

A Part reads a Measurement with m(name); the module remembers which ones were read,
so a build can tell whether it is a Draft.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

PACKAGED = Path(__file__).with_name("measurements.toml")


@dataclass(frozen=True)
class Measurement:
    name: str
    value: float
    determined: bool
    basis: str
    how: str | None
    note: str | None


FIELDS = ("value", "determined", "basis", "how", "note")
UNTAKEN = "drawn for the eye"  # a basis that says nobody took the Measurement


def _parse(name: str, fields: dict) -> Measurement:
    """One Measurement from its table, each field checked: a hand edit that would change what a field means (a
    quoted `false` reads as true) is refused in one line naming the Measurement and the field."""
    if not isinstance(fields, dict):
        raise ValueError(f"Measurement {name}: expected a table")
    for key in fields:
        if key not in FIELDS:
            raise ValueError(f"Measurement {name}: {key} is not a field of a Measurement; they are {', '.join(FIELDS)}")
    for key in ("value", "determined", "basis"):
        if key not in fields:
            raise ValueError(f"Measurement {name}: {key} is missing")
    value, determined = fields["value"], fields["determined"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Measurement {name}: value must be a number, unquoted; it is {value!r}")
    if not isinstance(determined, bool):
        raise ValueError(f"Measurement {name}: determined must be true or false, unquoted; it is {determined!r}")
    for key in ("basis", "how", "note"):
        if key in fields and not isinstance(fields[key], str):
            raise ValueError(f"Measurement {name}: {key} must be quoted text; it is {fields[key]!r}")
    basis = fields["basis"]
    if not basis.strip():
        raise ValueError(f"Measurement {name}: basis is empty")
    if determined and UNTAKEN in basis.lower():
        raise ValueError(f"Measurement {name}: basis still says {UNTAKEN!r}, and it is determined; "
                         f"say how it was taken")
    how = fields.get("how")
    if not determined and not (how and how.strip()):
        raise ValueError(f"Measurement {name}: how is missing, and it is not determined; say how to take it")
    return Measurement(
        name=name,
        value=float(value),
        determined=determined,
        basis=basis,
        how=how or None,
        note=fields.get("note"),
    )


_table: dict[str, Measurement] = {}
_used: dict[str, Measurement] = {}


def load(path: Path | None = None) -> dict[str, Measurement]:
    """Read a Measurements file (default: the packaged one) and make it the current table."""
    global _table
    with open(path or PACKAGED, "rb") as f:
        raw = tomllib.load(f)
    table = {name: _parse(name, fields) for name, fields in raw.items()}
    _table = table
    return dict(table)


def m(name: str) -> float:
    """The value of a Measurement, recording that it was read."""
    try:
        found = _table[name]
    except KeyError:
        raise KeyError(f"no Measurement named {name!r}") from None
    _used.setdefault(name, found)
    return found.value


def used() -> list[Measurement]:
    """The Measurements read since the last reset(), in order of first use, each once."""
    return list(_used.values())


def reset() -> None:
    _used.clear()


def drafts() -> list[Measurement]:
    """The Measurements read since the last reset() that are not determined."""
    return [x for x in used() if not x.determined]


load()
