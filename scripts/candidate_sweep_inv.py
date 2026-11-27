# -*- coding: utf-8 -*-
"""Runs inside Inventor execute_python: builds candidates, reads exact mass props."""
import copy
import math
import traceback

import win32com.client as wc

SRC = "C:/Users/Egor/Documents/Default Project/Zipline_QuietBlade/scripts/build_v7.py"
exec(compile(open(SRC, encoding="utf-8").read(), "build_v7.py", "exec"), globals())

RHO_AIR = 1.225
RPM = 3000
B = 2
R_TIP = 130.0


def polar(alpha):
    stall = math.radians(12.0)
    if abs(alpha) <= stall:
        cl = 2 * math.pi * alpha
        cd = 0.018 + 0.012 * cl * cl
    else:
        cl = 2 * math.pi * stall * math.sin(2 * alpha) * 0.9
        cd = 0.035 + 0.9 * (abs(alpha) - stall)
        cl = math.copysign(abs(cl), alpha)
    return cl, cd


def thrust(prm, rpm=RPM):
    w = 2 * math.pi * rpm / 60.0
    A = math.pi * (R_TIP / 1000.0) ** 2
    rs = [8 + i * (122.0 / 48) for i in range(49)]
    vi = 2.0
    for _ in range(40):
        T = 0.0
        for r in rs:
            Ur = w * r / 1000.0
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(prm["pitch"] / (2 * math.pi * r)),
                       math.radians(prm["pitch_root_max"]))
            cl, cd = polar(beta - phi)
            chord = inv_chord(prm, r) / 1000.0
            q = 0.5 * RHO_AIR * Ur * Ur * chord
            T += B * q * (cl * math.cos(phi) - cd * math.sin(phi)) * (rs[1] - rs[0]) / 1000.0
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO_AIR * A))
    return T


def inv_chord(prm, r):
    pts = prm["chord_pts"]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if r <= xs[0]:
        return ys[0]
    if r >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[-1]


def probe(pitch, chord_scale, paddle_k, name):
    prm = copy.deepcopy(PRM)
    prm["pitch_root_max"] = pitch
    prm["chord_pts"] = [(r, round(c * chord_scale, 2)) for r, c in prm["chord_pts"]]
    prm["paddle_k"] = paddle_k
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
    res = dict(name=name, pitch=pitch, chord=chord_scale, paddle=paddle_k,
               mass=mp.Mass * 1000, e=math.hypot(cm.X, cm.Y) * 10,
               cx=cm.X * 10, cy=cm.Y * 10, Izz=I[2],
               T=thrust(prm))
    # close candidate without saving (except keep flag handled outside)
    return res, prm, docx


results = []
try:
    configs = [
        (40.0, 1.00, 0.937, "CAND_A"),
        (30.0, 1.15, 0.937, "CAND_B"),
        (30.0, 1.15, 0.85, "CAND_C"),
        (30.0, 1.30, 0.85, "CAND_D"),
    ]
    for pitch, cs, pk, name in configs:
        try:
            res, prm, docx = probe(pitch, cs, pk, name)
            results.append(res)
            print("RESULT", res)
            docx.Close(True)
        except Exception:
            print("CAND ERR", name, traceback.format_exc())
except Exception:
    print(traceback.format_exc())

print("SWEEP DONE", len(results))
