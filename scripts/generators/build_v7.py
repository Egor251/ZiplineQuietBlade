# -*- coding: utf-8 -*-
"""v7: one-piece Y. The centre is not a cylinder of revolution but a 3-lobe
knuckle whose lobes swell towards each leg, so every leg grows out of the
casting instead of being plugged into a can. Motor mount is cut in that centre.
"""
import math
from math import sin, cos, tan, atan, pi, sqrt, radians, degrees

exec(compile(open(r"C:/Users/Egor/Documents/Default Project/Zipline_QuietBlade/scripts/build_v5.py",
                  encoding='utf-8').read(), 'build_v5.py', 'exec'), globals())

# knuckle: (z, base_r, amp_low, amp_high, amp_pad)
KNUCKLE = [
    (5.0,  9.2, 1.2, 0.3, 1.0),
    (6.5, 10.2, 4.0, 0.8, 2.0),
    (11.0, 10.5, 1.2, 1.0, 3.0),
    (15.5, 10.2, 0.5, 4.0, 1.5),
    (17.8, 9.0, 0.2, 0.6, 0.3),
]
SIGMA = 20.0
N_AZ = 108


def knuckle_profile(row, prm):
    z, r0, al, ah, ap = row
    legs = [(-prm['az'], al), (prm['az'], ah), (180.0, ap)]
    pts = []
    for k in range(N_AZ):
        phi = 360.0*k/N_AZ
        r = r0
        for (lang, amp) in legs:
            d = (phi - lang + 180.0) % 360.0 - 180.0
            r += amp*math.exp(-(d/SIGMA)**2)
        pts.append((r*cos(radians(phi)), r*sin(radians(phi))))
    return pts


def build_knuckle(cd, prm):
    specs = []
    for row in KNUCKLE:
        z = row[0]
        pts = knuckle_profile(row, prm)
        specs.append(([(x, y, z) for (x, y) in pts], (0.0, 0.0, z), (1, 0, 0), (0, 1, 0)))
    return loft_sections(cd, specs)


def cut_cyl(cd, prm, r_mm, z0, z1, plane_basis=False):
    """cut a cylinder r_mm from height z0 up to z1 (mm), axis = Z."""
    xy = cd.WorkPlanes.Item(3)
    wp = cd.WorkPlanes.AddByPlaneAndOffset(xy, z0*S)
    sk = cd.Sketches.Add(wp, False)
    sk.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(0.0, 0.0), r_mm*S)
    cd.Features.ExtrudeFeatures.AddByDistanceExtent(
        sk.Profiles.AddForSolid(), (z1-z0)*S, K_POS, K_CUT)


def build_mount(cd, prm):
    # Г8 through bore, Г12.5 counterbore from the bottom, 3 x M3 from the top
    cut_cyl(cd, prm, prm['hub_r0'], -2.0, 24.0)
    cut_cyl(cd, prm, prm['cbore_r'], prm['hub_z0']-1.0, prm['cbore_z1'])
    top = cd.WorkPlanes.AddByPlaneAndOffset(cd.WorkPlanes.Item(3), prm['bolt_z']*S)
    sk = cd.Sketches.Add(top, False)
    for i in range(prm['n_bolt']):
        ang = 2*pi*i/prm['n_bolt'] + pi/2
        u, v = to_uv(sk, (prm['bolt_r']*cos(ang), prm['bolt_r']*sin(ang), prm['bolt_z']))
        sk.SketchCircles.AddByCenterRadius(tg.CreatePoint2d(u, v), 0.5*prm['bolt_d']*S)
    cd.Features.ExtrudeFeatures.AddByDistanceExtent(
        sk.Profiles.AddForSolid(), 6.0*S, K_NEG, K_CUT)


def build_all_v7(doc, prm):
    cd = doc.ComponentDefinition
    build_knuckle(cd, prm)
    build_blade(cd, prm, -prm['az'], prm['z_low'])
    build_blade(cd, prm, prm['az'], prm['z_low'] + prm['z_step'])
    build_paddle(cd, prm)
    doc.Update2(True)
    return cd

