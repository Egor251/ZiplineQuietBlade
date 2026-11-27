import math
import struct
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.tri import Triangulation

STL = sys.argv[1]
OUT = sys.argv[2]

data = open(STL, "rb").read()
n = struct.unpack("<I", data[80:84])[0]
verts, faces, cache = [], [], {}
for i in range(n):
    o = 84 + i * 50
    tri = []
    for j in range(3):
        p = struct.unpack("<3f", data[o + 12 + j * 12:o + 24 + j * 12])
        key = (round(p[0], 3), round(p[1], 3))
        if key not in cache:
            cache[key] = len(verts)
            verts.append(key)
        tri.append(cache[key])
    faces.append(tri)
x = np.array([v[0] for v in verts])
y = np.array([v[1] for v in verts])
T = Triangulation(x, y, np.array(faces, dtype=int))
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
for ax, lim, title in [(axes[0], (-130, 130), "top"), (axes[1], (-40, 50), "root zoom")]:
    ax.tripcolor(T, np.ones(len(x)), cmap="Blues", shading="flat", vmin=0, vmax=1.5)
    ax.set_aspect("equal")
    ax.set_xlim(*lim)
    ax.set_ylim(-35, 35) if title == "root zoom" else ax.set_ylim(-130, 130)
    ax.grid(alpha=.2)
    ax.set_title(title)
plt.tight_layout()
plt.savefig(OUT, dpi=130)
print("saved:", OUT, "faces:", n)
