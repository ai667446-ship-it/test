# -*- coding: utf-8 -*-
"""第5戦（紫苑 vs 凪）のドットのエフェクト。舞台の解像度（1 ドット）で描く。
凪：風（白〜水色の三日月）と水（紺〜シアン〜白の泡）。紫苑：毒（紫〜薄紫、少し緑）と刀の軌跡。
各エフェクトは update() で 1 フレーム進み、draw(L) で層 L に描く（L.back / L.front は ImageDraw、L.glows は光の点）。
"""
import math

import numpy as np
from PIL import Image, ImageDraw

WIND = [(30, 120, 170), (90, 210, 240), (200, 248, 255), (255, 255, 255)]
WATER = [(10, 40, 110), (20, 110, 200), (60, 190, 240), (170, 240, 255), (255, 255, 255)]
POISON = [(40, 10, 70), (110, 40, 180), (170, 90, 240), (225, 180, 255), (250, 240, 255)]
TOXGREEN = [(40, 90, 30), (110, 200, 70), (190, 250, 140)]


def rgba(c, a):
    return (int(c[0]), int(c[1]), int(c[2]), int(max(0, min(255, a))))


class Layer:
    def __init__(self, size):
        self.back_im = Image.new("RGBA", size)
        self.front_im = Image.new("RGBA", size)
        self.back = ImageDraw.Draw(self.back_im)
        self.front = ImageDraw.Draw(self.front_im)
        self.glows = []


class Effect:
    dead = False
    t = 0

    def update(self):
        self.t += 1


class Particles(Effect):
    """粒：[x, y, vx, vy, 寿命, 色, 大きさ]"""

    def __init__(self, pts, grav=0.0, drag=0.96, front=True):
        self.p = [list(q) + [0] for q in pts]
        self.grav, self.drag, self.front = grav, drag, front

    def update(self):
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= self.drag
            q[3] = q[3] * self.drag + self.grav
            q[7] += 1
        self.p = [q for q in self.p if q[7] < q[4]]
        self.dead = not self.p

    def draw(self, L):
        d = L.front if self.front else L.back
        for x, y, vx, vy, life, col, sz, age in self.p:
            a = 255 * (1 - age / life) ** 0.6
            s = sz * (1 - 0.5 * age / life)
            if s < 0.8:
                d.point((x, y), fill=rgba(col, a))
            else:
                d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=rgba(col, a))


def burst(rng, x, y, n, speed, cols, life=(14, 30), dir=None, spread=math.pi, size=(1, 2), up=0.0):
    pts = []
    for _ in range(n):
        a = rng.uniform(-math.pi, math.pi) if dir is None else dir + rng.uniform(-spread, spread)
        s = rng.uniform(0.3, 1.0) * speed
        pts.append((x, y, math.cos(a) * s, math.sin(a) * s - up, int(rng.uniform(*life)),
                    cols[int(rng.integers(len(cols)))], rng.uniform(*size)))
    return pts


