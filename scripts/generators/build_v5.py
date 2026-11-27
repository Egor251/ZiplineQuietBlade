# -*- coding: utf-8 -*-
"""v5: same prop as v4 but with a properly rooted blade (deep, thick root)
and a real fillet where the blades meet the hub."""
import math
from math import sin, cos, tan, atan, pi, sqrt, radians, degrees

S = 0.1  # mm -> cm
K_JOIN, K_CUT = 20481, 20482
K_POS, K_NEG = 20993, 20994

PRM = dict(
    az=27.0,
    z_low=6.5,
    z_step=9.0,
    dihedral=2.0,
    pitch=100.0,
    pitch_root_max=40.0,
    camber=0.030,
    te=0.30,
    # r <= 10 is inside the hub: the root now reaches the bore wall (r=4)
    chord_pts=[(5.5, 7.0), (8, 8.4), (10, 9.4), (13, 10.3), (18, 11.2),
               (25, 12.3), (45, 13.6), (90, 12.0), (118, 10.8), (126, 9.0), (130, 6.0)],
    thick_pts=[(5.5, 6.0), (8, 5.0), (10, 4.4), (13, 3.85), (18, 3.4),
               (25, 3.05), (45, 2.9), (90, 2.2), (118, 1.6), (126, 1.2), (130, 0.8)],
    hub_r0=4.0, hub_r1=10.0, hub_z0=5.0, hub_z1=17.8,
    cbore_r=6.25, cbore_z1=7.5,
    bolt_r=8.0, bolt_d=3.2, n_bolt=3, bolt_z=17.8,
    # central knuckle: revolve profile (r, z) - barrel that tapers into a flat top pad
    hub=[(4.0, 5.0), (8.2, 5.0), (9.6, 5.6), (10.6, 7.4), (11.0, 9.8),
         (11.0, 12.6), (10.7, 14.8), (9.8, 16.6), (9.8, 17.8), (4.0, 17.8)],
    skirt=[(10.0, 2.20, 1.45), (13.0, 1.70, 1.35), (16.0, 1.35, 1.22),
           (19.5, 1.10, 1.10), (24.0, 0.98, 0.98)],
    paddle=[(-9, 8.4, 6.4), (-14, 9.2, 6.2), (-20, 9.8, 5.0), (-28, 10.4, 5.2),
            (-36, 11.4, 6.2), (-44, 15.2, 8.8), (-52, 19.6, 11.0), (-60, 21.7, 12.0),
            (-66, 20.0, 11.0), (-71, 16.0, 8.4), (-74, 10.0, 4.8), (-76.5, 3.5, 1.6)],
    paddle_z=12.0,
    paddle_k=0.937,
    # note: a station closer than ~8 mm to the axis makes the loft fail (sections collide)
    stations=[8.0, 10.5, 13.5, 17.0, 21.0, 26.0, 32.0, 40.0, 50.0,
              62.0, 75.0, 88.0, 101.0, 112.0, 119.0, 124.0, 127.5, 130.0],
)


# ---------------------------------------------------------------- helpers
def dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def P3(x, y, z):
    return tg.CreatePoint(x*S, y*S, z*S)


def UV(x, y, z):
    return tg.CreateUnitVector(x, y, z)


def catmull(pts, x):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs)-1):
        if xs[i] <= x <= xs[i+1]:
            h = xs[i+1]-xs[i]
            t = (x-xs[i])/h
            m0 = (ys[i+1]-ys[i-1])/(xs[i+1]-xs[i-1]) if i > 0 else (ys[1]-ys[0])/(xs[1]-xs[0])
            m1 = (ys[i+2]-ys[i])/(xs[i+2]-xs[i]) if i+2 < len(xs) else (ys[-1]-ys[-2])/(xs[-1]-xs[-2])
            h00 = 2*t**3-3*t**2+1
            h10 = t**3-2*t**2+t
            h01 = -2*t**3+3*t**2
            h11 = t**3-t**2
            return h00*ys[i] + h10*h*m0 + h01*ys[i+1] + h11*h*m1
    return ys[-1]


