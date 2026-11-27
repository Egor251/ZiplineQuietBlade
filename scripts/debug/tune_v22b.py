# -*- coding: utf-8 -*-
import build_variant as bv

for k in (1.105, 1.10):
    cfg = dict(chord_factor=1.0, skirt=None, pitch=185.0, pitch_root_max=19.0,
               camber=0.025, paddle_k=k, paddle_dy=0.92, fairing=18.0)
    bv.build("D_v22_k%04d" % round(k * 1000), cfg)
