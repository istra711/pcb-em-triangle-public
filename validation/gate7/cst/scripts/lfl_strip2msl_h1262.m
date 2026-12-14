% Like-for-like reference for the MoM transition.
%
% openEMS StripLine2MSL geometry rescaled to the size the MoM model assembles,
% with a uniform 250 um mesh and no edge meshing, to isolate FDTD vs MoM rather
% than mesh quality.

close all
clear
clc

physical_constants;
unit = 1e-6;

line_length     = 1250;
substrate_width = 4000;
air_spacer      = 1000;

msl_width               = 500;
msl_substrate_thickness = 254;

strip_width               = 500;
strip_substrate_thickness = 512;

connect_via_rad = 500/2;
connect_via_gap = 1250/2;

substrate_epr   = 3.66;
substrate_kappa = 0;

f_max      = 10e9;
resolution = 250;
feed_shift = 250;
meas_shift = 250;

FDTD = InitFDTD();
FDTD = SetGaussExcite( FDTD, f_max/2, f_max/2 );
BC   = {'PML_8' 'PML_8' 'PML_8' 'PML_8' 'PEC' 'MUR'};
FDTD = SetBoundaryCond( FDTD, BC );

CSX = InitCSX();

x_ext = line_length + 2000;
mesh.x = linspace( -x_ext, x_ext, round(2*x_ext/resolution) + 1 );
mesh.y = linspace( -substrate_width/2, substrate_width/2, ...
                   round(substrate_width/resolution) + 1 );
mesh.z = SmoothMeshLines( [-strip_substrate_thickness - 750, ...
                           -strip_substrate_thickness, 0, ...
                           strip_substrate_thickness, ...
                           strip_substrate_thickness + msl_substrate_thickness, ...
                           2*strip_substrate_thickness + msl_substrate_thickness + air_spacer], ...
                          resolution );
CSX = DefineRectGrid( CSX, unit, mesh );

printf('mesh: %d x %d x %d cells, min %0.1f um\n', numel(mesh.x)-1, ...
       numel(mesh.y)-1, numel(mesh.z)-1, ...
       min([min(diff(mesh.x)) min(diff(mesh.y)) min(diff(mesh.z))])*1e6);

CSX = AddMaterial( CSX, 'RO4350B' );
CSX = SetMaterialProperty( CSX, 'RO4350B', 'Epsilon', substrate_epr, ...
                           'Kappa', substrate_kappa );
start = [mesh.x(1), mesh.y(1), -strip_substrate_thickness];
stop  = [mesh.x(end), mesh.y(end), ...
         strip_substrate_thickness + msl_substrate_thickness];
CSX = AddBox( CSX, 'RO4350B', 0, start, stop );

CSX = AddMetal( CSX, 'gnd' );
CSX = AddMetal( CSX, 'metal' );

start = [-line_length -strip_width/2  0];
stop  = [0            +strip_width/2  0];
[CSX,port{1}] = AddStripLinePort( CSX, 100, 1, 'metal', start, stop, ...
    strip_substrate_thickness + 750, 'x', [0 0 -1], 'ExcitePort', true, ...
    'FeedShift', feed_shift, 'MeasPlaneShift', meas_shift );

start = [line_length  -strip_width/2  strip_substrate_thickness+msl_substrate_thickness];
stop  = [0            +strip_width/2  strip_substrate_thickness];
[CSX,port{2}] = AddMSLPort( CSX, 100, 2, 'metal', start, stop, 'x', [0 0 -1], ...
    'MeasPlaneShift', meas_shift );

start = [0, 0, 0];
stop  = [0, 0, strip_substrate_thickness+msl_substrate_thickness];
CSX = AddCylinder( CSX, 'metal', 100, start, stop, connect_via_rad );

p(1,1) = mesh.x(1);
p(2,1) = mesh.y(1);
p(1,2) = 0;
p(2,2) = mesh.y(1);
for a = linspace(-pi, pi, 21)
  p(1,end+1) = connect_via_gap*sin(a);
  p(2,end)   = connect_via_gap*cos(a);
endfor
p(1,end+1) = 0;
p(2,end  ) = mesh.y(1);
p(1,end+1) = mesh.x(end);
p(2,end  ) = mesh.y(1);
p(1,end+1) = mesh.x(end);
p(2,end  ) = mesh.y(end);
p(1,end+1) = mesh.x(1);
p(2,end  ) = mesh.y(end);
CSX = AddPolygon( CSX, 'gnd', 1, 'z', strip_substrate_thickness, p );

Sim_Path = 'tmp_lfl_h1262';
Sim_CSX  = 'strip2msl_lfl_h1262.xml';

[status, message, messageid] = rmdir( Sim_Path, 's' );
[status, message, messageid] = mkdir( Sim_Path );

WriteOpenEMS( [Sim_Path '/' Sim_CSX], FDTD, CSX );
RunOpenEMS( Sim_Path, Sim_CSX );

f = linspace( 0, f_max, 1601 );
port = calcPort( port, Sim_Path, f, 'RefImpedance', 50 );

s11 = port{1}.uf.ref ./ port{1}.uf.inc;
s21 = port{2}.uf.ref ./ port{1}.uf.inc;

fid = fopen('lfl_strip2msl_h1262.csv', 'w');
for i = 1:numel(f)
  fprintf(fid, '%.6e,%.6e,%.6e,%.6e,%.6e\n', f(i), real(s11(i)), ...
          imag(s11(i)), real(s21(i)), imag(s21(i)));
end
fclose(fid);

i1 = find(abs(f - 1e9) == min(abs(f - 1e9)), 1);
printf('openEMS like-for-like: f = %.3f GHz  S11 = %.4f %+.4fj  S21 = %.4f %+.4fj\n', ...
       f(i1)/1e9, real(s11(i1)), imag(s11(i1)), real(s21(i1)), imag(s21(i1)));
printf('|S11| = %.4f   |S21| = %.4f   %+0.2f dB\n', abs(s11(i1)), ...
       abs(s21(i1)), 20*log10(abs(s21(i1))));
