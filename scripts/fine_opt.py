# -*- coding: utf-8 -*-
"""Small-step hill-climb around v12 at fixed mission RPM 3700."""
import math

RHO = 1.225
CHORD = [(5.5, 9.0), (8, 11.0), (10, 12.5), (13, 14.0), (18, 15.0),
         (25, 17.0), (45, 19.0), (90, 17.0), (118, 14.0), (126, 10.0), (130, 6.0)]
RPM = 3700


def polar(alpha, m):
    a0 = -math.radians(103 * m)
    ae = alpha - a0
    stall = math.radians(14)
    if abs(ae) <= stall:
        cl = 2 * math.pi * ae
        cd = 0.018 + 0.012 * cl * cl + 0.12 * m
    else:
        cl = 2 * math.pi * stall * math.sin(2 * ae) * 0.9
        cd = 0.035 + 0.9 * (abs(ae) - stall) + 0.12 * m
        cl = math.copysign(abs(cl), ae)
    return cl, cd


def chord(r, scale):
    xs = [p[0] for p in CHORD]
    ys = [p[1] * scale for p in CHORD]
    for i in range(len(xs) - 1):
        if xs[i] <= r <= xs[i + 1]:
            t = (r - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1 - t) + ys[i + 1] * t
    return ys[0] if r < xs[0] else ys[-1]


def calc(pitch, camber, scale, cap, rpm=RPM):
    w = 2 * math.pi * rpm / 60
    A = math.pi * 0.13 ** 2
    rs = [10 + i * 120 / 48 for i in range(49)]
    dr = 0.12 / 48
    vi = 2.0
    for _ in range(50):
        T = Q = 0.0
        for r in rs:
            Ur = w * r / 1000
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(pitch / (2 * math.pi * r)), math.radians(cap))
            cl, cd = polar(beta - phi, camber)
            q = 0.5 * RHO * Ur * Ur * chord(r, scale) / 1000
            T += 2 * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
            Q += 2 * q * (cl * math.sin(phi) + cd * math.cos(phi)) * (r / 1000) * dr
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO * A))
    return T, Q * w


res = []
for pitch in (185, 190, 195):
    for camber in (0.015, 0.020, 0.025):
        for scale in (0.98, 1.00, 1.02):
            for cap in (19, 20, 21):
                T, P = calc(pitch, camber, scale, cap)
                score = T - 0.015 * P
                res.append((score, pitch, camber, scale, cap, T, P))

res.sort(key=lambda x: -x[0])
bT, bP = calc(190, 0.02, 1.0, 20)
print("baseline v12: pitch190 camber0.02 scale1.00 cap20 -> T=%.4f P=%.2f" % (bT, bP))
for r in res[:12]:
    print("score %.4f | pitch %d camber %.3f scale %.2f cap %d | T %.4f N P %.2f W" %
          (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))