class Arc(Effect):
    """斬撃・風斬りの三日月。中心 (cx, cy)、半径 r、a0 から sweep 度を描きながら伸び、太さ th で先細り。
    cols：外から芯へ（3〜4 色）。life フレームで消える。grow：振り抜くまでのフレーム"""

    def __init__(self, cx, cy, r, a0, sweep, th, cols, life=14, grow=4, squash=1.0, front=True):
        self.c, self.r, self.a0, self.sw, self.th = (cx, cy), r, a0, sweep, th
        self.cols, self.life, self.grow, self.sq, self.front = cols, life, grow, squash, front

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        d = L.front if self.front else L.back
        g = min(1.0, (self.t + 1) / self.grow)
        fade = 1.0 if self.t < self.grow else max(0.0, 1 - (self.t - self.grow) / (self.life - self.grow))
        head = self.a0 + self.sw * g
        tail = self.a0 + self.sw * max(0.0, g - 1.0 + (1 - fade) * 1.0) if self.t >= self.grow else self.a0
        n = 18
        for k, col in enumerate(self.cols):
            th = self.th * (1 - k / len(self.cols)) * (0.6 + 0.4 * fade)
            outer, inner = [], []
            for i in range(n + 1):
                u = i / n
                a = math.radians(tail + (head - tail) * u)
                w = th * math.sin(math.pi * min(1.0, u * 1.15)) ** 0.7     # 先細り
                ro, ri = self.r + w * 0.5, self.r - w * 0.5
                outer.append((self.c[0] + math.cos(a) * ro, self.c[1] + math.sin(a) * ro * self.sq))
                inner.append((self.c[0] + math.cos(a) * ri, self.c[1] + math.sin(a) * ri * self.sq))
            d.polygon(outer + inner[::-1], fill=rgba(col, 255 * fade ** 0.7))
        a = math.radians(head)
        L.glows.append((self.c[0] + math.cos(a) * self.r, self.c[1] + math.sin(a) * self.r * self.sq, self.r * 0.8, 0.35 * fade))


class WindBlade(Effect):
    """飛ぶ風の刃：縦の三日月が x0 → x1 へ。後ろに風の筋と粒"""

    def __init__(self, x0, y, x1, frames, rng, h=22):
        self.x0, self.y, self.x1, self.n, self.rng, self.h = x0, y, x1, frames, rng, h
        self.spawn = []
        self.streaks = []

    def pos(self):
        u = min(1.0, self.t / self.n)
        return self.x0 + (self.x1 - self.x0) * u

    def update(self):
        self.t += 1
        x = self.pos()
        self.streaks.append([x, self.y + self.rng.uniform(-self.h * 0.4, self.h * 0.4), 10])
        for s in self.streaks:
            s[2] -= 1
        self.streaks = [s for s in self.streaks if s[2] > 0]
        if self.t % 2 == 0:
            self.spawn.append(Particles(burst(self.rng, x, self.y, 3, 1.0, WIND[1:], (8, 16))))
        self.dead = self.t > self.n

    def draw(self, L):
        x = self.pos()
        sg = 1 if self.x1 > self.x0 else -1
        for sx, sy, k in self.streaks:
            L.front.line([(sx, sy), (sx - sg * 10 * k / 10, sy)], fill=rgba(WIND[2], 140 * k / 10))
        for j, col in enumerate(WIND):
            w = 5 - j * 1.2
            pts_o, pts_i = [], []
            for i in range(13):
                u = i / 12
                yy = self.y + (u - 0.5) * self.h
                bow = math.sin(math.pi * u)
                pts_o.append((x + sg * (bow * w + 1), yy))
                pts_i.append((x + sg * (bow * w * 0.2 - 2 + j), yy))
            L.front.polygon(pts_o + pts_i[::-1], fill=rgba(col, 235))
        L.glows.append((x, self.y, 14, 0.45))


