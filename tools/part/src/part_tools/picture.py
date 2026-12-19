"""Two pictures of a Part: the shaded solid seen from above the front left, and from below.

The solid is tessellated and drawn as shaded triangles with matplotlib's Agg backend: no window and
no GPU. The frame is the model's, right-handed with z up: seen from above the front left (the camera
at -x, -y, +z) x runs to the right of the picture, y runs away and to the left, z runs up. The light
comes from the upper left of the picture.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np  # noqa: E402
from matplotlib import pyplot  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

AZIMUTH = -135.0     # degrees: the camera at -x, -y
ELEVATION = 30.0     # degrees above the xy plane; below uses the negative
SIZE_PX = 1200
TOLERANCE = 0.05     # mm, chord error of the triangles drawn
BASE_COLOUR = np.array([0.36, 0.52, 0.72])
AMBIENT = 0.45
ZOOM = 1.25


def tessellate(shape) -> tuple[np.ndarray, np.ndarray]:
    """Vertices (n, 3) in mm and triangles (m, 3), wound so that each normal points out of the solid."""
    vertices, triangles = shape.tessellate(TOLERANCE)
    v = np.array([[p.X, p.Y, p.Z] for p in vertices])
    t = np.array(triangles, dtype=int)
    corners = v[t]
    if np.einsum("ij,ij->", corners[:, 0], np.cross(corners[:, 1], corners[:, 2])) < 0:  # signed volume
        t = t[:, ::-1]
    return v, t


def split_long_edges(corners: np.ndarray, longest: float, limit: int = 120_000) -> np.ndarray:
    """Cut every triangle (m, 3, 3) across its longest edge until none is longer than `longest`.

    matplotlib draws triangles back to front by their middles, which puts a big triangle in front of
    a small one it lies behind; short triangles keep that order right. Winding is kept."""
    while len(corners) < limit:
        edges = np.stack([np.linalg.norm(corners[:, (i + 1) % 3] - corners[:, i], axis=1) for i in range(3)], axis=1)
        which = edges.argmax(axis=1)
        big = edges.max(axis=1) > longest
        if not big.any():
            break
        keep, cut, w = corners[~big], corners[big], which[big]
        rows = np.arange(len(cut))
        a, b, c = (cut[rows, (w + k) % 3] for k in range(3))  # a-b is the longest edge
        mid = (a + b) / 2
        corners = np.concatenate([keep, np.stack([a, mid, c], axis=1), np.stack([mid, b, c], axis=1)])
    return corners


def to_camera(azimuth: float, elevation: float) -> np.ndarray:
    a, e = np.radians(azimuth), np.radians(elevation)
    return np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])


def light_direction(azimuth: float, elevation: float) -> np.ndarray:
    """Unit vector towards the light: up and to the left of the picture, and from the camera's side."""
    a = np.radians(azimuth)
    towards = to_camera(azimuth, elevation)
    right = np.array([-np.sin(a), np.cos(a), 0.0])
    up = np.cross(right, -towards)
    light = -0.5 * right + 0.6 * up + 0.6 * towards
    return light / np.linalg.norm(light)


def shaded_triangles(v: np.ndarray, t: np.ndarray, azimuth: float, elevation: float) -> tuple[np.ndarray, np.ndarray]:
    """The triangles that face the camera, as corners (m, 3, 3) and an RGB colour each."""
    corners = split_long_edges(v[t], (v.max(axis=0) - v.min(axis=0)).max() / 40)
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = normals / np.where(length == 0, 1, length)
    facing = normals @ to_camera(azimuth, elevation) > 0
    corners, normals = corners[facing], normals[facing]
    lit = AMBIENT + (1 - AMBIENT) * np.clip(normals @ light_direction(azimuth, elevation), 0, 1)
    return corners, np.clip(lit[:, None] * BASE_COLOUR, 0, 1)


def draw(v: np.ndarray, t: np.ndarray, elevation: float, path: Path) -> None:
    fig = pyplot.figure(figsize=(SIZE_PX / 100, SIZE_PX / 100), dpi=100)
    try:
        ax = fig.add_axes((0, 0, 1, 1), projection="3d")
        lo, hi = v.min(axis=0), v.max(axis=0)
        mid = (lo + hi) / 2
        half = (hi - lo).max() / 2  # equal axes: the same span in x, y and z around the middle
        ax.set_xlim(mid[0] - half, mid[0] + half)
        ax.set_ylim(mid[1] - half, mid[1] + half)
        ax.set_zlim(mid[2] - half, mid[2] + half)
        ax.set_box_aspect((1, 1, 1), zoom=ZOOM)
        ax.view_init(elev=elevation, azim=AZIMUTH)
        ax.set_axis_off()
        corners, colours = shaded_triangles(v, t, AZIMUTH, elevation)
        ax.add_collection3d(Poly3DCollection(corners, facecolors=colours, edgecolors=colours, linewidths=0.4))
        fig.savefig(path, dpi=100, facecolor="white")
    finally:
        pyplot.close(fig)


def write_pictures(shape, out: Path, stem: str) -> list[Path]:
    """`<stem>-above.png` and `<stem>-below.png` in `out`."""
    out.mkdir(parents=True, exist_ok=True)
    v, t = tessellate(shape)
    paths = []
    for name, elevation in (("above", ELEVATION), ("below", -ELEVATION)):
        path = out / f"{stem}-{name}.png"
        draw(v, t, elevation, path)
        paths.append(path)
    return paths
