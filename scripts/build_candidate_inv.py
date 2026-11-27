# -*- coding: utf-8 -*-
"""Build ONE candidate in Inventor, report exact mass props + thrust, close it.
Caller sets CAND = (name, pitch_root_max, chord_scale, paddle_k).
"""
import copy
import math
import traceback

import win32com.client as wc

SRC = "C:/Users/Egor/Documents/Default Project/Zipline_QuietBlade/scripts/build_v7.py"
if "build_knuckle" not in globals():
    exec(compile(open(SRC, encoding="utf-8").read(), "build_v7.py", "exec"), globals())

name, pitch, cs, pk = CAND
try:
    prm = copy.deepcopy(PRM)
    prm["skirt"] = None
    prm["pitch_root_max"] = pitch
    prm["chord_pts"] = [(r, round(c * cs, 2)) for r, c in prm["chord_pts"]]
    prm["paddle_k"] = pk
    inv.create_part(name=name)
    docx = wc.CastTo(inv.active_document(), "PartDocument")
    cd = docx.ComponentDefinition
    build_knuckle(cd, prm)
    build_blade(cd, prm, -prm["az"], prm["z_low"])
    build_blade(cd, prm, prm["az"], prm["z_low"] + prm["z_step"])
    build_paddle(cd, prm)
    build_mount(cd, prm)
    docx.Update2(True)
    mp = cd.MassProperties
    cm = mp.CenterOfMass
    I = mp.XYZMomentsOfInertia()
    res = dict(name=name, pitch=pitch, chord=cs, paddle=pk,
               volume=round(mp.Volume, 3),
               mass_pla=round(mp.Volume * 1.24, 2),
               e=round(math.hypot(cm.X, cm.Y) * 10, 3),
               cx=round(cm.X * 10, 3), cy=round(cm.Y * 10, 3),
               Izz=round(I[2], 5),
               dyn=round(math.hypot(I[4], I[5]), 5))
    res["T3000"] = round(thrust(prm), 3) if "thrust" in globals() else None
    print("CANDIDATE", res)
    docx.Close(True)
except Exception:
    print("CAND ERR", traceback.format_exc())
