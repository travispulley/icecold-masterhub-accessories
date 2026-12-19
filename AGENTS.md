# Working here

Read `GLOSSARY.md` first; use its words (Accessory, Part, Board, Measurement, not determined, Draft, Wing, Section, Clip, Coupon).

## Rules

- Python only through `uv` (`uv run --project tools/part ...`), never `python`, `python3` or `pip`. JavaScript through `bun`.
  Anything that burns CPU for more than a few seconds runs under `nice -n 19 ionice -c3`.
- Lengths in millimetres. Frame: the origin is the Base's top left corner on its face, x right, y up the face
  (row 0 lies just below y = 0), z up from the face. Right-handed.
- Every Part fits a 180 mm square bed and prints without supports. No magnet is ever required.
- A number is written once: Measurements in `hub/src/hub/measurements.toml`, fit clearances in `hub/src/hub/fit.py`,
  a Part's own sizes as named constants or options at the top of its file; everything else is an expression of them.
  A Part drawn to another's feature reads it from that Part (the Clip reads the Wing's slot from `parts/wing.py`).
- Every Part is a Draft until the Measurements are taken. A fit is tried on a Coupon before a whole Part is printed:
  `docs/fit.md` says how, and records what is settled.
- A Measurement taken on the real MasterHub is recorded as "Record a Measurement" in `README.md` says: one edit to
  `hub/src/hub/measurements.toml`, then `docs/measurements.md` regenerated.
- Run the tests from the repo root with `uv run --project tools/part pytest` (`pytest.ini` names the test folders).
  Every test runs on the tests' own Measurements, `tests/measurements.toml` (loaded by `conftest.py`), never on the
  packaged ones, so recording a Measurement breaks no test; a test about the packaged table loads it itself.
- Look at the pictures a build writes. Checks that pass do not show a defect that the eye does.
- No generated file is committed: `build/` is ignored. The lockfile `tools/part/uv.lock` is committed.
- Everything committed here is public: no machine name, no personal or absolute path, no serial number, nothing
  copied from private files, no vendor logo, artwork or CAD. `tests/test_private_words.py` checks every tracked file
  against a list kept outside the repo, and the pre-commit hook in `tools/hooks` runs it. Never bypass the hook.
- Licences are by folder and `REUSE.toml` states them: CERN-OHL-W-2.0 for the designs, the Measurements and the docs,
  MPL-2.0 for `tools/part` and `tools/gltf`. A new top-level folder gets a line there.

## Where things are

- `parts/`: one build123d source per Part: `wing.py`, `clip.py`, `peg-coupon.py`. The edge Coupon is the Wing at
  `--set out=1 --set along=1` and has no file of its own. Their tests are in `parts/tests/`.
- `hub/`: the shared dimensions, a Python package.
- `docs/`: `measurements.md` (every Measurement, generated from `measurements.toml`) and `fit.md` (how to try a fit
  on a Coupon, and the clearances settled).
- `tools/part/`: the Part tool: `part build PART.py [--set name=value] [--out DIR]`, with its tests in `tools/part/tests/`.
- `tools/gltf/`: the glTF validator the build runs, under bun.
- `tools/hooks/`: the pre-commit hook.
- `tests/`: tests of the repo itself, and `measurements.toml`, the tests' own Measurements.
