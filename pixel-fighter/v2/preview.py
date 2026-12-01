# -*- coding: utf-8 -*-
"""ドット文字列のプレビュー。python3 preview.py 名前... -> PNG"""
import sys
from PIL import Image

BG = (124, 120, 134)
FLOOR = (160, 156, 168)


def parse(s):
    rows = s.strip("\n").split("\n")
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def to_img(grid, pal, flip=False):
    h, w = len(grid), len(grid[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != ".":
                px[(w - 1 - x) if flip else x, y] = pal[ch] + (255,)
    return im


def sheet(images, scale=8, pad=6, bg=BG, ground=True):
    W = sum(i.width for i in images) + pad * (len(images) + 1)
    H = max(i.height for i in images) + pad * 2
    out = Image.new("RGBA", (W, H), bg + (255,))
    x = pad
    if ground:
        for yy in range(H - pad, H):
            for xx in range(W):
                out.putpixel((xx, yy), FLOOR + (255,))
    for im in images:
        out.alpha_composite(im, (x, H - pad - im.height))
        x += im.width + pad
    return out.resize((out.width * scale, out.height * scale), Image.NEAREST)
