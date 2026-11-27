import FreeCAD as App
import ObjectsFem

doc = App.newDocument("probm")
m = ObjectsFem.makeMeshGmsh(doc, "Mesh")
print("type:", m.TypeId)
print("props:", m.PropertiesList)
for p in m.PropertiesList:
    try:
        print(p, "=", getattr(m, p))
    except Exception as e:
        print(p, "ERR", repr(e))
