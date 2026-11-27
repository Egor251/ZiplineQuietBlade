# -*- coding: utf-8 -*-
"""Prepare QBlade/XFOIL inputs for the v13 blade section."""
import math
import os
import subprocess

BASE = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\QBlade"
os.makedirs(BASE, exist_ok=True)
CAMBER = 0.025
TC = 0.196          # representative mid-span thickness ratio of v13
P = 0.4
N = 100


def naca_yt(x, tc):
    return 5 * tc * (0.2969 * math.sqrt(x) - 0.1260*x - 0.3516*x*x +
                     0.2843*x**3 - 0.1015*x**4)


def naca_yc(x):
    if x < P:
        return CAMBER / (P*P) * (2*P*x - x*x)
    return CAMBER / ((1-P)**2) * ((1-2*P) + 2*P*x - x*x)


def naca_dyc(x):
    if x < P:
        return 2*CAMBER/(P*P)*(P - x)
    return 2*CAMBER/((1-P)**2)*(P - x)


xs = [0.5*(1-math.cos(math.pi*i/N)) for i in range(N+1)]
upper, lower = [], []
for x in xs:
    yt = naca_yt(x, TC)
    yc = naca_yc(x)
    dy = naca_dyc(x)
    th = math.atan(dy)
    upper.append((x - yt*math.sin(th), yc + yt*math.cos(th)))
    lower.append((x + yt*math.sin(th), yc - yt*math.cos(th)))

afl = os.path.join(BASE, "v13_airfoil.dat")
with open(afl, "w", encoding="utf-8") as f:
    f.write("v13 section, camber 2.5%, t/c 19.6%\n")
    for x, y in upper[::-1] + lower[1:]:
        f.write("%.8f %.8f\n" % (x, y))
print("airfoil:", afl)

WORK = r"C:\qb_tmp"
os.makedirs(WORK, exist_ok=True)
import shutil
shutil.copy(afl, os.path.join(WORK, "v13.dat"))
cmd = "\n".join([
    "LOAD", "v13.dat", "",
    "OPER",
    "RE 60000",
    "MACH 0",
    "ITER 200",
    "ALFA -10 20 1",
    "SAVE", "v13_polar.txt",
    "QUIT", "",
])
xfoil = os.path.join(BASE, "XFoil.exe")
try:
    p = subprocess.run([xfoil], input=cmd, text=True, capture_output=True, timeout=120, cwd=WORK)
    print("xfoil rc:", p.returncode)
    print("xfoil tail:", p.stdout[-1200:])
except Exception as e:
    print("xfoil ERR:", repr(e))

plr_src = os.path.join(WORK, "v13_polar.txt")
plr = os.path.join(BASE, "v13_polar_xfoil.txt")
if os.path.exists(plr_src):
    shutil.copy(plr_src, plr)
print("polar exists:", os.path.exists(plr), os.path.getsize(plr) if os.path.exists(plr) else -1)
