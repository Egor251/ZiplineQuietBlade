# -*- coding: utf-8 -*-
"""Colour-coded 3D preview of a propeller STL: blades / hub / counterweight,
four viewpoints in one contact sheet. Usage: python preview_color.py OUT.png STL..."""
import struct
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = sys.argv[1]
paths = sys.argv[2:]

COLORS = {
    "blade+": (0.20, 0.55, 0.95),   # blue
    "blade-": (0.15, 0.75, 0.45),   # green
    "base": (0.85, 0.55, 0.15),     # orange -- hub / knuckle
    "weight": (0.90, 0.20, 0.25),   # red -- counterweight
}
VIEWS = [("iso", 25, -60), ("top", 85, -90), ("side", 6, -90), ("under", -55, -60),
         ("iso_back", 25, 120), ("front", 6, 0)]


def load(path):
    d = open(path, "rb").read()
    n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d, dtype=np.uint8, offset=84, count=n * 50).reshape(n, 50)
    tri = np.frombuffer(a[:, 12:48].tobytes(), dtype="<f4").reshape(n, 3, 3).astype(float)
    return tri[::max(1, n // 26000)]


def classify(tri):
    c = tri.mean(axis=1)
    r = np.hypot(c[:, 0], c[:, 1])
    kind = np.full(len(c), "blade+", dtype=object)
    kind[c[:, 1] < 0] = "blade-"
    kind[r < 12] = "base"
    kind[(c[:, 0] < -5) & (r >= 6)] = "weight"
    return kind


fig, axes = plt.subplots(len(paths), len(VIEWS), figsize=(5 * len(VIEWS), 4.6 * len(paths)),
                         subplot_kw={"projection": "3d"})
axes = np.atleast_2d(axes)
for i, path in enumerate(paths):
    tri = load(path)
    kind = classify(tri)
    name = path.split("\\")[-1].replace("Zipline_QuietBlade_", "").replace(".stl", "")
    for j, (vname, elev, azim) in enumerate(VIEWS):
        ax = axes[i, j]
        coll = Poly3DCollection(tri, facecolors=np.array([COLORS[k] for k in kind]),
                                edgecolors="none", linewidths=0, shade=False)
        ax.add_collection3d(coll)
        lim = 125
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_zlim(-20, 45)
        ax.set_box_aspect((2, 2, 0.52))
        ax.view_init(elev, azim)
        ax.set_axis_off()
        ax.set_title("%s / %s" % (name, vname), fontsize=10)
plt.tight_layout()
plt.savefig(OUT, dpi=115)
print("saved", OUT, "models", len(paths))