class Mist(Effect):
    """毒霧：src から dst へ転がって広がる紫の雲（塊がふくらみ、ゆっくり漂い、薄れる）"""

    def __init__(self, x0, x1, ground, rng, frames=36, life=110):
        self.blobs = []
        for i in range(46):
            u = i / 45
            delay = int(u * frames)
            x = x0 + (x1 - x0) * u + rng.uniform(-6, 6)
            y = ground - rng.uniform(2, 34) * (0.5 + 0.5 * math.sin(math.pi * min(1, u * 1.4)))
            r = rng.uniform(6, 12)
            self.blobs.append([x, y, r, delay, rng.uniform(-0.12, 0.12), rng.uniform(-0.12, -0.02),
                               int(rng.integers(3)), rng.uniform(0, 6.28)])
        self.life, self.rng = life, rng
        self.spawn = []

    def update(self):
        self.t += 1
        if self.t % 3 == 0 and self.t < self.life - 30:
            b = self.blobs[int(self.rng.integers(len(self.blobs)))]
            if self.t > b[3]:
                self.spawn.append(Particles(burst(self.rng, b[0], b[1], 2, 0.4, [POISON[3], TOXGREEN[2]], (20, 40), up=0.2)))
        self.dead = self.t >= self.life

    def draw(self, L):
        fade = min(1.0, (self.life - self.t) / 40)
        for x, y, r, delay, vx, vy, tone, ph in self.blobs:
            k = self.t - delay
            if k <= 0:
                continue
            g = 1 - (1 - min(1, k / 14)) ** 3
            rr = r * (0.3 + 0.9 * g) * (1 + 0.15 * math.sin(self.t * 0.08 + ph))
            xx, yy = x + vx * k, y + vy * k
            col = [POISON[1], POISON[2], (120, 60, 150)][tone]
            a = 120 * fade * g
            L.front.ellipse([xx - rr, yy - rr * 0.7, xx + rr, yy + rr * 0.7], fill=rgba(col, a))
            L.front.ellipse([xx - rr * 0.5, yy - rr * 0.5, xx + rr * 0.3, yy + rr * 0.1], fill=rgba(POISON[3], a * 0.5))
        L.glows.append((sum(b[0] for b in self.blobs) / len(self.blobs), self.blobs[0][1], 50, 0.12 * fade))


class Rune(Effect):
    """床の陣（寝かせた楕円）：二重の輪・回る刻み・中の星形。end() で消える。pulse で脈打つ"""

    def __init__(self, x, ground, r, cols, grow=10, spokes=8, tri=True):
        self.x, self.g, self.r, self.cols, self.grow, self.sp, self.tri = x, ground, r, cols, grow, spokes, tri
        self.ended = None
        self.boost = 0.0

    def end(self):
        if self.ended is None:
            self.ended = self.t

    def update(self):
        self.t += 1
        if self.ended is not None and self.t - self.ended > 10:
            self.dead = True

    def draw(self, L):
        g = 1 - (1 - min(1, self.t / self.grow)) ** 3
        fade = 1.0 if self.ended is None else max(0, 1 - (self.t - self.ended) / 10)
        r = self.r * g
        sq = 0.28
        a = 230 * fade
        x, y = self.x, self.g - 1
        c0, c1, c2 = self.cols[1], self.cols[2], self.cols[3]
        b = 1 + 0.3 * self.boost
        L.back.ellipse([x - r * 1.05, y - r * sq * 1.05, x + r * 1.05, y + r * sq * 1.05], fill=rgba(c0, 50 * fade))
        for rr, col in ((r, c2), (r * 0.82, c1), (r * 0.45, c1)):
            L.back.ellipse([x - rr, y - rr * sq, x + rr, y + rr * sq], outline=rgba(col, a))
        rot = self.t * 0.05
        for k in range(self.sp):                                   # 輪の間の刻み（回る）
            an = rot + k * math.tau / self.sp
            p0 = (x + math.cos(an) * r * 0.84, y + math.sin(an) * r * 0.84 * sq)
            p1 = (x + math.cos(an) * r * 0.98, y + math.sin(an) * r * 0.98 * sq)
            L.back.line([p0, p1], fill=rgba(c2, a))
        if self.tri:
            for tri in (0, 1):
                pts = [(x + math.cos(-rot * 1.4 + tri * math.pi / 3 + k * math.tau / 3) * r * 0.8,
                        y + math.sin(-rot * 1.4 + tri * math.pi / 3 + k * math.tau / 3) * r * 0.8 * sq) for k in range(3)]
                L.back.line(pts + [pts[0]], fill=rgba(c1, a))
        L.glows.append((x, y - 2, r * 1.1 * b, (0.22 + 0.25 * self.boost) * fade))


