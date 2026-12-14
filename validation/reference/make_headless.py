"""Prepare a headless copy of the openEMS stripline-to-MSL tutorial.

Removes the GUI/plot calls and appends a CSV export of (f, S11, S21) so the
reference becomes numbers instead of a picture.
"""

import os
import re
import shutil

SRC = r"C:\openEMS\matlab\Tutorials\StripLine2MSL.m"
WORK = r"C:\Users\istra\AppData\Local\Temp\opencode\ems_ref"
os.makedirs(WORK, exist_ok=True)

text = open(SRC, encoding="utf-8", errors="replace").read()

# drop GUI + plotting
text = re.sub(r"^.*CSXGeomPlot.*$", "", text, flags=re.M)
text = re.sub(r"%% Post-Processing.*$", "", text, flags=re.S)

export = """
%% headless export
f = linspace( 0, f_max, 1601 );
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

out = os.path.join(WORK, "StripLine2MSL_headless.m")
open(out, "w", encoding="utf-8", newline="\n").write(text + export)
print("wrote", out, len(out))
