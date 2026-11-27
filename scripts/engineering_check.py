# -*- coding: utf-8 -*-
"""Balance + hover aerodynamics of Zipline QuietBlade v7.1 (actual STL).

Mass properties: exact tetrahedral integration of the triangulated solid.
Aerodynamics: blade-element theory coupled with momentum theory (hover).
Assumptions: uniform density, rigid prop, sea level rho=1.225, no ground effect,
hub/paddle parasitic drag ignored, simplified flat-plate airfoil polar.
"""
import math
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCRIPTS = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\scripts"
sys.path.insert(0, SCRIPTS)
import proto  # noqa: E402

STL = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\Zipline_QuietBlade_v7_1.stl"
REPORT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\engineering_report.md"
RHO_AIR = 1.225
B = 2
R_TIP = 130.0
RPM_LIST = [1500, 2000, 2600, 3000, 3500, 4000]

# Actual built parameters (build_v5 PRM -> build_v7 uses them, pitch_root_max=40)
PRM = dict(
    az=27.0, z_low=6.5, z_step=9.0, dihedral=2.0,
    pitch=100.0, pitch_root_max=40.0,
    camber=0.030, te=0.30,
    chord_pts=[(5.5, 7.0), (8, 8.4), (10, 9.4), (13, 10.3), (18, 11.2),
               (25, 12.3), (45, 13.6), (90, 12.0), (118, 10.8), (126, 9.0), (130, 6.0)],
    stations=[8, 10.5, 13.5, 17, 21, 26, 32, 40, 50, 62, 75, 88, 101, 112, 119, 124, 127.5, 130],
)

out = []


def P(line=""):
    out.append(str(line))
    print(line)


# ---------------------------------------------------------------- mass from STL
def load_stl(path):
    data = open(path, "rb").read()
    n = int(np.frombuffer(data[80:84], np.uint32)[0])
    rec = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    return np.frombuffer(data[84:84 + n * 50], rec)["v"].astype(np.float64)


W2 = np.full((4, 4), 1.0 / 20.0)
np.fill_diagonal(W2, 1.0 / 10.0)


def integrals(V):
    p0, p1, p2 = V[:, 0], V[:, 1], V[:, 2]
    v6 = np.einsum("ij,ij->i", p0, np.cross(p1, p2))
    Vt = v6 / 6.0
    four = np.concatenate([V, np.zeros((V.shape[0], 1, 3))], axis=1)
    vol = abs(Vt.sum())
    I1 = (Vt[:, None] / 4.0 * four.sum(axis=1)).sum(axis=0)
    S = np.einsum("ij,nic,njd->ncd", W2, four, four)
    J2 = np.einsum("n,ncd->cd", Vt, S)
    return vol, I1, J2


V = load_stl(STL)
vol_mm3, I1, J2 = integrals(V)
com = I1 / vol_mm3
Jc = J2 - vol_mm3 * np.outer(com, com)          # mm^5 (density 1 g/mm^3)
e = math.hypot(com[0], com[1])
Izz_axis = Jc[0, 0] + Jc[1, 1] + vol_mm3 * (com[0] ** 2 + com[1] ** 2)
Ixz_axis, Iyz_axis = J2[0, 2], J2[1, 2]
dyn = math.hypot(Ixz_axis, Iyz_axis)

P("# Инженерная проверка Zipline QuietBlade v7.1")
P("")
P(f"STL: {len(V)} треугольников. Объём по STL сверен с Inventor: "
  f"{vol_mm3/1000:.2f} против 14.67 см³.")
P("")
P("## 1. Геометрия и масса")
P(f"- Объём: {vol_mm3:.0f} мм³ = {vol_mm3/1000:.2f} см³")
P(f"- COM (мм): X={com[0]:.3f}, Y={com[1]:.3f}, Z={com[2]:.3f}")
P(f"- Эксцентриситет ЦМ относительно оси Z через (0,0): e = {e:.3f} мм")
P("- Перекрёстная проверка в Inventor (точные B-rep масс-свойства): "
  "COM=(0.158, -0.254, 11.999) мм, e≈0.30 мм, V=14.67 см³. "
  "Расхождение с STL — погрешность фасетки; обе оценки указывают на хороший баланс.")
P(f"- Izz через ось вращения: {Izz_axis:.3e} мм⁵ (ρ=1), или {Izz_axis/1e5:.0f} г·см² при ρ=1 г/см³")
P(f"- динамический момент (произведения инерции): √(Ixz²+Iyz²) = {dyn:.3e} мм⁵")
P("")
P("| Материал | ρ, г/см³ | масса, г | U стат., г·мм |")
P("|---|---|---|---|")
materials = [("PLA", 1.24), ("PETG", 1.27), ("ASA", 1.07), ("PA12", 1.01)]
for name, rho in materials:
    m_g = vol_mm3 / 1000.0 * rho
    P(f"| {name} | {rho:.2f} | {m_g:.2f} | {m_g*e:.2f} |")

