# -*- coding: utf-8 -*-
"""手打ちドット絵の共通部品：文字の格子（1 文字 = 1 ドット）をパレットで画像にする"""
from PIL import Image


def grid(rows, w=None):
    """(開始列, 文字列) か 文字列 の並びを、幅をそろえた格子にする"""
    out = []
    for r in rows:
        if isinstance(r, tuple):
            c, s = r
            r = "." * c + s
        out.append(r)
    w = w or max(len(r) for r in out)
    return [r.ljust(w, ".")[:w] for r in out]


def render(rows, pal, scale=1):
    h, w = len(rows), len(rows[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != "." and ch != " ":
                px[x, y] = pal[ch] + (255,)
    if scale != 1:
        im = im.resize((w * scale, h * scale), Image.NEAREST)
    return im
