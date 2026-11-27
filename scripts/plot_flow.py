import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\OF_case\postProcessing\sampleDict\500"
OUT = r"C:\Users\Egor\Documents\Default Project\Zipline_QuietBlade\cfd_flow.png"


def load(name):
    return np.loadtxt(os.path.join(BASE, name))


fig, axes = plt.subplots(2, 2, figsize=(13, 9))
ax = axes[0, 0]
d = load("wakeAxis_U.xy")
ax.plot(d[:, 0] - 0.145, d[:, 3], color="#1565c0", lw=2)
ax.axvline(0, color="gray", ls="--")
ax.set(xlabel="z, m", ylabel="Uz, m/s", title="Axial velocity along rotor axis")
ax.grid(alpha=.3)

ax = axes[0, 1]
d = load("wakeAxis_k_p.xy")
ax.plot(d[:, 0] - 0.145, d[:, 1], color="#c62828", lw=2)
ax.axvline(0, color="gray", ls="--")
ax.set(xlabel="z, m", ylabel="p, Pa", title="Pressure along rotor axis")
ax.grid(alpha=.3)

ax = axes[1, 0]
for f, lab, col in (("radialAbove_U.xy", "z=+0.03 m", "#2e7d32"),
                    ("radialBelow_U.xy", "z=-0.05 m", "#ef6c00")):
    d = load(f)
    ax.plot(d[:, 0] - 0.3, d[:, 3], label=lab, color=col, lw=2)
ax.axvline(0, color="gray", ls="--")
ax.set(xlabel="x, m", ylabel="Uz, m/s", title="Radial distribution of axial velocity")
ax.legend(); ax.grid(alpha=.3)

ax = axes[1, 1]
for f, lab, col in (("radialAbove_k_p.xy", "z=+0.03 m", "#2e7d32"),
                    ("radialBelow_k_p.xy", "z=-0.05 m", "#ef6c00")):
    d = load(f)
    ax.plot(d[:, 0] - 0.3, d[:, 1], label=lab, color=col, lw=2)
ax.axvline(0, color="gray", ls="--")
ax.set(xlabel="x, m", ylabel="p, Pa", title="Radial pressure distribution")
ax.legend(); ax.grid(alpha=.3)

plt.tight_layout()
plt.savefig(OUT, dpi=130)
print("saved", OUT)
