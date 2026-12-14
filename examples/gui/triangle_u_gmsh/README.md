# Gmsh U-shaped conductor

Open `triangle_u_gmsh.json` in the GUI (File > Open job...), choose
`mode = triangle`, and press **Check** or **Run**.

- A 4 x 4 mm U with 1 mm arms; ports on the two arm ends.
- `triangle_mesher = gmsh`: OCC surface, Frontal-Delaunay, 0.5 mm target.
- Three frequencies: 1, 3 and 5 GHz.

Expected mesh: about 540 triangles.  This example exercises the optional Gmsh
backend and the vector-copper path; a circular or ring copper can be loaded the
same way from a `copper_polygons` or `copper_gerber` job.

To refine a corner locally, add a box to the `Triangle backend` panel, e.g.
`1.5,1.5,3.5,3.5,0.15,0.5` (x0,y0,x1,y1,edge,transition in mm).  It requires
`mesher = gmsh` and produces a local 0.15 mm target with a 0.5 mm ramp.
