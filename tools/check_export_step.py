"""Validate an exported STEP with a real CAD kernel (FreeCAD), not with a parser.

The unit tests check the entity graph; this checks the thing that actually
matters -- that OpenCASCADE reads it as a closed, valid solid with the right
volume.  FreeCAD is used as an external oracle and is not a runtime dependency;
if it is absent the check says SKIP and exits 0.

    $env:PYTHONPATH='src'
    python tools/check_export_step.py
    python tools/check_export_step.py --freecad "C:\\FreeCAD_1.1.4-Windows-x86_64\\bin\\freecadcmd.exe"
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from mom2d.export import Box, Cylinder, write_step

SEARCH = [
    r"C:\FreeCAD_1.1.4-Windows-x86_64\bin\freecadcmd.exe",
    r"C:\FreeCAD_1.1.4-Windows-x86_64\FreeCADCmd.exe",
    r"C:\Program Files\FreeCAD 0.19\bin\FreeCADCmd.exe",
]

PROBE = r"""
import sys
import Part
shape = Part.Shape()
shape.read(sys.argv[-1])
print("SOLIDS", len(shape.Solids))
print("SHELLS", len(shape.Shells))
print("FACES", len(shape.Faces))
print("VALID", shape.isValid())
print("CLOSED", shape.isClosed())
try:
    print("VOLUME_MM3", round(shape.Volume, 9))
except Exception as exc:
    print("VOLUME_ERR", exc)
"""


def find_freecad(explicit=None):
    if explicit:
        return explicit if Path(explicit).exists() else None
    for p in SEARCH:
        if Path(p).exists():
            return p
    return shutil.which("freecadcmd") or shutil.which("FreeCADCmd")


def run(freecad, step_path):
    with tempfile.TemporaryDirectory() as d:
        probe = Path(d) / "probe.py"
        probe.write_text(PROBE, encoding="utf-8")
        out = subprocess.run([freecad, str(probe), str(step_path)],
                             capture_output=True, text=True, timeout=300)
    text = out.stdout + out.stderr
    vals = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] in ("SOLIDS", "SHELLS", "FACES",
                                            "VALID", "CLOSED", "VOLUME_MM3"):
            vals[parts[0]] = parts[1]
    return vals, text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freecad", default=None)
    args = ap.parse_args(argv)

    solids = [Box(0.0, 1.0e-3, 0.0, 0.5e-3, 0.0, 0.25e-3),
              Cylinder(2.0e-3, 0.0, 0.0, 1.0e-3, 0.2e-3, segments=24)]
    want = sum(s.volume() for s in solids) * 1e3 ** 3     # mm^3

    out = Path(tempfile.gettempdir()) / "mom2d_export_check.step"
    write_step(out, solids, name="check")

    freecad = find_freecad(args.freecad)
    if not freecad:
        print("SKIP: no FreeCAD command found; the STEP was written to", out)
        return 0
    print(f"FreeCAD: {freecad}")
    vals, text = run(freecad, out)
    if not vals:
        print(text[-2000:])
        print("FAIL: could not parse the probe output")
        return 1

    print(f"  solids {vals.get('SOLIDS')}  shells {vals.get('SHELLS')}  "
          f"faces {vals.get('FACES')}")
    print(f"  valid {vals.get('VALID')}  closed {vals.get('CLOSED')}")
    got = float(vals.get("VOLUME_MM3", "nan"))
    print(f"  volume {got:.9f} mm^3   analytic {want:.9f}   "
          f"({100 * (got / want - 1):+.2e} %)")

    ok = (vals.get("SOLIDS") == "2" and vals.get("VALID") == "True"
          and vals.get("CLOSED") == "True"
          # FreeCAD's own volume integration is good to ~1e-9 relative, so the
          # gate is 1e-7, still far tighter than any geometric interest.
          and abs(got / want - 1.0) < 1e-7)
    print("\nPASS" if ok else "\nFAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
