# -*- coding: utf-8 -*-
"""フラット塗り（輪郭線なし・2トーン）用のキャンバス。
パーツを下から積み、各パーツは「基本色＋影色」。影は光と反対側（右下）の縁に付く。
上に重なったパーツの縁には、そのパーツの影色を1ドット入れて塊を分ける。
"""
import math
import numpy as np
from PIL import Image, ImageDraw


class Flat:
    def __init__(self, w, h, ox, oy, pal):
        self.w, self.h, self.ox, self.oy, self.pal = w, h, ox, oy, pal
        self.col = np.full((h, w), "", dtype=object)
        self.pid = np.full((h, w), -1, dtype=int)
        self.sep = {}
        self.n = 0

    # ------------------------------------------------ 形
    def _P(self, pts):
        return [(x + self.ox, y + self.oy) for x, y in pts]

    def poly(self, pts):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon(self._P(pts), fill=255)
        return np.array(im) > 0

    def ellipse(self, cx, cy, rx, ry):
        im = Image.new("L", (self.w, self.h), 0)
        cx, cy = cx + self.ox, cy + self.oy
        ImageDraw.Draw(im).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        return np.array(im) > 0

    def line(self, pts, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).line(self._P(pts), fill=255, width=width)
        return np.array(im) > 0

    def limb(self, a, b, r0, r1):
        """a→b の太さが r0→r1 で変わる手足（カプセル形）。"""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        m = self.poly([(ax + nx * r0, ay + ny * r0), (bx + nx * r1, by + ny * r1),
                       (bx - nx * r1, by - ny * r1), (ax - nx * r0, ay - ny * r0)])
        m |= self.ellipse(ax, ay, r0, r0) | self.ellipse(bx, by, r1, r1)
        return m

    # ------------------------------------------------ 塗り
    def add(self, mask, base, shadow=None, shade=(1, 1), sep=True):
        """shade=(dx,dy): 影を付ける方向とドット数。(1,1)=右と下に1ドット"""
        shadow = shadow or base
        pid = self.n
        self.n += 1
        c = np.full(mask.shape, base, dtype=object)
        if shade:
            sx, sy = shade
            if sx:
                c[mask & ~shift(mask, -int(math.copysign(1, sx)) * abs(sx), 0)] = shadow
            if sy:
                c[mask & ~shift(mask, 0, -int(math.copysign(1, sy)) * abs(sy))] = shadow
        self.col[mask] = c[mask]
        self.pid[mask] = pid
        if sep:
            self.sep[pid] = shadow
        return pid

    def paint(self, mask, name, on=None):
        m = mask & (self.pid >= 0)
        if on is not None:
            m &= np.isin(self.pid, on if isinstance(on, (list, tuple)) else [on])
        self.col[m] = name

    def dot(self, x, y, name):
        X, Y = int(round(x)) + self.ox, int(round(y)) + self.oy
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.col[Y, X] = name
            if self.pid[Y, X] < 0:
                self.pid[Y, X] = 10 ** 6

    def stamp(self, x, y, rows, key):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    self.dot(x + i, y + j, key[ch])

    # ------------------------------------------------ 仕上げ
    def image(self):
        col = self.col.copy()
        pid = self.pid
        h, w = pid.shape
        filled = pid >= 0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.full_like(pid, -1)
            nb[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)] = \
                pid[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)]
            edge = filled & (nb >= 0) & (nb < pid) & (pid < 10 ** 6)
            for p, c in self.sep.items():
                col[edge & (pid == p)] = c
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        ys, xs = np.nonzero(col != "")
        for y, x in zip(ys, xs):
            px[int(x), int(y)] = self.pal[col[y, x]] + (255,)
        return img


def shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        mask[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out
