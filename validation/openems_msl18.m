% Headless openEMS reference for the 18 mm, 2.5 mm microstrip line.
% Geometry matches the 2-port TRL interior line: 2.5 mm width,
% 1.651 mm FR-4 (eps_r=4.7), bottom PEC, 18 mm long.
close all
clear
clc

physical_constants;
unit = 1e-6;
MSL_length = 30000;
MSL_width = 2500;
substrate_thickness = 1651;
substrate_epr = 4.7;
f_max = 2e9;
resolution = 250;

FDTD = InitFDTD();
FDTD = SetGaussExcite( FDTD, f_max/2, f_max/2 );
BC = {'PML_8' 'PML_8' 'MUR' 'MUR' 'PEC' 'MUR'};
FDTD = SetBoundaryCond( FDTD, BC );

CSX = InitCSX();
mesh.x = SmoothMeshLines( [-MSL_length/2 MSL_length/2], resolution, 1.5, 0 );
mesh.y = SmoothMeshLines( [-10000 10000], resolution, 1.5, 0 );
mesh.z = SmoothMeshLines( [0 substrate_thickness 10*substrate_thickness], resolution );
CSX = DefineRectGrid( CSX, unit, mesh );

CSX = AddMaterial( CSX, 'FR4' );
CSX = SetMaterialProperty( CSX, 'FR4', 'Epsilon', substrate_epr );
start = [mesh.x(1), mesh.y(1), 0];
stop  = [mesh.x(end), mesh.y(end), substrate_thickness];
CSX = AddBox( CSX, 'FR4', 0, start, stop );

CSX = AddMetal( CSX, 'PEC' );
portstart = [mesh.x(1), -MSL_width/2, substrate_thickness];
portstop  = [0,          MSL_width/2, 0];
[CSX,port{1}] = AddMSLPort( CSX, 999, 1, 'PEC', portstart, portstop, ...
    0, [0 0 -1], 'ExcitePort', true, 'FeedShift', 10*resolution, ...
    'MeasPlaneShift', 6000 );
portstart = [mesh.x(end), -MSL_width/2, substrate_thickness];
portstop  = [0,            MSL_width/2, 0];
[CSX,port{2}] = AddMSLPort( CSX, 999, 2, 'PEC', portstart, portstop, ...
    0, [0 0 -1], 'MeasPlaneShift', 6000 );

Sim_Path = 'tmp_msl18';
Sim_CSX  = 'msl18.xml';
[status, message, messageid] = rmdir( Sim_Path, 's' );
[status, message, messageid] = mkdir( Sim_Path );
WriteOpenEMS( [Sim_Path '/' Sim_CSX], FDTD, CSX );
RunOpenEMS( Sim_Path, Sim_CSX );

f = [1e9 1.5e9];
port = calcPort( port, Sim_Path, f, 'RefImpedance', 50 );
s11 = port{1}.uf.ref ./ port{1}.uf.inc;
s21 = port{2}.uf.ref ./ port{1}.uf.inc;
fid = fopen( 'sparams_msl18.csv', 'w' );
for k = 1:numel(f)
  fprintf( fid, '%.6e,%.9e,%.9e,%.9e,%.9e\n', ...
           f(k), real(s11(k)), imag(s11(k)), real(s21(k)), imag(s21(k)) );
end
fclose( fid );
printf( 'openEMS 18 mm line: S11 = %.6f %+.6fj  S21 = %.6f %+.6fj\n', ...
        real(s11(1)), imag(s11(1)), real(s21(1)), imag(s21(1)) );



