# -*- coding: utf-8 -*-
"""レヴァナ（焔蝶の魔女）の魔法エフェクト — 赤い炎と紫の蝕。全部ドット絵（舞台 320×240 の座標）。

  Butterfly      炎の蝶（羽ばたく 2 コマ・赤／橙／紫）。path(t) で飛ぶ道を決め、消えるときは火の粉に散る
  Garden         蝕の花園：床に紫と赤の花が咲き広がり、蝕の筋が這う
  Cage           幻夢ノ檻：相手を囲む紫の光の格子と、回る紋の輪
  GiantButterfly 終焔の蝶：背後に大きな炎の蝶が羽を広げ、前へ飛ぶ
"""
import math

import numpy as np

import fx5
from anim import GROUND

RED = [(255, 236, 220), (255, 150, 90), (236, 52, 48), (150, 16, 40), (70, 6, 30)]
VIO = [(250, 220, 255), (214, 120, 255), (150, 60, 220), (80, 20, 130)]
EMBER = [(255, 220, 150), (255, 140, 60), (236, 52, 48), (190, 90, 240)]

# 羽（右向き・中心が胴）：開いた形と閉じかけの形
_OPEN = ["##.....##", "###...###", "####.####", ".##+b+##.", "..##b##..", ".##.b.##.", ".#.....#."]
_HALF = ["..#...#..", ".##...##.", ".###.###.", "..#+b+#..", "...#b#...", "..##b##..", "........."]


def butterfly(L, x, y, k, pal, al=255, scale=1, front=True):
    """羽ばたく蝶を 1 匹描く（k：コマ番号）"""
    g = _OPEN if (k // 3) % 2 == 0 else _HALF
    d = L.front if front else L.back
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            col = {"#": pal[2], "+": pal[1], "b": pal[0]}[ch]
            if ch == "#" and (j == 0 or i in (0, 8)):
                col = pal[3]
            px, py = x + (i - 4) * scale, y + (j - 3) * scale
            if scale == 1:
                d.point((px, py), fill=fx5.rgba(col, al))
            else:
                d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=fx5.rgba(col, al))


class Butterfly(fx5.Effect):
    """炎の蝶。path(u) → (x, y)（u は 0→1）。life フレームで道をたどり、最後に火の粉に散る（burst=True）"""

    def __init__(self, path, life, rng, pal=None, burst=True, scale=1, delay=0, glow=0.25):
        self.path, self.life, self.rng = path, life, rng
        self.pal = pal or (RED if rng.random() < 0.7 else VIO)
        self.burst, self.scale, self.delay, self.glow = burst, scale, delay, glow
        self.spawn = []
        self.k0 = int(rng.integers(0, 6))

    def pos(self):
        u = max(0.0, min(1.0, (self.t - self.delay) / self.life))
        return self.path(u)

    def update(self):
        self.t += 1
        if self.t > self.delay and self.t % 3 == 0:                  # 羽から落ちる火の粉
            x, y = self.pos()
            c = EMBER[int(self.rng.integers(0, 4))]
            self.spawn.append(fx5.Particles([(x + self.rng.uniform(-2, 2), y + 1, self.rng.uniform(-0.2, 0.2),
                                              self.rng.uniform(0.1, 0.5), 10, c, 1)], drag=0.96))
        if self.t >= self.life + self.delay:
            self.dead = True
            if self.burst:
                x, y = self.pos()
                pts = []
                for _ in range(10):
                    a = self.rng.uniform(0, math.tau)
                    v = self.rng.uniform(0.6, 2.2)
                    pts.append((x, y, math.cos(a) * v, math.sin(a) * v, int(self.rng.uniform(8, 18)),
                                EMBER[int(self.rng.integers(0, 4))], 1))
                self.spawn.append(fx5.Particles(pts, drag=0.9))

    def draw(self, L):
        if self.t < self.delay:
            return
        x, y = self.pos()
        al = 255 * min(1.0, (self.t - self.delay) / 4)
        butterfly(L, int(round(x)), int(round(y)), self.t + self.k0, self.pal, al, self.scale)
        L.glows.append((x, y, 8 * self.scale, self.glow))


