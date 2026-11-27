# -*- coding: utf-8 -*-
import math
import sys

sys.path.insert(0, r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\scripts")
import proto

RHO = 1.225
R = 130.0


def polar(a):
    s = math.radians(12)
    if abs(a) <= s:
        cl = 2 * math.pi * a
        cd = 0.018 + 0.012 * cl * cl
    else:
        cl = 2 * math.pi * s * math.sin(2 * a) * 0.9
        cd = 0.035 + 0.9 * (abs(a) - s)
        cl = math.copysign(abs(cl), a)
    return cl, cd


def chord(prm, r):
    xs = [p[0] for p in prm["chord_pts"]]
    ys = [p[1] for p in prm["chord_pts"]]
    if r <= xs[0]:
        return ys[0]
    if r >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[-1]


def thrust(prm, rpm=3000):
    w = 2 * math.pi * rpm / 60
    A = math.pi * (R / 1000) ** 2
    rs = [8 + i * 122 / 48 for i in range(49)]
    vi = 2.0
    for _ in range(50):
        T = 0.0
        for r in rs:
            Ur = w * r / 1000
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(prm["pitch"] / (2 * math.pi * r)),
                       math.radians(prm["pitch_root_max"]))
            cl, cd = polar(beta - phi)
            q = 0.5 * RHO * Ur * Ur * chord(prm, r) / 1000
            T += 2 * q * (cl * math.cos(phi) - cd * math.sin(phi)) * 0.122 / 48
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO * A))
    return T


def make(mode):
    prm = dict(proto.PRM)
    prm["pitch_root_max"] = 20.0
    if mode == "v8":
        prm["chord_pts"] = [(r, round(c * 1.08, 2)) for r, c in prm["chord_pts"]]
    else:
        prm["chord_pts"] = [(r, round(c * (1.10 if r >= 25 else 1.0), 2))
                            for r, c in prm["chord_pts"]]
    return prm


for name in ("v8", "v9"):
    p = make(name)
    T = thrust(p)
    print(name, "T@3000 = %.4f N (%.1f gf)" % (T, T / 9.80665 * 1000))
