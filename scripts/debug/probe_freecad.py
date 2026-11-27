import sys

print("Python:", sys.version)
try:
    import FreeCAD as App
    print("FreeCAD:", App.Version())
except Exception as e:
    print("FreeCAD import ERR:", repr(e))
try:
    import Part
    print("Part OK")
except Exception as e:
    print("Part ERR:", repr(e))
try:
    import Fem
    print("Fem OK")
except Exception as e:
    print("Fem ERR:", repr(e))
try:
    import ObjectsFem
    print("ObjectsFem OK")
except Exception as e:
    print("ObjectsFem ERR:", repr(e))
print("done")
