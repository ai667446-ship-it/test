# -*- coding: utf-8 -*-
"""狐火エフェクト。熱量マップを作り、しきい値＋ディザで6段階の炎色に落とす。"""
import math
import numpy as np
from PIL import Image
from engine import PAL

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FIRE = ["fire5", "fire4", "fire3", "fire2", "fire1", "fire0"]
BLUE = ["blue4", "blue3", "blue2", "blue1", "blue0", "blue0"]
LEVELS = [0.10, 0.22, 0.38, 0.58, 0.80, 1.05]   # この値を超えたら1段明るく


class Heat:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.f = np.zeros((h, w), dtype=float)
        yy, xx = np.mgrid[0:h, 0:w]
        self.xx, self.yy = xx, yy

    def blob(self, x, y, r, amt=1.0, sx=1.0, sy=1.0):
        if r <= 0:
            return
        x0, x1 = int(max(0, x - r * sx * 2.5)), int(min(self.w, x + r * sx * 2.5 + 1))
        y0, y1 = int(max(0, y - r * sy * 2.5)), int(min(self.h, y + r * sy * 2.5 + 1))
        if x0 >= x1 or y0 >= y1:
            return
        dx = (self.xx[y0:y1, x0:x1] - x) / (r * sx)
        dy = (self.yy[y0:y1, x0:x1] - y) / (r * sy)
        self.f[y0:y1, x0:x1] += amt * np.exp(-(dx * dx + dy * dy))

    def stroke(self, pts, r0, r1, amt=1.0, step=1.5):
        """折れ線に沿って太さ r0→r1 で炎を置く。"""
        total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) or 1
        acc = 0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            seg = math.dist(a, b)
            n = max(1, int(seg / step))
            for k in range(n):
                u = k / n
                p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                tt = (acc + seg * u) / total
                self.blob(p[0], p[1], r0 + (r1 - r0) * tt, amt)
            acc += seg

    def render(self, levels=LEVELS, ramp=None):
        ramp = ramp or FIRE
        h, w = self.f.shape
        dith = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        v = self.f
        lev = np.full(v.shape, -1, dtype=int)
        for i, th in enumerate(levels):
            # しきい値の手前 0.08 はディザで混ぜる
            lev[v + (dith - 0.5) * 0.10 > th] = i
        ys, xs = np.nonzero(lev >= 0)
        for y, x in zip(ys, xs):
            px[int(x), int(y)] = PAL[ramp[lev[y, x]]] + (255,)
        return img


def foxfire(heat, x, y, t, size=1.0, phase=0.0):
    """ゆらめく狐火（しずく形）。"""
    wob = math.sin(t * 9 + phase) * 1.2 * size
    heat.blob(x, y, 3.2 * size, 1.15)
    heat.blob(x + wob * 0.5, y - 3.5 * size, 2.4 * size, 0.8)
    heat.blob(x + wob, y - 6.5 * size, 1.4 * size, 0.6)
    heat.blob(x, y, 1.4 * size, 0.6)


def embers(heat, rng, cx, cy, n, spread, t, amt=0.9):
    for i in range(n):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, spread)
        heat.blob(cx + math.cos(a) * d, cy + math.sin(a) * d - t * rng.uniform(4, 14),
                  rng.uniform(0.5, 1.1), amt)
