# -*- coding: utf-8 -*-
"""1D blade strength check for v13: centrifugal + thrust bending."""
import math
import sys

sys.path.insert(0, r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\scripts")
import proto

RHO = 1.24e-3       # g/mm^3 PLA
CHORD = [(r, c * 1.02) for r, c in [
    (5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
    (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]]
THICK = [(5.5, 3.0), (8, 3.6), (10, 4.0), (13, 4.4), (18, 4.5),
         (25, 4.3), (45, 3.8), (90, 3.0), (118, 2.2), (126, 1.5), (130, 0.8)]
rs = [10 + i * 120 / 400 for i in range(401)]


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


area = [0.685 * interp(CHORD, r) * interp(THICK, r) for r in rs]
mass_blade = RHO * sum(area) * (rs[1] - rs[0])
rcm = sum(a * r for a, r in zip(area, rs)) / sum(area)
c0, t0 = interp(CHORD, rs[0]), interp(THICK, rs[0])
A0 = 0.685 * c0 * t0
I0 = c0 * t0 ** 3 / 12.0

print("root chord %.2f mm, thickness %.2f mm, area %.2f mm2, I %.2f mm4" % (c0, t0, A0, I0))
print("one blade: mass %.2f g, centroid r %.1f mm" % (mass_blade, rcm))

for label, rpm, T_per_prop in (("hover", 3700, 2.56), ("T/W=2", 5120, 4.90)):
    w = 2 * math.pi * rpm / 60
    Fcf = (mass_blade / 1000) * (rcm / 1000) * w * w
    sig_cf = Fcf / (A0 * 1e-6) / 1e6
    T_blade = T_per_prop / 2
    M = T_blade * (0.7 * 130 / 1000)
    sig_b = M * (t0 / 2 / 1000) / (I0 * 1e-12) / 1e6
    sig_total = sig_cf + sig_b
    print("%s @%d rpm: Fcf=%.1f N  sigma_cf=%.1f MPa  sigma_bend=%.1f MPa  total=%.1f MPa" %
          (label, rpm, Fcf, sig_cf, sig_b, sig_total))
    print("   safety vs PLA 45 MPa: %.2f ; vs FDM layer 22 MPa: %.2f" %
          (45 / sig_total, 22 / sig_total))
