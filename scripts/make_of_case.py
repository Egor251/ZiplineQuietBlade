# -*- coding: utf-8 -*-
"""Build an OpenFOAM MRF case for the rotating v13 Y-propeller."""
import math
import os
import shutil
import struct

BASE = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade"
CASE = os.path.join(BASE, "OF_case")
TPL = os.path.join(BASE, "OF_template")
STL = os.path.join(BASE, "Zipline_QuietBlade_v13.stl")
RPM = 3700.0

for d in ("0", "constant/triSurface", "system"):
    os.makedirs(os.path.join(CASE, d), exist_ok=True)


def write(path, text):
    with open(os.path.join(CASE, path), "w", encoding="utf-8") as f:
        f.write(text)


header = """FoamFile {{ version 2.0; format ascii; class {cls}; {loc}object {obj}; }}
"""


def foam(cls, obj, loc, body):
    return "/*---- OpenFOAM ----*/\n" + header.format(cls=cls, loc=loc, obj=obj) + body


def stl_header(n, name):
    return (name + "  " * 20).encode("ascii")[:80].ljust(80) + struct.pack("<I", n)


def scaled_stl(src, dst, scale=0.001):
    data = open(src, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np_dtype = None
    out = bytearray(stl_header(n, "prop"))
    for i in range(n):
        o = 84 + i * 50
        normal = struct.unpack("<3f", data[o:o + 12])
        verts = [struct.unpack("<3f", data[o + 12 + j * 12:o + 24 + j * 12]) for j in range(3)]
        attr = data[o + 48:o + 50]
        out += struct.pack("<12f", *normal) if False else struct.pack("<3f", *normal)
        for v in verts:
            out += struct.pack("<3f", v[0] * scale, v[1] * scale, v[2] * scale)
        out += attr
    open(dst, "wb").write(bytes(out))


def cylinder_stl(path, radius=0.16, z0=-0.06, z1=0.07, nseg=64):
    tris = []
    for i in range(nseg):
        a0 = 2 * math.pi * i / nseg
        a1 = 2 * math.pi * (i + 1) / nseg
        p0 = (radius * math.cos(a0), radius * math.sin(a0), z0)
        p1 = (radius * math.cos(a1), radius * math.sin(a1), z0)
        p2 = (radius * math.cos(a1), radius * math.sin(a1), z1)
        p3 = (radius * math.cos(a0), radius * math.sin(a0), z1)
        tris += [(p0, p1, p2), (p0, p2, p3)]
        c = (0.0, 0.0, z0)
        tris.append((c, p1, p0))
        c = (0.0, 0.0, z1)
        tris.append((c, p3, p2))
    out = bytearray(stl_header(len(tris), "rotorZone"))
    for t in tris:
        out += struct.pack("<3f", 0, 0, 0)
        for p in t:
            out += struct.pack("<3f", *p)
        out += b"\x00\x00"
    open(path, "wb").write(bytes(out))


scaled_stl(STL, os.path.join(CASE, "constant/triSurface/prop.stl"))
cylinder_stl(os.path.join(CASE, "constant/triSurface/rotorZone.stl"))

# block mesh
write("system/blockMeshDict", """FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }
convertToMeters 1;
vertices
(
 (-0.35 -0.35 -0.15) (0.35 -0.35 -0.15) (0.35 0.35 -0.15) (-0.35 0.35 -0.15)
 (-0.35 -0.35  0.15) (0.35 -0.35  0.15) (0.35 0.35  0.15) (-0.35 0.35  0.15)
);
blocks
( hex (0 1 2 3 4 5 6 7) (40 40 20) simpleGrading (1 1 1) );
edges ();
boundary
(
 inlet  { type patch; faces ((0 4 7 3)); }
 outlet { type patch; faces ((1 2 6 5)); }
 walls  { type patch; faces ((0 1 5 4) (2 3 7 6) (0 3 2 1) (4 5 6 7)); }
);
mergePatchPairs ();
""")

write("system/snappyHexMeshDict", """FoamFile { version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }
castellatedMesh true;
snap true;
addLayers false;
geometry
{
 prop.stl { type triSurfaceMesh; name prop; }
 rotorZone.stl { type triSurfaceMesh; name rotorZone; }
}
castellatedMeshControls
{
 maxLocalCells 200000;
 maxGlobalCells 1000000;
 minRefinementCells 10;
 maxLoadUnbalance 0.10;
 nCellsBetweenLevels 2;
 features ();
 refinementSurfaces
 {
  prop { level (2 3); patchInfo { type wall; inGroups (prop); } }
  rotorZone
  {
   level (0 0);
   faceZone rotorZone;
   cellZone rotor;
   cellZoneInside insidePoint;
   insidePoint (0 0 0);
  }
 }
 resolveFeatureAngle 30;
 refinementRegions ();
 allowFreeStandingZoneFaces true;
 locationInMesh (0.30 0.30 0.12);
}
snapControls
{
 nSmoothPatch 3;
 tolerance 2.0;
 nSolveIter 30;
 nRelaxIter 5;
 nFeatureSnapIter 10;
 implicitFeatureSnap false;
 explicitFeatureSnap true;
 multiRegionFeatureSnap false;
}
addLayersControls { relativeSizes true; layers { prop { nSurfaceLayers 1; } } expansionRatio 1.0; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothThickness 10; nMedialAxisIter 10; nSmoothNormals 3; featureAngle 60; nRelaxIter 5; nSnapFeasibility 3; }
meshQualityControls
{
 maxNonOrtho 65;
 maxBoundarySkewness 20;
 maxInternalSkewness 4;
 maxConcave 80;
 minFlatness 0.5;
 minVol 1e-13;
 minTetQuality 1e-9;
 minArea -1;
 minTwist 0.02;
 minDeterminant 0.001;
 minFaceWeight 0.05;
 minVolRatio 0.01;
 minTriangleTwist -1;
 nSmoothScale 4;
 errorReduction 0.75;
}
mergeTolerance 1e-6;
""")

write("system/controlDict", """FoamFile { version 2.0; format ascii; class dictionary; object controlDict; }
application simpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 250;
deltaT 1;
writeControl timeStep;
writeInterval 50;
purgeWrite 0;
writeFormat ascii;
writePrecision 6;
writeCompression off;
timeFormat general;
timePrecision 6;
runTimeModifiable true;
functions
{
 forces
 {
  type forces;
  libs ("libforces.so");
  patches (prop);
  rho rhoInf;
  rhoInf 1.225;
  log true;
  writeControl timeStep;
  writeInterval 10;
 }
}
""")

for f in ("fvSchemes", "fvSolution"):
    shutil.copy(os.path.join(TPL, "system", f), os.path.join(CASE, "system", f))
for f in ("transportProperties", "turbulenceProperties"):
    shutil.copy(os.path.join(TPL, "constant", f), os.path.join(CASE, "constant", f))
shutil.copy(os.path.join(TPL, "constant/MRFProperties"), os.path.join(CASE, "constant/MRFProperties"))
p = os.path.join(CASE, "constant/MRFProperties")
s = open(p, encoding="utf-8").read().replace("cellZone    rotor;", "cellZone    rotor;").replace("omega     104.72;", "omega     %.3f;" % (RPM * 2 * math.pi / 60))
open(p, "w", encoding="utf-8").write(s)

write("0/U", """FoamFile { version 2.0; format ascii; class volVectorField; object U; }
dimensions [0 1 -1 0 0 0 0];
internalField uniform (0 0 0);
boundaryField
{
 inlet  { type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0); }
 outlet { type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0); }
 walls  { type slip; }
 prop   { type noSlip; }
 rotorZone { type slip; }
}
""")
write("0/p", """FoamFile { version 2.0; format ascii; class volScalarField; object p; }
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0;
boundaryField
{
 inlet  { type fixedValue; value uniform 0; }
 outlet { type fixedValue; value uniform 0; }
 walls  { type zeroGradient; }
 prop   { type zeroGradient; }
 rotorZone { type zeroGradient; }
}
""")
write("0/k", """FoamFile { version 2.0; format ascii; class volScalarField; object k; }
dimensions [0 2 -2 0 0 0 0];
internalField uniform 0.1;
boundaryField
{
 inlet  { type inletOutlet; inletValue uniform 0.1; value uniform 0.1; }
 outlet { type inletOutlet; inletValue uniform 0.1; value uniform 0.1; }
 walls  { type kqRWallFunction; value uniform 0.1; }
 prop   { type kqRWallFunction; value uniform 0.1; }
 rotorZone { type kqRWallFunction; value uniform 0.1; }
}
""")
write("0/epsilon", """FoamFile { version 2.0; format ascii; class volScalarField; object epsilon; }
dimensions [0 2 -3 0 0 0 0];
internalField uniform 0.01;
boundaryField
{
 inlet  { type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }
 outlet { type inletOutlet; inletValue uniform 0.01; value uniform 0.01; }
 walls  { type epsilonWallFunction; value uniform 0.01; }
 prop   { type epsilonWallFunction; value uniform 0.01; }
 rotorZone { type epsilonWallFunction; value uniform 0.01; }
}
""")
write("0/nut", """FoamFile { version 2.0; format ascii; class volScalarField; object nut; }
dimensions [0 2 -1 0 0 0 0];
internalField uniform 1e-05;
boundaryField
{
 inlet  { type calculated; value uniform 1e-05; }
 outlet { type calculated; value uniform 1e-05; }
 walls  { type nutkWallFunction; value uniform 1e-05; }
 prop   { type nutkWallFunction; value uniform 1e-05; }
 rotorZone { type nutkWallFunction; value uniform 1e-05; }
}
""")
print("case ready:", CASE)
