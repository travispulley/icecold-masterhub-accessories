"""A 10 by long by 5 box, with a hole through it when holes is on. Reads no Measurement."""
from build123d import Align, Box, Cylinder, Pos

NAME = "plain"
OPTIONS = {"long": 20.0, "holes": False}


def build(long=20.0, holes=False):
    shape = Box(10, long, 5, align=Align.MIN)
    if holes:
        shape -= Pos(5, 5, 2.5) * Cylinder(1.5, 5)
    return shape


def expect(long=20.0, holes=False):
    return {"size": (10, long, 5)}


def notes(long=20.0, holes=False):
    return [f"this one is {long:g} long"]
