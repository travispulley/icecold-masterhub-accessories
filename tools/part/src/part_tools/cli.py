"""The `part` command.

  part build PART.py [--set name=value ...] [--out DIR]
        Build the Part, write STEP, 3MF and GLB and two pictures, read each file back and check it
        against the model, and write the build's report, <stem>.readback.json.

A Part is a Python file that defines NAME and build(**options), which returns one build123d solid in
millimetres. It may also define:
  OPTIONS  a dict of every option with its default; the default's type is the option's type, and a
           bool is given as true or false. `--set name=value` changes one.
  EXPECT   {"size": (x, y, z), "volume": mm3, "volume_tolerance": mm3}, or
  expect(**options)  the same dict worked out from the options (it wins over EXPECT).
  notes(**options)   lines printed after the checks, for this build's options; a notes() that
                     takes no parameter is called without them.

A Part that read a Measurement that is not determined is a Draft: the build says so and names every
file with `-draft`. A Draft is not a problem and does not change the exit code. Options that differ
from their defaults are in the file names too, the report's included, so two builds with different
options do not overwrite each other's files.

Run it from the repo root as:  uv run --project tools/part part build parts/wing.py
"""
from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import sys
import time
from pathlib import Path

KINDS = ("step", "3mf", "glb")


def parse_options(defaults: dict, sets: list[str]) -> dict:
    """The Part's options with each `name=value` of `sets` applied, read as the type of the default."""
    listing = ", ".join(f"{k}={number(v)}" for k, v in defaults.items()) or "none"
    options = dict(defaults)
    for text in sets:
        key, equals, raw = text.partition("=")
        if not equals or key not in defaults:
            raise SystemExit(f"--set {text}: not an option of this Part; its options are {listing}")
        kind = type(defaults[key])
        try:
            if kind is bool:
                if raw not in ("true", "false"):
                    raise ValueError
                options[key] = raw == "true"
            else:
                options[key] = kind(raw)
        except ValueError:
            raise SystemExit(f"--set {text}: {key} takes a {kind.__name__}; this Part's options are {listing}") from None
    return options


def number(value) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def stem(name: str, options: dict, defaults: dict, draft: bool) -> str:
    """`name`, then -key+value for each option that differs from its default (a True as the bare key),
    sorted by key, then -draft."""
    parts = [name]
    for key in sorted(options):
        if options[key] != defaults.get(key):
            parts.append(f"-{key}" if options[key] is True else f"-{key}+{number(options[key])}")
    if draft:
        parts.append("-draft")
    return "".join(parts)