class Spikes(Effect):
    """毒の棘：床から紫の棘が突き出し、緑がかった毒の飛沫を散らして崩れる"""

    def __init__(self, x, ground, spread, rng, n=9, h=30):
        self.x, self.g, self.rng = x, ground, rng
        self.sp = [(x + rng.uniform(-spread, spread), h * rng.uniform(0.55, 1.0), rng.uniform(-0.4, 0.4),
                    rng.uniform(2.0, 3.6), int(rng.uniform(0, 5))) for _ in range(n)]
        self.life = 34
        self.spawn = []

    def update(self):
        self.t += 1
        if self.t == 3:
            for x, h, lean, w, _ in self.sp:
                self.spawn.append(Particles(burst(self.rng, x, self.g - h * 0.6, 4, 2.0,
                                                  [POISON[2], POISON[3], TOXGREEN[1]], (12, 24), dir=-math.pi / 2,
                                                  spread=1.0), grav=0.08))
        if self.t == self.life - 8:
            for x, h, lean, w, _ in self.sp:
                self.spawn.append(Particles(burst(self.rng, x, self.g - h * 0.4, 5, 1.6, POISON[1:4], (10, 20)), grav=0.1))
        self.dead = self.t >= self.life

    def draw(self, L):
        for x, h, lean, w, delay in self.sp:
            k = self.t - delay
            if k <= 0:
                continue
            g = min(1, k / 3)
            hh = h * (1 - (1 - g) ** 3) * (1 if self.t < self.life - 8 else 0.35)
            tip = (x + math.sin(lean) * hh, self.g - hh)
            L.front.polygon([(x - w, self.g), tip, (x + w, self.g)], fill=rgba(POISON[1], 255))
            L.front.polygon([(x - w * 0.2, self.g), tip, (x + w * 0.7, self.g)], fill=rgba(POISON[2], 255))
            L.front.line([(x + w * 0.1, self.g - 2), tip], fill=rgba(POISON[3], 255))
        L.glows.append((self.x, self.g - 14, 26, 0.4 * max(0, 1 - self.t / self.life)))


