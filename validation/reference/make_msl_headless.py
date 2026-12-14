"""Generate a headless openEMS microstrip reference from the notch-filter tutorial.

Same port construction (AddMSLPort, two ports on one line), but a straight 15 mm
line of 0.5 mm on 0.254 mm RO4350B, 0-10 GHz, lossless, reference planes 5 mm
out. The filter stub is removed and the S-parameters are exported as CSV.
"""

import os
import re

SRC = r"C:\openEMS\matlab\Tutorials\MSL_NotchFilter.m"
WORK = r"C:\Users\istra\AppData\Local\Temp\opencode\ems_msl"
os.makedirs(WORK, exist_ok=True)

s = open(SRC, encoding="utf-8", errors="replace").read()

# parameters
s = s.replace("MSL_length = 50000;", "MSL_length = 15000;")
s = s.replace("MSL_width = 600;", "MSL_width = 500;")
s = s.replace("substrate_thickness = 254;", "substrate_thickness = 254;")
s = s.replace("substrate_epr = 3.66;", "substrate_epr = 3.66;")
s = s.replace("f_max = 7e9;", "f_max = 10e9;")

# the y-mesh in the tutorial is stretched for the stub: replace by a plain one
s = re.sub(r"mesh\.y = SmoothMeshLines\( \[0 MSL_width/2.*?\n", "", s)
s = re.sub(r"mesh\.y = SmoothMeshLines\( \[-15\*MSL_width.*?\n", "", s)
s = s.replace("CSX = DefineRectGrid( CSX, unit, mesh );",
              "mesh.y = SmoothMeshLines( [0 MSL_width/2+[-resolution/3 resolution/3*2]/4], resolution/4, 1.5, 0 );\n"
              "mesh.y = sort(unique([-mesh.y mesh.y]));\n"
              "CSX = DefineRectGrid( CSX, unit, mesh );")

# drop the filter stub and the GUI plot
s = re.sub(r"%% Filter-stub.*?substrate_thickness \);\n", "", s, flags=re.S)
s = re.sub(r"^.*CSXGeomPlot.*$", "", s, flags=re.M)

# keep only the frequency sweep; export CSV
s = re.sub(r"%% post-processing.*$", "", s, flags=re.S)
s += """
%% headless export
f = linspace( 1e6, f_max, 1601 );
port = calcPort( port, Sim_Path, f, 'RefImpedance', 50);
s11 = port{1}.uf.ref./ port{1}.uf.inc;
s21 = port{2}.uf.ref./ port{1}.uf.inc;
fid = fopen( 'sparams.csv', 'w' );
for k = 1:numel(f)
  fprintf( fid, '%.6e,%.9e,%.9e,%.9e,%.9e\\n', f(k), real(s11(k)), imag(s11(k)), real(s21(k)), imag(s21(k)) );
end
fclose( fid );
disp( 'wrote sparams.csv' );
"""

out = os.path.join(WORK, "MSL_headless.m")
open(out, "w", encoding="utf-8", newline="\n").write(s)
print("wrote", out, len(s))
