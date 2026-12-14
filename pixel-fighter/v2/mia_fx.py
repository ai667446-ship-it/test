# -*- coding: utf-8 -*-
"""白夜ミア（氣・金）とベリアル（闇・紫）の技のエフェクト（全部ドット絵、fx5 の部品）。"""
import math

import numpy as np

import fx5
from anim import GROUND

KI = [(255, 252, 230), (255, 226, 110), (240, 180, 40), (150, 96, 10)]          # 氣（白金→金）
DARK = [(236, 220, 255), (170, 100, 255), (100, 40, 190), (30, 10, 50)]         # 闇（白紫→紫→黒紫）
SMOKE = [(60, 34, 90), (40, 22, 64), (24, 14, 40), (90, 54, 130)]


def burst(rng, x, y, n, speed, cols, life=(10, 24), dir=None, spread=math.pi, grav=0.06, front=True, size=(1, 2)):
    return fx5.Particles(fx5.burst(rng, x, y, n, speed, cols, life, dir=dir, spread=spread, size=size), grav=grav,
                         drag=0.94, front=front)


def smoke(rng, x, y, n, r=6, up=0.5, life=(24, 44), front=False):
    """闇の煙：ゆっくり上る黒紫のかたまり"""
    pts = []
    for _ in range(n):
        pts.append((x + rng.uniform(-r, r), y + rng.uniform(-r, r) * 0.6, rng.uniform(-0.3, 0.3), -rng.uniform(0.1, up),
                    int(rng.uniform(*life)), SMOKE[int(rng.integers(0, 4))], int(rng.integers(2, 4))))
    return fx5.Particles(pts, drag=0.97, front=front)


class Streak(fx5.Effect):
    """拳の軌跡：前へ伸びる太い光の線（d=1 右・-1 左）。cols は内→外の色"""

    def __init__(self, x, y, d, length, life, w, cols, ang=0.0):
        self.x, self.y, self.d, self.len, self.life, self.w, self.cols, self.ang = x, y, d, length, life, w, cols, ang

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        ln = self.len * (0.4 + 0.6 * min(1.0, self.t / 2))
        ca, sa = math.cos(self.ang), math.sin(self.ang)
        x0 = self.x - self.d * ln * (0.6 + 0.4 * u) * ca
        y0 = self.y - ln * (0.6 + 0.4 * u) * sa
        x1, y1 = self.x + self.d * 4 * ca, self.y + 4 * sa
        al = 255 * (1 - u)
        for k, (wd, col) in enumerate(((self.w + 2, self.cols[2]), (self.w, self.cols[1]), (max(1, self.w - 2), self.cols[0]))):
            L.front.line([(x0 + self.d * k * 3 * ca, y0 + k * 3 * sa), (x1, y1)], fill=fx5.rgba(col, al), width=int(wd))
        L.glows.append((x1, y1, 10 + self.w * 2, 0.35 * (1 - u)))


class Arc(fx5.Effect):
    """蹴りの弧：中心 (x, y)・半径 r・角度 a0→a1（度）を描く三日月"""

    def __init__(self, x, y, r, a0, a1, life, w, cols, sq=0.7):
        self.x, self.y, self.r, self.a0, self.a1, self.life, self.w, self.cols, self.sq = x, y, r, a0, a1, life, w, cols, sq

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        g = min(1.0, (self.t + 1) / 3)
        a_end = self.a0 + (self.a1 - self.a0) * g
        al = 255 * (1 - u) ** 1.2
        n = 16
        for k, (wd, col) in enumerate(((self.w + 2, self.cols[2]), (self.w, self.cols[1]), (max(1, self.w - 2), self.cols[0]))):
            pts = []
            for j in range(n + 1):
                a = math.radians(self.a0 + (a_end - self.a0) * j / n)
                rr = self.r - k
                pts.append((self.x + math.cos(a) * rr, self.y + math.sin(a) * rr * self.sq))
            L.front.line(pts, fill=fx5.rgba(col, al), width=int(wd))
        a = math.radians(a_end)
        L.glows.append((self.x + math.cos(a) * self.r, self.y + math.sin(a) * self.r * self.sq, 12, 0.3 * (1 - u)))


class Circle(fx5.Effect):
    """召喚の陣：床に紫と金の二重の輪と文字の点（grow で広がる）。fade で消える"""

    def __init__(self, x, r, life, grow=10):
        self.x, self.r, self.life, self.grow = x, r, life, grow

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / self.grow)) ** 3
        fade = min(1.0, (self.life - self.t) / 10)
        r = self.r * g
        for rr, col, al in ((r, DARK[1], 230), (r * 0.78, KI[1], 200), (r * 0.55, DARK[2], 200)):
            L.back.ellipse([self.x - rr, GROUND - rr * 0.22, self.x + rr, GROUND + rr * 0.22], outline=fx5.rgba(col, al * fade))
        for k in range(12):
            a = math.radians(k * 30 + self.t * 3)
            L.back.point((self.x + math.cos(a) * r * 0.9, GROUND + math.sin(a) * r * 0.2), fill=fx5.rgba(KI[0], 255 * fade))
        for k in range(5):                                       # 星形
            a0, a1 = math.radians(k * 144 - self.t * 2), math.radians((k + 1) * 144 - self.t * 2)
            L.back.line([(self.x + math.cos(a0) * r * 0.55, GROUND + math.sin(a0) * r * 0.12),
                         (self.x + math.cos(a1) * r * 0.55, GROUND + math.sin(a1) * r * 0.12)], fill=fx5.rgba(DARK[1], 200 * fade))
        L.glows.append((self.x, GROUND - 4, r * 1.2, 0.3 * fade))


