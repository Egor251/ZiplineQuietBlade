import FreeCAD as App
import ObjectsFem

doc = App.newDocument("probs2")
s = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Ccx")
print("proxy type:", type(s.Proxy))
print("proxy methods:", [x for x in dir(s.Proxy) if not x.startswith("_")])
