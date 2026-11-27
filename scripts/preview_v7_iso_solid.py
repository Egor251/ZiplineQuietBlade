import math
import struct

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.tri import Triangulation

STL = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\Zipline_QuietBlade_v7_rebuild.stl"
OUT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\v7_rebuild_iso_solid.png"

data = open(STL, "rb").read()
n = struct.unpack("<I", data[80:84])[0]
pts, faces, cache = [], [], {}
for i in range(n):
    o = 84 + i * 50
    tri = []
    for j in range(3):
        p = struct.unpack("<3f", data[o + 12 + j * 12:o + 24 + j * 12])
        key = p
        if key not in cache:
            cache[key] = len(pts)
            pts.append(p)
        tri.append(cache[key])
    faces.append(tri)

P = np.array(pts)
# isometric rotation
elev, azim = math.radians(30), math.radians(-55)
Rz = np.array([[math.cos(azim), -math.sin(azim), 0], [math.sin(azim), math.cos(azim), 0], [0, 0, 1]])
Rx = np.array([[1, 0, 0], [0, math.cos(elev), -math.sin(elev)], [0, math.sin(elev), math.cos(elev)]])
Q = P @ Rz.T @ Rx.T
x, y, z = Q[:, 0], Q[:, 1], Q[:, 2]
tri = Triangulation(x, y, np.array(faces, dtype=int))
depth = (tri.triangles.mean(axis=1) if False else np.array(faces, dtype=int))
shade = np.clip(0.35 + 0.65 * (z[np.array(faces)].mean(axis=1) + 15) / 45, 0.25, 1)
fig, ax = plt.subplots(figsize=(12, 8))
ax.tripcolor(tri, shade, cmap="Blues", shading="flat", vmin=0, vmax=1.2)
ax.set_aspect("equal")
ax.set_title("v7 rebuild — isometric (actual STL)")
ax.axis("off")
plt.savefig(OUT, dpi=130)
print("saved:", OUT)