class Wings(fx5.Effect):
    """黒翼：at() → (x, y, d) の背から生える黒紫の翼（ぎざぎざ）。羽ばたき・紫の縁"""

    def __init__(self, at, life, size=30):
        self.at, self.life, self.size = at, life, size

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        x, y, d = self.at()
        g = 1 - (1 - min(1.0, self.t / 6)) ** 3
        fade = min(1.0, (self.life - self.t) / 6)
        s = self.size * g
        flap = math.sin(self.t * 0.5) * 0.25
        for side, dd in ((-1, L.back), (1, L.back)):
            pts = [(x, y)]
            for k in range(6):
                u = k / 5
                a = math.radians(-150 + side * 0 - 40 * u + flap * 40) if side < 0 else math.radians(-110 - 50 * u - flap * 40)
                rr = s * (0.6 + 0.4 * (k % 2 == 0))
                pts.append((x - d * math.cos(a) * rr * (1.2 if side < 0 else 0.8) * -1, y + math.sin(a) * rr))
            pts.append((x - d * 6, y + 4))
            dd.polygon(pts, fill=fx5.rgba(SMOKE[2], 230 * fade), outline=fx5.rgba(DARK[1], 230 * fade))
        L.glows.append((x, y - s * 0.4, s, 0.2 * fade))


class Beam(fx5.Effect):
    """魔神共鳴：金と紫の 2 本の光がより合わさった太い光線（x0 → x1）"""

    def __init__(self, x0, y, x1, life, w=10):
        self.x0, self.y, self.x1, self.life, self.w = x0, y, x1, life, w

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = min(1.0, self.t / 4)
        fade = min(1.0, (self.life - self.t) / 6)
        x1 = self.x0 + (self.x1 - self.x0) * g
        w = self.w * (0.7 + 0.3 * math.sin(self.t * 1.3)) * fade
        L.front.rectangle([self.x0, self.y - w, x1, self.y + w], fill=fx5.rgba(DARK[2], 200 * fade))
        L.front.rectangle([self.x0, self.y - w * 0.6, x1, self.y + w * 0.6], fill=fx5.rgba(KI[2], 230 * fade))
        L.front.rectangle([self.x0, self.y - w * 0.25, x1, self.y + w * 0.25], fill=fx5.rgba(KI[0], 255 * fade))
        n = 24
        for k, col in enumerate((KI[1], DARK[1])):                     # より合わさる 2 本
            pts = []
            for j in range(n + 1):
                xx = self.x0 + (x1 - self.x0) * j / n
                pts.append((xx, self.y + math.sin(j * 0.9 + self.t * 0.8 + k * math.pi) * w * 1.1))
            L.front.line(pts, fill=fx5.rgba(col, 255 * fade), width=2)
        for j in range(0, int(abs(x1 - self.x0)), 16):
            L.glows.append((self.x0 + j * (1 if x1 > self.x0 else -1), self.y, w * 2.4, 0.25 * fade))


class GiantDemon(fx5.Effect):
    """終焉ノ双王：背後に浮かぶ巨大な悪魔の上半身（角・燃える目・両の手）の影。life で現れて消える"""

    def __init__(self, x, y, size, life):
        self.x, self.y, self.s, self.life = x, y, size, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / 14)) ** 3
        fade = min(1.0, (self.life - self.t) / 8)
        a = 200 * g * fade
        s = self.s * (0.85 + 0.15 * g)
        x, y = self.x, self.y + (1 - g) * 20
        d = L.back
        # 体と肩
        d.polygon([(x - s, y + s * 1.2), (x - s * 0.9, y + s * 0.2), (x - s * 0.4, y - s * 0.1), (x + s * 0.4, y - s * 0.1),
                   (x + s * 0.9, y + s * 0.2), (x + s, y + s * 1.2)], fill=fx5.rgba(SMOKE[2], a), outline=fx5.rgba(DARK[2], a))
        # 頭と角
        d.ellipse([x - s * 0.28, y - s * 0.62, x + s * 0.28, y - s * 0.05], fill=fx5.rgba(SMOKE[1], a), outline=fx5.rgba(DARK[1], a))
        for sd in (-1, 1):
            d.polygon([(x + sd * s * 0.18, y - s * 0.5), (x + sd * s * 0.55, y - s * 1.0), (x + sd * s * 0.3, y - s * 0.42)],
                      fill=fx5.rgba((246, 244, 240), a))
            ex, ey = x + sd * s * 0.11, y - s * 0.33                   # 燃える目
            d.ellipse([ex - 2, ey - 1, ex + 2, ey + 1], fill=fx5.rgba((255, 170, 60), 255 * g * fade))
            L.glows.append((ex, ey, 6, 0.4 * g * fade))
            # 両の手（開いた指）
            hx, hy = x + sd * s * 1.25, y + s * 0.25
            d.ellipse([hx - s * 0.22, hy - s * 0.18, hx + s * 0.22, hy + s * 0.18], fill=fx5.rgba(SMOKE[1], a),
                      outline=fx5.rgba(DARK[1], a))
            for f in range(4):
                ang = math.radians(-60 - f * 25) if sd > 0 else math.radians(-120 + f * 25)
                d.line([(hx, hy), (hx + math.cos(ang) * s * 0.42, hy + math.sin(ang) * s * 0.42)], fill=fx5.rgba(DARK[1], a),
                       width=3)
        L.glows.append((x, y, s * 1.4, 0.3 * g * fade))


