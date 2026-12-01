# -*- coding: utf-8 -*-
"""パーツの合成。尻尾は自分の影色で縁取って、同じ白の髪と分ける。"""
import numpy as np
from PIL import Image
from preview import parse, to_img


def edge_tint(img, color, skip=()):
    """不透明部分の外周1ドットを color にする（skip の色は除く）。"""
    a = np.array(img)
    m = a[..., 3] > 0
    inner = m.copy()
    inner[1:, :] &= m[:-1, :]
    inner[:-1, :] &= m[1:, :]
    inner[:, 1:] &= m[:, :-1]
    inner[:, :-1] &= m[:, 1:]
    edge = m & ~inner
    for c in skip:
        edge &= ~np.all(a[..., :3] == c, axis=-1)
    a[edge, :3] = color
    return Image.fromarray(a, "RGBA")


def compose(layers, size=None):
    """layers: [(img, (x,y))] 下から順に。"""
    W = size[0] if size else max(im.width + x for im, (x, y) in layers)
    H = size[1] if size else max(im.height + y for im, (x, y) in layers)
    out = Image.new("RGBA", (W, H))
    for im, pos in layers:
        out.alpha_composite(im, pos)
    return out


def tail_img(grid, pal):
    t = to_img(parse(grid), pal)
    return edge_tint(t, pal["h"], skip=[pal[k] for k in "RrO"])