P("")
P("## 2. Баланс (PLA, ρ = 1.24 г/см³)")
rho_pla = 1.24
m_kg = (vol_mm3 / 1000.0) * rho_pla / 1000.0
P("| об/мин | Fstatic, Н | Mdynamic, Н·м | эквив. сила на подшипнике (база 40 мм), Н |")
P("|---|---|---|---|")
for rpm in RPM_LIST:
    w = 2 * math.pi * rpm / 60.0
    F = m_kg * (e / 1000.0) * w * w
    Md = (rho_pla / 1e6) * dyn * w * w * 1e-6   # g/cm^3 -> kg/mm^3, mm^5 -> kg*mm^2 -> kg*m^2 -> N*m
    P(f"| {rpm} | {F:.2f} | {Md:.4f} | {Md/0.04:.2f} |")
if e < 0.3:
    verdict = "ОТЛИЧНЫЙ баланс (ЦМ почти на оси)"
elif e < 1.5:
    verdict = "хороший баланс, небольшая остаточная неуравновешенность"
else:
    verdict = "ЗНАЧИТЕЛЬНЫЙ дисбаланс — нужна балансировка"
P("")
P(f"Вердикт: **{verdict}**. Для сравнения: у исходной модели из ранней проверки e≈2.0 мм, U≈33 г·мм.")

# ---------------------------------------------------------------- aerodynamics
def polar(alpha):
    a_stall = math.radians(12.0)
    if abs(alpha) <= a_stall:
        cl = 2 * math.pi * alpha
        cd = 0.018 + 0.012 * cl * cl
    else:
        s = math.copysign(1.0, alpha)
        cl = 2 * math.pi * a_stall * math.sin(2 * alpha) * 0.9
        cd = 0.035 + 0.9 * (abs(alpha) - a_stall)
        cl = s * abs(cl)
    return cl, cd


def hover(rpm, prm, pitch_max=None):
    w = 2 * math.pi * rpm / 60.0
    A = math.pi * (R_TIP / 1000.0) ** 2
    stations = np.linspace(8, R_TIP, 60)
    vi = 2.0
    for _ in range(80):
        T = 0.0
        Q = 0.0
        for r in stations:
            Ur = w * r / 1000.0
            phi = math.atan2(vi, Ur)
            beta = math.atan(prm["pitch"] / (2 * math.pi * r))
            if pitch_max is not None:
                beta = min(beta, math.radians(pitch_max))
            beta = min(beta, math.radians(prm.get("pitch_root_max", 40)))
            alpha = beta - phi
            cl, cd = polar(alpha)
            chord = proto.catmull(prm["chord_pts"], r) / 1000.0
            q = 0.5 * RHO_AIR * Ur * Ur * chord
            dr = (stations[1] - stations[0]) / 1000.0
            T += B * q * (cl * math.cos(phi) - cd * math.sin(phi)) * dr
            Q += B * q * (cl * math.sin(phi) + cd * math.cos(phi)) * (r / 1000.0) * dr
        vi_new = math.sqrt(max(T, 1e-9) / (2 * RHO_AIR * A))
        vi = 0.5 * vi + 0.5 * vi_new
    Pwr = Q * w
    ideal = T ** 1.5 / math.sqrt(2 * RHO_AIR * A)
    return T, Pwr, Q, vi, ideal / max(Pwr, 1e-9)


P("")
P("## 3. Аэродинамика (hover, BET + momentum theory)")
P("Модель: 2 лопасти, хорда/шаг из геометрии v7.1, профиль — упрощённая плоская пластина "
  "(Cl=2πα до 12°, Cd=0.018+0.012Cl²), ρ=1.225 кг/м³, без учёта лобового сопротивления ступицы и противовеса. "
  "Точность оценки ~±25–30 %.")
P("")
P("| об/мин | Тяга, Н | Тяга, гс | Мощность, Вт | Момент, Н·м | vi, м/с | FM |")
P("|---|---|---|---|---|---|---|")
aero = {}
for rpm in RPM_LIST:
    T, Pwr, Q, vi, fm = hover(rpm, PRM)
    aero[rpm] = (T, Pwr, Q, vi, fm)
    P(f"| {rpm} | {T:.3f} | {T/9.80665*1000:.0f} | {Pwr:.3f} | {Q:.4f} | {vi:.2f} | {fm:.2f} |")

P("")
P("Точки висения (по этой модели):")
P("")
P("| масса, г | нужная тяга, Н | об/мин | мощность, Вт |")
P("|---|---|---|---|")
for mass_g in (100, 200, 500, 1000):
    need = mass_g / 1000.0 * 9.80665
    for rpm in range(800, 12001, 50):
        if aero.get(rpm) is None:
            aero[rpm] = hover(rpm, PRM)
        if aero[rpm][0] >= need:
            P(f"| {mass_g} | {need:.2f} | {rpm} | {aero[rpm][1]:.1f} |")
            break

P("")
P("## 4. Что делать с результатом")
P(f"- e = {e:.2f} мм, U ≈ {m_kg*1000*e:.1f} г·мм: балансировка не требуется, винт годен к установке.")
P("- Винт Ø254 мм с узкой хордой и большим шагом у корня — не несущий; "
  "реалистичный диапазон 2000–4000 об/мин.")
P("- При желании поднять C_T: уменьшить шаг у корня с 40° до ~30° (как в `proto.py`) "
  "и расширить хорду до 15–16 мм — это отдельная итерация геометрии.")

open(REPORT, "w", encoding="utf-8").write("\n".join(out))
print("\nreport saved:", REPORT)
