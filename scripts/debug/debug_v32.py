# -*- coding: utf-8 -*-
import traceback
import build_variant as bv

S = 150.0 / 130.0
base = dict(scale=S, chord_factor=1.0, skirt=None, pitch=185.0,
            pitch_root_max=19.0, camber=0.025, lowre="s3021.dat",
            paddle_k=1.086, paddle_dy=0.95 * S)

cases = {
    "A_nosmooth": dict(base, smooth_root=False),
    "B_r1_unscaled": dict(base, smooth_root=True, root_amp=0.15, root_r1=28.0),
    "C_amp0": dict(base, smooth_root=True, root_amp=0.0, root_r1=28.0 * S),
}
for name, cfg in cases.items():
    try:
        bv.build("DBG_" + name, cfg)
        print("OK", name)
    except Exception:
        print("FAIL", name, traceback.format_exc().splitlines()[-3:])
