# -*- coding: utf-8 -*-
"""原画から髪だけの領域を取り出す（揺らすため）。
髪の色（紺〜青）で、頭（花飾りのまわり）とつながっている所だけ。コートの白・金の縁を壁にして、
紺の裏地を髪と間違えないようにする。"""
import numpy as np
from scipy import ndimage as nd


def hair_mask(rgba, head, reach):
    a = rgba.astype(np.int32)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    lum = (r + g + b) / 3
    hairish = (al > 120) & (b > r + 12) & (b >= g) & (lum < 150)
    hairish |= (al > 120) & (b > 170) & (r < 90) & (g < 170)                       # 青い毛先
    wall = (r > 190) & (g > 190) & (b > 190)                                         # 白（コート・袖・肌の明るい所）
    wall |= (r > 160) & (g > 120) & (b < 120) & (r - b > 70)                         # 金
    wall |= (r > 170) & (g > 120) & (b > 100) & (r > b + 25)                         # 肌
    wall = nd.binary_dilation(wall, iterations=3)
    m = hairish & ~wall
    m = nd.binary_opening(m, iterations=1)
    lab, n = nd.label(m)
    hy, hx = head
    yy, xx = np.ogrid[:m.shape[0], :m.shape[1]]
    near = (yy - hy) ** 2 + (xx - hx) ** 2 < (reach * 0.22) ** 2
    ids = np.unique(lab[near & m])
    ids = ids[ids > 0]
    keep = np.isin(lab, ids)
    keep &= ((yy - hy) ** 2 + (xx - hx) ** 2 < reach ** 2)
    return keep
