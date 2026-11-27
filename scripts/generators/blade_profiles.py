import numpy as np, struct, glob, os, math

D = r"C:\Users\Egor\AppData\Local\Temp\opencode\facets"


def load(p):
    with open(p, 'rb') as f:
        nv, nt = struct.unpack('<ii', f.read(8))
        coords = np.frombuffer(f.read(4*3*nv), dtype='<f4').reshape(nv, 3).astype(np.float64)
        idx = np.frombuffer(f.read(4*3*nt), dtype='<i4').reshape(nt, 3).astype(np.int64) - 1
    return coords, idx


bodies = {}
for p in sorted(glob.glob(os.path.join(D, "b*.bin"))):
    bodies[int(os.path.basename(p)[1:3])] = load(p)


def props(coords, idx):
    v = coords[idx]
    a, b, c = v[:, 0], v[:, 1], v[:, 2]
    V6 = np.einsum('ij,ij->i', a, np.cross(b, c))
    V = V6.sum()/6.0
    Ssum = a+b+c
    Q = np.einsum('nki,nkj->nij', v, v)
    SS = Ssum[:, :, None]*Ssum[:, None, :]
    M2 = (V6/6.0)[:, None, None]*(0.1*Q + 0.05*(SS-Q))
    M2s = M2.sum(0)
    IO = np.eye(3)*np.trace(M2s)-M2s
    C = ((V6/6.0)[:, None]*Ssum/4).sum(0)/V
    IC = IO - V*((C@C)*np.eye(3)-np.outer(C, C))
    return V, C, IC


P = {k: props(*bodies[k]) for k in bodies}
A = [2, 4, 6, 8, 10]
VA = sum(P[k][0] for k in A)
CA = sum(P[k][0]*P[k][1] for k in A)/VA
IA = np.zeros((3, 3))
for k in A:
    V, C, IC = P[k]
    d = C-CA
    IA += IC + V*((d@d)*np.eye(3)-np.outer(d, d))
F = 1e-3  # cm^5 (rho=1 g/cm3) -> kg cm2
print("=== PROP A: tensors (kg cm2, rho=1) ===")
print("about COM: diag (%.6f, %.6f, %.6f)  off/P (%.6f, %.6f, %.6f)" % (
    IA[0, 0]*F, IA[1, 1]*F, IA[2, 2]*F, IA[0, 1]*F, IA[0, 2]*F, IA[1, 2]*F))
print("(Inventor semantics check: Pxz/Pyz here are PRODUCTS about COM)")
ax = 0.0
e_mm = math.hypot(CA[0], CA[1])*10
print("COM=(%.2f, %.2f, %.2f) mm ; axis (0,0) ; e=%.2f mm" % (CA[0]*10, CA[1]*10, CA[2]*10, e_mm))
Izz_axis = IA[2, 2] + VA*(CA[0]**2+CA[1]**2)
print("Izz about axis: %.6f kg cm2 (rho=1)" % (Izz_axis*F))

# ---- blade radial profiles about axis (0,0) ----
print("\n=== radial profiles (axis 0,0) ===")
for k, name in ((2, 'bladeA_low(-Y,z1)'), (4, 'bladeA_high(+Y,z2)'), (10, 'paddle/wide')):
    co, idx = bodies[k]
    v = co[idx]
    n = np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0])
    Aa = 0.5*np.linalg.norm(n, axis=1)
    nn = n/np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-12)
    cent = v.mean(axis=1)
    r = np.hypot(cent[:, 0], cent[:, 1])
    phi = np.arctan2(cent[:, 1], cent[:, 0])
    print("--- %s  area=%.1f cm2  r=[%.1f..%.1f] mm  phi=[%.1f..%.1f] deg" % (
        name, Aa.sum(), r.min()*10, r.max()*10, np.degrees(phi.min()), np.degrees(phi.max())))
    dr = 0.5
    bins = np.arange(0, 14, dr)
    print("   r_mm  area_cm2  chord_mm  pitch_deg  meanZ_mm  phi_deg")
    for i in range(len(bins)-1):
        m = (r >= bins[i]) & (r < bins[i+1]) & (Aa > 1e-6)
        if m.sum() < 5:
            continue
        w = Aa[m]
        N = (nn[m]*w[:, None]).sum(0)
        N /= max(np.linalg.norm(N), 1e-12)
        ph = np.average(phi[m], weights=w)
        rt = np.array([math.cos(ph), math.sin(ph), 0.0])
        tt = np.array([-math.sin(ph), math.cos(ph), 0.0])
        nt = abs(N@tt); nz = abs(N[2])
        beta = math.degrees(math.atan2(nt, nz))
        chord = w.sum()/dr*10.0
        zz = np.average(cent[m, 2], weights=w)*10
        print("   %5.1f  %7.2f  %7.1f  %8.1f  %7.1f  %6.1f" % (
            (bins[i]+bins[i+1])/2*10, w.sum(), chord, beta, zz, math.degrees(ph)))
