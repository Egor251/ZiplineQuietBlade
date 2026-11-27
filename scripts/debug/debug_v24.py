# -*- coding: utf-8 -*-
import copy
import math
import sys
import traceback

import build_variant as bv

def log(*a):
    print(*a, flush=True)

try:
    log("connect ok")
    prm = copy.deepcopy(bv.PRM)
    log("doc create")
    doc = bv.create_part("DBG_V24")
    cd = doc.ComponentDefinition
    log("knuckle")
    bv.build_knuckle(cd, prm)
    log("blade1")
    bv.build_blade_smooth(cd, prm, -prm["az"], prm["z_low"], amp=0.34, r1=32.0)
    log("blade2")
    bv.build_blade_smooth(cd, prm, prm["az"], prm["z_low"] + prm["z_step"], amp=0.34, r1=32.0)
    log("paddle")
    prm["paddle_k"] = 0.90
    bv.build_paddle_shifted(cd, prm, 0.79)
    log("mount")
    bv.build_mount(cd, prm)
    log("update")
    doc.Update2(True)
    log("mass")
    mp = cd.MassProperties
    cm = mp.CenterOfMass
    log("RESULT", round(mp.Mass * 1000, 2), round(math.hypot(cm.X, cm.Y) * 10, 3))
except Exception:
    log("ERR", traceback.format_exc())