def arc_path(p0, p1, bend, rng=None, wob=0.0):
    """p0 → p1 を弧を描いて飛ぶ道（bend：横へのふくらみ）。wob で小さく揺れる"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln, dx / ln
    ph = rng.uniform(0, math.tau) if rng is not None else 0.0

    def f(u):
        b = math.sin(u * math.pi) * bend + math.sin(u * 14 + ph) * wob
        return (p0[0] + dx * u + nx * b, p0[1] + dy * u + ny * b)
    return f


class Garden(fx5.Effect):
    """蝕の花園：x を中心に床へ花が咲き広がる（grow フレーム）。花びらは紫と赤、間を蝕の筋が這う"""

    def __init__(self, x, r, grow, life, rng):
        self.x, self.r, self.grow, self.life, self.rng = x, r, grow, life, rng
        self.flowers = []
        for k in range(14):
            a = rng.uniform(-1, 1)
            self.flowers.append((x + a * r, rng.uniform(0, 1), int(rng.integers(3, 6)), k % 3, rng.uniform(0, 1) * 0.6))
        self.veins = [(rng.uniform(-1, 1) * r, rng.uniform(0.5, 1.0)) for _ in range(9)]

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = min(1.0, self.t / self.grow)
        fade = min(1.0, (self.life - self.t) / 14)
        y = GROUND
        rr = self.r * g
        L.back.ellipse([self.x - rr, y - rr * 0.16, self.x + rr, y + rr * 0.16], fill=fx5.rgba(VIO[3], 120 * fade))
        rng = np.random.default_rng(self.t // 3)
        for dx, ln in self.veins:                                    # 蝕の筋
            x1 = self.x + dx * g
            L.back.line([(self.x, y), (x1, y + rng.uniform(-2, 2)), (x1 + dx * 0.2 * g, y - 1)],
                        fill=fx5.rgba(VIO[1], 200 * fade))
        for fx_, h, n, kind, d0 in self.flowers:                     # 花（茎が伸びて開く）
            u = max(0.0, min(1.0, (g - d0) / (1 - d0)))
            if u <= 0:
                continue
            xx = self.x + (fx_ - self.x) * g
            top = y - (4 + 10 * h) * u
            L.front.line([(xx, y), (xx, top)], fill=fx5.rgba((80, 20, 60), 230 * fade))
            pal = [RED[2], VIO[2], RED[1]][kind]
            rad = n * u
            for a in range(0, 360, 60):
                px = xx + math.cos(math.radians(a + self.t * 2)) * rad
                py = top + math.sin(math.radians(a + self.t * 2)) * rad * 0.7
                L.front.ellipse([px - 1.2, py - 1.2, px + 1.2, py + 1.2], fill=fx5.rgba(pal, 240 * fade))
            L.front.point((xx, top), fill=fx5.rgba(RED[0], 255 * fade))
            L.glows.append((xx, top, 5, 0.12 * fade))


class Cage(fx5.Effect):
    """幻夢ノ檻：at() を囲む紫の光の格子（下から伸びる）と、足もとで回る紋の輪"""

    def __init__(self, at, r, life):
        self.at, self.r, self.life = at, r, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        x, y = self.at()
        g = 1 - (1 - min(1.0, self.t / 10)) ** 3
        fade = min(1.0, (self.life - self.t) / 8)
        h = 52 * g
        for k in range(10):
            a = math.radians(k * 36 + self.t * 3)
            bx = x + math.cos(a) * self.r
            front = math.sin(a) > 0
            d = L.front if front else L.back
            d.line([(bx, GROUND), (bx, GROUND - h)], fill=fx5.rgba(VIO[1] if front else VIO[2], (230 if front else 150) * fade))
            d.point((bx, GROUND - h - 1), fill=fx5.rgba(VIO[0], 255 * fade))
        for yy in (GROUND - h, GROUND - h * 0.5):
            pts = [(x + math.cos(math.radians(a)) * self.r, yy + math.sin(math.radians(a)) * self.r * 0.25) for a in range(0, 361, 15)]
            L.front.line(pts, fill=fx5.rgba(VIO[1], 200 * fade))
        pts = [(x + math.cos(math.radians(a - self.t * 4)) * (self.r + 6), GROUND + math.sin(math.radians(a - self.t * 4)) * (self.r + 6) * 0.22)
               for a in range(0, 361, 10)]
        L.back.line(pts, fill=fx5.rgba(RED[2], 220 * fade))
        L.glows.append((x, GROUND - h * 0.5, self.r * 1.6, 0.3 * fade))


class GiantButterfly(fx5.Effect):
    """終焔の蝶：大きな炎の蝶。form フレームで羽を広げ、その後 path(u) にそって fly フレームで飛ぶ。
    hold_at：飛ぶ途中で止まる位置（ぶつかり合い）"""

    def __init__(self, x, y, size, form, life, rng):
        self.x, self.y, self.size, self.form, self.life, self.rng = x, y, size, form, life, rng
        self.spawn = []
        self.tx, self.ty = x, y

    def move(self, x, y):
        self.tx, self.ty = x, y

    def update(self):
        self.t += 1
        self.x += (self.tx - self.x) * 0.35
        self.y += (self.ty - self.y) * 0.35
        if self.t % 2 == 0:                                           # 羽の縁から舞う火の粉
            a = self.rng.uniform(0, math.tau)
            s = self.size * min(1.0, self.t / self.form)
            self.spawn.append(fx5.Particles([(self.x + math.cos(a) * s, self.y + math.sin(a) * s * 0.7,
                                              self.rng.uniform(-0.5, 0.5), -self.rng.uniform(0.2, 0.9), 18,
                                              EMBER[int(self.rng.integers(0, 4))], 1)], drag=0.97))
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / self.form)) ** 3
        s = self.size * g
        flap = 0.75 + 0.25 * math.cos(self.t * 0.35)
        x, y = self.x, self.y
        fade = min(1.0, (self.life - self.t) / 6)
        for side in (-1, 1):                                          # 上の羽・下の羽
            up = [(x, y - 2), (x + side * s * 0.45 * flap, y - s * 0.95), (x + side * s * 1.05 * flap, y - s * 0.85),
                  (x + side * s * 0.95 * flap, y - s * 0.2), (x + side * 2, y)]
            lo = [(x, y + 1), (x + side * s * 0.75 * flap, y + s * 0.15), (x + side * s * 0.65 * flap, y + s * 0.75),
                  (x + side * s * 0.2 * flap, y + s * 0.6)]
            L.front.polygon(up, fill=fx5.rgba(RED[3], 200 * fade), outline=fx5.rgba(RED[1], 255 * fade))
            L.front.polygon(lo, fill=fx5.rgba(VIO[3], 200 * fade), outline=fx5.rgba(VIO[1], 255 * fade))
            inner = [(x + (px - x) * 0.6, y + (py - y) * 0.6) for px, py in up]
            L.front.polygon(inner, fill=fx5.rgba(RED[2], 220 * fade))
            inner2 = [(x + (px - x) * 0.55, y + (py - y) * 0.55) for px, py in lo]
            L.front.polygon(inner2, fill=fx5.rgba(VIO[2], 220 * fade))
            rng = np.random.default_rng(self.t // 2 + (side > 0) * 99)
            for _ in range(4):                                        # 羽脈（光る筋）
                k = rng.uniform(0.3, 0.9)
                L.front.line([(x, y), (x + side * s * k * flap, y - s * rng.uniform(0.1, 0.8))],
                             fill=fx5.rgba(RED[1], 200 * fade))
        L.front.line([(x, y - s * 0.3), (x, y + s * 0.45)], fill=fx5.rgba(RED[0], 255 * fade), width=2)
        L.glows.append((x, y, s * 1.6, 0.55 * fade))