def to_uv(sk, p):
    T = sk.SketchToModelTransform
    e1 = (T.Cell(1, 1), T.Cell(2, 1), T.Cell(3, 1))
    e2 = (T.Cell(1, 2), T.Cell(2, 2), T.Cell(3, 2))
    o = (T.Cell(1, 4), T.Cell(2, 4), T.Cell(3, 4))
    d = (p[0]*S-o[0], p[1]*S-o[1], p[2]*S-o[2])
    return dot(d, e1)/dot(e1, e1), dot(d, e2)/dot(e2, e2)


def closed_spline(sk, pts3d):
    coll = app.TransientObjects.CreateObjectCollection()
    for p in pts3d:
        u, v = to_uv(sk, p)
        coll.Add(tg.CreatePoint2d(u, v))
    spl = sk.SketchSplines.Add(coll)
    try:
        spl.Closed = True
    except Exception:
        pass
    return spl


def closed_poly(sk, pts3d):
    pts = [tg.CreatePoint2d(*to_uv(sk, p)) for p in pts3d]
    first = sk.SketchLines.AddByTwoPoints(pts[0], pts[1])
    prev = first
    for i in range(2, len(pts)):
        prev = sk.SketchLines.AddByTwoPoints(prev.EndSketchPoint, pts[i])
    sk.SketchLines.AddByTwoPoints(prev.EndSketchPoint, first.StartSketchPoint)


def naca_yt(xi, tc, te_mm, chord):
    y = 5.0*tc*(0.2969*sqrt(xi) - 0.1260*xi - 0.3516*xi**2 + 0.2843*xi**3 - 0.1015*xi**4)
    return y + 0.5*(te_mm/chord)*xi


def naca_yc(xi, m, p=0.4):
    if xi < p:
        return m/(p*p)*(2*p*xi - xi*xi)
    return m/((1-p)**2)*((1-2*p) + 2*p*xi - xi*xi)


def blade_section(r, prm, a, tdir):
    beta = atan(prm['pitch']/(2*pi*r))
    if degrees(beta) > prm['pitch_root_max']:
        beta = radians(prm['pitch_root_max'])
    chord = catmull(prm['chord_pts'], r)
    thick = catmull(prm['thick_pts'], r)
    zc = prm['z_low'] + tan(radians(prm['dihedral']))*(r - 20.0)
    u = (tdir[0]*cos(beta), tdir[1]*cos(beta), -sin(beta))
    w = cross(a, u)
    c = (a[0]*r, a[1]*r, zc)
    tc = thick/chord
    N = 16
    xs = [0.5*(1 - cos(pi*i/N)) for i in range(N+1)]
    up, lo = [], []
    for xi in xs:
        xc = max(xi, 1e-4)
        yt = naca_yt(xc, tc, prm['te'], chord)*chord
        yc = naca_yc(xc, prm['camber'])*chord
        base = (c[0] + u[0]*chord*(xi-0.5), c[1] + u[1]*chord*(xi-0.5), c[2] + u[2]*chord*(xi-0.5))
        up.append((base[0] + w[0]*(-yc+yt), base[1] + w[1]*(-yc+yt), base[2] + w[2]*(-yc+yt)))
        lo.append((base[0] + w[0]*(-yc-yt), base[1] + w[1]*(-yc-yt), base[2] + w[2]*(-yc-yt)))
    return list(reversed(up)) + lo[1:-1]


