import FreeCAD as App
import Part
import ObjectsFem

doc = App.newDocument("meshdiag")
box = doc.addObject("Part::Feature", "Box")
box.Shape = Part.makeBox(20, 10, 5)
analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
m = ObjectsFem.makeMeshGmsh(doc, "Mesh")
print("enum dims:", m.getEnumerationsOfProperty("ElementDimension"))
m.Shape = box
m.ElementDimension = "3D"
m.CharacteristicLengthMin = 1.0
m.CharacteristicLengthMax = 2.0
analysis.addObject(m)
doc.recompute()
print("state:", m.State)
print("nodes:", m.FemMesh.NodeCount, "vols:", m.FemMesh.VolumeCount)
print("workdir:", m.WorkingDirectory)
