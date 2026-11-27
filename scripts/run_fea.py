# -*- coding: utf-8 -*-
"""FreeCAD FEA (CalculiX) of one v13 blade: centrifugal + thrust loads."""
import math
import os

import FreeCAD as App
import Part
import ObjectsFem

OUT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\fea_blade.FCStd"
CHORD = [(5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
         (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]
THICK = [(5.5, 3.0), (8, 3.6), (10, 4.0), (13, 4.4), (18, 4.5),
         (25, 4.3), (45, 3.8), (90, 3.0), (118, 2.2), (126, 1.5), (130, 0.8)]
CHORD = [(r, c * 1.02) for r, c in CHORD]
STATIONS = [10, 14, 18, 23, 28, 34, 42, 52, 64, 76, 88, 101, 112, 119, 124, 127.5, 130]
PITCH = 185.0
CAP = 19.0
CAMBER = 0.025
Z_LOW = 6.5
DIHEDRAL = 2.0
AZ = -27.0


def catmull(pts, x):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            h = xs[i + 1] - xs[i]
            t = (x - xs[i]) / h
            m0 = (ys[i + 1] - ys[i - 1]) / (xs[i + 1] - xs[i - 1]) if i > 0 else (ys[1] - ys[0]) / (xs[1] - xs[0])
            m1 = (ys[i + 2] - ys[i]) / (xs[i + 2] - xs[i]) if i + 2 < len(xs) else (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
            return ((2*t**3-3*t**2+1)*ys[i] + (t**3-2*t**2+t)*h*m0 +
                    (-2*t**3+3*t**2)*ys[i+1] + (t**3-t**2)*h*m1)
    return ys[-1]


def naca_yt(xi, tc, te_mm, chord):
    y = 5*tc*(0.2969*math.sqrt(xi) - 0.1260*xi - 0.3516*xi**2 + 0.2843*xi**3 - 0.1015*xi**4)
    return y + 0.5*(te_mm/chord)*xi


def naca_yc(xi, m, p=0.4):
    if xi < p:
        return m/(p*p)*(2*p*xi - xi*xi)
    return m/((1-p)**2)*((1-2*p) + 2*p*xi - xi*xi)


def section(r):
    beta = math.atan(PITCH/(2*math.pi*r))
    if math.degrees(beta) > CAP:
        beta = math.radians(CAP)
    chord = catmull(CHORD, r)
    thick = catmull(THICK, r)
    zc = Z_LOW + math.tan(math.radians(DIHEDRAL))*(r-20.0)
    a = math.radians(AZ)
    ax, ay = math.cos(a), math.sin(a)
    tdir = (-ay, ax, 0.0)
    u = (tdir[0]*math.cos(beta), tdir[1]*math.cos(beta), -math.sin(beta))
    w = (ay*u[2], -ax*u[2], ax*u[1]-ay*u[0])
    c = (ax*r, ay*r, zc)
    tc = thick/chord
    N = 16
    xs = [0.5*(1-math.cos(math.pi*i/N)) for i in range(N+1)]
    up, lo = [], []
    for xi in xs:
        xc = max(xi, 1e-4)
        yt = naca_yt(xc, tc, 0.30, chord)*chord
        yc = naca_yc(xc, CAMBER)*chord
        b = (c[0]+u[0]*chord*(xi-0.5), c[1]+u[1]*chord*(xi-0.5), c[2]+u[2]*chord*(xi-0.5))
        up.append((b[0]+w[0]*(-yc+yt), b[1]+w[1]*(-yc+yt), b[2]+w[2]*(-yc+yt)))
        lo.append((b[0]+w[0]*(-yc-yt), b[1]+w[1]*(-yc-yt), b[2]+w[2]*(-yc-yt)))
    pts = list(reversed(up)) + lo[1:-1]
    return pts


doc = App.newDocument("BladeFEA")
wires = []
for r in STATIONS:
    pts = section(r)
    pts.append(pts[0])
    wires.append(Part.makePolygon([App.Vector(*p) for p in pts]))
shape = Part.makeLoft(wires, True, False)
print("shape valid:", shape.isValid(), "volume mm3:", round(shape.Volume, 1))
if not shape.isValid() or shape.Volume <= 0:
    raise RuntimeError("bad loft")

obj = doc.addObject("Part::Feature", "Blade")
obj.Shape = shape
doc.recompute()

# end faces
root_i = tip_i = None
for i, f in enumerate(shape.Faces, start=1):
    com = f.CenterOfMass
    rad = math.hypot(com.x, com.y)
    if rad < 20:
        root_i = i
    elif rad > 120:
        tip_i = i
print("root face:", root_i, "tip face:", tip_i)
if root_i is None or tip_i is None:
    raise RuntimeError("faces not found")

analysis = ObjectsFem.makeAnalysis(doc, "Analysis")

mat = ObjectsFem.makeMaterialSolid(doc, "PLA")
mat.Material = {"Name": "PLA", "YoungsModulus": "3000 MPa", "PoissonRatio": "0.36",
                "Density": "1.24e-6 kg/mm^3"}
analysis.addObject(mat)

fixed = ObjectsFem.makeConstraintFixed(doc, "Fixed")
fixed.References = [(obj, "Face%d" % root_i)]
analysis.addObject(fixed)

# centrifugal at tip face, radial direction (hover 3700 rpm, 51 N)
com = shape.Faces[tip_i-1].CenterOfMass
d = math.hypot(com.x, com.y)
force_cf = ObjectsFem.makeConstraintForce(doc, "Centrifugal")
force_cf.References = [(obj, "Face%d" % tip_i)]
force_cf.Direction = None
force_cf.DirectionVector = App.Vector(com.x/d, com.y/d, 0)
force_cf.Force = 51000.0
analysis.addObject(force_cf)

# thrust at tip face, vertical (half of 2.56 N per blade)
force_th = ObjectsFem.makeConstraintForce(doc, "Thrust")
force_th.References = [(obj, "Face%d" % tip_i)]
force_th.Direction = None
force_th.DirectionVector = App.Vector(0, 0, -1)
force_th.Force = 1280.0
analysis.addObject(force_th)

mesh = ObjectsFem.makeMeshGmsh(doc, "Mesh")
mesh.Shape = obj
mesh.ElementDimension = "3D"
mesh.CharacteristicLengthMin = 1.0
mesh.CharacteristicLengthMax = 2.5
analysis.addObject(mesh)
App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Gmsh").SetString(
    "gmshBinaryPath", r"D:\Programs\FreeCAD\bin\gmsh.exe")
from femmesh.gmshtools import GmshTools
GmshTools(mesh).create_mesh()
print("mesh nodes:", mesh.FemMesh.NodeCount, "elements:", mesh.FemMesh.VolumeCount)

solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Ccx")
analysis.addObject(solver)
App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Ccx").SetString(
    "ccxBinaryPath", r"D:\Programs\FreeCAD\bin\ccx.exe")
from femtools.ccxtools import CcxTools
ccx = CcxTools(solver)
ok = ccx.run()
print("ccx run ok:", ok)
for r in analysis.Group:
    if hasattr(r, "StressValues"):
        try:
            print("RESULT", r.Name, "max von Mises:", max(r.StressValues))
        except Exception as e:
            print("result read err", repr(e))
doc.saveAs(OUT)
print("saved:", OUT)
