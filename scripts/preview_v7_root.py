import struct

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.tri import Triangulation

STL = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\Zipline_QuietBlade_v7_rebuild.stl"
OUT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\v7_root_zoom.png"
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
tri = Triangulation(x, y, np.array(faces, dtype=int))
fig, ax = plt.subplots(figsize=(11, 9))
ax.tripcolor(tri, np.ones(len(x)), cmap="Blues", shading="flat", vmin=0, vmax=1.5)
ax.set_aspect("equal")
ax.set_xlim(-40, 50)
ax.set_ylim(-35, 35)
ax.grid(alpha=.25)
ax.set_title("v7 root zone (zoom)")
plt.savefig(OUT, dpi=140)
print("saved:", OUT)
