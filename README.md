# Ice Cold MasterHub accessories

Ice Cold's accessories for Cooler Master's MasterHub: things you make yourself to use with one. Everything needed to
make an Accessory belongs here: printed Parts, circuit boards and their enclosures, pictures and build notes. So far it
holds printed Parts only: pieces that continue the Base's face, clips, and the test pieces (Coupons) used to settle how
they fit.

Ice Cold is an unofficial project. It is not made, endorsed or supported by Cooler Master, and it contains no vendor
logo, artwork or CAD. Every Part is drawn from the Measurements in `docs/measurements.md`, never from a vendor's
files. A Measurement nobody has taken yet is a value read from a photograph or drawn for the eye, and a Part that
reads one is a Draft: `docs/measurements.md` lists those still owed.

**Experimental, and a work in progress:** see [Draft](#draft) below for what that means for a Part. **Your help is very
much appreciated.** Contributions, feedback and testing all are:

- **Print a Coupon and say how it fitted**, or [record a Measurement](#record-a-measurement) from your own MasterHub:
  each one takes a Part out of Draft for everybody.
- **Tell what you found or what you would like**: in [Discussions](https://github.com/travispulley/icecold-masterhub/discussions) or in
  an issue here.
- **Send a Part, a Board, or a change**: [CONTRIBUTING.md](CONTRIBUTING.md) says how.
- **Please share it.** If you know someone with a MasterHub, or a place where its owners talk, pass this on: a star, a
  post or a link is how it finds the people it is for.

The tooling is developed on Linux first. Windows and macOS support are possible, and will come after it.

## Draft

A Part is a Draft while it rests on a Measurement that is not determined: a dimension known only from a photograph
or a guess. It is built with the best value known, and nothing printed from it is known to fit. The build says so,
names each such Measurement with how to take it, and writes every file with `-draft` in its name. A Part that rests
only on determined Measurements is not a Draft. Print a Coupon first, to try a fit before printing a whole Part:
`docs/fit.md` says how. A Coupon cut from a Draft tries the drawing, not the fit.

## Build a Part

```
uv run --project tools/part part build parts/wing.py [--set name=value ...] [--out DIR]
```

`--set` changes one of the Part's options (each option is listed, with its default, when you name one that does not
exist). A Part refuses an option it cannot be built with, in one line that names it, before it writes anything.

This writes STEP, 3MF and GLB files and two pictures (from above and from below) under `build/parts/<name>/` (or
`DIR`), reads each file back, compares it with the model (volume, bounding box, centre of mass, unit), and prints a
`PROBLEM:` line and exits non-zero for any difference. It writes what it found to `<stem>.readback.json` beside the
files. Every option that differs from its default is in the names of all these files, the report's included, so two
builds with different options do not overwrite each other. Look at the pictures the build writes before you print.

The build also checks the GLB against the glTF specification with the Khronos validator, which runs under `bun`. With
bun present, the first build or test run installs the validator's packages into `tools/gltf/node_modules`, from the
network. Without bun, or when that install fails, the check does not run, and the build says so.

Run the tests from the repo root with `uv run --project tools/part pytest`.

## Record a Measurement

`docs/measurements.md` lists the Measurements still owed, each with the one action that takes it. When you have taken
one, the record is one edit, to that Measurement's table in `hub/src/hub/measurements.toml`:

1. Set its `value` to what you measured, in millimetres.
2. Set `determined = true`, unquoted.
3. Rewrite its `basis` to say how it was taken: the tool and the date, as in `basis = "calipers, 2026-12-14"`. A
   determined Measurement whose basis still says "drawn for the eye" is refused.
4. For `peg_diameter` and `base_edge_radius`, also write the shape you noted in its `note`.

Then regenerate the list, and run the tests:

```
uv run --project tools/part python -m hub.doc > docs/measurements.md
uv run --project tools/part pytest
```

The tests run on a table of their own (`tests/measurements.toml`), so no value you record changes what they expect.

A Part stops being a Draft only when every Measurement it reads is determined: until then its build still names those
it rests on, and still writes `-draft` files. Files built before you recorded a Measurement are not rebuilt or
removed: the old `-draft` files in `build/` stay until you delete them.

## The Parts

| Part | file | what it is |
|---|---|---|
| Wing | `parts/wing.py` | continues the Base's face past one of its edges; one Section per build |
| Clip | `parts/clip.py` | goes round the Base's edge, ties itself to a Wing and stops it tipping up; does not grip the Base |
| peg Coupon | `parts/peg-coupon.py` | two cells of Wing face with their pegs, to settle `peg_clearance` |
| edge Coupon | `parts/wing.py --set out=1 --set along=1` | the smallest Wing, to try the tongue and the Clip on the Base |

## The Wing

`parts/wing.py`. A Wing continues the Base's face past one of its edges: its top is level with the face, its cells
carry the Base's grid on, and it has pegs where the Base's pattern would put them, so a Module that hangs over the
edge sits on the Wing as it does on the Base. A tongue that lies under the Base stops it rising or tipping its outer
side down. Where no Module lies across the edge, a Clip stops it tipping its outer side up: the Clip's back stands in
a dovetail slot in the Wing's wall beside the Base. Nothing yet stops the Wing sliding away from the Base's edge or
along it; that waits on the Measurements of the Base's edge and underside. A Wing longer than a print bed is made of
Sections that join with upright dovetails: no glue, tool or hardware. Each build makes one Section. It prints face up,
on the tongue and the feet of its walls, with no supports. It is a Draft while any Measurement it reads is not
determined, and until then nothing printed from it is known to fit.

The two to build first lie on the left edge from the top row:

- **2 by 4**, one Section: `uv run --project tools/part part build parts/wing.py`
- **2 by 6**, two Sections: the same with `--set along=6`, then with `--set along=6 --set section=2`. Join the
  Sections first, on the desk away from the Base: stand the second, then lower the first one's dovetails into its
  sockets from above. Then slide the joined Wing to the Base. The tongue must slide in under the Base, so a Section
  cannot be lowered into place beside it.

Its options; their defaults are `OPTIONS` at the top of `parts/wing.py`, and the clearances' come from
`hub/src/hub/fit.py`:

| option | what it sets |
|---|---|
| `edge` | the Base's edge it lies against: `left`, `right`, `top` or `bottom` |
| `out` | how many cells out from the edge |
| `along` | how many cells along the edge |
| `start` | the row (left and right edges) or column (top and bottom) it starts at |
| `section` | which Section to build, counted from 1 at `start` |
| `magnets` | `true`: a magnet pocket under each cell without a peg, open below |
| `magnet_d`, `magnet_h` | a magnet pocket's width and depth |
| `peg_clearance` | taken off each peg's radius, for a Module's socket |
| `edge_clearance` | between the Wing and the Base's edge; half of it between two Sections |
| `tongue_clearance` | between the tongue and the Base's underside |
| `tongue_reach` | how far the tongue runs from the Wing under the Base; it must stop short of the Base's feet |

## The Clip

`parts/clip.py`. A C whose jaws go round the Base's edge, its back a dovetail that you lower into a Wing's Clip slot
from above before sliding the Wing to the Base. Its jaws clear the Base by `clip_clearance` and grip nothing. What it
does:

- It ties itself to the Wing: the Wing moves neither away from the Clip nor along the edge without it.
- Its top jaw, standing on the face, stops the Wing tipping its outer side up about the edge of the Base's face, after
  a few degrees of play.
- It does not hold Wing and Clip to the Base: together they slide off the Base's edge, or along it, as freely as the
  Wing alone. What will (a lip, a groove, a foot to catch) waits on the Measurements of the Base's edge and underside.

Its top jaw stands on the face, so it goes only where no Module lies across that edge. The design means it for a Base
stood up or carried; as drawn, it does not yet hold a Wing on such a Base. It is built lying as it prints, on its back
with its jaws up. Its options: `clip_clearance` (between its jaws and the Base), `width` (its width along the edge at
the slot's mouth; the default leaves 0.2 mm each side) and `jaw` (how far its jaws reach in from the edge, short of
any pad). Drawn for the eye: its form is settled only when the Measurements are taken.

## Contribute a Part

A Part is one Python file in `parts/` that defines `NAME` and `build(**options)`, which returns one build123d solid
in millimetres, and optionally `OPTIONS` (every option with its default; the default's type is the option's type),
`EXPECT` or `expect(**options)`, and `notes(**options)`. Where its drawing puts features close together, it also gives
`clearances(**options)`: each such gap in millimetres, a negative one an interference, which the Part refuses before
it builds. A new Part comes with a test file of its own in `parts/tests/`. Every Part fits a 180 mm square bed and
prints without supports, and none needs a magnet. Read `AGENTS.md` for the conventions and `GLOSSARY.md` for the
words.

## Contribute a Board, or anything else an Accessory needs

An Accessory may be more than printed Parts: a unit of your own that snaps onto a Pad as a Module does (a breakout of
its USB port, say), with a Board, an enclosure, pictures and the notes to build it. All of that belongs here. None is
here yet, so the layout of such a folder is not settled: open an issue before you send one, and the first will settle
it. What already holds:

- Send the files a person changes, not only what is made from them: the KiCad project with its schematic and layout,
  not only Gerbers or a PDF; an enclosure as a Part.
- Say what it connects to and what it draws. Nothing here states the electrical limits of a Pad yet, so nothing here
  can tell you a Board is safe for a Base: a Board on a Pad can damage the Base, the Board, or what is plugged into
  either, and whoever builds one does so at their own risk.
- The rules of [CONTRIBUTING.md](CONTRIBUTING.md) hold as for a Part: nothing from a vendor's files, and a dimension
  of the real MasterHub is a Measurement.
- Its firmware, where it has any, belongs in
  [`icecold-masterhub-firmware`](https://github.com/travispulley/icecold-masterhub-firmware), and what a computer needs to drive it in
  [`icecold-masterhub`](https://github.com/travispulley/icecold-masterhub).

The pre-commit hook in `tools/hooks` checks every tracked file against a list of private words that is not published.
Where you have the list, turn the hook on with `git config core.hooksPath tools/hooks`: it refuses a commit while the
list is missing. The test run skips the check where the list is absent.

## Licence

Copyright 2026 Travis Pulley. Two licences, by folder; [`REUSE.toml`](REUSE.toml) states them exactly and both texts
are in [`LICENSES/`](LICENSES/). The top-level [`LICENSE`](LICENSE) is a copy of the first, the one most of the repo is under.

| What | Where | Licence |
|---|---|---|
| The designs (Parts, Boards and whatever else an Accessory is made from), the Measurements, and the docs about them | `parts/`, `hub/`, `docs/`, `tests/`, and the rest | [CERN-OHL-W-2.0](LICENSES/CERN-OHL-W-2.0.txt) |
| The tooling that builds and checks a Part | `tools/part/`, `tools/gltf/` | [MPL-2.0](LICENSES/MPL-2.0.txt) |

- **CERN-OHL-W-2.0** is a licence for hardware designs. Make, sell and change these designs freely, and tell whoever gets one where its
  design files are (the source location below). If you pass on a
  changed design, or things made from it, share the changed design files under the same licence. What you design
  around one stays yours.
- **MPL-2.0** is its like for software: if you pass on a changed version of a tooling file, share that file's changes.

Source location: <https://github.com/travispulley/icecold-masterhub-accessories>

To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md).
