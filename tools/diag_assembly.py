"""Diagnostic: where does assembly time actually go?"""
import sys
import time
import pathlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from mom2d.assembly import pair_bases, QuadratureConfig
from mom2d.basis import RooftopSpace
from mom2d.geometry import BBox, GridSpec, rasterize, rect
from mom2d.greens.layered import LayeredGreen
from mom2d.stackup import Layer, Stackup

CELL = 0.1e-3
g = LayeredGreen(
    Stackup((Layer("fr4", 0.2e-3, eps_r=4.3, tan_delta=0.02),)),
    top="open", bottom="pec", top_eps_r=1.0)

grid = GridSpec(CELL, BBox(0.0, 0.0, 6 * CELL, 4 * CELL))
space = RooftopSpace(rasterize([rect(0.0, 0.0, 6 * CELL, 4 * CELL)], grid))
print("N =", space.n_unknowns, flush=True)

t0 = time.perf_counter()
g.prepare(5e9, float(np.hypot(grid.nx, grid.ny) * grid.cell_m))
print(f"prepare: {time.perf_counter() - t0:.2f} s", flush=True)

cfg = QuadratureConfig()
print("cfg:", cfg, flush=True)
b = [(u.ix, u.iy, u.axis) for u in space.unknowns]

t0 = time.perf_counter()
pair_bases(grid, b[0], b[0], g, 0.0, 5e9, cfg)
self_dt = time.perf_counter() - t0
print(f"self pair: {self_dt*1e3:.1f} ms", flush=True)

t0 = time.perf_counter()
pair_bases(grid, b[0], b[1], g, 0.0, 5e9, cfg)
near_dt = time.perf_counter() - t0
print(f"near pair: {near_dt*1e3:.1f} ms", flush=True)

far = (b[-1][0], b[-1][1], b[-1][2])
t0 = time.perf_counter()
pair_bases(grid, b[0], far, g, 0.0, 5e9, cfg)
far_dt = time.perf_counter() - t0
print(f"far pair:  {far_dt*1e3:.1f} ms", flush=True)

n = space.n_unknowns
print(f"projection for N={n}: {(self_dt*24 + far_dt*(n*n-24))/60:.1f} min", flush=True)
