# -*- coding: utf-8 -*-
"""スプライト文字列 -> 画像。プレビュー生成用の共通関数。"""
from PIL import Image
from sprites import PALETTE


def parse(s):
    rows = [r for r in s.strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def blit(canvas, grid, x, y, pal=PALETTE):
    W, H = canvas.size
    px = canvas.load()
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            X, Y = x + i, y + j
            if 0 <= X < W and 0 <= Y < H:
                c = pal[ch]
                px[X, Y] = c + (255,) if len(c) == 3 else c


def upscale(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)
