# -*- coding: utf-8 -*-
"""Parameter sweep of the Y prop: thrust / balance / blade-root stress.

Fast offline mesh from proto.py is used for the sweep; the winning set is then
rebuilt in Inventor and verified with exact B-rep mass properties.
"""
import copy
import math
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SCRIPTS = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\scripts"
sys.path.insert(0, SCRIPTS)
import proto  # noqa: E402

RHO_AIR = 1.225
RHO_PLA = 1.24e-3          # g/mm^3
RPM_TEST = 3000
B = 2
R_TIP = 130.0

W2 = np.full((4, 4), 1.0 / 20.0)
np.fill_diagonal(W2, 1.0 / 10.0)


def mass_props(mesh):
    V = np.array(mesh.v, dtype=float)
    F = np.array(mesh.t, dtype=int)
    p0, p1, p2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vt = np.einsum("ij,ij->i", p0, np.cross(p1, p2)) / 6.0
    four = np.concatenate([np.stack([p0, p1, p2], axis=1), np.zeros((len(F), 1, 3))], axis=1)
    vol = abs(vt.sum())
    c = (vt[:, None] / 4.0 * four.sum(axis=1)).sum(axis=0) / vol
    S = np.einsum("ij,nic,njd->ncd", W2, four, four)
    J = np.einsum("n,ncd->cd", vt, S) - vol * np.outer(c, c)
    return vol, c, J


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


def thrust_at_rpm(rpm, prm):
    w = 2 * math.pi * rpm / 60.0
    A = math.pi * (R_TIP / 1000.0) ** 2
    rs = np.linspace(8, R_TIP, 48)
    dr = (rs[1] - rs[0]) / 1000.0
    vi = 2.0
    for _ in range(45):
        T = 0.0
        for r in rs:
            Ur = w * r / 1000.0
            phi = math.atan2(vi, Ur)
            beta = min(math.atan(prm["pitch"] / (2 * math.pi * r)),
                       math.radians(prm["pitch_root_max"]))
            cl, cd = polar(beta - phi)
            chord = proto.catmull(prm["chord_pts"], r) / 1000.0
            q = 0.5 * RHO_AIR * Ur * Ur * chord
            T += B * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
        vi = 0.5 * vi + 0.5 * math.sqrt(max(T, 1e-9) / (2 * RHO_AIR * A))
    return T


def root_stress_mpa(prm, rpm):
    # blade mass from section area (airfoil ~0.68 * chord * thickness)
    r = np.linspace(8, 130, 120)
    c = np.array([proto.catmull(prm["chord_pts"], x) for x in r]) / 1000.0
    t = np.array([proto.catmull(prm["thick_pts"], x) for x in r]) / 1000.0
    area = 0.68 * c * t
    m_blade = RHO_PLA * 1e3 * np.trapezoid(area, r) / 1000.0  # kg
    rcm = np.trapezoid(area * r, r) / np.trapezoid(area, r) / 1000.0
    F = m_blade * rcm * (2 * math.pi * rpm / 60) ** 2
    a_root = area[0] * 1e6  # mm^2
    return F / a_root


results = []
for pitch in (30.0, 33.0, 36.0, 40.0):
    for chord_scale in (1.0, 1.15, 1.3):
        for paddle_k in (0.85, 0.95, 1.05, 1.15):
            prm = copy.deepcopy(proto.PRM)
            prm["pitch_root_max"] = pitch
            prm["chord_pts"] = [(r, round(c * chord_scale, 2)) for r, c in prm["chord_pts"]]
            prm["paddle_k"] = paddle_k
            m = proto.build_mesh(prm)
            vol, com, J = mass_props(m)
            e = math.hypot(com[0], com[1])
            mass_g = vol * RHO_PLA
            T = thrust_at_rpm(RPM_TEST, prm)
            sig = root_stress_mpa(prm, RPM_TEST)
            # objective: maximise thrust, penalise imbalance, mass, stress
            score = T * 100 - 25 * e - 3 * mass_g - 1.2 * max(0, sig - 12)
            results.append(dict(pitch=pitch, chord=chord_scale, paddle=paddle_k,
                                e=e, mass=mass_g, T=T, sig=sig, score=score,
                                Izz=J[0, 0] + J[1, 1]))

results.sort(key=lambda d: -d["score"])
print("top candidates:")
for d in results[:12]:
    print("pitch %.0f chord %.2f paddle %.2f | e %.3f mm mass %.1f g T %.3f N sig %.1f MPa score %.1f"
          % (d["pitch"], d["chord"], d["paddle"], d["e"], d["mass"], d["T"], d["sig"], d["score"]))

best = results[0]
print("\nBEST:", best)
with open(r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\optimization_result.txt", "w", encoding="utf-8") as f:
    f.write("pitch_root_max=%s\nchord_scale=%s\npaddle_k=%s\n" % (best["pitch"], best["chord"], best["paddle"]))
    f.write("e=%.3f mm mass=%.2f g T@3000=%.3f N root_stress=%.1f MPa\n" %
            (best["e"], best["mass"], best["T"], best["sig"]))
    f.write("\nall results (sorted):\n")
    for d in results:
        f.write("%.1f %.1f %.2f %.3f %.2f %.3f %.1f\n" %
                (d["score"], d["pitch"], d["chord"], d["e"], d["mass"], d["T"], d["sig"]))
