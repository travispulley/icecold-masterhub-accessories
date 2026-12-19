# Measurements

This file is generated from `hub/src/hub/measurements.toml`; do not edit it by hand. To record a Measurement you have taken, follow "Record a Measurement" in `README.md`.

A Measurement is one dimension of the real MasterHub, with how it is known. One that is not determined has a value to draw with, and nothing cut from it is known to fit; every Part that reads one is a Draft. Calipers are best; a ruler photograph is a first cut.

## Owed

1. Note two numbers. With calipers, measure the Base's face across its short side and along its long side. (A cell is the short side over 4, and should equal the long side over 6.)
   - `cell`, drawn with 31.65; basis: three flattened photographs (31.65, 31.67, 31.69), OpenMasterHUB's calipers (31.65) and the spec sheet's 190 x 126.5 face (31.67, 31.63) agree; a ruler reading of 2.5 in between pegs two cells apart would give 31.75, and is not yet settled by calipers on the face.

2. Note one number. Calipers across the Base's edge, face to underside, away from any foot.
   - `base_thickness`, drawn with 13.2; basis: calipers, 2026-12-12: 13.2 assembled, and 11.7 + 1.4 = 13.1 from the opened shell; to be taken again once the Base is back together.

3. Note the shape in a word (square, rounded, chamfered, lipped) and one number: how far the rounding or chamfer reaches in from the edge.
   - `base_edge_radius`, drawn with 2; basis: drawn for the eye.
   - Note: the edge's shape decides whether this number means anything, so write the shape in this note when you take it. Until then the Wing and the Clip are drawn against a square edge.

4. Note one number. Lay the Base on a flat table and measure the gap under its edge with feeler stock or a stack of paper of known thickness.
   - `base_foot_height`, drawn with 1.5; basis: drawn for the eye.

5. Note one number. Turn the Base over and measure the shortest distance from any edge in to a foot, or to anything else that stands down from its underside.
   - `base_foot_inset`, drawn with 25; basis: drawn for the eye.
   - Note: a Wing's tongue, under the Base, stops short of this.

6. Note the peg's shape in a word, then one number: calipers across a peg at its foot.
   - `peg_diameter`, drawn with 3.5; basis: OpenMasterHUB's calipers, 2026-12-11: a dome 3.5 across; a first reading here was about 1/8 in (3.2), 2026-12-12.
   - Note: round: a dome, one in every other cell, at the cell's middle.

7. Note one number. Caliper depth rod from a peg's top to the face.
   - `peg_height`, drawn with 1.85; basis: OpenMasterHUB's calipers, 2026-12-11: 1.85; a first reading here was between 1.6 and 2, 2026-12-12.

8. Note one number. Calipers across the same peg at its top; the taper is the foot's width less this.
   - `peg_taper`, drawn with 0.3; basis: drawn for the eye.

9. Note one number. Under any Module, calipers across a hole that a peg enters, at its mouth.
   - `socket_width`, drawn with 3.55; basis: OpenMasterHUB's calipers, 2026-12-11: a round dimple 3.55 across in every cell; a rough ruler photograph here gave 4.2 to 5 at the mouth, 2026-12-12.

10. Note one number. Under any Module, a caliper depth rod into a hole that a peg enters, down to its floor.
    - `socket_depth`, drawn with 2.3; basis: OpenMasterHUB's calipers, 2026-12-11: 2.3; not yet taken here.

## Taken

| name | value | basis | note |
|---|---|---|---|
| `peg_parity` | 0 | flattened photograph of the top plate, 2026-12-12, matched to the pad table: a peg in the top left cell | which cells hold pegs: a cell does when (column + row) % 2 equals this |
| `pad_inset` | 6.1 | flattened photograph of the top plate, 2026-12-12: fifteen pads, 5.9 to 6.4 (a quarter inch is 6.35) |  |
| `module_thickness` | 15.13 | calipers, 2026-12-12 (a second reading gave 15.4) |  |
