import ObjectsFem

names = [x for x in dir(ObjectsFem) if x.startswith("make")]
print("count:", len(names))
for n in names:
    if any(k in n.lower() for k in ("mesh", "ccx", "calculix", "solver", "result", "material", "constraint")):
        print(n)
