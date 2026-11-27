# -*- coding: utf-8 -*-
"""Geometric scaling of v11: thrust vs diameter and RPM (BEMT, Re-independent polar)."""
import math

RHO = 1.225
CHORD = [(5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
         (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]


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


def chord_at(r, k):
    xs = [p[0] * k for p in CHORD]
    ys = [p[1] * k for p in CHORD]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[0] if r < xs[0] else ys[-1]


def calc(D_mm, rpm, pitch_mm=175.0):
    k = D_mm / 260.0
    R = D_mm / 2000.0
    w = 2 * math.pi * rpm / 60
    A = math.pi * R * R
    rs_mm = [(8 + i * 122 / 48) * k for i in range(49)]
    rs = [x / 1000.0 for x in rs_mm]
    dr = rs[1] - rs[0]
    vi = 1.0
    for _ in range(60):
        T = Q = 0.0
        for r, r_mm in zip(rs, rs_mm):
            Ur = w * r
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(pitch_mm * k / (2 * math.pi * r_mm)), math.radians(20))
            cl, cd = polar(beta - phi)
            q = 0.5 * RHO * Ur * Ur * chord_at(r_mm, k) / 1000.0
            T += 2 * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
            Q += 2 * q * (cl * math.sin(phi) + cd * math.cos(phi)) * r * dr
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-12) / (2 * RHO * A))
    return T, Q * w


print("=== same RPM 3000 ===")
for D in (260, 127, 76, 50):
    T, P = calc(D, 3000)
    print("D=%3d mm  T=%.5f N (%.2f gf)  P=%.4f W" % (D, T, T / 9.80665 * 1000, P))

print("\n=== D=50 mm, different RPM ===")
for rpm in (3000, 6000, 10000, 15000, 20000, 25000, 30000, 40000):
    T, P = calc(50, rpm)
    print("rpm=%6d  T=%.4f N (%.1f gf)  P=%.2f W" % (rpm, T, T / 9.80665 * 1000, P))

print("\n=== RPM needed for 20 gf ===")
need = 0.020 * 9.80665
for D in (260, 127, 76, 50):
    lo, hi = 1000, 200000
    for _ in range(40):
        mid = (lo + hi) / 2
        T, _ = calc(D, mid)
        if T < need:
            lo = mid
        else:
            hi = mid
    rpm = (lo + hi) / 2
    T, P = calc(D, rpm)
    print("D=%3d mm -> %7.0f rpm, P=%.2f W, tip speed=%.0f m/s" %
          (D, rpm, P, math.pi * (D / 1000) * rpm / 60))
