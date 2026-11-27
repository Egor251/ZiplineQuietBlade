import FreeCAD as App

path = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\fea_blade.FCStd"
doc = App.openDocument(path)
print("objects:")
for o in doc.Objects:
    print(" ", o.Name, o.TypeId, getattr(o, "Label", ""))
    if "Result" in o.TypeId or "Fem" in o.TypeId:
        props = [p for p in o.PropertiesList if any(k in p.lower() for k in ("stress", "von", "displacement", "values", "node"))]
        if props:
            print("    props:", props)
            for p in props:
                try:
                    v = getattr(o, p)
                    if isinstance(v, (list, tuple)) and len(v) > 0:
                        print("    ", p, "len", len(v), "max", max(v) if isinstance(v[0], (int, float)) else "n/a")
                    else:
                        print("    ", p, str(v)[:120])
                except Exception as e:
                    print("    ", p, "ERR", repr(e))
