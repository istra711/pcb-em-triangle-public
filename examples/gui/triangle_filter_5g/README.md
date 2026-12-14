# Triangle 5 GHz three-line filter

Open `triangle_filter_5g.json` in the GUI (File > Open job...), choose
`mode = triangle`, and press **Check** or **Run**.

- Three 2.54 mm wide, 15.875 mm long traces with two 0.635 mm gaps.
- Port 1 at the left end of the lower trace, port 2 at the right end of the
  upper trace; the other four ends are open.
- `triangle_mesher = graded`: 0.635 mm interior, 0.15 mm bands at the open ends
  and gap edges.
- `triangle_open_end_shorten_mm = 0.0214`: the calibrated effective open-end
  shortening.  Remove it to see the uncorrected result.
- The single frequency is 5 GHz.

Expected mesh: about 2062 unknowns / 1440 triangles.  Check assembles the
dense matrix (about 8 minutes on this machine); Run adds the solve and writes a
Touchstone file.  Against the 0.2117 mm raster reference the corrected raw
result is `max |dS| ≈ 8.1e-3`; without the shortening it is `6.15e-2`.

The shortening is calibrated on a separate open-ended line and checked on this
filter only.  It is a geometry correction, not a general solver law; validate it
on another layout before reusing the number.
