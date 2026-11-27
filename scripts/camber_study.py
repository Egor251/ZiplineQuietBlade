# -*- coding: utf-8 -*-
"""Effect of airfoil camber on v11 thrust (thin-airfoil zero-lift shift)."""
import math

RHO = 1.225
CHORD = [(5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
         (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]


def polar(alpha, m):
    a0 = -math.radians(103 * m)          # NACA zero-lift angle, approx
    ae = alpha - a0                       # effective angle from zero lift
    stall = math.radians(14)
    if abs(ae) <= stall:
        cl = 2 * math.pi * ae
        cd = 0.018 + 0.012 * cl * cl + 0.12 * m
    else:
        cl = 2 * math.pi * stall * math.sin(2 * ae) * 0.9
        cd = 0.035 + 0.9 * (abs(ae) - stall) + 0.12 * m
        cl = math.copysign(abs(cl), ae)
    return cl, cd


def chord(r):
    xs = [p[0] for p in CHORD]
    ys = [p[1] for p in CHORD]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[0] if r < xs[0] else ys[-1]


def calc(camber, rpm=3000, pitch=175.0):
    w = 2 * math.pi * rpm / 60
    R = 0.13
    A = math.pi * R * R
    rs = [10 + i * 120 / 48 for i in range(49)]
    dr = 0.12 / 48
    vi = 2.0
    for _ in range(60):
        T = Q = 0.0
        for r in rs:
            Ur = w * r / 1000
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(pitch / (2 * math.pi * r)), math.radians(20))
            cl, cd = polar(beta - phi, camber)
            q = 0.5 * RHO * Ur * Ur * chord(r) / 1000
            T += 2 * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
            Q += 2 * q * (cl * math.sin(phi) + cd * math.cos(phi)) * (r / 1000) * dr
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO * A))
    return T, Q * w


for m in (0.0, 0.02, 0.03, 0.05, 0.07, 0.09):
    T, P = calc(m)
    print("camber %.2f  T=%.4f N (%.1f гс)  P=%.2f Вт" % (m, T, T / 9.80665 * 1000, P))
