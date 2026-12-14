"""Gerber (RS-274X) import: parsing, units, polarity and rasterisation."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mom2d.gerber import read_gerber  # noqa: E402


def _write(text, name="layer.gbr"):
    d = tempfile.mkdtemp()
    p = pathlib.Path(d) / name
    p.write_text(text, encoding="latin-1")
    return p


class GerberImport(unittest.TestCase):
    def test_line_bbox_and_mask(self):
        p = _write("""%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000000Y0D01*
M02*
""")
        g = read_gerber(p)
        self.assertEqual(len(g.primitives), 1)
        self.assertAlmostEqual(g.bbox_mm[0], -0.25)
        self.assertAlmostEqual(g.bbox_mm[2], 10.25)
        m = g.rasterize(0.5)
        self.assertEqual(m.shape, (1, 21))
        self.assertEqual(int(m.sum()), 21)

    def test_metric_and_inch_units(self):
        p = _write("""%FSLAX24Y24*%
%MOIN*%
%ADD10C,0.020000*%
D10*
X0Y0D02*
X10000Y0D01*
M02*
""")
        g = read_gerber(p)
        self.assertEqual(g.units, "inch")
        # 1.0000 inch = 25.4 mm, plus half of a 0.02 inch (0.254 mm) stroke.
        self.assertAlmostEqual(g.bbox_mm[0], -0.254, places=6)
        self.assertAlmostEqual(g.bbox_mm[2], 25.654, places=6)

    def test_trailing_zero_omission(self):
        p = _write("""%FSTAX24Y24*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000Y0D01*
M02*
""")
        g = read_gerber(p)
        # 2.4 with trailing omission: "10000" is right-padded to "100000",
        # i.e. 10.0 mm rather than the 0.1 mm leading-omission reading.
        self.assertAlmostEqual(g.bbox_mm[0], -0.25)
        self.assertAlmostEqual(g.bbox_mm[2], 10.25)

    def test_incremental_coordinates_from_fs(self):
        p = _write("""%FSLIX24Y24*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000Y0D01*
X10000Y0D01*
M02*
""")
        g = read_gerber(p)
        # Two 1 mm moves, so the line ends at x = 2 mm (not 1 mm absolute).
        self.assertAlmostEqual(g.bbox_mm[0], -0.25)
        self.assertAlmostEqual(g.bbox_mm[2], 2.25)

    def test_separate_x_and_y_formats(self):
        p = _write("""%FSLAX24Y13*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000Y1000D01*
M02*
""")
        g = read_gerber(p)
        # X 2.4: 10000 -> 1.0 mm; Y 1.3: 1000 -> 1.0 mm.  Reusing the X
        # format for Y would put the end point at y = 0.1 mm.
        self.assertAlmostEqual(g.bbox_mm[1], -0.25)
        self.assertAlmostEqual(g.bbox_mm[3], 1.25)

    def test_rect_flash_and_clear_polarity(self):
        p = _write("""%FSLAX46Y46*%
%MOMM*%
%ADD10R,2.000000X2.000000*%
D10*
X5000000Y5000000D03*
%LPC*%
X5000000Y5000000D03*
M02*
""")
        g = read_gerber(p)
        m = g.rasterize(0.5)
        self.assertEqual(int(m.sum()), 0, "the clear flash must erase the dark one")

    def test_region_and_polygon_aperture(self):
        p = _write("""%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.200000*%
D10*
G36*
X0Y0D02*
X2000000Y0D01*
X2000000Y2000000D01*
X0Y2000000D01*
X0Y0D01*
G37*
%ADD11P,2.000000X6X0.000000*%
D11*
X5000000Y5000000D03*
M02*
""")
        g = read_gerber(p)
        self.assertEqual(len(g.primitives), 2)
        m = g.rasterize(0.5)
        # 2 x 2 mm square = 16 cells, plus a hexagon of diameter 2 mm.
        self.assertGreaterEqual(int(m.sum()), 16)

    def test_polygonize_stroke_and_flash(self):
        from shapely.geometry import Point

        p = _write("""%FSLAX46Y46*%
%MOMM*%
%ADD10C,0.500000*%
D10*
X0Y0D02*
X10000000Y0D01*
%ADD11R,1.000000X0.500000*%
D11*
X10000000Y0D03*
M02*
""")
        poly = read_gerber(p).polygons()
        self.assertTrue(poly.is_valid)
        self.assertGreater(poly.area, 5.0)
        self.assertTrue(poly.contains(Point(0.0, 0.0)))
        self.assertTrue(poly.contains(Point(10.0, 0.0)))

    def test_polygonize_clear_polarity_cuts_a_hole(self):
        from shapely.geometry import Point

        p = _write("""%FSLAX46Y46*%
%MOMM*%
%ADD10R,2.000000X2.000000*%
D10*
X5000000Y5000000D03*
%ADD11R,1.000000X1.000000*%
D11*
%LPC*%
X5000000Y5000000D03*
%LPD*%
M02*
""")
        poly = read_gerber(p).polygons()
        self.assertAlmostEqual(poly.area, 3.0, places=6)
        self.assertTrue(poly.contains(Point(4.2, 5.0)))
        self.assertFalse(poly.contains(Point(4.8, 5.0)))

    def test_macro_is_warned_not_silently_drawn(self):
        p = _write("""%FSLAX46Y46*%
%MOMM*%
%AMMACRO*
1,1,1,1,0*
%
%ADD10MACRO*%
%ADD11C,0.500000*%
D10*
X0Y0D03*
D11*
X1000000Y1000000D03*
M02*
""")
        g = read_gerber(p)
        self.assertTrue(any("macro" in w.lower() for w in g.warnings))
        m = g.rasterize(0.25)
        self.assertGreater(int(m.sum()), 0)


if __name__ == "__main__":
    unittest.main()
