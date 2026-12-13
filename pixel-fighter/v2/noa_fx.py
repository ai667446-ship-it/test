# -*- coding: utf-8 -*-
"""雷神 ノア（金の雷）のエフェクトと舞台。すべてドット（舞台座標 320×240 で描いて拡大）。

  city_stage   政府の街の夜：雷雲、紫の空、光る窓のビル群と中央の塔（部隊章）、黒い石の床に金の縁
  Bolt         稲妻（白い芯＋金の縁＋枝）
  Crackle      体にまとわりつく小さな電撃
  Rune         床の雷の陣（登場・勝利）
  Pillar       落雷の柱
  Thrust       雷槍の突きの光の筋（前へ伸びる槍形の閃光）
  Sweep        迅雷斬：横一閃の金の弧（厚い三日月）
  Dome         雷幕：半球の雷の障壁（六角の網目に電撃が走る）
  Chains       雷鎖：光の鎖が伸びて相手を巻き、締めつける
  Shock        雷鳴波：前へ飛ぶ縦長の輪（3 重）
  GiantSpear   雷神ノ裁：空に巨大な雷槍が形を成し、落ちて突き立つ
  sparks       金と白の火花
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import fx5
from anim import GROUND

CORE = (255, 255, 255)
GOLD = [(150, 90, 10), (240, 170, 40), (255, 220, 110), (255, 246, 200)]
PURP = (150, 110, 255)


# ------------------------------------------------------------------ 舞台
def city_stage(size, seed=5):
    w, h = size
    rng = np.random.default_rng(seed)
    yy = np.arange(h)[:, None].astype(np.float32)
    top, hor = np.array([10, 8, 26], np.float32), np.array([58, 40, 104], np.float32)
    u = np.clip(yy / (GROUND - 30), 0, 1)
    base = top + (hor - top) * u[..., None] ** 1.3
    a = np.broadcast_to(base[:, None, :], (h, w, 3)).copy()
    dith = (np.add.outer(np.arange(h), np.arange(w)) % 2 == 0)
    for k in range(3):                                       # 雷雲の帯
        cy = 16 + k * 22
        ph = rng.uniform(0, 6)
        xs = np.arange(w)
        edge = cy + 6 * np.sin(xs * 0.05 + ph) + 3 * np.sin(xs * 0.14 + ph * 2)
        col = np.array([26 + k * 6, 22 + k * 6, 56 + k * 10])
        for x in range(w):
            y0, y1 = int(edge[x] - 10), int(edge[x])
            a[max(0, y0):y1, x] = col
            if 0 <= y1 < h and dith[y1, x]:
                a[y1, x] = col
            if 0 <= y0 - 1 < h:
                a[y0 - 1, x] = col + np.array([40, 30, 50])
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    # 遠いビル（紫の影）→ 近いビル（黒・光る窓）
    for layer, (col, hmin, hmax, win) in enumerate((((40, 30, 78), 30, 70, (120, 96, 170)),
                                                   ((18, 14, 34), 20, 56, (255, 206, 100)))):
        x = -rng.integers(0, 10)
        while x < w:
            bw = int(rng.integers(12, 26))
            bh = int(rng.integers(hmin, hmax))
            if layer == 1 and abs(x + bw / 2 - w / 2) < 30:
                bh = min(bh, 30)
            y0 = GROUND - bh
            d.rectangle([x, y0, x + bw, GROUND], fill=col + (255,))
            if rng.random() < 0.4:
                d.rectangle([x + bw // 2 - 1, y0 - 6, x + bw // 2, y0], fill=col + (255,))
            for wy in range(y0 + 3, GROUND - 3, 4):
                for wx in range(x + 2, x + bw - 1, 3):
                    if rng.random() < (0.35 if layer else 0.25):
                        d.point((wx, wy), fill=win + (255,))
            x += bw + int(rng.integers(0, 4))
    # 中央の塔（政府庁舎）：尖塔と金の部隊章
    tx = w // 2
    d.polygon([(tx - 12, GROUND), (tx - 9, GROUND - 92), (tx - 4, GROUND - 100), (tx, GROUND - 124),
               (tx + 4, GROUND - 100), (tx + 9, GROUND - 92), (tx + 12, GROUND)], fill=(14, 10, 28, 255))
    for wy in range(GROUND - 88, GROUND - 4, 5):
        for wx in (tx - 6, tx - 2, tx + 2, tx + 5):
            if rng.random() < 0.45:
                d.point((wx, wy), fill=(255, 214, 110, 255))
    for p in ((tx, GROUND - 82), (tx - 1, GROUND - 81), (tx + 1, GROUND - 81), (tx, GROUND - 80), (tx - 1, GROUND - 79),
              (tx - 3, GROUND - 83), (tx + 3, GROUND - 83), (tx - 4, GROUND - 84), (tx + 4, GROUND - 84)):
        d.point(p, fill=(255, 220, 110, 255))
    # 床：黒い石、金の縁、目地
    d.rectangle([0, GROUND, w, h], fill=(20, 18, 32, 255))
    d.line([(0, GROUND), (w, GROUND)], fill=(214, 166, 60, 255))
    for x in range(-40, w, 24):
        d.line([(x, GROUND + 1), (x - 14, h)], fill=(30, 26, 46, 255))
    for y in (GROUND + 9, GROUND + 22, GROUND + 40):
        d.line([(0, y), (w, y)], fill=(30, 26, 46, 255))
    return img


# ------------------------------------------------------------------ 雷
def zigzag(rng, x0, y0, x1, y1, step=5, jit=3.0):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
    nx, ny = -(y1 - y0), (x1 - x0)
    L = math.hypot(nx, ny) or 1
    nx, ny = nx / L, ny / L
    pts = [(x0, y0)]
    for j in range(1, n):
        u = j / n
        o = rng.uniform(-jit, jit)
        pts.append((x0 + (x1 - x0) * u + nx * o, y0 + (y1 - y0) * u + ny * o))
    pts.append((x1, y1))
    return pts


class Bolt(fx5.Effect):
    def __init__(self, p0, p1, life=12, w=1, seed=0, branches=2, jit=3.0, front=True, delay=0, col=None):
        self.p0, self.p1, self.life, self.w, self.seed = p0, p1, life, w, seed
        self.br, self.jit, self.front, self.delay = branches, jit, front, delay
        self.col = col or GOLD

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life + self.delay

    def draw(self, L):
        k = self.t - self.delay
        if k < 0:
            return
        rng = np.random.default_rng(self.seed * 977 + k // 2)
        p0 = self.p0() if callable(self.p0) else self.p0
        p1 = self.p1() if callable(self.p1) else self.p1
        pts = zigzag(rng, *p0, *p1, jit=self.jit)
        fade = 1 - k / self.life
        d = L.front if self.front else L.back
        a = 255 * min(1.0, fade * 1.6)
        c = self.col
        d.line(pts, fill=fx5.rgba(c[1], a * 0.8), width=self.w + 2)
        d.line(pts, fill=fx5.rgba(c[3], a), width=self.w + 1)
        d.line(pts, fill=fx5.rgba(CORE, a), width=self.w)
        for _ in range(self.br):
            j = int(rng.integers(1, max(2, len(pts) - 1)))
            bx, by = pts[j]
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
            ln = rng.uniform(6, 16)
            bp = zigzag(rng, bx, by, bx + math.cos(ang) * ln, by + math.sin(ang) * ln, step=3, jit=1.5)
            d.line(bp, fill=fx5.rgba(c[2], a * 0.9), width=1)
        L.glows.append(((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, 10 + 4 * self.w, 0.3 * fade))


class Crackle(fx5.Effect):
    def __init__(self, fn, frames, r=14, n=2, seed=0, h=26):
        self.fn, self.frames, self.r, self.n, self.seed, self.h = fn, frames, r, n, seed, h

    def update(self):
        self.t += 1
        self.dead = self.t >= self.frames

    def draw(self, L):
        if self.t % 2:
            return
        rng = np.random.default_rng(self.seed * 31 + self.t)
        cx, cy = self.fn()
        for _ in range(self.n):
            x0, y0 = cx + rng.uniform(-self.r, self.r), cy - rng.uniform(0, self.h)
            ang = rng.uniform(0, math.tau)
            ln = rng.uniform(5, 11)
            pts = zigzag(rng, x0, y0, x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln, step=3, jit=1.6)
            L.front.line(pts, fill=fx5.rgba(GOLD[2], 230), width=1)
            L.front.point(pts[len(pts) // 2], fill=fx5.rgba(CORE, 255))


class Rune(fx5.Effect):
    """床の雷の陣：二重の輪と、輪の間の文字のような刻み。輪の上を電撃が回る"""

    def __init__(self, x, r, frames, seed=0):
        self.x, self.r, self.frames, self.seed = x, r, frames, seed

    def update(self):
        self.t += 1
        self.dead = self.t >= self.frames

    def draw(self, L):
        g = 1 - (1 - min(1, self.t / 14)) ** 3
        fade = min(1.0, (self.frames - self.t) / 14)
        r = self.r * g
        y, sq = GROUND - 1, 0.26
        a = 255 * fade
        L.back.ellipse([self.x - r, y - r * sq, self.x + r, y + r * sq], fill=fx5.rgba(GOLD[0], 80 * fade))
        for rr, col in ((r, GOLD[3]), (r * 0.78, GOLD[2]), (r * 0.4, GOLD[1])):
            L.back.ellipse([self.x - rr, y - rr * sq, self.x + rr, y + rr * sq], outline=fx5.rgba(col, a))
        for k in range(16):                                   # 輪の間の刻み
            an = k / 16 * math.tau - self.t * 0.03
            p0 = (self.x + math.cos(an) * r * 0.8, y + math.sin(an) * r * 0.8 * sq)
            p1 = (self.x + math.cos(an) * r * 0.96, y + math.sin(an) * r * 0.96 * sq)
            L.back.line([p0, p1], fill=fx5.rgba(GOLD[2], a * 0.8))
        rng = np.random.default_rng(self.seed + self.t // 2)
        for k in range(5):
            an = self.t * 0.12 + k * math.tau / 5
            p0 = (self.x + math.cos(an) * r, y + math.sin(an) * r * sq)
            p1 = (self.x + math.cos(an + 0.5) * r, y + math.sin(an + 0.5) * r * sq)
            L.front.line(zigzag(rng, *p0, *p1, step=3, jit=1.5), fill=fx5.rgba(CORE, a), width=1)
        L.glows.append((self.x, y, r * 0.8, 0.25 * fade))


class Pillar(fx5.Effect):
    def __init__(self, x, w, life=16, seed=0, top=-20):
        self.x, self.w, self.life, self.seed, self.top = x, w, life, seed, top

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        fade = 1 - self.t / self.life
        rng = np.random.default_rng(self.seed * 13 + self.t // 2)
        pts = zigzag(rng, self.x + rng.uniform(-6, 6), self.top, self.x, GROUND - 1, step=7, jit=4)
        a = 255 * min(1, fade * 1.5)
        for w_, col in ((self.w + 4, GOLD[1]), (self.w + 2, GOLD[3]), (self.w, CORE)):
            L.front.line(pts, fill=fx5.rgba(col, a * (0.7 if col == GOLD[1] else 1)), width=w_)
        r = 6 + self.w * 3 * (1 - fade)
        L.front.ellipse([self.x - r * 1.6, GROUND - r * 0.4, self.x + r * 1.6, GROUND + r * 0.4],
                        fill=fx5.rgba(CORE, a * 0.8))
        L.glows.append((self.x, GROUND - 30, 20 + self.w * 4, 0.6 * fade))


def sparks(rng, x, y, n, speed, life=(10, 24), dir=None, spread=math.pi, up=0.0):
    cols = [CORE, GOLD[3], GOLD[2], GOLD[1]]
    return fx5.Particles(fx5.burst(rng, x, y, n, speed, cols, life, dir=dir, spread=spread, size=(1, 2), up=up),
                         grav=0.12, drag=0.95)


# ------------------------------------------------------------------ 槍の技
class Thrust(fx5.Effect):
    """突きの閃光：(x, y) から向き d へ、槍形に細く伸びて消える"""

    def __init__(self, x, y, d, length=46, life=9, w=3, seed=0):
        self.x, self.y, self.d, self.len, self.life, self.w, self.seed = x, y, d, length, life, w, seed

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        g = 1 - (1 - min(1.0, self.t / 3)) ** 2
        ln = self.len * g
        x1 = self.x + self.d * ln
        hw = self.w * (1 - u)
        a = 255 * (1 - u)
        poly = [(self.x, self.y - hw), (x1 - self.d * 6, self.y - hw * 0.6), (x1, self.y), (x1 - self.d * 6, self.y + hw * 0.6),
                (self.x, self.y + hw)]
        L.front.polygon(poly, fill=fx5.rgba(GOLD[2], a * 0.8))
        L.front.line([(self.x, self.y), (x1, self.y)], fill=fx5.rgba(CORE, a))
        for k in (-1, 1):                                     # 両脇の速度線
            yy = self.y + k * (hw + 2)
            L.front.line([(self.x + self.d * ln * 0.2, yy), (self.x + self.d * ln * 0.7, yy)], fill=fx5.rgba(GOLD[3], a * 0.6))
        L.glows.append((x1, self.y, 8, 0.4 * (1 - u)))


class Sweep(fx5.Effect):
    """迅雷斬：厚い三日月形の金の弧が横一閃し、外側に電撃のぎざぎざ"""

    def __init__(self, x, y, r, a0, a1, life=18, seed=0, sq=0.5):
        self.x, self.y, self.r, self.a0, self.a1, self.life, self.seed, self.sq = x, y, r, a0, a1, life, seed, sq

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        g = min(1.0, self.t / 4)
        fade = 1 - u
        n = 40
        a_end = self.a0 + (self.a1 - self.a0) * g
        rng = np.random.default_rng(self.seed + self.t // 2)
        outer, inner, zz = [], [], []
        for k in range(n + 1):
            v = k / n
            an = math.radians(self.a0 + (a_end - self.a0) * v)
            th = 7 * math.sin(v * math.pi) * fade + 1
            r = self.r + 4 * u
            outer.append((self.x + math.cos(an) * r, self.y + math.sin(an) * r * self.sq))
            inner.append((self.x + math.cos(an) * (r - th), self.y + math.sin(an) * (r - th) * self.sq))
            zz.append((self.x + math.cos(an) * (r + 2 + rng.uniform(0, 3)), self.y + math.sin(an) * (r + 2 + rng.uniform(0, 3)) * self.sq))
        L.front.polygon(outer + inner[::-1], fill=fx5.rgba(GOLD[2], 220 * fade))
        L.front.line(outer, fill=fx5.rgba(CORE, 255 * fade), width=1)
        L.front.line(zz[::2], fill=fx5.rgba(GOLD[3], 200 * fade), width=1)
        mid = outer[n // 2]
        L.glows.append((mid[0], mid[1], self.r * 0.6, 0.45 * fade))


class Dome(fx5.Effect):
    """雷幕：半球の障壁。縁は金、面は六角の網目（点）、表面を電撃が走る。block() で受けた所が光る"""

    def __init__(self, x, r, life, rng):
        self.x, self.r, self.life, self.rng = x, r, life, rng
        self.spawn = []
        self.hit = None

    def block(self, px, py):
        self.hit = (px, py, self.t)
        self.spawn.append(sparks(self.rng, px, py, 16, 2.6, dir=0.0, spread=1.1))

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / 8)) ** 3
        fade = min(1.0, (self.life - self.t) / 10)
        r = self.r * g
        y = GROUND
        hit = self.hit is not None and self.t - self.hit[2] < 6
        for yy in range(int(y - r), int(y)):                  # 面：六角の網目（ずらした点の格子）
            row = (yy - int(y - r))
            for xx in range(int(self.x - r), int(self.x + r) + 1):
                ex, ey = (xx - self.x) / r, (yy - y) / r
                if ex * ex + ey * ey >= 0.98:
                    continue
                if row % 4 == 0 and (xx + (row // 4) * 2) % 4 == 0:
                    L.front.point((xx, yy), fill=fx5.rgba(GOLD[2], (200 if hit else 110) * fade))
        pts = [(self.x + math.cos(math.radians(a)) * r, y - math.sin(math.radians(a)) * r) for a in range(0, 181, 6)]
        L.front.line(pts, fill=fx5.rgba(GOLD[3], 255 * fade), width=1)
        inner = [(self.x + math.cos(math.radians(a)) * r * 0.93, y - math.sin(math.radians(a)) * r * 0.93) for a in range(0, 181, 6)]
        L.front.line(inner, fill=fx5.rgba(GOLD[1], 180 * fade), width=1)
        rng = np.random.default_rng(self.t // 2)
        for k in range(2):                                    # 表面を走る電撃
            a0 = rng.uniform(10, 170)
            p0 = (self.x + math.cos(math.radians(a0)) * r, y - math.sin(math.radians(a0)) * r)
            p1 = (self.x + math.cos(math.radians(a0 + 30)) * r * 0.6, y - math.sin(math.radians(a0 + 30)) * r * 0.6)
            L.front.line(zigzag(rng, *p0, *p1, step=3, jit=1.5), fill=fx5.rgba(CORE, 230 * fade))
        L.glows.append((self.x, y - r * 0.5, r, (0.25 + (0.3 if hit else 0)) * fade))


class Chains(fx5.Effect):
    """雷鎖：src() から dst() へ光の鎖が 3 本伸び（grow フレーム）、相手の体を巻いて締めつける。break_() で砕ける"""

    def __init__(self, src, dst, grow, life, rng):
        self.src, self.dst, self.grow, self.life, self.rng = src, dst, grow, life, rng
        self.spawn = []
        self.broken = False

    def break_(self):
        x, y = self.dst()
        self.spawn.append(sparks(self.rng, x, y - 10, 40, 3.2))
        for k in range(3):
            self.spawn.append(fx5.Ring(x, y - 6 - k * 8, 14, GOLD[3], 10, sq=0.35))
        self.dead = True

    def update(self):
        self.t += 1
        self.dead = self.dead or self.t >= self.life

    def _chain(self, L, p0, p1, a, sag, k):
        n = max(2, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / 3))
        for j in range(n + 1):
            v = j / n
            x = p0[0] + (p1[0] - p0[0]) * v
            y = p0[1] + (p1[1] - p0[1]) * v + sag * math.sin(v * math.pi)
            col = GOLD[3] if (j + k) % 2 else GOLD[1]
            if (j + k) % 2:
                L.front.point((x, y), fill=fx5.rgba(col, a))
                L.front.point((x, y - 1), fill=fx5.rgba(col, a * 0.6))
            else:
                L.front.rectangle([x - 1, y - 1, x + 1, y + 1], outline=fx5.rgba(col, a))

    def draw(self, L):
        s, d = self.src(), self.dst()
        g = min(1.0, self.t / self.grow)
        fade = min(1.0, (self.life - self.t) / 8)
        a = 255 * fade
        for k, (dy, sag) in enumerate(((-18, -6), (-8, 4), (2, 8))):
            tgt = (d[0], d[1] + dy)
            p1 = (s[0] + (tgt[0] - s[0]) * g, s[1] + (tgt[1] - s[1]) * g)
            self._chain(L, s, p1, a, sag * (1 - g * 0.5), k + self.t // 3)
        if g >= 1:                                            # 体に巻きつく輪（締めつけで縮む）
            tight = min(1.0, (self.t - self.grow) / 10)
            for k, dy in enumerate((-18, -8, 2)):
                rx = 12 - 4 * tight
                cy = d[1] + dy
                pts = [(d[0] + math.cos(an) * rx, cy + math.sin(an) * rx * 0.3) for an in np.linspace(0, math.tau, 24)]
                for j, p in enumerate(pts):
                    if (j + self.t // 2 + k) % 2:
                        L.front.point(p, fill=fx5.rgba(GOLD[3], a))
            if self.t % 4 < 2:
                L.glows.append((d[0], d[1] - 8, 16, 0.35 * fade))


class Shock(fx5.Effect):
    """雷鳴波：縦長の輪（3 重）が x0 → x1 へ飛ぶ。輪の縁は金と白、後ろに電撃の尾"""

    def __init__(self, x0, x1, y, frames, rng, rings=3):
        self.x0, self.x1, self.y, self.n, self.rng, self.rings = x0, x1, y, frames, rng, rings
        self.d = 1 if x1 > x0 else -1
        self.spawn = []

    def update(self):
        self.t += 1
        if self.t == self.n:
            self.spawn.append(sparks(self.rng, self.x1, self.y, 30, 3.4, dir=0.0 if self.d > 0 else math.pi, spread=1.2))
        self.dead = self.t >= self.n + 8

    def draw(self, L):
        for k in range(self.rings):
            u = (self.t - k * 3) / self.n
            if u < 0:
                continue
            if u > 1:
                fade = max(0.0, 1 - (u - 1) * 4)
                u = 1
            else:
                fade = 1.0
            x = self.x0 + (self.x1 - self.x0) * u
            ry = 10 + 10 * u + k * 2
            rx = ry * 0.35
            a = 255 * fade * (1 - 0.2 * k)
            box = [x - rx, self.y - ry, x + rx, self.y + ry]
            L.front.ellipse(box, outline=fx5.rgba(GOLD[2], a), width=2)
            L.front.ellipse([box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1], outline=fx5.rgba(CORE, a * 0.8), width=1)
            L.glows.append((x, self.y, ry, 0.3 * fade))
        u = min(1.0, self.t / self.n)
        x = self.x0 + (self.x1 - self.x0) * u
        rng = np.random.default_rng(self.t // 2)
        if self.t < self.n:
            L.front.line(zigzag(rng, self.x0, self.y, x, self.y, step=5, jit=2.5), fill=fx5.rgba(GOLD[3], 200), width=1)


class GiantSpear(fx5.Effect):
    """雷神ノ裁：空 (x, y_top) に巨大な雷槍が光の線から形を成し（form フレーム）、
    fall フレームで (x, GROUND) へ斜めに落ちて突き立つ。突き立ったあとも光りながら残る"""

    def __init__(self, x0, y0, x1, form, hold, fall, stay, rng, L=110):
        self.x0, self.y0, self.x1, self.form, self.hold, self.fall, self.stay = x0, y0, x1, form, hold, fall, stay
        self.rng, self.L = rng, L
        self.spawn = []
        self.life = form + hold + fall + stay

    def tip(self):
        t = self.t - self.form - self.hold
        u = min(1.0, max(0.0, t / self.fall))
        u = u * u
        return (self.x0 + (self.x1 - self.x0) * u, self.y0 + (GROUND + 6 - self.y0) * u)

    def landed(self):
        return self.t >= self.form + self.hold + self.fall

    def update(self):
        self.t += 1
        if self.t < self.form and self.t % 2 == 0:            # 光の粒が集まる
            tx, ty = self.tip()
            for _ in range(3):
                an = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(30, 60)
                self.spawn.append(fx5.Particles([(tx + math.cos(an) * rr, ty - 40 + math.sin(an) * rr * 0.6,
                                                  -math.cos(an) * rr / 14, -math.sin(an) * rr * 0.6 / 14, 14,
                                                  GOLD[int(self.rng.integers(1, 4))], 1)], drag=1.0))
        self.dead = self.t >= self.life

    def draw(self, L):
        tx, ty = self.tip()
        dx, dy = self.x1 - self.x0, GROUND + 6 - self.y0
        ln = math.hypot(dx, dy) or 1
        ux, uy = dx / ln, dy / ln
        nx, ny = -uy, ux
        g = min(1.0, self.t / self.form)
        fade = 1.0 if not self.landed() else max(0.0, 1 - (self.t - self.form - self.hold - self.fall) / self.stay)
        a = 255 * (0.4 + 0.6 * g) * fade
        L_ = self.L * g
        butt = (tx - ux * L_, ty - uy * L_)
        neck = (tx - ux * 26, ty - uy * 26)
        # 柄：黒い芯に金の縁、金の稲妻の筋
        L.front.line([butt, neck], fill=fx5.rgba(GOLD[1], a), width=6)
        L.front.line([butt, neck], fill=fx5.rgba((30, 26, 40), a), width=3)
        for k in range(0, int(ln and L_ - 26), 6):
            p = (butt[0] + ux * k + nx * (1 if (k // 6) % 2 else -1), butt[1] + uy * k + ny * (1 if (k // 6) % 2 else -1))
            L.front.point(p, fill=fx5.rgba(GOLD[3], a))
        # 穂：ぎざぎざの金の刃、芯は白
        head = [(neck[0] + nx * 3, neck[1] + ny * 3), (neck[0] + ux * 6 + nx * 9, neck[1] + uy * 6 + ny * 9),
                (neck[0] + ux * 11 + nx * 3, neck[1] + uy * 11 + ny * 3), (neck[0] + ux * 15 + nx * 7, neck[1] + uy * 15 + ny * 7),
                (tx, ty), (neck[0] + ux * 15 - nx * 7, neck[1] + uy * 15 - ny * 7),
                (neck[0] + ux * 11 - nx * 3, neck[1] + uy * 11 - ny * 3), (neck[0] + ux * 6 - nx * 9, neck[1] + uy * 6 - ny * 9),
                (neck[0] - nx * 3, neck[1] - ny * 3)]
        L.front.polygon(head, fill=fx5.rgba(GOLD[2], a), outline=fx5.rgba(GOLD[3], a))
        L.front.line([neck, (tx, ty)], fill=fx5.rgba(CORE, a), width=2)
        L.front.line([(neck[0] - nx * 10, neck[1] - ny * 10), (neck[0] + nx * 10, neck[1] + ny * 10)], fill=fx5.rgba(GOLD[3], a), width=2)
        rng = np.random.default_rng(self.t // 2)
        for _ in range(3):                                     # まとわりつく電撃
            k = rng.uniform(0, 1)
            p = (butt[0] + (tx - butt[0]) * k, butt[1] + (ty - butt[1]) * k)
            an = rng.uniform(0, math.tau)
            q = (p[0] + math.cos(an) * 12, p[1] + math.sin(an) * 12)
            L.front.line(zigzag(rng, *p, *q, step=3, jit=2), fill=fx5.rgba(CORE, a * 0.9))
        L.glows.append(((tx + butt[0]) / 2, (ty + butt[1]) / 2, 50, 0.6 * fade * g))
