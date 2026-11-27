import FreeCAD as App
import ObjectsFem

doc = App.newDocument("probm2")
m = ObjectsFem.makeMeshGmsh(doc, "Mesh")
print("mesh methods:", [x for x in dir(m) if not x.startswith("_")])
print("proxy methods:", [x for x in dir(m.Proxy) if not x.startswith("_")][:60])
