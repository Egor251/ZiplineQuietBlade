import FreeCAD as App
import ObjectsFem

doc = App.newDocument("probe")
f = ObjectsFem.makeConstraintForce(doc, "Force")
print("type:", f.TypeId)
print("props:", [p for p in f.PropertiesList])
for p in f.PropertiesList:
    try:
        print(p, "=", getattr(f, p))
    except Exception as e:
        print(p, "ERR", repr(e))
