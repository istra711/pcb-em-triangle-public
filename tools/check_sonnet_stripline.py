"""Sonnet Lite cross-check of the stripline cross-section.

Runs the installed Sonnet Lite ``em.exe`` on two 0.5 mm striplines:
the symmetric 0.512/0.512 mm stack used by the MoM model, and the openEMS
0.512/0.512 + 0.750 mm air stack.  The 50 ohm benchmark ``s50.son`` from the
installation is the template; the result is read from the Sonnet log.

    $env:PYTHONPATH='src'
    python tools/check_sonnet_stripline.py
    python tools/check_sonnet_stripline.py --freq-ghz 10 --save

The script needs the Sonnet Lite installation (default
``C:\\Program Files\\Sonnet Software\\17.56``).  The 3-layer project is
accepted by Sonnet Lite; the symmetric project is the control that matches the
MoM line data (52.96 ohm / eps_eff 3.66) to 2 %.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_SONNET = pathlib.Path(r"C:\Program Files\Sonnet Software\17.56")
SAVE = ROOT / "validation" / "gate7" / "sonnet"


def _template(sonnet: pathlib.Path) -> str:
    path = sonnet / "examples" / "stripline_benchmarks" / "s50.son"
    if not path.exists():
        raise SystemExit(f"Sonnet benchmark not found: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def _project(template: str, *, air_gap: bool, freq_ghz: float) -> str:
    text = template
    if air_gap:
        text = text.replace(
            "BOX 1 4.996541 11.539117 256 256 100 0",
            "BOX 2 4.996541 11.539117 256 256 100 0")
        text = text.replace(
            '      0.5 1 1 0 0 0 2 "Air"\n'
            '      0.5 1 1 0 0 0 2 "Air"',
            '      0.512 3.66 1 0 0 0 2 "RO4350B"\n'
            '      0.512 3.66 1 0 0 0 2 "RO4350B"\n'
            '      0.750 1 1 0 0 0 2 "Air"')
    else:
        text = text.replace(
            '      0.5 1 1 0 0 0 2 "Air"\n'
            '      0.5 1 1 0 0 0 2 "Air"',
            '      0.512 3.66 1 0 0 0 2 "RO4350B"\n'
            '      0.512 3.66 1 0 0 0 2 "RO4350B"')
    # 0.5 mm wide strip, centred on the original 1.442 mm line.
    text = text.replace("0 5.0483636", "0 5.5195584")
    text = text.replace("4.996541 5.0483636", "4.996541 5.5195584")
    text = text.replace("4.996541 6.4907532", "4.996541 6.0195584")
    text = text.replace("0 6.4907532", "0 6.0195584")
    text = text.replace("FREQ Y AN SWEEP 15.0",
                        f"FREQ Y AN SWEEP {float(freq_ghz):g}")
    return text


def _run(sonnet: pathlib.Path, text: str, name: str, work: pathlib.Path):
    d = work / name
    d.mkdir(parents=True, exist_ok=True)
    project = d / f"{name}.son"
    project.write_text(text, encoding="utf-8", newline="\n")
    em = sonnet / "bin" / "em.exe"
    if not em.exists():
        raise SystemExit(f"em.exe not found: {em}")
    r = subprocess.run([str(em), project.name], cwd=d,
                       capture_output=True, text=True, timeout=1800)
    log = d / "sondata" / name / "log_response.log"
    if r.returncode != 0 or not log.exists():
        raise SystemExit(
            f"Sonnet failed for {name} (rc={r.returncode})\n"
            f"{r.stdout[-1000:]}\n{r.stderr[-1000:]}")
    raw = log.read_text(encoding="utf-8", errors="replace")
    eff = re.search(r"Eeff=\(([-+0-9.eE]+)", raw)
    z0 = re.search(r"Z0=\(([-+0-9.eE]+)", raw)
    if not eff or not z0:
        raise SystemExit(f"cannot parse Sonnet log: {log}")
    return float(eff.group(1)), float(z0.group(1)), raw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sonnet-root", type=pathlib.Path, default=DEFAULT_SONNET)
    ap.add_argument("--freq-ghz", type=float, default=10.0)
    ap.add_argument("--save", action="store_true",
                    help="copy the projects and logs to validation/gate7/sonnet")
    args = ap.parse_args(argv)

    template = _template(args.sonnet_root)
    cases = (("sym", False), ("airgap", True))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for name, air_gap in cases:
            text = _project(template, air_gap=air_gap,
                            freq_ghz=args.freq_ghz)
            eff, z0, raw = _run(args.sonnet_root, text, name, work)
            rows.append((name, eff, z0))
            if args.save:
                SAVE.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(work / name / f"{name}.son",
                                SAVE / f"{name}.son")
                shutil.copyfile(
                    work / name / "sondata" / name / "log_response.log",
                    SAVE / f"{name}_response.log")

    print(f"Sonnet Lite stripline, {args.freq_ghz:g} GHz, 0.5 mm wide")
    print(f"{'case':>8} {'eps_eff':>9} {'Z0/ohm':>9}")
    for name, eff, z0 in rows:
        print(f"{name:>8} {eff:9.5f} {z0:9.3f}")
    print("\nControl: sym should be 52.96 ohm / 3.66 (MoM line data);")
    print("airgap is the openEMS stack (63.56 ohm / 3.368 expected).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
