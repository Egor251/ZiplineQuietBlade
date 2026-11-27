# -*- coding: utf-8 -*-
import build_variant as bv

for k in (1.14, 1.15):
    cfg = dict(chord_factor=1.06, skirt=None, pitch=185.0, pitch_root_max=19.0,
               camber=0.025, paddle_k=k, paddle_dy=0.95)
    bv.build("D_v21_k%03d" % round(k * 100), cfg)
