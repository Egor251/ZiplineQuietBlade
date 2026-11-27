# -*- coding: utf-8 -*-
"""One-candidate builder with mid-span chord scaling and Y-shifted paddle."""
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
        pts = []
        for i in range(36):
            a = 2 * math.pi * i / 36
            pts.append((x, dy + 0.5 * w * k * math.cos(a), zc + 0.5 * t * k * math.sin(a)))
        closed_spline(sk, pts)
        profiles.append(sk.Profiles.AddForSolid())
    coll = app.TransientObjects.CreateObjectCollection()
    for p in profiles:
        coll.Add(p)
    cd.Features.LoftFeatures.Add(cd.Features.LoftFeatures.CreateLoftDefinition(coll, K_JOIN))


def iterate(name, pitch, mid_scale, paddle_k, dy, save_path=None):
    prm = copy.deepcopy(PRM)
    prm["skirt"] = None
    prm["pitch_root_max"] = pitch
    prm["chord_pts"] = [(r, round(c * (mid_scale if r >= 25 else 1.0), 2))
                        for r, c in prm["chord_pts"]]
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
    res = dict(name=name, pitch=pitch, mid=mid_scale, paddle=paddle_k, dy=dy,
               mass=round(mp.Mass * 1000, 2), e=round(math.hypot(cm.X, cm.Y) * 10, 3),
               cx=round(cm.X * 10, 3), cy=round(cm.Y * 10, 3),
               Izz=round(I[2], 4), dyn=round(math.hypot(I[4], I[5]), 5))
    if "thrust" in globals():
        res["T3000"] = round(thrust(prm), 3)
    if save_path:
        d.SaveAs(save_path, False)
        print("SAVED", save_path)
    else:
        d.Close(True)
    return res


try:
    res = iterate(*CAND)
    print("ITER", res)
except Exception:
    print("ITER ERR", traceback.format_exc())
