# -*- coding: utf-8 -*-
"""Generate QBlade ASCII inputs for the v13 blade (polar + blade definition)."""
import math
import os

BASE = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\QBlade"
os.makedirs(BASE, exist_ok=True)
CAMBER = 0.025
PITCH = 185.0
CAP = 19.0
CHORD = [(r, c * 1.02) for r, c in [
    (5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
    (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]]
STATIONS = [10, 14, 18, 23, 28, 34, 42, 52, 64, 76, 88, 101, 112, 119, 124, 127.5, 130]


def interp(pts, x):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[-1]


a0 = -math.radians(103 * CAMBER)
stall = math.radians(14)


def polar(alpha_deg):
    a = math.radians(alpha_deg)
    ae = a - a0
    if abs(ae) <= stall:
        cl = 2 * math.pi * ae
        cd = 0.018 + 0.012 * cl * cl + 0.12 * CAMBER
    else:
        cl = 2 * math.pi * stall * math.sin(2 * ae) * 0.9
        cd = 0.035 + 0.9 * (abs(ae) - stall) + 0.12 * CAMBER
        cl = math.copysign(abs(cl), ae)
    cm = -0.02 * cl
    return cl, cd, cm


# 360 polar with Viterna extrapolation beyond +-40 deg
plr = os.path.join(BASE, "v13_polar_360.txt")
with open(plr, "w", encoding="utf-8") as f:
    f.write("alpha_deg CL CD CM\n")
    for a in range(-180, 181):
        cl, cd, cm = polar(a)
        if abs(a) > 40:
            ar = math.radians(abs(a) - 40)
            cl_v = (2 * math.pi * math.radians(40) * math.sin(2 * math.radians(40))) * math.sin(2 * ar) * 0.6
            cd_v = 0.05 + 1.1 * (1 - math.cos(ar))
            s = math.copysign(1.0, a)
            cl = s * abs(cl_v)
            cd = max(cd, cd_v)
        f.write("%d %.6f %.6f %.6f\n" % (a, cl, cd, cm))
print("polar:", plr)

# blade definition (.bld)
bld = os.path.join(BASE, "v13_blade.bld")
with open(bld, "w", encoding="utf-8") as f:
    f.write("----------------------------------------QBlade Blade Definition File------------------------------------------------\n")
    f.write("Generated with : v13 parametric generator\nArchive Format: 310002\nTime : 12:00:00\nDate : 25.11.2026\n\n")
    f.write("----------------------------------------Object Name-----------------------------------------------------------------\n")
    f.write("v13_blade OBJECTNAME\n\n")
    f.write("----------------------------------------Parameters------------------------------------------------------------------\n")
    f.write("PROP ROTORTYPE\n")
    f.write("2 NUMBLADES\n\n")
    f.write("----------------------------------------Blade Data------------------------------------------------------------------\n")
    f.write("POS [m] CHORD [m] TWIST [deg] OFFSET_X [m] OFFSET_Y [m] TAXIS [-] POLAR_FILE\n")
    for r in STATIONS:
        beta = math.degrees(math.atan(PITCH / (2 * math.pi * r)))
        beta = min(beta, CAP)
        chord_m = interp(CHORD, r) / 1000.0
        f.write("%.4f %.5f %.3f 0.00000 0.00000 0.5000 v13_polar_360.plr\n" %
                (r / 1000.0, chord_m, beta))
print("blade:", bld)
