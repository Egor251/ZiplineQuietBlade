# -*- coding: utf-8 -*-
import math
import sys

RHO = 1.225
R = 130.0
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


def chord(r):
    xs = [p[0] for p in CHORD]
    ys = [p[1] for p in CHORD]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[0] if r < xs[0] else ys[-1]


def calc(rpm=3000):
    w = 2 * math.pi * rpm / 60
    A = math.pi * (R / 1000) ** 2
    rs = [10 + i * 120 / 48 for i in range(49)]
    vi = 2.0
    for _ in range(50):
        T = Q = 0.0
        for r in rs:
            Ur = w * r / 1000
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(100 / (2 * math.pi * r)), math.radians(20))
            cl, cd = polar(beta - phi)
            q = 0.5 * RHO * Ur * Ur * chord(r) / 1000
            dr = 0.12 / 48
            T += 2 * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
            Q += 2 * q * (cl * math.sin(phi) + cd * math.cos(phi)) * (r / 1000) * dr
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO * A))
    return T, Q * w


for rpm in (1500, 2000, 2600, 3000, 3500, 4000):
    T, P = calc(rpm)
    print(rpm, "T=%.4f N (%.0f gf)  P=%.2f W" % (T, T / 9.80665 * 1000, P))
