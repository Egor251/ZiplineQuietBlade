import struct

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

STL = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\Zipline_QuietBlade_v7_rebuild.stl"
OUT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\v7_rebuild_view.png"

data = open(STL, "rb").read()
n = struct.unpack("<I", data[80:84])[0]
step = max(1, n // 18000)
tris = []
for i in range(0, n, step):
    o = 84 + i * 50
    tris.append([struct.unpack("<3f", data[o + 12 + j * 12:o + 24 + j * 12]) for j in range(3)])

fig = plt.figure(figsize=(13, 7))
for k, (elev, azim, title) in enumerate([(32, -55, "v7 rebuild — iso"), (88, -90, "v7 rebuild — top")]):
    ax = fig.add_subplot(1, 2, k + 1, projection="3d")
    ax.add_collection3d(Poly3DCollection(tris, facecolors="#4c9be8", edgecolors="none", alpha=.95))
    ax.set_xlim(-130, 130)
    ax.set_ylim(-130, 130)
    ax.set_zlim(-5, 30)
    ax.set_box_aspect((260, 260, 70))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_title(title)
plt.tight_layout()
plt.savefig(OUT, dpi=120)
print("triangles:", n, "step:", step, "saved:", OUT)
