import ctypes
import os
import sys

ROOT = r"D:\Programs\QBladeCE_2.0.9.7"
sys.path.insert(0, os.path.join(ROOT, "SIL_Interface"))
os.environ["PATH"] = ROOT + ";" + os.environ.get("PATH", "")
from QBladeLibrary import QBladeLibrary

q = QBladeLibrary(os.path.join(ROOT, "QBladeCE_2.0.9.7.dll"))
q.createInstance(1, 32)
dll = ctypes.CDLL(os.path.join(ROOT, "QBladeCE_2.0.9.7.dll"))

fns = {
    "ImportMultiRePolarFile": [ctypes.c_char_p],
    "ImportQBladeFullBlade": [ctypes.c_char_p, ctypes.c_int],
    "ImportTurbineDefinition": [ctypes.c_char_p, ctypes.c_int],
    "ImportSimulationDefinition": [ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_bool, ctypes.c_bool, ctypes.c_bool],
}
for name, args in fns.items():
    try:
        f = getattr(dll, name)
        f.argtypes = args
        f.restype = ctypes.c_void_p
        print(name, "bound", flush=True)
    except Exception as e:
        print(name, "ERR", repr(e), flush=True)

try:
    r = dll.ImportMultiRePolarFile(b"C:\\qb_run\\v13_polar_360.plr")
    print("polar ptr:", r, flush=True)
except Exception as e:
    print("polar ERR", repr(e), flush=True)

try:
    r = dll.ImportQBladeFullBlade(b"C:\\qb_run\\v13_blade.bld", 0)
    print("blade ptr:", r, flush=True)
except Exception as e:
    print("blade ERR", repr(e), flush=True)

q.unload()
