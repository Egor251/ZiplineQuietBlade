# -*- coding: utf-8 -*-
"""Offline mesher + renderer for the Y prop (no Inventor).
Builds the same analytic geometry the Inventor generator builds:
  * central "puck"  : revolve of a profile, but with a per-azimuth bulge (trefoil)
  * blades          : loft between sections (NACA-ish, helix pitch, dihedral)
  * counterweight   : loft between ellipse sections
Renders shaded PNG so the root transition can be judged before touching CAD.
"""
import numpy as np, struct, math, sys
from math import sin, cos, tan, atan, pi, sqrt, radians, degrees
from PIL import Image, ImageDraw

# ------------------------------------------------------------------ params
PRM = dict(
    az=27.0,              # blade azimuth (deg)
    z_low=6.5, z_step=9.0,
    dihedral=2.0,
    pitch=100.0, pitch_root_max=30.0,
    camber=0.030, te=0.30,
    chord_pts=[(5.5, 7.0), (8, 8.4), (10, 9.4), (13, 10.3), (18, 11.2),
               (25, 12.3), (45, 13.6), (90, 12.0), (118, 10.8), (126, 9.0), (130, 6.0)],
    thick_pts=[(5.5, 6.0), (8, 5.0), (10, 4.4), (13, 3.85), (18, 3.4),
               (25, 3.05), (45, 2.9), (90, 2.2), (118, 1.6), (126, 1.2), (130, 0.8)],
    # central puck: revolve profile (r,z) - barrel/dome
    hub=[(4.0, 5.0), (8.6, 5.0), (9.6, 5.4), (10.4, 7.0), (10.8, 9.5),
         (10.8, 13.0), (10.4, 15.5), (9.4, 17.0), (8.2, 17.9), (4.0, 17.9)],
    bulge=1.9,            # extra radius near the leg azimuths
    bulge_sigma=26.0,     # deg
    paddle=[(-9, 8.4, 6.4), (-14, 9.2, 6.2), (-20, 9.8, 5.0), (-28, 10.4, 5.2),
            (-36, 11.4, 6.2), (-44, 15.2, 8.8), (-52, 19.6, 11.0), (-60, 21.7, 12.0),
            (-66, 20.0, 11.0), (-71, 16.0, 8.4), (-74, 10.0, 4.8), (-76.5, 3.5, 1.6)],
    paddle_z=12.0, paddle_k=0.937,
    stations=[8.0, 10.5, 13.5, 17.0, 21.0, 26.0, 32.0, 40.0, 50.0,
              62.0, 75.0, 88.0, 101.0, 112.0, 119.0, 124.0, 127.5, 130.0],
)