class WaterBind(Effect):
    """流水の拘束：足もとの水の輪 → 渦が体を巻き上がる（hold まで）→ 水柱が噴き上がる（erupt）"""

    def __init__(self, x, ground, rng, hold):
        self.x, self.g, self.rng, self.hold = x, ground, rng, hold
        self.cols = []
        self.spawn = []
        self.life = hold + 40

    def update(self):
        self.t += 1
        if self.t == self.hold:
            for j in range(5):
                xx = self.x + (j - 2) * 7 + self.rng.uniform(-2, 2)
                self.cols.append([xx, 0, self.rng.uniform(42, 70), self.rng.uniform(4.5, 7.0), j * 2])
            self.spawn.append(Particles(burst(self.rng, self.x, self.g - 10, 60, 3.2, WATER[2:], (20, 40), dir=-math.pi / 2,
                                              spread=1.1, size=(1, 2.5)), grav=0.12))
        if self.t > self.hold and self.t % 2 == 0 and self.t < self.hold + 26:
            for c in self.cols:
                self.spawn.append(Particles(burst(self.rng, c[0], self.g - c[1], 3, 1.8, WATER[3:], (12, 24),
                                                  dir=-math.pi / 2, spread=1.4), grav=0.12))
        for c in self.cols:
            k = self.t - self.hold - c[4]
            if k > 0:
                c[1] = c[2] * (1 - (1 - min(1, k / 6)) ** 3) * (1 if k < 22 else max(0, 1 - (k - 22) / 10))
        self.dead = self.t >= self.life

    def draw(self, L):
        x, g = self.x, self.g
        grow = 1 - (1 - min(1, self.t / 10)) ** 3
        end = max(0.0, 1 - max(0, self.t - self.hold - 14) / 14)
        r = 22 * grow
        for rr, col in ((r, WATER[3]), (r * 0.8, WATER[2]), (r * 0.55, WATER[2])):
            L.back.ellipse([x - rr, g - 1 - rr * 0.28, x + rr, g - 1 + rr * 0.28], outline=rgba(col, 220 * end))
        L.back.ellipse([x - r, g - 1 - r * 0.28, x + r, g - 1 + r * 0.28], fill=rgba(WATER[1], 70 * end))
        if self.t < self.hold + 4:                                 # 渦：体のまわりを巻き上がる水の帯（奥は後ろ、手前は前）
            hgt = min(44, self.t * 1.6)
            for band in range(3):
                pts_b, pts_f = [], []
                for i in range(30):
                    u = i / 29
                    yy = g - 2 - u * hgt
                    an = self.t * 0.35 + band * 2.1 + u * 9
                    rad = 12 - u * 4 + band
                    p = (x + math.cos(an) * rad, yy + math.sin(an) * 2)
                    (pts_f if math.sin(an) > 0 else pts_b).append(p)
                for pts, d in ((pts_b, L.back), (pts_f, L.front)):
                    for p in pts:
                        d.rectangle([p[0] - 1, p[1] - 0.5, p[0] + 1, p[1] + 0.5], fill=rgba(WATER[2 + band % 2], 210))
            L.glows.append((x, g - 20, 26, 0.3))
        for cx, h, H, w, _ in self.cols:                             # 水柱
            if h <= 0:
                continue
            top = g - h
            wob = lambda yy: math.sin(yy * 0.5 + self.t * 0.9) * 1.0
            pts_l = [(cx - w + wob(yy), yy) for yy in np.linspace(g, top, 10)]
            pts_r = [(cx + w + wob(yy + 3), yy) for yy in np.linspace(top, g, 10)]
            L.front.polygon(pts_l + pts_r, fill=rgba(WATER[2], 225))
            L.front.polygon([(p[0] + w * 0.45, p[1]) for p in pts_l] + [(p[0] - w * 0.45, p[1]) for p in pts_r],
                            fill=rgba(WATER[3], 235))
            L.front.ellipse([cx - w - 1.5, top - 3, cx + w + 1.5, top + 3], fill=rgba(WATER[4], 240))
            L.glows.append((cx, top + h * 0.4, w * 3, 0.35))


class Lotus(Effect):
    """毒の蓮：花びらが開き（bloom フレーム）、膨らんで爆ぜる"""

    def __init__(self, x, y, size, rng, bloom=24, delay=0):
        self.x, self.y, self.s, self.rng, self.bloom, self.delay = x, y, size, rng, bloom, delay
        self.spawn = []
        self.life = delay + bloom + 4

    def update(self):
        self.t += 1
        if self.t == self.life - 1:
            self.spawn.append(Particles(burst(self.rng, self.x, self.y, 26, 3.0 * self.s, POISON[2:] + [TOXGREEN[2]],
                                              (14, 30), size=(1, 2.5)), grav=0.03))
            self.spawn.append(Ring(self.x, self.y, 18 * self.s, POISON[3], 12))
        self.dead = self.t >= self.life

    def draw(self, L):
        k = self.t - self.delay
        if k <= 0:
            return
        u = min(1.0, k / self.bloom)
        op = 1 - (1 - u) ** 2
        s = self.s * (0.4 + 0.6 * op) * (1 + 0.25 * max(0, (k - self.bloom) / 4))
        rot = k * 0.03
        for layer, (n, ln, wd, col) in enumerate(((8, 9, 3.4, POISON[1]), (6, 7, 3.0, POISON[2]), (5, 4.5, 2.4, POISON[3]))):
            for i in range(n):
                an = rot * (1 if layer % 2 else -1) + i * math.tau / n + layer * 0.3
                spread = 0.25 + 0.75 * op
                tipd = ln * s * spread
                tip = (self.x + math.cos(an) * tipd, self.y + math.sin(an) * tipd * 0.75 - layer * 1.2 * s)
                l_ = (self.x + math.cos(an + 0.5) * wd * s * 0.6, self.y + math.sin(an + 0.5) * wd * s * 0.45)
                r_ = (self.x + math.cos(an - 0.5) * wd * s * 0.6, self.y + math.sin(an - 0.5) * wd * s * 0.45)
                L.front.polygon([(self.x, self.y), l_, tip, r_], fill=rgba(col, 235))
        L.front.ellipse([self.x - 1.5 * s, self.y - 1.5 * s, self.x + 1.5 * s, self.y + 1.5 * s], fill=rgba(TOXGREEN[2], 255))
        L.glows.append((self.x, self.y, 12 * s, 0.25 + 0.4 * u))


