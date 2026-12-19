"""Fit clearances, in millimetres: how much room a printed Part leaves where it meets the MasterHub
or another Part. docs/fit.md says how each is settled."""

PEG_CLEARANCE = 0.15  # taken off a peg's radius where a printed socket receives it
EDGE_CLEARANCE = 0.2  # left between a printed edge and the Base's or a Module's edge
TONGUE_CLEARANCE = 0.3  # left around a tongue that slides in a groove
CLIP_CLEARANCE = 0.2  # left between a Clip's jaws and the Base's face, edge and underside
