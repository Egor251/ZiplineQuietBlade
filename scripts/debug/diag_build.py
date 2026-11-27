# -*- coding: utf-8 -*-
import traceback
import build_variant as bv

cfgs = {
    "D_CHORD100": dict(chord_factor=1.00, skirt=None, pitch=185.0, pitch_root_max=19.0,
                       camber=0.025, paddle_k=1.26, paddle_dy=0.95),
    "D_CHORD104": dict(chord_factor=1.04, skirt=None, pitch=185.0, pitch_root_max=19.0,
                       camber=0.025, paddle_k=1.26, paddle_dy=0.95),
    "D_CHORD106": dict(chord_factor=1.06, skirt=None, pitch=185.0, pitch_root_max=19.0,
                       camber=0.025, paddle_k=1.26, paddle_dy=0.95),
}
for name, cfg in cfgs.items():
    try:
        r = bv.build(name, cfg)
        print("OK", name, r["mass_g"], r["e_mm"])
    except Exception:
        print("FAIL", name, traceback.format_exc().splitlines()[-3:])
