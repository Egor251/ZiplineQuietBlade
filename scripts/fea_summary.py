import FreeCAD as App
import math

doc = App.openDocument(r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\fea_blade.FCStd")
res = [o for o in doc.Objects if o.TypeId == "Fem::FemResultObjectPython"][0]
vals = res.vonMises
mesh = [o for o in doc.Objects if o.Name == "CCX_Results_Mesh"][0].FemMesh
nodes = mesh.Nodes
items = []
for n, v in zip(res.NodeNumbers, vals):
    p = nodes[n]
    r = math.hypot(p.x, p.y)
    items.append((v, r, n, (p.x, p.y, p.z)))
items.sort(key=lambda x: -x[0])
print("max von Mises: %.3f MPa at node %d, r=%.1f mm, pos=%s" %
      (items[0][0], items[0][2], items[0][1], tuple(round(q, 2) for q in items[0][3])))
for lo, hi in ((12, 20), (20, 40), (40, 80), (80, 120), (120, 131)):
    seg = [x for x in items if lo < x[1] <= hi]
    if seg:
        print("  r %3d-%3d mm: max %.3f MPa" % (lo, hi, seg[0][0]))
print("displacement max: %.3f mm" % max(res.DisplacementLengths))
print("safety vs 45 MPa: %.2f ; vs FDM 22 MPa: %.2f" % (45 / items[0][0], 22 / items[0][0]))