def load_part(path: Path):
    spec = importlib.util.spec_from_file_location(f"part_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ("NAME", "build"):
        if not hasattr(module, name):
            raise SystemExit(f"{path}: a Part must define {name}")
    return module


def check_expect(expect: dict, model: dict) -> list[str]:
    problems = []
    if "size" in expect:
        size = [hi - lo for lo, hi in zip(model["bbox_min"], model["bbox_max"])]
        if max(abs(a - b) for a, b in zip(size, expect["size"])) > 1e-6:
            problems.append(f"model: size {[round(x, 4) for x in size]} mm, expected {list(expect['size'])}")
    if "volume" in expect and abs(model["volume"] - expect["volume"]) > expect.get("volume_tolerance", 0.01):
        problems.append(f"model: volume {model['volume']:.3f} mm3, expected {expect['volume']}")
    return problems


def part_notes(module, options: dict) -> list[str]:
    """The Part's notes, given the build's options when its notes() takes any parameter."""
    notes = getattr(module, "notes", None)
    if notes is None:
        return []
    return notes(**options) if inspect.signature(notes).parameters else notes()


def fmt(values) -> str:
    return "(" + ", ".join(f"{round(v, 3) + 0.0:.3f}" for v in values) + ")"


def build_part(path: Path, sets: list[str], out: Path | None = None) -> tuple[int, dict]:
    """Build one Part and check it. Returns the exit code (1 if there is a problem) and the report."""
    from hub import measurements

    from . import export, gltf_check, picture, readback

    t0 = time.time()
    measurements.reset()  # before the file loads too: a Measurement read at import counts, none of the last build does
    module = load_part(Path(path))
    defaults = dict(getattr(module, "OPTIONS", {}))
    options = parse_options(defaults, sets)
    shape = module.build(**options)
    expect = module.expect(**options) if hasattr(module, "expect") else getattr(module, "EXPECT", {})
    drafts = measurements.drafts()
    out = out or Path("build/parts") / module.NAME
    name = stem(module.NAME, options, defaults, bool(drafts))

    model = readback.describe_model(shape)
    problems = [] if model["bodies"] == 1 and model["closed"] else [f"model: {model['bodies']} bodies, valid={model['closed']}"]
    problems += check_expect(expect, model)
    files = export.export_all(shape, out, name)
    pictures = picture.write_pictures(shape, out, name)

    report = {"part": module.NAME, "source": str(path), "options": options, "draft": [d.name for d in drafts],
              "model": model, "exports": {}, "pictures": [str(p) for p in pictures]}
    print(f"{name}: built from {path} into {out}/   (lengths in mm, model frame)")
    if drafts:
        print(f"DRAFT: rests on {len(drafts)} Measurements that are not determined")
        for d in drafts:
            print(f"  {d.name} = {number(d.value)} mm ({d.basis}); to settle: {d.how}")
    changed = {k: v for k, v in options.items() if v != defaults.get(k)}
    if changed:
        print("  options: " + ", ".join(f"{k}={number(v)}" for k, v in sorted(changed.items())))
    print(f"  {'':6} {'unit in file':24} {'volume mm3':>11}  {'bbox min':24} {'bbox max':27} {'centre of mass':27} body")
    print(f"  {'model':6} {'millimetre':24} {model['volume']:11.3f}  {fmt(model['bbox_min']):24} {fmt(model['bbox_max']):27} "
          f"{fmt(model['centre_of_mass']):27} 1 solid")
    for kind in KINDS:
        got = readback.READERS[kind](files[kind])
        got.pop("vertices_mm")
        problems += readback.compare(kind, model, got)
        body = "1 solid" if kind == "step" else f"{got['bodies']} closed mesh, {got['triangles']} triangles" if got["closed"] else "OPEN"
        print(f"  {kind:6} {got['unit']:24} {got['volume']:11.3f}  {fmt(got['bbox_min']):24} {fmt(got['bbox_max']):27} "
              f"{fmt(got['centre_of_mass']):27} {body}")
        report["exports"][kind] = {"file": str(files[kind]), "bytes": files[kind].stat().st_size, **got}
    for m in report["exports"]["glb"]["materials"]:
        print(f"  glb material {m['name']}: metallic {m['metallic']}, roughness {m['roughness']}")
    valid = gltf_check.validate(files["glb"])
    report["exports"]["glb"]["gltf_validator"] = valid
    problems += gltf_check.problems("glb", valid)
    print(f"  glb as glTF 2.0: {gltf_check.summary(valid)}")
    for p in pictures:
        print(f"  picture: {p}")
    for line in part_notes(module, options):
        print(f"  note: {line}")
    report["problems"] = problems
    (out / f"{name}.readback.json").write_text(json.dumps(report, indent=1))
    for p in problems:
        print(f"PROBLEM: {p}")
    print(f"  {'FAILED' if problems else 'ok'}: {len(problems)} problems, {time.time() - t0:.1f} s; print {files['3mf']}")
    return (1 if problems else 0), report


def cmd_build(args) -> int:
    return build_part(Path(args.part), args.set, Path(args.out) if args.out else None)[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="part", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("part")
    b.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="set one of the Part's options")
    b.add_argument("--out")
    b.set_defaults(run=cmd_build)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
