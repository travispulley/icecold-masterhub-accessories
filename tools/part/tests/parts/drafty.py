"""A box one cell on a side: it reads the cell, which is not determined, so it is a Draft."""
from build123d import Align, Box

from hub import grid

NAME = "drafty"


def build():
    c = grid.cell()
    return Box(c, c, c, align=Align.MIN)


def notes():
    return ["a notes() that takes no options"]
