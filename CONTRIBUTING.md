# Contributing

Thanks for helping. The README's [Contribute a Part](README.md#contribute-a-part) says what a Part is and what comes
with one, and [Contribute a Board, or anything else an Accessory needs](README.md#contribute-a-board-or-anything-else-an-accessory-needs)
covers the rest; [AGENTS.md](AGENTS.md) holds the conventions and [GLOSSARY.md](GLOSSARY.md) the words.

## Where a number comes from

- A dimension of the real MasterHub is a Measurement: taken from the hardware with a named tool, or from a published
  source that is named. A guess is recorded as owed, never as taken.
- Nothing from a vendor's CAD, logo or artwork may be contributed, and no Module's full serial number.

## Checks

    uv run --project tools/part pytest

## How a change gets in

This repo is a published snapshot of the tree the work is done in. A pull request is welcome and is read here, but it is
not merged with the button: it is applied to the working tree with its author kept, and comes back in the next
export, whose commit names you with a `Co-authored-by` line. The pull request is then closed with a link to that
export.

## Licence

By contributing you agree your work is licensed as the folder it lands in is: CERN-OHL-W-2.0 for the designs, the
Measurements and the docs, MPL-2.0 for the tooling under `tools/part` and `tools/gltf`. See the README's
[Licence](README.md#licence) section.
