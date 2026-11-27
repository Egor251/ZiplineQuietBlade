# -*- coding: utf-8 -*-
import copy, math, os
import build_variant as bv

def sec_report(tag, cfg):
    prm = copy.deepcopy(bv.PRM)
    cf = cfg.get("chord_factor", 1.0)
    if cf is not None:
        prm["chord_pts"] = [(r, round(c * (cf if r >= 25 else 1.0), 3)) for r, c in bv.CHORD]
    prm["pitch"] = cfg.get("pitch", 185.0)
    prm["pitch_root_max"] = cfg.get("pitch_root_max", 19.0)
    prm["camber"] = cfg.get("camber", 0.025)
    s = cfg.get("scale")
    if s:
        prm = bv.scale_prm(prm, s)
    if cfg.get("lowre"):
        bv.enable_lowre(os.path.join(bv.BASE, cfg["lowre"]))
    a = (math.cos(math.radians(prm["az"])), math.sin(math.radians(prm["az"])), 0.0)
    tdir = (-a[1], a[0], 0.0)
    print("---", tag, "stations", len(prm["stations"]))
    for r in prm["stations"]:
        try:
            pts = bv.blade_section(r, prm, a, tdir)
            # project into section plane: u along chord, w across
            beta = math.atan(prm["pitch"] / (2 * math.pi * r))
            if math.degrees(beta) > prm["pitch_root_max"]:
                beta = math.radians(prm["pitch_root_max"])
            u = (tdir[0]*math.cos(beta), tdir[1]*math.cos(beta), -math.sin(beta))
            w = bv.cross(a, u)
            xy = [(p[0]*u[0]+p[1]*u[1]+p[2]*u[2], p[0]*w[0]+p[1]*w[1]+p[2]*w[2]) for p in pts]
            area = 0.5*abs(sum(xy[i][0]*xy[(i+1)%len(xy)][1]-xy[(i+1)%len(xy)][0]*xy[i][1] for i in range(len(xy))))
            print(" r=%6.2f area=%8.3f n=%d" % (r, area, len(pts)))
        except Exception as e:
            print(" r=", r, "ERR", str(e)[:80])
    bv.disable_lowre()

base31 = dict(chord_factor=1.0, pitch=185.0, pitch_root_max=19.0, camber=0.025, lowre="s3021.dat")
sec_report("v31", base31)
base32 = dict(base31, scale=150.0/130.0)
sec_report("v32", base32)
