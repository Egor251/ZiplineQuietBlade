import os
import sys
import traceback

os.chdir(r"C:\qb_run")

ROOT = r"D:\Programs\QBladeCE_2.0.9.7"
sys.path.insert(0, os.path.join(ROOT, "SIL_Interface"))
os.environ["PATH"] = ROOT + ";" + os.environ.get("PATH", "")
from QBladeLibrary import QBladeLibrary

try:
    qb = QBladeLibrary(os.path.join(ROOT, "QBladeCE_2.0.9.7.dll"))
    print("created lib")
    print("instance:", qb.createInstance(1, 32))
    print("load sim:", qb.loadSimDefinition(b"C:\\qb_run\\v13_sim.sim"))
    print("init:", qb.initializeSimulation())
    for i in range(2000):
        ok = qb.advanceTurbineSimulation()
        if not ok:
            print("sim failed at", i)
            break
    else:
        print("sim steps done")
    for name in (b"Rotational Speed [rpm]", b"Rotor Thrust [N]", b"Thrust [N]",
                 b"Torque [Nm]", b"Rotor Torque [Nm]", b"Time [s]", b"Power [W]"):
        try:
            print(name.decode(), qb.getCustomData_at_num(name, 0.5, 0))
        except Exception as e:
            print(name.decode(), "ERR", repr(e))
    op = (qb._QBladeLibrary__class__ if False else None)
    qb.storeProject(b"C:\\qb_run\\v13_done.qpr")
    qb.exportResults(0, b"C:\\qb_run", b"v13_results", b"")
    print("saved results")
    qb.unload()
except Exception:
    print(traceback.format_exc())
