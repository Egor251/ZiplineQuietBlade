import FreeCAD as App
import ObjectsFem

doc = App.newDocument("probs")
s = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Ccx")
print("type:", s.TypeId)
print("methods:", [x for x in dir(s) if not x.startswith("_") and any(k in x.lower() for k in ("write", "run", "input", "result", "solve"))])
print("props:", s.PropertiesList)