class BackRing(fx5.Ring):
    """広がる輪をキャラの後ろ（背面）に描く：顔や攻撃を隠さない"""

    def draw(self, L):
        u = self.t / self.life
        r = self.r * (0.3 + 0.9 * (1 - (1 - u) ** 2))
        w = max(1, int(2 * (1 - u)))
        L.back.ellipse([self.x - r, self.y - r * self.sq, self.x + r, self.y + r * self.sq],
                       outline=fx5.rgba(self.col, 220 * (1 - u)), width=w)


class ImpactSpark(fx5.Effect):
    """当たりの火花：当たった向き（d）へ長く伸びる星形の閃光＋同じ向きへ飛ぶ火花の線＋向こう側に開く衝撃の弧。
    光るだけにせず「どちらから・どれだけ重く」当たったかを形で見せる。power 1＝連打、2＝強打、3＝大技"""

    def __init__(self, rng, x, y, d, power, cols, ang=0.0):
        self.x, self.y, self.d, self.p, self.cols, self.ang = x, y, d, power, cols, ang
        self.life = 5 + 3 * power
        n = 4 + 4 * power
        self.sp = []
        for _ in range(n):                                     # 火花：当たった向きへ ±40° に飛ぶ線
            a = ang + rng.uniform(-0.7, 0.7)
            v = rng.uniform(2.0, 4.0) * (0.8 + 0.4 * power)
            self.sp.append([x, y, d * v * math.cos(a), v * math.sin(a) - rng.uniform(0, 0.8), int(rng.uniform(4, 7 + 2 * power))])
        self.spikes = [(ang + (0 if d > 0 else math.pi), 1.0)] + \
                      [(rng.uniform(0, math.tau), rng.uniform(0.35, 0.6)) for _ in range(3 + power)]

    def update(self):
        self.t += 1
        for q in self.sp:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.86
            q[3] = q[3] * 0.86 + 0.12
            q[4] -= 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        x, y, P = self.x, self.y, self.p
        if self.t < 3 + P:                                      # 星形の閃光（最初の数フレームだけ）
            k = 1 - self.t / (3 + P)
            R = (5 + 5 * P) * (0.6 + 0.4 * k)
            for a, s in self.spikes:
                ex, ey = x + math.cos(a) * R * s * 1.6, y + math.sin(a) * R * s * 0.9
                nx, ny = -math.sin(a) * (1 + P * 0.6), math.cos(a) * (1 + P * 0.6)
                L.front.polygon([(x + nx, y + ny), (ex, ey), (x - nx, y - ny)], fill=fx5.rgba(self.cols[1], 255 * k))
                L.front.line([(x, y), (ex, ey)], fill=fx5.rgba(self.cols[0], 255 * k))
            L.front.ellipse([x - 2 - P, y - 2 - P, x + 2 + P, y + 2 + P], fill=fx5.rgba(self.cols[0], 255 * k))
        for sx, sy, vx, vy, lf in self.sp:                     # 火花の線（速さの分だけ尾を引く）
            if lf > 0:
                L.front.line([(sx - vx * 1.4, sy - vy * 1.4), (sx, sy)], fill=fx5.rgba(self.cols[1 if lf > 3 else 2], 255))
        if P >= 2:                                              # 向こう側に開く衝撃の弧（背面に描く）
            r = (8 + 8 * P) * (0.4 + 0.8 * u)
            c = x + self.d * r * 0.3
            a0 = -60 if self.d > 0 else 120
            L.back.arc([c - r * 0.6, y - r, c + r * 0.6, y + r], a0, a0 + 120, fill=fx5.rgba(self.cols[1], 230 * (1 - u)),
                       width=max(1, int(3 - 2 * u)))
        L.glows.append((x, y, 6 + 5 * P, 0.3 * (1 - u)))
