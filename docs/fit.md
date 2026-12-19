# Trying a fit

A Part is a Draft while any Measurement it reads is not determined (`docs/measurements.md` lists those still owed),
and a Coupon cut from a Draft tries the drawing, not the fit: it shows how the drawing goes together, not whether it
fits a real MasterHub. Take the Measurements a Coupon reads first (its build names any still owed); then the Coupons
below settle the clearances.

## Why Coupons

Printers differ. The same file prints a little larger on one than on another, so a peg that seats when printed on one
sticks or rattles when printed on the next. Every clearance where a printed Part meets the MasterHub is therefore an
option of the Part, with its default in `hub/src/hub/fit.py`. A Coupon is a small Part printed only to try a fit: it
costs minutes and grams where a whole Part costs hours. Print it on the printer, in the material and at the layer
height you will print the Part with, and change the one option it shows is wrong.

## The peg Coupon

`parts/peg-coupon.py`: two cells by two of a Wing's face, a plate with the Wing's two pegs on it. Print three:

```
uv run --project tools/part part build parts/peg-coupon.py --set peg_clearance=0.05
uv run --project tools/part part build parts/peg-coupon.py --set peg_clearance=0.15
uv run --project tools/part part build parts/peg-coupon.py --set peg_clearance=0.25
```

Its outer edge has one notch for every 0.05 mm of clearance (1, 3 and 5), so a printed Coupon says which it is.

Press each, pegs up, into the sockets under the corner of a Module that hangs over the Base's edge. Keep the tightest
that seats fully, the plate flat against the Module, and lifts off without force. Build the Wing with that value
(`--set peg_clearance=0.15`). If even 0.25 is tight, print 0.35 and 0.45. If even 0.05 is loose, no clearance will
fix it: the peg is drawn too small, so take `peg_diameter` again.

## The edge Coupon and the Clip

The edge Coupon is the smallest Wing, one cell, and has no file of its own. Print one, and one Clip:

```
uv run --project tools/part part build parts/wing.py --set out=1 --set along=1
uv run --project tools/part part build parts/clip.py
```

With the Base on a flat desk:

1. Slide the Coupon's tongue under the Base's edge until the Coupon stands beside it.
2. Lay a straightedge across the joint. The Coupon's top should be level with the Base's face.
3. Draw the Coupon back out. Lower the Clip's back into the Coupon's slot from above, then slide the two to the Base
   together: the tongue goes under the Base and the Clip's jaws round its edge.

What to change:

| What you see | What to change |
|---|---|
| The tongue will not slide under the Base, or lifts it: the Base rocks and the Coupon stands low | `tongue_clearance` up by 0.1 |
| The Coupon lifts, or dips at its outer side when pressed there, more than you want before the tongue bears on the Base | `tongue_clearance` down by 0.1 |
| The Coupon is proud of the face, or low, with the Base on its feet and the tongue free | No clearance: `base_thickness` or `base_foot_height` is drawn wrong; take it again |
| The Clip will not go round the Base's edge, or its lower jaw will not pass under | `clip_clearance` up by 0.05 (Clip) |
| The Clip will not drop into the slot | `width` down by 0.1 (Clip) |
| The Clip rattles in the slot, or with the Clip on the Coupon draws away from the Base more than you want | `width` up by 0.1, no wider than the slot's mouth: the Clip's room in the slot sets that play |
| With the Clip on, the Coupon's outer side lifts more than you want before the Clip stops it | `clip_clearance` down by 0.05, not below 0, or `width` up by 0.1: the top jaw's room over the face and the Clip's room in the slot set that play |

`tongue_clearance` is an option of the Wing, and the edge Coupon takes it as the Wing does: build the Wing with the
value the Coupon settled. `clip_clearance` and `width` are the Clip's.

`edge_clearance` is not tried on the edge Coupon. It moves the Wing's Base-facing side, its slot and its tongue
together, so all it changes is where the Wing's pegs stand against the Base's grid when the Wing is pushed against the
Base, and the edge Coupon's one cell may or may not hold a peg, as the Base's pattern falls. Try it on a Wing, with a
Module lying across the joint onto a cell of the Wing's column beside the Base that has a peg. If, with the Wing
pushed against the Base, the Module will not seat on the Wing's peg, lower `edge_clearance` by 0.1. If it will not
seat with the Wing drawn back from the Base either, no clearance will fix it: the cell is drawn wrong, so take `cell`
again.

What the Clip can and cannot do. Its jaws clear the Base's face, edge and underside by `clip_clearance` and grip
nothing. The dovetail at its back ties it to the Wing, and its top jaw, standing on the face, stops the Wing tipping
its outer side up about the edge of the Base's face, after a few degrees of play. It does not hold Wing and Clip to
the Base: together they slide off the Base's edge, or along it, as freely as the Wing alone, and no option changes
that. What will hold them (a lip, a groove, a foot to catch) waits on the Measurements of the Base's edge and
underside, and the Clip's form is settled only when they are taken. Its top jaw stands on the face, so a Clip goes
only where no Module lies across that edge; where a Module hangs over the edge onto a Wing, there is no room for a
Clip, and the tongue keeps the Wing down. The design means the Clip for a Base stood up or carried; as drawn, it does
not yet hold a Wing on such a Base.

## Settled

| printer | material | layer height | option | value | date |
|---|---|---|---|---|---|

Nothing is settled yet: a clearance is settled only on a Coupon whose Measurements are taken. Each row will be one
clearance a Coupon settled, with the printer, material and layer height it was printed with, the option, its value and
the date.
