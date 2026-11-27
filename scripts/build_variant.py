# -*- coding: utf-8 -*-
"""Standalone variant builder (no MCP). Connects to the running Inventor,
reuses the proven build_v7/iterate_v10 geometry helpers, saves .ipt and .stl,
and reports mass/balance.

Usage: python build_variant.py v21
"""
import copy
import glob
import json
import math
import os
import sys
import traceback

import pythoncom
import win32com.client as wc

BASE = "C:/Users/Egor/Documents/Default Project/Zipline_QuietBlade"

# --- connect ---------------------------------------------------------------
raw = pythoncom.GetActiveObject("Inventor.Application")
app = wc.Dispatch(raw.QueryInterface(pythoncom.IID_IDispatch))
tg = app.TransientGeometry

# --- load proven geometry helpers ------------------------------------------
src = open(os.path.join(BASE, "iterate_v10.py"), encoding="utf-8").read()
exec(compile(src, "iterate_v10.py", "exec"), globals())  # defines PRM, CHORD, build_* etc.


# --- low-Re airfoil (Selig S1223 shape, camber/thickness rescaled to our design) ---
_LOWRE = None


def load_selig(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 2:
            try:
                rows.append((float(parts[0]), float(parts[1])))
            except ValueError:
                pass
    i0 = min(range(len(rows)), key=lambda i: rows[i][0])
    upper = sorted(rows[:i0 + 1])
    lower = sorted(rows[i0:])

    def interp(tab, x):
        if x <= tab[0][0]:
            return tab[0][1]
        if x >= tab[-1][0]:
            return tab[-1][1]
        for i in range(len(tab) - 1):
            if tab[i][0] <= x <= tab[i + 1][0]:
                t = (x - tab[i][0]) / (tab[i + 1][0] - tab[i][0])
                return tab[i][1] * (1 - t) + tab[i + 1][1] * t
        return tab[-1][1]

    xs = [i / 200.0 for i in range(201)]
    yc = [0.5 * (interp(upper, x) + interp(lower, x)) for x in xs]
    yt = [0.5 * (interp(upper, x) - interp(lower, x)) for x in xs]
    ycmax = max(abs(v) for v in yc)
    ytmax = max(yt)
    return xs, [v / ycmax for v in yc], [v / ytmax for v in yt]


def enable_lowre(coord_path):
    global naca_yt, naca_yc, _LOWRE
    if _LOWRE is not None:
        return
    xs, ycs, yts = load_selig(coord_path)

    def interp(tab, x):
        if x <= 0.0:
            return tab[0]
        if x >= 1.0:
            return tab[-1]
        i = min(int(x * 200), 199)
        t = x * 200 - i
        return tab[i] * (1 - t) + tab[i + 1] * t

    orig = (naca_yt, naca_yc)

    def _yt(xi, tc, te_mm, chord):
        return 0.5 * tc * interp(yts, xi) + 0.5 * (te_mm / chord) * xi

    def _yc(xi, m, p=0.4):
        return m * interp(ycs, xi)

    _LOWRE = orig
    naca_yt = _yt
    naca_yc = _yc


def disable_lowre():
    global naca_yt, naca_yc, _LOWRE
    if _LOWRE is not None:
        naca_yt, naca_yc = _LOWRE
        _LOWRE = None


def create_part(name):
    tp = app.FileLocations.TemplatesPath
    patterns = [
        os.path.join(tp, "Metric", "Standard (mm).ipt"),
        os.path.join(tp, "Metric", "Standard.ipt"),
    ]
    template = None
    for p in patterns:
        if os.path.exists(p):
            template = p
            break
    if template is None:
        found = glob.glob(os.path.join(tp, "**", "*.ipt"), recursive=True)
        template = found[0] if found else ""
    doc = app.Documents.Add(12290, template, True)
    try:
        doc.DisplayName = name
    except Exception:
        pass
    return wc.CastTo(doc, "PartDocument")


def set_material(doc):
    mats = doc.Materials
    pl = None
    for i in range(1, mats.Count + 1):
        m = mats.Item(i)
        if m.Name == "PLA_1.24":
            pl = m
            break
    if pl is None:
        pl = mats.Add("PLA_1.24", 1.24)
    doc.ComponentDefinition.Material = pl
    doc.Update2(True)


def export_stl(doc, path):
    tr = wc.CastTo(
        app.ApplicationAddIns.ItemById("{533E9A98-FC3B-11D4-8E7E-0010B541CD80}"),
        "TranslatorAddIn",
    )
    ctx = app.TransientObjects.CreateTranslationContext()
    ctx.Type = 13059
    opts = app.TransientObjects.CreateNameValueMap()
    tr.HasSaveCopyAsOptions(doc, ctx, opts)
    opts.SetValue("Resolution", 2)
    opts.SetValue("OutputFileType", 0)
    med = app.TransientObjects.CreateDataMedium()
    med.FileName = path
    tr.SaveCopyAs(doc, ctx, opts, med)


def root_bump(r, amp=0.34, r0=8.0, r1=32.0):
    """Smooth chord/thickness bulge of the blade root, inside the SAME loft."""
    if r >= r1:
        return 1.0, 1.0
    t = max(0.0, (r - r0) / (r1 - r0))
    f = 1.0 + amp * (math.sin(math.pi * t) ** 2)
    return f, 1.0 + 0.45 * (f - 1.0)


def blade_section_vrtds(r, prm, a, tdir, tip):
    """VRTDS: progressively unload the outer 0.93R..1.0R of the blade.
    Local beta is reduced down to a slightly negative value and camber is
    driven negative, deliberately sacrificing local thrust to kill tip vortex."""
    if not tip or r < tip.get("start", 112.0):
        return blade_section(r, prm, a, tdir)
    pr = dict(prm)
    R = tip.get("R", max(prm["stations"]))
    t = min(1.0, max(0.0, (r - tip["start"]) / (R - tip["start"])))
    beta = math.atan(pr["pitch"] / (2 * math.pi * r))
    if math.degrees(beta) > pr["pitch_root_max"]:
        beta = math.radians(pr["pitch_root_max"])
    beta_new = beta + math.radians(tip.get("beta_end", -16.0) * t)
    pr["pitch"] = 2 * math.pi * r * math.tan(beta_new)
    pr["pitch_root_max"] = 90.0
    c0 = pr["camber"]
    c1 = tip.get("camber_end", -0.03)
    pr["camber"] = c0 + (c1 - c0) * t
    return blade_section(r, pr, a, tdir)


def build_blade_smooth(cd, prm, az_deg, z_low, amp=0.34, r1=32.0, tip=None):
    """One continuous loft: enlarged root stations taper smoothly to the airfoil.
    No separate skirt solid, so there is no sharp 'matchbox' step at the hub."""
    a = (math.cos(math.radians(az_deg)), math.sin(math.radians(az_deg)), 0.0)
    tdir = (-a[1], a[0], 0.0)
    pr = dict(prm)
    pr["z_low"] = z_low
    specs = []
    for r in prm["stations"]:
        fc, ft = root_bump(r, amp=amp, r1=r1)
        if abs(fc - 1.0) < 1e-9 and abs(ft - 1.0) < 1e-9:
            sec = blade_section_vrtds(r, pr, a, tdir, tip)
        else:
            sec = _scaled_section(r, pr, a, tdir, z_low, fc, ft)
        specs.append((sec, (a[0] * r, a[1] * r, 0.0), (0, 0, 1), tdir))
    return loft_sections(cd, specs)


def build_fairing(cd, height=18.0, base_r=9.8, base_z=17.8, nseg=14):
    """Smooth ogive spinner above the hub to suppress the central separation."""
    xz = cd.WorkPlanes.Item(2)
    sk = cd.Sketches.Add(xz, False)
    pts = []
    for i in range(nseg + 1):
        t = i / nseg
        pts.append((base_r * (1.0 - t * t), 0.0, base_z + height * t))
    pts.append((0.0, 0.0, base_z))
    closed_poly(sk, pts)
    return cd.Features.RevolveFeatures.AddFull(
        sk.Profiles.AddForSolid(), cd.WorkAxes.Item(3), K_JOIN
    )


def scale_prm(prm, s):
    """Uniform similarity transform of all dimensional parameters (mm)."""
    p = copy.deepcopy(prm)
    for key in ("z_low", "z_step", "pitch", "te", "hub_r0", "hub_r1", "hub_z0",
                "hub_z1", "cbore_r", "cbore_z1", "bolt_r", "bolt_d", "bolt_z",
                "paddle_z"):
        if key in p:
            p[key] = p[key] * s
    for key in ("chord_pts", "thick_pts"):
        p[key] = [(r * s, v * s) for r, v in p[key]]
    p["stations"] = [r * s for r in p["stations"]]
    p["paddle"] = [(x * s, w * s, t * s) for x, w, t in p["paddle"]]
    if p.get("hub"):
        p["hub"] = [(r * s, z * s) for r, z in p["hub"]]
    return p


VARIANTS = {
    "v32": dict(
        scale=150.0 / 130.0,
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0 * 150.0 / 130.0,
        lowre="s3021.dat",
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.086,
        paddle_dy=0.95 * 150.0 / 130.0,
    ),
    "v31": dict(
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        lowre="s3021.dat",
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.11,
        paddle_dy=0.95,
    ),
    "v30": dict(
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        lowre="s1223.dat",
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.11,
        paddle_dy=0.95,
    ),
    "v29": dict(
        scale=150.0 / 130.0,
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0 * 150.0 / 130.0,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.11,
        paddle_dy=0.95 * 150.0 / 130.0,
    ),
    "v28": dict(
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        tip_unload=dict(start=115.0, R=130.0, beta_end=-8.0, camber_end=-0.01),
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.11,
        paddle_dy=0.95,
    ),
    "v27": dict(
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        tip_unload=dict(start=112.0, R=130.0, beta_end=-16.0, camber_end=-0.03),
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.11,
        paddle_dy=0.95,
    ),
    "v26": dict(
        chord_factor=1.0,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.05,
        paddle_dy=0.95,
    ),
    "v25": dict(
        chord_factor=None,
        skirt=None,
        smooth_root=True,
        root_amp=0.15,
        root_r1=28.0,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=0.94,
        paddle_dy=0.79,
    ),
    "v24": dict(
        chord_factor=None,
        skirt=None,
        smooth_root=True,
        root_amp=0.34,
        root_r1=32.0,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=0.95,
        paddle_dy=0.79,
    ),
    "v21": dict(
        chord_factor=1.06,
        skirt=None,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.06,
        paddle_dy=0.95,
    ),
    "v22": dict(
        chord_factor=1.0,
        skirt=None,
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=1.0,
        paddle_dy=0.92,
        fairing=18.0,
    ),
    "v23": dict(
        chord_factor=None,
        skirt=[(8.0, 2.2, 1.7), (12.0, 1.8, 1.45), (16.0, 1.45, 1.25), (20.0, 1.15, 1.08)],
        pitch=185.0,
        pitch_root_max=19.0,
        camber=0.025,
        paddle_k=0.954,
        paddle_dy=0.79,
        fairing=12.0,
    ),
}


def build(name, cfg):
    global KNUCKLE
    prm = copy.deepcopy(PRM)
    cf = cfg.get("chord_factor", 1.0)
    if cf is not None:
        prm["chord_pts"] = [
            (r, round(c * (cf if r >= 25 else 1.0), 3)) for r, c in CHORD
        ]
    prm["skirt"] = cfg.get("skirt")
    prm["pitch"] = cfg.get("pitch", 185.0)
    prm["pitch_root_max"] = cfg.get("pitch_root_max", 19.0)
    prm["camber"] = cfg.get("camber", 0.025)
    prm["paddle_k"] = cfg.get("paddle_k", 1.0)

    if cfg.get("lowre"):
        enable_lowre(os.path.join(BASE, cfg["lowre"]))

    s = cfg.get("scale")
    knuckle0 = None
    if s:
        prm = scale_prm(prm, s)
        knuckle0 = KNUCKLE
        KNUCKLE = [(z * s, r * s, a * s, b * s, c * s)
                   for (z, r, a, b, c) in KNUCKLE]

    doc = create_part(name)
    cd = doc.ComponentDefinition
    build_knuckle(cd, prm)
    if cfg.get("smooth_root"):
        amp = cfg.get("root_amp", 0.34)
        r1 = cfg.get("root_r1", 32.0)
        tip = cfg.get("tip_unload")
        build_blade_smooth(cd, prm, -prm["az"], prm["z_low"], amp=amp, r1=r1, tip=tip)
        build_blade_smooth(cd, prm, prm["az"], prm["z_low"] + prm["z_step"], amp=amp, r1=r1, tip=tip)
    else:
        build_blade(cd, prm, -prm["az"], prm["z_low"])
        build_blade(cd, prm, prm["az"], prm["z_low"] + prm["z_step"])
    build_paddle_shifted(cd, prm, cfg.get("paddle_dy", 0.9))
    build_mount(cd, prm)
    if cfg.get("fairing"):
        build_fairing(cd, height=cfg["fairing"])
    if knuckle0 is not None:
        KNUCKLE = knuckle0
    disable_lowre()
    doc.Update2(True)
    set_material(doc)

    ipt = os.path.join(BASE, name + ".ipt")
    stl = os.path.join(BASE, name + ".stl")
    doc.SaveAs(ipt, False)
    export_stl(doc, stl)

    mp = cd.MassProperties
    cm = mp.CenterOfMass
    res = dict(
        name=name,
        mass_g=round(mp.Mass * 1000, 2),
        e_mm=round(math.hypot(cm.X, cm.Y) * 10, 3),
        cx=round(cm.X * 10, 3),
        cy=round(cm.Y * 10, 3),
        bodies=cd.SurfaceBodies.Count,
        stl_bytes=os.path.getsize(stl),
    )
    print("RESULT", json.dumps(res, ensure_ascii=False))
    return res


if __name__ == "__main__":
    key = sys.argv[1] if len(sys.argv) > 1 else "v21"
    try:
        build("Zipline_QuietBlade_" + key, VARIANTS[key])
    except Exception:
        print("BUILD ERR", traceback.format_exc())
