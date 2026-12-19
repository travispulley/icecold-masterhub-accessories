"""Like plain, but its expect() still says 20 whatever the options are."""
from build123d import Align, Box

NAME = "stale"
OPTIONS = {"long": 20.0}


def build(long=20.0):
    return Box(10, long, 5, align=Align.MIN)


def expect(**options):
    return {"size": (10, 20, 5)}
