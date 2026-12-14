% Headless openEMS 4-port coupled-line reference.
% Pad-free 194 mm interior, two 2.5 mm traces at 7.5 mm centres,
% 1.651 mm FR-4 (eps_r=4.7), bottom PEC.
% Physical line 206 mm; measurement planes 6 mm in from each end.
close all
clear
clc

physical_constants;
unit = 1e-6;
L_phys = 206000;
L_ref  = 194000;
w      = 2500;
sep    = 7500;
yc     = sep/2;
sub_t  = 1651;
sub_er = 4.7;
f_max  = 2e9;
resolution = 250;

FDTD = InitFDTD();
FDTD = SetGaussExcite( FDTD, f_max/2, f_max/2 );
BC = {'PML_8' 'PML_8' 'MUR' 'MUR' 'PEC' 'MUR'};
FDTD = SetBoundaryCond( FDTD, BC );

CSX = InitCSX();
mesh.x = SmoothMeshLines( [-L_phys/2 L_phys/2], resolution, 1.5, 0 );
mesh.y = SmoothMeshLines( [-10000 10000], resolution, 1.5, 0 );
mesh.z = SmoothMeshLines( [0 sub_t 10*sub_t], resolution );
CSX = DefineRectGrid( CSX, unit, mesh );

CSX = AddMaterial( CSX, 'FR4' );
CSX = SetMaterialProperty( CSX, 'FR4', 'Epsilon', sub_er );
CSX = AddBox( CSX, 'FR4', 0, ...
    [mesh.x(1), mesh.y(1), 0], ...
    [mesh.x(end), mesh.y(end), sub_t] );
CSX = AddMetal( CSX, 'PEC' );

ports = {};
for k = 1:4
  if k == 1
    x0 = mesh.x(1); x1 = 0; y0 = yc + w/2; y1 = yc - w/2;
  elseif k == 2
    x0 = mesh.x(end); x1 = 0; y0 = yc + w/2; y1 = yc - w/2;
  elseif k == 3
    x0 = mesh.x(1); x1 = 0; y0 = -yc + w/2; y1 = -yc - w/2;
  else
    x0 = mesh.x(end); x1 = 0; y0 = -yc + w/2; y1 = -yc - w/2;
  end
  [CSX,port] = AddMSLPort( CSX, 999, k, 'PEC', ...
      [x0, y0, sub_t], [x1, y1, 0], 0, [0 0 -1], ...
      'ExcitePort', k == 1, 'FeedShift', 10*resolution, ...
      'MeasPlaneShift', 6000 );
  ports{k} = port;
end

Sim_Path = 'tmp_coupled4';
Sim_CSX  = 'coupled4.xml';
[status, message, messageid] = rmdir( Sim_Path, 's' );
[status, message, messageid] = mkdir( Sim_Path );
WriteOpenEMS( [Sim_Path '/' Sim_CSX], FDTD, CSX );
RunOpenEMS( Sim_Path, Sim_CSX );

f = [1e9];
for k = 1:4
  ports{k} = calcPort( ports{k}, Sim_Path, f, 'RefImpedance', 50 );
end
fid = fopen( 'sparams_coupled4.csv', 'w' );
for k = 1:4
  s = ports{k}.uf.ref ./ ports{1}.uf.inc;
  fprintf( fid, '%d,%.9e,%.9e,%.9e,%.9e\n', ...
           k, f(1), real(s(1)), imag(s(1)), abs(s(1)) );
end
fclose( fid );
for k = 1:4
  s = ports{k}.uf.ref ./ ports{1}.uf.inc;
  printf( 'openEMS 4-port S%d1 = %.6f %+.6fj  |S| = %.6f\n', ...
          k, real(s(1)), imag(s(1)), abs(s(1)) );
end

