# -*- coding: utf-8 -*-
"""パーツを形で組み、陰影と輪郭を自動で付けるドット絵エンジン。"""
import math
import numpy as np
from PIL import Image, ImageDraw

# ------------------------------------------------------------------ palette
# 色はすべてここで管理（Aseprite 側のパレットもこの順で作る）
PAL = {
    "outline":   (36, 24, 38),
    "white0":    (255, 252, 247),
    "white1":    (236, 230, 226),
    "white2":    (199, 188, 196),
    "white3":    (146, 128, 150),
    "skin0":     (255, 236, 222),
    "skin1":     (248, 210, 186),
    "skin2":     (222, 156, 132),
    "red0":      (255, 104, 84),
    "red1":      (226, 48, 56),
    "red2":      (164, 26, 60),
    "red3":      (98, 18, 52),
    "teal0":     (140, 214, 200),
    "teal1":     (74, 160, 160),
    "teal2":     (36, 92, 116),
    "navy":      (28, 46, 84),
    "eye":       (52, 28, 48),
    "iris":      (232, 150, 60),
    "gold0":     (255, 226, 130),
    "gold1":     (224, 164, 60),
    "gold2":     (148, 92, 36),
    "fire0":     (255, 255, 236),
    "fire1":     (255, 228, 140),
    "fire2":     (255, 150, 70),
    "fire3":     (240, 64, 56),
    "fire4":     (150, 24, 64),
    "fire5":     (72, 16, 56),
    "night0":    (20, 16, 32),
    "night1":    (32, 26, 52),
    "night2":    (50, 42, 78),
    "night3":    (76, 64, 108),
    "mist":      (118, 104, 150),
    "blue0":     (232, 252, 255),
    "blue1":     (140, 222, 255),
    "blue2":     (70, 146, 240),
    "blue3":     (44, 66, 170),
    "blue4":     (30, 30, 96),
    "stone0":    (206, 204, 192),
    "stone1":    (158, 156, 150),
    "stone2":    (110, 108, 116),
    "stone3":    (68, 64, 82),
    "moss0":     (150, 186, 110),
    "moss1":     (88, 128, 84),
}
PAL_ORDER = list(PAL.keys())

RAMPS = {
    "white": ["white0", "white1", "white2", "white3"],
    "hair":  ["white0", "white1", "white2", "white3"],
    "skin":  ["skin0", "skin0", "skin1", "skin2"],
    "red":   ["red0", "red1", "red2", "red3"],
    "teal":  ["teal0", "teal1", "teal2", "navy"],
    "gold":  ["gold0", "gold0", "gold1", "gold2"],
    "dark":  ["outline", "outline", "outline", "outline"],
    "stone": ["stone0", "stone1", "stone2", "stone3"],
    "blue":  ["blue0", "blue1", "blue2", "blue3"],
    "moss":  ["moss0", "moss0", "moss1", "moss1"],
}