def catmull(pts, x):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
            m0 = (ys[i + 1] - ys[i - 1]) / (xs[i + 1] - xs[i - 1]) if i > 0 else (ys[1] - ys[0]) / (xs[1] - xs[0])
            m1 = (ys[i + 2] - ys[i]) / (xs[i + 2] - xs[i]) if i + 2 < len(xs) else (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
            return ((2*t**3-3*t**2+1)*ys[i] + (t**3-2*t**2+t)*h*m0 +
                    (-2*t**3+3*t**2)*ys[i+1] + (t**3-t**2)*h*m1)
    return ys[-1]


def naca_yt(xi, tc, te_mm, chord):
    y = 5.0*tc*(0.2969*sqrt(xi) - 0.1260*xi - 0.3516*xi**2 + 0.2843*xi**3 - 0.1015*xi**4)
    return y + 0.5*(te_mm/chord)*xi


def naca_yc(xi, m, p=0.4):
    if xi < p: return m/(p*p)*(2*p*xi - xi*xi)
    return m/((1-p)**2)*((1-2*p) + 2*p*xi - xi*xi)


def blade_section(r, prm, a, tdir, z_low):
    beta = atan(prm['pitch']/(2*pi*r))
    if degrees(beta) > prm['pitch_root_max']:
        beta = radians(prm['pitch_root_max'])
    chord = catmull(prm['chord_pts'], r)
    thick = catmull(prm['thick_pts'], r)
    zc = z_low + tan(radians(prm['dihedral']))*(r - 20.0)
    u = (tdir[0]*cos(beta), tdir[1]*cos(beta), -sin(beta))
    w = (a[1]*u[2]-a[2]*u[1], a[2]*u[0]-a[0]*u[2], a[0]*u[1]-a[1]*u[0])
    c = (a[0]*r, a[1]*r, zc)
    tc = thick/chord
    N = 16
    xs = [0.5*(1 - cos(pi*i/N)) for i in range(N+1)]
    up, lo = [], []
    for xi in xs:
        xc = max(xi, 1e-4)
        yt = naca_yt(xc, tc, prm['te'], chord)*chord
        yc = naca_yc(xc, prm['camber'])*chord
        b = (c[0] + u[0]*chord*(xi-0.5), c[1] + u[1]*chord*(xi-0.5), c[2] + u[2]*chord*(xi-0.5))
        up.append((b[0] + w[0]*(-yc+yt), b[1] + w[1]*(-yc+yt), b[2] + w[2]*(-yc+yt)))
        lo.append((b[0] + w[0]*(-yc-yt), b[1] + w[1]*(-yc-yt), b[2] + w[2]*(-yc-yt)))
    return list(reversed(up)) + lo[1:-1]


# ------------------------------------------------------------------ meshing
class Mesh:
    def __init__(self):
        self.v = []
        self.t = []

    def add(self, pts):
        i0 = len(self.v)
        self.v.extend(pts)
        return i0

    def quad(self, a, b, c, d):
        self.t.append((a, b, c)); self.t.append((a, c, d))

    def loft(self, rings, closed_rings=True, caps=False, cap_start=None, cap_end=None):
        idx = [self.add(r) for r in rings]
        n = len(rings[0])
        for k in range(len(rings) - 1):
            i0, i1 = idx[k], idx[k + 1]
            m = n if closed_rings else n - 1
            for i in range(m):
                j = (i + 1) % n
                self.quad(i0 + i, i0 + j, i1 + j, i1 + i)
        if caps:
            self.cap(idx[0], rings[0], reverse=(cap_start is not None))
            self.cap(idx[-1], rings[-1], reverse=(cap_end is not None))
        return idx

    def cap(self, i0, ring, reverse=False):
        # fan around the centroid
        cx = sum(p[0] for p in ring)/len(ring)
        cy = sum(p[1] for p in ring)/len(ring)
        cz = sum(p[2] for p in ring)/len(ring)
        ci = self.add([(cx, cy, cz)])
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            if reverse:
                self.t.append((ci, i0 + j, i0 + i))
            else:
                self.t.append((ci, i0 + i, i0 + j))


def hub_rings(prm, n_az=120):
    """Revolve profile with per-azimuth bulge towards the 3 legs."""
    prof = prm['hub']
    legs = [radians(-prm['az']), radians(prm['az']), radians(180.0)]
    sig = radians(prm['bulge_sigma'])
    rings = []
    for (r, z) in prof:
        w = 0.0
        if r > 6.0:   # bulge only on the outer wall
            w = 1.0
        ring = []
        for k in range(n_az):
            phi = 2*pi*k/n_az
            b = 0.0
            for L in legs:
                d = (phi - L + pi) % (2*pi) - pi
                b += math.exp(-(d/sig)**2)
            rr = r + prm['bulge']*min(b, 1.0)*w
            ring.append((rr*cos(phi), rr*sin(phi), z))
        rings.append(ring)
    return rings


def build_mesh(prm):
    m = Mesh()
    # central puck (revolved profile with bulge)
    rings = hub_rings(prm)
    # bottom cap and top cap: the profile starts/ends at r=4 (bore) -> close with annulus? keep simple: close flat
    idx = [m.add(r) for r in rings]
    n = len(rings[0])
    for k in range(len(rings) - 1):
        i0, i1 = idx[k], idx[k+1]
        for i in range(n):
            j = (i + 1) % n
            m.quad(i0+i, i0+j, i1+j, i1+i)
    # end caps: connect inner circle (r=4) instead of centroid
    for k, rev in ((0, True), (-1, False)):
        rc = []
        for i in range(n):
            x, y, z = rings[k][i]
            rr = math.hypot(x, y)
            s = 4.0/rr if rr > 1e-9 else 0.0
            rc.append((x*s, y*s, z))
        ic = m.add(rc)
        i0 = idx[k]
        for i in range(n):
            j = (i + 1) % n
            if rev:
                m.t.append((i0+i, ic+i, ic+j)); m.t.append((i0+i, ic+j, i0+j))
            else:
                m.t.append((i0+i, i0+j, ic+j)); m.t.append((i0+i, ic+j, ic+i))
    # blades (+ optional flared "skirt" that fills the root junction like a fillet)
    for az_deg, z_low in ((-prm['az'], prm['z_low']), (prm['az'], prm['z_low'] + prm['z_step'])):
        a = (cos(radians(az_deg)), sin(radians(az_deg)), 0.0)
        tdir = (-a[1], a[0], 0.0)
        secs = [blade_section(r, prm, a, tdir, z_low) for r in prm['stations']]
        m.loft(secs, closed_rings=True, caps=True)
        if prm.get('skirt'):
            sk = []
            for (r, fc, ft) in prm['skirt']:
                c = (a[0]*r, a[1]*r, z_low + tan(radians(prm['dihedral']))*(r-20.0))
                ring = []
                N = 16
                xs = [0.5*(1-cos(pi*i/N)) for i in range(N+1)]
                chord = catmull(prm['chord_pts'], max(r, 10.0))*fc
                thick = catmull(prm['thick_pts'], max(r, 10.0))*ft
                beta = atan(prm['pitch']/(2*pi*r))
                if degrees(beta) > prm['pitch_root_max']:
                    beta = radians(prm['pitch_root_max'])
                u = (tdir[0]*cos(beta), tdir[1]*cos(beta), -sin(beta))
                w = (a[1]*u[2]-a[2]*u[1], a[2]*u[0]-a[0]*u[2], a[0]*u[1]-a[1]*u[0])
                up, lo = [], []
                tc = thick/chord
                for xi in xs:
                    xc = max(xi, 1e-4)
                    yt = naca_yt(xc, tc, prm['te'], chord)*chord
                    yc = naca_yc(xc, prm['camber'])*chord
                    b = (c[0]+u[0]*chord*(xi-0.5), c[1]+u[1]*chord*(xi-0.5), c[2]+u[2]*chord*(xi-0.5))
                    up.append((b[0]+w[0]*(-yc+yt), b[1]+w[1]*(-yc+yt), b[2]+w[2]*(-yc+yt)))
                    lo.append((b[0]+w[0]*(-yc-yt), b[1]+w[1]*(-yc-yt), b[2]+w[2]*(-yc-yt)))
                ring = list(reversed(up)) + lo[1:-1]
                sk.append(ring)
            m.loft(sk, closed_rings=True, caps=True)
    # counterweight
    zc = prm['paddle_z']; k = prm['paddle_k']
    secs = []
    for (x, w, t) in prm['paddle']:
        ring = []
        for i in range(36):
            ang = 2*pi*i/36
            ring.append((x, 0.5*w*k*cos(ang), zc + 0.5*t*k*sin(ang)))
        secs.append(ring)
    m.loft(secs, closed_rings=True, caps=True)
    return m


# ------------------------------------------------------------------ render
def render(mesh, path, R, size=(1500, 1000), light=(-0.35, -0.5, 0.78), color=(196, 199, 206),
           center=None, zoom=1.0):
    V = np.array(mesh.v); T = V[np.array(mesh.t)]
    Nn = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
    ln = np.linalg.norm(Nn, axis=1); ln[ln < 1e-12] = 1e-12
    W, H = size[0]*2, size[1]*2
    P = T @ R.T
    xs, ys, zs = P[:, :, 0], P[:, :, 1], P[:, :, 2]
    if center is None:
        cx, cy = (xs.min()+xs.max())/2, (ys.min()+ys.max())/2
    else:
        cx, cy = center
    span = max(xs.max()-xs.min(), ys.max()-ys.min())/zoom
    scale = min(W*0.92/span, H*0.92/span)
    px = (xs - cx)*scale + W/2
    py = -(ys - cy)*scale + H/2
    order = np.argsort(zs.mean(1))
    L = np.array(light, float); L /= np.linalg.norm(L)
    Lr = R @ L
    lam = np.clip(np.abs((Nn/ln[:, None]) @ Lr), 0, 1)
    shade = 0.22 + 0.78*lam
    img = Image.new('RGB', (W, H), (26, 29, 36))
    d = ImageDraw.Draw(img)
    for i in order:
        c = tuple(int(np.clip(v*shade[i], 0, 255)) for v in color)
        d.polygon([(px[i, 0], py[i, 0]), (px[i, 1], py[i, 1]), (px[i, 2], py[i, 2])], fill=c)
    img = img.resize(size, Image.LANCZOS)
    img.save(path)
    print("saved", path, "tris", len(mesh.t))


def rot(ax, ay, az):
    cx, sx = cos(ax), sin(ax); cy, sy = cos(ay), sin(ay); cz, sz = cos(az), sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\Egor\Documents\Default Project\y_proto"
    m = build_mesh(PRM)
    render(m, out + "_iso.png", rot(radians(-62), 0, radians(-30)))
    render(m, out + "_hub.png", rot(radians(-58), 0, radians(-38)), zoom=3.4,
           center=(0, 0))
    render(m, out + "_top.png", rot(0, 0, 0))
