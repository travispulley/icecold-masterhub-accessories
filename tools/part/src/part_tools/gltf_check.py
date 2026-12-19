"""Check a GLB against the glTF 2.0 specification with the Khronos glTF Validator.

The read-back measures what the file holds; this says whether the file is a correct glTF at all,
which is what decides whether three.js, Blender and other readers will take it.

The validator runs through `tools/gltf/validate.ts` under bun, which installs the validator's
packages from the network on its first run. `GLTF_VALIDATE` names another script. Without bun or the
script, or when the script could not run (it exits 2: the install failed, say, with no network),
there is no check: `validate` returns None and the caller says so, because a build that quietly
skipped the check would read as one that passed it.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[3] / "gltf" / "validate.ts"


def validate(path: Path) -> dict | None:
    """{"validator", "errors", "warnings", "infos", "hints", "messages"}; None if it cannot run here.

    `messages` keeps the errors and warnings only, each with its code, text and JSON pointer.
    """
    script = Path(os.environ.get("GLTF_VALIDATE") or SCRIPT)
    bun = shutil.which("bun")
    if not bun or not script.exists():
        return None
    run = subprocess.run([bun, str(script), str(path), "--json"], capture_output=True, text=True, timeout=300)
    if run.returncode == 2:  # it could not run
        return None
    if run.returncode not in (0, 1):  # 1 is "the file has errors"
        raise RuntimeError(f"glTF validator failed on {path}: {run.stderr.strip() or run.stdout.strip()}")
    report = json.loads(run.stdout)
    return {"validator": report["validator"], **{k: report[k] for k in ("errors", "warnings", "infos", "hints")},
            "messages": [m for m in report["messages"] if m["severity"] in ("error", "warning")]}


def problems(label: str, result: dict | None) -> list[str]:
    """One problem line per error. Warnings are counted in the report and are not problems."""
    if result is None:
        return []
    return [f"{label}: glTF validator: {m['code']}: {m['message']}" + (f" at {m['pointer']}" if m["pointer"] else "")
            for m in result["messages"] if m["severity"] == "error"]


def summary(result: dict | None) -> str:
    if result is None:
        return ("the validator did not run (it needs bun, tools/gltf/validate.ts and the validator's packages, which "
                "bun installs from the network on a first run), so this file is NOT checked as glTF")
    return f"{result['errors']} errors, {result['warnings']} warnings ({result['validator']})"