class Ring(Effect):
    """広がる輪（衝撃）"""

    def __init__(self, x, y, r, col, life, sq=0.6):
        self.x, self.y, self.r, self.col, self.life, self.sq = x, y, r, col, life, sq

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        r = self.r * (0.3 + 0.9 * (1 - (1 - u) ** 2))
        w = max(1, int(3 * (1 - u)))
        L.front.ellipse([self.x - r, self.y - r * self.sq, self.x + r, self.y + r * self.sq],
                        outline=rgba(self.col, 255 * (1 - u)), width=w)


class Torrent(Effect):
    """蒼渦の奔流：手もとから前へ伸びる巨大な水の渦。head(fs) が先端の x、half が太さの半分。
    帯が波打ちながら流れ、らせんの筋が回り、泡と飛沫が散る。stop() で細くなって消える"""

    def __init__(self, x0_fn, y_fn, head_fn, rng, half=16):
        self.x0, self.y, self.head, self.rng, self.half = x0_fn, y_fn, head_fn, rng, half
        self.ended = None
        self.spawn = []

    def stop(self):
        if self.ended is None:
            self.ended = self.t

    def update(self):
        self.t += 1
        if self.ended is not None and self.t - self.ended > 14:
            self.dead = True
        x0, x1, y = self.x0(), self.head(), self.y()
        if self.ended is None and self.t % 2 == 0:
            for _ in range(3):
                xx = self.rng.uniform(min(x0, x1), max(x0, x1))
                self.spawn.append(Particles(burst(self.rng, xx, y + self.rng.uniform(-self.half, self.half), 2, 1.6,
                                                  WATER[3:], (10, 20), dir=-math.pi / 2, spread=1.6), grav=0.1))
            self.spawn.append(Particles(burst(self.rng, x1, y, 6, 2.8, WATER[2:], (10, 22), dir=math.pi if x1 < x0 else 0,
                                              spread=1.2), grav=0.06))

    def draw(self, L):
        x0, x1, y = self.x0(), self.head(), self.y()
        grow = min(1.0, self.t / 6)
        fade = 1.0 if self.ended is None else max(0.0, 1 - (self.t - self.ended) / 14)
        H = self.half * grow * (0.4 + 0.6 * fade)
        sg = -1 if x1 < x0 else 1
        n = max(2, int(abs(x1 - x0) / 2))
        xs = np.linspace(x0, x1, n)
        for j, (col, k) in enumerate(((WATER[0], 1.0), (WATER[1], 0.85), (WATER[2], 0.6), (WATER[3], 0.3))):
            top, bot = [], []
            for i, x in enumerate(xs):
                u = i / (n - 1)
                env = min(1.0, u * 6 + 0.35) * (1 + 0.25 * math.sin(u * 3.0))
                w = H * k * env + math.sin(x * 0.25 - self.t * 0.8 + j) * 1.2
                top.append((x, y - w + math.sin(x * 0.12 - self.t * 0.5) * 1.5))
                bot.append((x, y + w + math.sin(x * 0.12 - self.t * 0.5 + 1) * 1.5))
            L.front.polygon(top + bot[::-1], fill=rgba(col, 235 * fade if j else 200 * fade))
        for s in range(3):                                         # らせんの筋（流れる）
            pts = []
            for i, x in enumerate(xs):
                u = i / (n - 1)
                an = x * 0.22 * -sg + self.t * 0.6 + s * 2.1
                pts.append((x, y + math.sin(an) * H * 0.75 * min(1.0, u * 6 + 0.35)))
            for i in range(1, len(pts)):
                an = xs[i] * 0.22 * -sg + self.t * 0.6 + s * 2.1
                if math.cos(an) > 0:
                    L.front.line([pts[i - 1], pts[i]], fill=rgba(WATER[4], 230 * fade), width=1)
        hx = x1                                                    # 先端の渦巻く頭
        for k_, col in ((1.25, WATER[1]), (0.95, WATER[2]), (0.6, WATER[3]), (0.3, WATER[4])):
            r = H * k_
            L.front.ellipse([hx - r * 0.8, y - r, hx + r * 0.8, y + r], fill=rgba(col, 240 * fade))
        for i in range(6):
            an = self.t * 0.5 + i * math.tau / 6
            p = (hx + math.cos(an) * H * 0.9, y + math.sin(an) * H * 1.1)
            L.front.line([p, (p[0] - sg * 4, p[1] + math.cos(an) * 2)], fill=rgba(WATER[4], 220 * fade))
        L.glows.append((hx, y, H * 3.0, 0.6 * fade))
        L.glows.append(((x0 + x1) / 2, y, abs(x1 - x0) * 0.6, 0.25 * fade))