# ---------------------------------------------------------------- builders
def build_hub(cd, prm):
    xz = cd.WorkPlanes.Item(2)
    sk = cd.Sketches.Add(xz, False)
    r0, r1 = prm['hub_r0'], prm['hub_r1']
    z0, z1 = prm['hub_z0'], prm['hub_z1']
    if prm.get('hub'):
        pts = [(r, 0.0, z) for (r, z) in prm['hub']]
    else:
        pts = [(r0, 0, z0), (r1-0.8, 0, z0), (r1, 0, z0+0.9),
               (r1, 0, z1-1.0), (r1-0.9, 0, z1), (r0, 0, z1)]
    closed_poly(sk, pts)
    cd.Features.RevolveFeatures.AddFull(sk.Profiles.AddForSolid(), cd.WorkAxes.Item(3), K_JOIN)

    sk2 = cd.Sketches.Add(xz, False)
    closed_poly(sk2, [(r0, 0, z0), (prm['cbore_r'], 0, z0),
                      (prm['cbore_r'], 0, prm['cbore_z1']), (r0, 0, prm['cbore_z1'])])
    cd.Features.RevolveFeatures.AddFull(sk2.Profiles.AddForSolid(), cd.WorkAxes.Item(3), K_CUT)

    top = cd.WorkPlanes.AddByPlaneAndOffset(cd.WorkPlanes.Item(3), prm['bolt_z']*S)
    sk3 = cd.Sketches.Add(top, False)
    for i in range(prm['n_bolt']):
        ang = 2*pi*i/prm['n_bolt'] + pi/2
        u, v = to_uv(sk3, (prm['bolt_r']*cos(ang), prm['bolt_r']*sin(ang), prm['bolt_z']))
        sk3.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(u, v), 0.5*prm['bolt_d']*S)
    cd.Features.ExtrudeFeatures.AddByDistanceExtent(
        sk3.Profiles.AddForSolid(), (prm['hub_z1']-prm['hub_z0'])*S, K_NEG, K_CUT)


def _scaled_section(r, prm, a, tdir, z_low, fc, ft):
    """blade_section with chord/thickness scaled (used for the flared root skirt)."""
    if fc == 1.0 and ft == 1.0:
        pr = dict(prm); pr['z_low'] = z_low
        return blade_section(r, pr, a, tdir)
    pr = dict(prm)
    pr['z_low'] = z_low
    base_c = catmull(prm['chord_pts'], max(r, 10.0))
    base_t = catmull(prm['thick_pts'], max(r, 10.0))
    pr['chord_pts'] = [(0.0, base_c*fc), (500.0, base_c*fc)]
    pr['thick_pts'] = [(0.0, base_t*ft), (500.0, base_t*ft)]
    return blade_section(r, pr, a, tdir)


def loft_sections(cd, specs):
    """specs: list of (pts3d, origin_mm, axis1, axis2)."""
    profiles = []
    for (pts, org, u1, u2) in specs:
        wp = cd.WorkPlanes.AddFixed(P3(*org), UV(*u1), UV(*u2))
        sk = cd.Sketches.Add(wp, False)
        closed_spline(sk, pts)
        profiles.append(sk.Profiles.AddForSolid())
    coll = app.TransientObjects.CreateObjectCollection()
    for p in profiles:
        coll.Add(p)
    return cd.Features.LoftFeatures.Add(cd.Features.LoftFeatures.CreateLoftDefinition(coll, K_JOIN))


def build_blade(cd, prm, az_deg, z_low):
    a = (cos(radians(az_deg)), sin(radians(az_deg)), 0.0)
    tdir = (-a[1], a[0], 0.0)
    pr = dict(prm)
    pr['z_low'] = z_low
    specs = []
    for r in prm['stations']:
        specs.append((blade_section(r, pr, a, tdir),
                      (a[0]*r, a[1]*r, 0.0), (0, 0, 1), tdir))
    f = loft_sections(cd, specs)
    # flared root skirt: fills the junction like a fillet and buries into the knuckle
    if prm.get('skirt'):
        sspecs = []
        for (r, fc, ft) in prm['skirt']:
            sspecs.append((_scaled_section(r, pr, a, tdir, z_low, fc, ft),
                           (a[0]*r, a[1]*r, 0.0), (0, 0, 1), tdir))
        loft_sections(cd, sspecs)
    return f


def build_paddle(cd, prm):
    yz = cd.WorkPlanes.Item(1)
    profiles = []
    zc = prm['paddle_z']
    k = prm.get('paddle_k', 1.0)
    for (x, w, t) in prm['paddle']:
        wp = cd.WorkPlanes.AddByPlaneAndOffset(yz, x*S)
        sk = cd.Sketches.Add(wp, False)
        pts = []
        for i in range(36):
            a = 2*pi*i/36
            pts.append((x, 0.5*w*k*cos(a), zc + 0.5*t*k*sin(a)))
        closed_spline(sk, pts)
        profiles.append(sk.Profiles.AddForSolid())
    coll = app.TransientObjects.CreateObjectCollection()
    for p in profiles:
        coll.Add(p)
    return cd.Features.LoftFeatures.Add(cd.Features.LoftFeatures.CreateLoftDefinition(coll, K_JOIN))


