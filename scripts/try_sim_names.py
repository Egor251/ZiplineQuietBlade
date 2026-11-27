import os
import re
import sys
import traceback

BASE = r"C:\qb_run"
ROOT = r"D:\Programs\QBladeCE_2.0.9.7"
sys.path.insert(0, os.path.join(ROOT, "SIL_Interface"))
os.environ["PATH"] = ROOT + ";" + os.environ.get("PATH", "")
os.chdir(BASE)
from QBladeLibrary import QBladeLibrary

src = open(os.path.join(BASE, "v13_sim.sim"), encoding="utf-8").read()
candidates = ["v13_turbine", "Turbine", "v13_blade", "Rotor", "v13", "v13_drone", "Blade1", "Turbine1"]

for name in candidates:
    text = re.sub(r"(\n\s+v13_turbine\s+TURBNAME)", "\n    " + name + " TURBNAME", src)
    fp = os.path.join(BASE, "_try.sim")
    open(fp, "w", encoding="utf-8").write(text)
    q = None
    try:
        q = QBladeLibrary(os.path.join(ROOT, "QBladeCE_2.0.9.7.dll"))
        q.createInstance(1, 32)
        q.loadProject(os.path.join(BASE, "v13_done.qpr").encode())
        r = q.loadSimDefinition(fp.encode())
        c = q.initializeSimulation()
        ok = q.advanceTurbineSimulation()
        print("NAME", name, "load", r, "init", c, "adv", ok, flush=True)
        q.unload()
        if ok:
            print("SUCCESS with", name, flush=True)
            break
    except Exception as e:
        print("NAME", name, "ERR", type(e).__name__, str(e)[:120], flush=True)
        try:
            if q:
                q.unload()
        except Exception:
            pass
