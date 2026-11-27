# -*- coding: utf-8 -*-
"""Redesigned blade sections: thin root, wider chord, fewer root stations."""
import copy
import math
import traceback

import win32com.client as wc

SRC = "C:/Users/Egor/Documents/Default Project/Zipline_QuietBlade/scripts/build_v7.py"
if "build_knuckle" not in globals():
    exec(compile(open(SRC, encoding="utf-8").read(), "build_v7.py", "exec"), globals())


def build_paddle_shifted(cd, prm, dy):
    yz = cd.WorkPlanes.Item(1)
    profiles = []
    zc = prm["paddle_z"]
    k = prm.get("paddle_k", 1.0)
    for (x, w, t) in prm["paddle"]:
        wp = cd.WorkPlanes.AddByPlaneAndOffset(yz, x * S)
        sk = cd.Sketches.Add(wp, False)
        pts = [(x, dy + 0.5 * w * k * math.cos(2 * math.pi * i / 36),
                zc + 0.5 * t * k * math.sin(2 * math.pi * i / 36)) for i in range(36)]
        closed_spline(sk, pts)
        profiles.append(sk.Profiles.AddForSolid())
    coll = app.TransientObjects.CreateObjectCollection()
    for p in profiles:
        coll.Add(p)
    cd.Features.LoftFeatures.Add(cd.Features.LoftFeatures.CreateLoftDefinition(coll, K_JOIN))


CHORD = [(5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
         (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]
THICK = [(5.5, 3.0), (8, 3.6), (10, 4.0), (13, 4.4), (18, 4.5),
         (25, 4.3), (45, 3.8), (90, 3.0), (118, 2.2), (126, 1.5), (130, 0.8)]
STATIONS = [10, 14, 18, 23, 28, 34, 42, 52, 64, 76, 88, 101, 112, 119, 124, 127.5, 130]


def iterate2(name, paddle_k, dy, save_path=None, chord=CHORD, thick=THICK, stations=STATIONS, pitch=100.0, camber=0.03, cap=20.0):
    prm = copy.deepcopy(PRM)
    prm["skirt"] = None
    prm["pitch"] = pitch
    prm["camber"] = camber
    prm["pitch_root_max"] = cap
    prm["chord_pts"] = chord
    prm["thick_pts"] = thick
    prm["stations"] = stations
    prm["paddle_k"] = paddle_k
    inv.create_part(name=name)
    d = wc.CastTo(inv.active_document(), "PartDocument")
    cd = d.ComponentDefinition
    build_knuckle(cd, prm)
    build_blade(cd, prm, -prm["az"], prm["z_low"])
    build_blade(cd, prm, prm["az"], prm["z_low"] + prm["z_step"])
    build_paddle_shifted(cd, prm, dy)
    build_mount(cd, prm)
    d.Update2(True)
    mats = d.Materials
    pl = None
    for i in range(1, mats.Count + 1):
        x = mats.Item(i)
        if x.Name == "PLA_1.24":
            pl = x
            break
    if pl is None:
        pl = mats.Add("PLA_1.24", 1.24)
    cd.Material = pl
    d.Update2(True)
    mp = cd.MassProperties
    cm = mp.CenterOfMass
    I = mp.XYZMomentsOfInertia()
    res = dict(name=name, mass=round(mp.Mass * 1000, 2),
               e=round(math.hypot(cm.X, cm.Y) * 10, 3),
               cx=round(cm.X * 10, 3), cy=round(cm.Y * 10, 3),
               Izz=round(I[2], 4), dyn=round(math.hypot(I[4], I[5]), 5),
               paddle=paddle_k, dy=dy)
    if save_path:
        d.SaveAs(save_path, False)
        print("SAVED", save_path)
    else:
        d.Close(True)
    return res


try:
    LAST10 = iterate2(*CAND10)
    print("ITER10", LAST10)
except Exception:
    LAST10 = {"error": traceback.format_exc()}
    print("ITER10 ERR", LAST10["error"])
