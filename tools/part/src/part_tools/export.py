"""STEP, 3MF and GLB from one build123d solid modelled in millimetres.

Every file states its unit:
  STEP  millimetre, in its header (SI_UNIT(.MILLI.,.METRE.)).
  3MF   unit="millimeter" on the model element.
  GLB   metres with Y up, which glTF 2.0 fixes and has no field for; `asset.extras` says so.

Model axes are kept in STEP and 3MF. In the GLB a model point (x, y, z) mm is at
(x, z, -y) / 1000: a rotation, not a mirror.

OpenCascade's glTF writer gives each material a base colour and nothing else, and gives a shape
with no colour no material at all. glTF reads a missing `metallicFactor`, or a missing material,
as 1.0: fully metallic, which is dark in any viewer without an environment map. `fix_glb` writes
the factors out, and a plain grey material where there is none.
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

from build123d import Mesher, Unit, export_gltf, export_step

UNITS = {"step": "millimetre", "3mf": "millimetre", "glb": "metre (glTF: Y up)"}
STAMP = "2000-01-01T00:00:00"  # in the STEP header instead of the clock, so a rebuild is the same file
LINEAR_DEFLECTION = 0.005      # mm, chord error of the meshes
ANGULAR_DEFLECTION = 0.1       # radians
METALLIC = 0.0
ROUGHNESS = 0.6
NO_COLOUR = [0.6, 0.6, 0.6, 1.0]  # for a shape that was given no colour


def write_step(shape, path: Path) -> None:
    export_step(shape, path, unit=Unit.MM, timestamp=STAMP)


def write_3mf(shape, path: Path, name: str) -> None:
    mesher = Mesher(unit=Unit.MM)
    mesher.add_shape(shape, linear_deflection=LINEAR_DEFLECTION, angular_deflection=ANGULAR_DEFLECTION, part_number=name)
    mesher.write(path)


def write_glb(shape, path: Path) -> None:
    export_gltf(shape, path, unit=Unit.MM, binary=True,
                linear_deflection=LINEAR_DEFLECTION, angular_deflection=ANGULAR_DEFLECTION)
    fix_glb(path)


def read_glb_chunks(path: Path) -> tuple[dict, bytes]:
    data = Path(path).read_bytes()
    magic, version, _ = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"{path}: not a glTF 2.0 binary")
    n, kind = struct.unpack_from("<II", data, 12)
    if kind != 0x4E4F534A:
        raise ValueError(f"{path}: first chunk is not JSON")
    return json.loads(data[20:20 + n]), data[20 + n:]


def fix_glb(path: Path) -> None:
    """Write the material factors and the unit note into the GLB's JSON chunk."""
    doc, rest = read_glb_chunks(path)
    bare = [p for mesh in doc.get("meshes", []) for p in mesh["primitives"] if "material" not in p]
    if bare:
        doc.setdefault("materials", []).append({"name": "uncoloured", "doubleSided": True,
                                                "pbrMetallicRoughness": {"baseColorFactor": NO_COLOUR}})
        for primitive in bare:
            primitive["material"] = len(doc["materials"]) - 1
    for material in doc.get("materials", []):
        pbr = material.setdefault("pbrMetallicRoughness", {})
        pbr["metallicFactor"] = METALLIC
        pbr["roughnessFactor"] = ROUGHNESS
    doc.setdefault("asset", {})["extras"] = {"unit": "metre", "up": "+Y", "model_unit": "millimetre",
                                              "model_axes": "model (x, y, z) mm = glTF (x, -z, y) * 1000"}
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text + rest
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(body)) + body)


def export_all(shape, out: Path, name: str) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = {kind: out / f"{name}.{kind}" for kind in ("step", "3mf", "glb")}
    write_step(shape, files["step"])
    write_3mf(shape, files["3mf"], name)
    write_glb(shape, files["glb"])
    return files