class Orbs:
    """紫苑の連れている黒い霊の玉 2 つ（赤い目・紫の炎）。主の後ろでゆらゆら漂い、遅れてついてくる"""

    def __init__(self):
        self.p = [None, None]

    def draw(self, L, anchor, face, f, show=True):
        if not show:
            return
        offs = [(-15, -44), (-22, -30)]
        for j, (ox, oy) in enumerate(offs):
            tx = anchor[0] + ox * face + math.sin(f * 0.04 + j * 2) * 2
            ty = anchor[1] + oy + math.sin(f * 0.07 + j * 1.3) * 2.5
            if self.p[j] is None:
                self.p[j] = [tx, ty]
            q = self.p[j]
            q[0] += (tx - q[0]) * 0.12
            q[1] += (ty - q[1]) * 0.12
            x, y = q
            r = 4.2 - j * 0.6
            for k in range(3):                                     # 紫の炎のゆらめき
                fx_ = x - face * (2 + k) + math.sin(f * 0.3 + k) * 0.8
                L.back.polygon([(fx_, y - r - 3 - k), (fx_ - 1.6, y - r + 1), (fx_ + 1.6, y - r + 1)], fill=rgba(POISON[2], 170))
            L.back.ellipse([x - r - 0.8, y - r - 0.8, x + r + 0.8, y + r + 0.8], fill=rgba(POISON[1], 200))
            L.back.ellipse([x - r, y - r, x + r, y + r], fill=(24, 16, 36, 255))
            L.back.point((x + face * 1.2 - 1, y - 0.5), fill=(255, 60, 70, 255))
            L.back.point((x + face * 1.2 + 1, y - 0.5), fill=(255, 60, 70, 255))
            L.back.line([(x + face * 1.2 - 1.5, y + 1.5), (x + face * 1.2 + 1.5, y + 1.5)], fill=(150, 90, 230, 255))
            L.glows.append((x, y, 8, 0.12))


class FXSet:
    def __init__(self):
        self.items = []

    def add(self, e):
        self.items.append(e)
        return e

    def update(self):
        new = []
        for e in self.items:
            e.update()
            sp = getattr(e, "spawn", None)
            if sp:
                new += sp
                sp.clear()
        self.items = [e for e in self.items if not e.dead] + new

    def draw(self, L):
        for e in self.items:
            e.draw(L)