def build_all(doc, prm):
    cd = doc.ComponentDefinition
    build_hub(cd, prm)
    build_blade(cd, prm, -prm['az'], prm['z_low'])
    build_blade(cd, prm, prm['az'], prm['z_low'] + prm['z_step'])
    build_paddle(cd, prm)
    doc.Update2(True)
    return cd


def combine_all(cd):
    bodies = [cd.SurfaceBodies.Item(i) for i in range(1, cd.SurfaceBodies.Count+1)]
    base = bodies[0]
    for b in bodies[1:]:
        cd.Features.CombineFeatures.Add(base, b, K_JOIN)
    return cd.SurfaceBodies.Count


def report(cd):
    out = []
    for i in range(1, cd.SurfaceBodies.Count+1):
        b = cd.SurfaceBodies.Item(i)
        r = b.RangeBox
        out.append("  b%d V=%.3f cm3 X[%.1f..%.1f] Y[%.1f..%.1f] Z[%.1f..%.1f]" % (
            i, b.MassProperties.Volume, r.MinPoint.X*10, r.MaxPoint.X*10,
            r.MinPoint.Y*10, r.MaxPoint.Y*10, r.MinPoint.Z*10, r.MaxPoint.Z*10))
    mp = cd.MassProperties
    cm = mp.CenterOfMass
    out.append("TOTAL V=%.3f cm3  COM=(%.2f, %.2f, %.2f) mm  e=%.2f mm  bodies=%d" % (
        mp.Volume, cm.X*10, cm.Y*10, cm.Z*10, math.hypot(cm.X, cm.Y)*10, cd.SurfaceBodies.Count))
    return "\n".join(out)


# ---------------------------------------------------------------- root fillet
def blade_hub_edges(cd, body_index=1, hub_r=10.0, tol=0.05):
    """Edges of the hub cylinder that border a blade face (not the top/bottom rims)."""
    body = cd.SurfaceBodies.Item(body_index)
    found = []
    for fi in range(1, body.Faces.Count+1):
        f = body.Faces.Item(fi)
        try:
            g = f.Geometry
        except Exception:
            continue
        if not hasattr(g, 'Radius'):
            continue
        if abs(g.Radius*10 - hub_r) > tol:
            continue
        for ei in range(1, f.Edges.Count+1):
            e = f.Edges.Item(ei)
            other = None
            for k in range(1, e.Faces.Count+1):
                fk = e.Faces.Item(k)
                if fk is not f:
                    other = fk
            tag = "?"
            try:
                og = other.Geometry
                tag = "plane" if hasattr(og, 'Normal') else type(og).__name__
            except Exception:
                tag = "err"
            found.append((fi, ei, e, tag))
    return found


def fillet_roots(cd, radius=2.0, body_index=1):
    body = cd.SurfaceBodies.Item(body_index)
    cand = blade_hub_edges(cd, body_index)
    sel = [c for c in cand if c[3] != "plane"]
    info = ["hub cylinder: %d edges (%d non-planar neighbours)" % (len(cand), len(sel))]
    if not sel:
        return False, "\n".join(info)
    ec = app.TransientObjects.CreateEdgeCollection()
    for c in sel:
        ec.Add(c[2])
    try:
        fd = cd.Features.FilletFeatures.CreateFilletDefinition()
        fd.AddConstantRadiusEdgeSet(ec, radius*S)
        cd.Features.FilletFeatures.Add(fd)
        return True, "\n".join(info) + "\nfillet R=%.1f added on %d edge(s)" % (radius, len(sel))
    except Exception as ex:
        return False, "\n".join(info) + "\nfillet R=%.1f FAILED: %s" % (radius, str(ex)[:120])
