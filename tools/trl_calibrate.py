"""Apply a 2-port TRL calibration to a measured DUT.

This is an optional validation tool, not a runtime dependency of mom2d.  It
uses scikit-rf for the TRL algebra; the measured standards must be in the order
Thru, Reflect, Line and share the same frequency grid.

    pip install scikit-rf
    $env:PYTHONPATH='src'
    python tools/trl_calibrate.py thru.s2p reflect.s2p line.s2p dut.s2p -o dut_cal.s2p

The resulting reference plane is the center of the Thru.  Reflect polarity is
inferred by scikit-rf unless `--reflect` is given.  This tool does not invent
standards: the three files must be measured on the same fixture.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("thru")
    ap.add_argument("reflect")
    ap.add_argument("line")
    ap.add_argument("dut")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--reflect", choices=("open", "short"), default=None,
                    help="reflect polarity; omit to let TRL infer it")
    ap.add_argument("--estimate-line", action="store_true",
                    help="estimate the line length instead of assuming ~90 deg")
    args = ap.parse_args(argv)
    try:
        import skrf as rf
    except ImportError as exc:
        raise SystemExit("scikit-rf is required for this optional tool") from exc

    names = [args.thru, args.reflect, args.line, args.dut]
    for name in names:
        if not Path(name).exists():
            raise SystemExit(f"missing file: {name}")
    thru, reflect, line, dut = (rf.Network(name) for name in names)
    ideals = [None,
              {"open": 1.0, "short": -1.0}.get(args.reflect),
              None]
    cal = rf.calibration.TRL(
        measured=[thru, reflect, line], ideals=ideals,
        estimate_line=args.estimate_line)
    result = cal.apply_cal(dut)
    result.write_touchstone(args.out)
    print(f"wrote calibrated DUT: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
