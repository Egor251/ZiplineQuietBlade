# -*- coding: utf-8 -*-
import build_variant as bv

for k in (1.086, 1.085):
    cfg = dict(chord_factor=1.0, skirt=None, smooth_root=True, root_amp=0.15,
               root_r1=28.0, lowre="s3021.dat", pitch=185.0, pitch_root_max=19.0,
               camber=0.025, paddle_k=k, paddle_dy=0.95)
    bv.build("D_v31_k%04d" % round(k * 1000), cfg)
