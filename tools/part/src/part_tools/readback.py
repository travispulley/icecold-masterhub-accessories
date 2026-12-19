"""Read an export back from the file and report it in the model's own frame, in millimetres.

Each reader returns: the unit the file states, volume, bounding box, centre of mass, and whether
it is one closed body. The centre of mass is the cheap test for a mirrored or swapped axis: it
moves unless the Part is symmetric about that axis, so the tests use a shape with no symmetry.

The 3MF and the GLB are parsed here from their XML and JSON, not through the library that wrote them.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import trimesh

from .export import read_glb_chunks

NS_3MF = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
TO_MM = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0, "inch": 25.4, "foot": 304.8, "meter": 1000.0}


def describe_model(shape) -> dict:
    box = shape.bounding_box()
    return {"unit": "millimetre", "volume": shape.volume, "bbox_min": list(box.min), "bbox_max": list(box.max),
            "centre_of_mass": list(shape.center()), "bodies": len(shape.solids()), "closed": bool(shape.is_valid)}


def _mesh_report(vertices: np.ndarray, faces: np.ndarray, weld: bool) -> dict:
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    if weld:  # a file that repeats vertices face by face (GLB) is closed only once they are joined
        mesh.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=6)
    closed = bool(mesh.is_watertight and mesh.is_winding_consistent)
    return {"volume": float(mesh.volume), "bbox_min": mesh.bounds[0].tolist(), "bbox_max": mesh.bounds[1].tolist(),
            "centre_of_mass": mesh.center_mass.tolist() if closed else mesh.centroid.tolist(),
            "bodies": int(mesh.body_count), "closed": closed, "triangles": int(len(mesh.faces)),
            "vertices_mm": mesh.vertices}


def read_step(path: Path) -> dict:
    from build123d import import_step

    text = Path(path).read_text(errors="replace")
    prefixed = re.search(r"SI_UNIT\(\s*\.(\w+)\.\s*,\s*\.METRE\.\s*\)", text)
    bare = re.search(r"SI_UNIT\(\s*\$\s*,\s*\.METRE\.\s*\)", text)
    # An inch or foot file defines its unit on top of a metric one, so look for it first.
    inch = re.search(r"CONVERSION_BASED_UNIT\(\s*'(INCH|FOOT)'", text, re.I)
    unit = inch.group(1).lower() if inch \
        else {"MILLI": "millimetre", "CENTI": "centimetre"}.get(prefixed.group(1), prefixed.group(1).lower() + "metre") if prefixed \
        else "metre" if bare else None
    shape = import_step(path)  # build123d converts whatever the file states to millimetres
    report = describe_model(shape)
    report["unit"] = unit
    report["vertices_mm"] = np.array([list(v) for v in shape.vertices()])
    return report


def read_3mf(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        models = [n for n in z.namelist() if n.lower().endswith(".model")]
        if len(models) != 1:
            raise ValueError(f"{path}: {len(models)} model parts, expected 1")
        root = ET.fromstring(z.read(models[0]))
    unit = root.get("unit", "millimeter")
    objects = root.findall(f"{NS_3MF}resources/{NS_3MF}object")
    items = root.findall(f"{NS_3MF}build/{NS_3MF}item")
    meshes = {o.get("id"): o.find(f"{NS_3MF}mesh") for o in objects}
    parts, offset = [], 0
    for item in items:
        mesh = meshes.get(item.get("objectid"))
        if mesh is None:
            raise ValueError(f"{path}: build item {item.get('objectid')} is not a plain mesh object")
        v = np.array([[float(e.get(k)) for k in "xyz"] for e in mesh.iter(f"{NS_3MF}vertex")])
        t = np.array([[int(e.get(k)) for k in ("v1", "v2", "v3")] for e in mesh.iter(f"{NS_3MF}triangle")])
        if item.get("transform"):  # 4x3, row vectors: v' = v . M + last row
            m = np.array([float(x) for x in item.get("transform").split()]).reshape(4, 3)
            v = v @ m[:3] + m[3]
        parts.append((v, t + offset))
        offset += len(v)
    vertices = np.vstack([p[0] for p in parts]) * TO_MM[unit]
    faces = np.vstack([p[1] for p in parts])
    report = _mesh_report(vertices, faces, weld=False)
    report.update(unit={"millimeter": "millimetre"}.get(unit, unit), build_items=len(items),
                  mesh_objects=sum(m is not None for m in meshes.values()))
    return report


def glb_materials(path: Path) -> list[dict]:
    """Each material's factors as a viewer will read them: glTF's default for a missing factor is 1.0."""
    doc, _ = read_glb_chunks(path)
    out = []
    if any("material" not in p for mesh in doc.get("meshes", []) for p in mesh["primitives"]):
        out.append({"name": None, "metallic": 1.0, "roughness": 1.0, "base_colour": [1, 1, 1, 1], "metallic_written": False})
    for material in doc.get("materials", []):
        pbr = material.get("pbrMetallicRoughness", {})
        out.append({"name": material.get("name"), "metallic": pbr.get("metallicFactor", 1.0),
                    "roughness": pbr.get("roughnessFactor", 1.0), "base_colour": pbr.get("baseColorFactor", [1, 1, 1, 1]),
                    "metallic_written": "metallicFactor" in pbr})
    return out


def read_glb(path: Path) -> dict:
    doc, _ = read_glb_chunks(path)
    scene = trimesh.load(path, force="scene")  # applies the node transforms
    mesh = scene.to_geometry()
    v = np.asarray(mesh.vertices, dtype=float)
    vertices = np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]) * 1000.0  # glTF metres, Y up -> model mm, Z up
    report = _mesh_report(vertices, np.asarray(mesh.faces), weld=True)
    extras = doc.get("asset", {}).get("extras", {})
    report.update(unit=f"{extras.get('unit', 'metre')} (glTF {doc['asset']['version']}: Y up)",
                  unit_written="unit" in extras, materials=glb_materials(path))
    return report


READERS = {"step": read_step, "3mf": read_3mf, "glb": read_glb}
EXPECTED_UNIT = {"step": "millimetre", "3mf": "millimetre", "glb": "metre (glTF 2.0: Y up)"}


def compare(kind: str, model: dict, got: dict, mesh_tolerance: float = 0.01) -> list[str]:
    """Problems with one export against the model. Lengths in mm; a mesh may differ by its chord error."""
    exact = kind == "step"
    length = 1e-6 if exact else mesh_tolerance
    volume = 1e-9 if exact else 5e-4  # relative
    problems = []
    if got["unit"] != EXPECTED_UNIT[kind]:
        problems.append(f"{kind}: states unit {got['unit']!r}, expected {EXPECTED_UNIT[kind]!r}")
    if abs(got["volume"] - model["volume"]) > volume * model["volume"]:
        problems.append(f"{kind}: volume {got['volume']:.4f} mm3, model {model['volume']:.4f}")
    for key in ("bbox_min", "bbox_max", "centre_of_mass"):
        worst = max(abs(a - b) for a, b in zip(got[key], model[key]))
        if worst > length:
            problems.append(f"{kind}: {key} {[round(x, 4) for x in got[key]]} mm, model {[round(x, 4) for x in model[key]]}"
                            " (a mirrored or swapped axis shows here)")
    if got["bodies"] != 1 or not got["closed"]:
        problems.append(f"{kind}: {got['bodies']} bodies, closed={got['closed']}; expected one closed body")
    if kind == "3mf" and (got["mesh_objects"], got["build_items"]) != (1, 1):
        problems.append(f"3mf: {got['mesh_objects']} mesh objects and {got['build_items']} build items, expected 1 and 1")
    if kind == "glb":
        for m in got["materials"]:
            if m["metallic"] != 0.0:
                problems.append(f"glb: material {m['name']} has metallic factor {m['metallic']}, expected 0")
    return problems