class Canvas:
    """z順にパーツを積む。各ピクセルは (色名, パーツID) を持つ。"""

    def __init__(self, w, h, ox, oy):
        self.w, self.h, self.ox, self.oy = w, h, ox, oy
        self.color = np.full((h, w), "", dtype=object)
        self.part = np.full((h, w), -1, dtype=int)
        self.nparts = 0
        self.lines = {}   # part id -> 境界線の色
        self.selout = True
        # 白い部分は外側だと薄すぎるので一段濃い色に
        self.selout_map = {"white3": "white3", "skin2": "red2", "teal2": "navy",
                           "red3": "red3", "stone3": "stone3"}

    # 座標変換（キャラ原点 = 足元中央）
    def P(self, pts):
        return [(x + self.ox, y + self.oy) for x, y in pts]

    def mask_poly(self, pts):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon(self.P(pts), fill=255)
        return np.array(im) > 0

    def mask_ellipse(self, cx, cy, rx, ry):
        im = Image.new("L", (self.w, self.h), 0)
        cx, cy = cx + self.ox, cy + self.oy
        ImageDraw.Draw(im).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        return np.array(im) > 0

    def mask_line(self, pts, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).line(self.P(pts), fill=255, width=width)
        return np.array(im) > 0

    def add(self, mask, ramp, light=(-1, -1), shade=2, hi=1, line=True,
            clip=None, line_color=None):
        """mask を ramp で塗る。光は左上から。"""
        if clip is not None:
            mask = mask & clip
        r = RAMPS[ramp] if isinstance(ramp, str) else ramp
        pid = self.nparts
        self.nparts += 1
        base = np.full(mask.shape, r[1], dtype=object)
        # 影（光と反対側の縁）
        if shade:
            sx, sy = -light[0] * shade, -light[1] * shade
            shifted = shift(mask, -sx, -sy)
            base[mask & ~shifted] = r[2]
            sx2, sy2 = -light[0], -light[1]
            shifted1 = shift(mask, -sx2, -sy2)
            base[mask & ~shifted1] = r[3] if shade >= 3 else r[2]
        # ハイライト（光側の縁）
        if hi:
            lx, ly = light
            shifted = shift(mask, -lx * hi, -ly * hi)
            base[mask & ~shifted] = r[0]
        self.color[mask] = base[mask]
        self.part[mask] = pid
        if line:
            self.lines[pid] = line_color or r[3]
        return pid

    def paint(self, mask, cname):
        """既存パーツの上に色だけ塗る（模様・陰影用）。"""
        m = mask & (self.part >= 0)
        self.color[m] = cname

    def paint_free(self, mask, cname, pid=None):
        """パーツを新しく置く（陰影なし）。"""
        if pid is None:
            pid = self.nparts
            self.nparts += 1
        self.color[mask] = cname
        self.part[mask] = pid
        return pid

    def pixel(self, x, y, cname):
        X, Y = x + self.ox, y + self.oy
        if 0 <= X < self.w and 0 <= Y < self.h:
            self.color[Y, X] = cname
            if self.part[Y, X] < 0:
                self.part[Y, X] = 9999

    def stamp(self, x, y, rows, key, only_on_parts=False):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key:
                    X, Y = x + i + self.ox, y + j + self.oy
                    if 0 <= X < self.w and 0 <= Y < self.h:
                        if only_on_parts and self.part[Y, X] < 0:
                            continue
                        self.color[Y, X] = key[ch]
                        if self.part[Y, X] < 0:
                            self.part[Y, X] = 9999

    def finish(self, outline="outline"):
        """内部の境界線（セルアウト）と外周の輪郭を付けて画像にする。"""
        col = self.color.copy()
        part = self.part
        h, w = part.shape
        filled = part >= 0
        # 内部の境界：上に重なったパーツ側の縁を暗く
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb = np.full_like(part, -1)
            ys = slice(max(dy, 0), h + min(dy, 0))
            yd = slice(max(-dy, 0), h + min(-dy, 0))
            xs = slice(max(dx, 0), w + min(dx, 0))
            xd = slice(max(-dx, 0), w + min(-dx, 0))
            nb[yd, xd] = part[ys, xs]
            edge = filled & (nb >= 0) & (nb < part) & (part != 9999)
            for pid, lc in self.lines.items():
                m = edge & (part == pid)
                col[m] = lc
        # 外周の輪郭（4近傍）
        grown = filled.copy()
        grown[1:, :] |= filled[:-1, :]
        grown[:-1, :] |= filled[1:, :]
        grown[:, 1:] |= filled[:, :-1]
        grown[:, :-1] |= filled[:, 1:]
        ring = grown & ~filled
        col[ring] = outline
        if self.selout:
            # 光側（左上）の輪郭は、内側パーツの暗い色にする
            for dy, dx in ((1, 0), (0, 1)):
                inner = np.full_like(part, -1)
                ys = slice(max(dy, 0), h + min(dy, 0))
                yd = slice(max(-dy, 0), h + min(-dy, 0))
                xs = slice(max(dx, 0), w + min(dx, 0))
                xd = slice(max(-dx, 0), w + min(-dx, 0))
                inner[yd, xd] = part[ys, xs]
                for pid, lc in self.lines.items():
                    m = ring & (inner == pid)
                    col[m] = self.selout_map.get(lc, lc)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        ys, xs = np.nonzero(col != "")
        for y, x in zip(ys, xs):
            px[int(x), int(y)] = PAL[col[y, x]] + (255,)
        return img


def shift(mask, dx, dy):
    """mask を (dx,dy) ずらしたもの。はみ出しは False。"""
    out = np.zeros_like(mask)
    h, w = mask.shape
    xs = slice(max(dx, 0), w + min(dx, 0))
    xd = slice(max(-dx, 0), w + min(-dx, 0))
    ys = slice(max(dy, 0), h + min(dy, 0))
    yd = slice(max(-dy, 0), h + min(-dy, 0))
    out[ys, xs] = mask[yd, xd]
    return out


def rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)
