"""Render docs/measurements.md from the packaged Measurements.

    uv run --project tools/part python -m hub.doc > docs/measurements.md
"""

from __future__ import annotations

from hub.measurements import PACKAGED, load


def _num(v: float) -> str:
    return f"{v:g}"


def render() -> str:
    table = load(PACKAGED)
    owed = [x for x in table.values() if not x.determined]
    taken = [x for x in table.values() if x.determined]
    out = [
        "# Measurements",
        "",
        "This file is generated from `hub/src/hub/measurements.toml`; do not edit it by hand. To record a "
        "Measurement you have taken, follow \"Record a Measurement\" in `README.md`.",
        "",
        "A Measurement is one dimension of the real MasterHub, with how it is known. One that is "
        "not determined has a value to draw with, and nothing cut from it is known to fit; every "
        "Part that reads one is a Draft. Calipers are best; a ruler photograph is a first cut.",
        "",
        "## Owed",
        "",
    ]
    if owed:
        for i, x in enumerate(owed, 1):
            item = f"{i}. "
            under = " " * len(item)  # a bullet nested under the item: a line of its own when rendered
            out += [
                f"{item}{x.how}",
                f"{under}- `{x.name}`, drawn with {_num(x.value)}; basis: {x.basis}.",
            ]
            if x.note:
                out.append(f"{under}- Note: {x.note}.")
            out.append("")
    else:
        out += ["None: every Measurement is determined.", ""]
    out += ["## Taken", ""]
    if taken:
        out += ["| name | value | basis | note |", "|---|---|---|---|"]
        for x in taken:
            out.append(f"| `{x.name}` | {_num(x.value)} | {x.basis} | {x.note or ''} |")
    else:
        out.append("None yet.")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(render(), end="")
