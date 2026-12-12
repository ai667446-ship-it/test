# -*- coding: utf-8 -*-
"""音・振動のエフェクト（鳴海しずく専用）。すべてドット単位（ステージ解像度）で描く。

・Ripple      輪郭のはっきりした同心円の波紋（白い外線＋淡い水色の内線＋ディザの点線）。空間の歪みを伴う
・VibeWall    円形の振動障壁。縁がふるえ、中心から小さな波紋が絶えず広がる。block() で受け止めの衝撃波、break_() で砕ける
・SonicWave   敵へ伝わる衝撃波（「)))」の波面が進み、通り道の空気が歪み、床の塵が舞う）
・GroundCrack 床を走る亀裂（伸びていく）
・Levitate    振動で浮き上がる破片（震えながら浮き、release() で弾け飛ぶ）
・Hush        無響：外から内へ吸い込まれる輪

空間の歪み：WARPS に登録した波（輪・点）に沿って、ステージ画像の画素を 1〜2 ドット押しのける（apply_warps）。
step_warps() を 1 フレームに 1 回（止まっていないときだけ）呼ぶ。
"""
import math

import numpy as np
from PIL import Image

import fx5
from anim import GROUND

WHITE = (255, 255, 255)
PALE = (214, 232, 255)
SKYB = (150, 196, 250)
DEEP = (70, 96, 170)
ROCK = [(92, 86, 112), (128, 122, 148), (168, 162, 186)]

WARPS = []
MAXD = 1.6


def reset():
    WARPS.clear()


def add_warp(x, y, v, amp, life, sq=1.0, r0=0.0, width=5.0, kind="ring", follow=None):
    """kind="ring"：半径 r0 から速さ v（負で縮む）で広がる輪に沿って歪む／"point"：(x, y) のまわりが膨らむ"""
    w = dict(x=x, y=y, v=v, amp=amp, life=life, sq=sq, r0=r0, width=width, kind=kind, age=0, follow=follow)
    WARPS.append(w)
    return w


def step_warps():
    for w in WARPS:
        w["age"] += 1
        if w["follow"] is not None:
            w["x"], w["y"] = w["follow"]()
    WARPS[:] = [w for w in WARPS if w["age"] < w["life"]]


def apply_warps(im):
    """im（RGBA のステージ画像）を歪ませた新しい画像を返す。歪みはドット単位（最近傍）"""
    if not WARPS:
        return im
    a = np.array(im)
    H, W_ = a.shape[:2]
    dx = np.zeros((H, W_), np.float32)
    dy = np.zeros((H, W_), np.float32)
    touched = False
    for w in WARPS:
        u = w["age"] / w["life"]
        A = w["amp"] * (1 - u) ** 1.3
        if A < 0.3:
            continue
        if w["kind"] == "ring":
            R = max(0.0, w["r0"] + w["v"] * w["age"])
            reach = R + w["width"] + 1
        else:
            R = 0.0
            reach = w["width"] + 1
        x0, x1 = int(max(0, w["x"] - reach)), int(min(W_, w["x"] + reach + 1))
        y0, y1 = int(max(0, w["y"] - reach * w["sq"])), int(min(H, w["y"] + reach * w["sq"] + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        ex, ey = xx - w["x"], (yy - w["y"]) / w["sq"]
        d = np.sqrt(ex * ex + ey * ey) + 1e-3
        if w["kind"] == "ring":
            k = (d - R) / w["width"]
            m = np.where(np.abs(k) < 1, np.sin(k * math.pi) * (1 - np.abs(k)), 0.0)
        else:
            k = d / w["width"]
            m = np.where(k < 1, np.sin(k * math.pi) * (1 - k) * 1.6, 0.0)
        dx[y0:y1, x0:x1] += (A * m * ex / d).astype(np.float32)
        dy[y0:y1, x0:x1] += (A * m * ey / d * w["sq"]).astype(np.float32)
        touched = True
    if not touched:
        return im
    np.clip(dx, -MAXD, MAXD, out=dx)                             # 歪みは最大 1〜2 ドット（絵を壊さない）
    np.clip(dy, -MAXD, MAXD, out=dy)
    sx = np.clip(np.round(np.arange(W_)[None, :] - dx), 0, W_ - 1).astype(np.int32)
    sy = np.clip(np.round(np.arange(H)[:, None] - dy), 0, H - 1).astype(np.int32)
    return Image.fromarray(a[sy, sx], "RGBA")


def ring_px(d, cx, cy, r, sq, col, a, dotted=0):
    """1 ドットの輪。dotted>0 で点線（dotted 個おきに描く）"""
    if r < 0.6:
        return
    if not dotted:
        d.ellipse([round(cx - r), round(cy - r * sq), round(cx + r), round(cy + r * sq)], outline=fx5.rgba(col, a), width=1)
        return
    n = max(12, int(r * 2 * math.pi / 2))
    for j in range(n):
        if j % (dotted + 1):
            continue
        an = j / n * math.tau
        d.point((round(cx + math.cos(an) * r), round(cy + math.sin(an) * r * sq)), fill=fx5.rgba(col, a))


class Ripple(fx5.Effect):
    """同心円の波紋。rings 本が lag フレームずつ遅れて広がる。warp>0 で空間も歪む"""

    def __init__(self, x, y, r, life=18, sq=1.0, rings=3, lag=3, warp=1.0, delay=0, bold=False):
        self.x, self.y, self.r, self.life, self.sq = x, y, r, life, sq
        self.rings, self.lag, self.delay, self.bold = rings, lag, delay, bold
        self.warp = warp
        self.spawned = False

    def update(self):
        self.t += 1
        if not self.spawned and self.t > self.delay and self.warp > 0:
            add_warp(self.x, self.y, self.r / self.life * 1.15, 0.9 + 0.5 * self.warp, int(self.life * 0.8), sq=self.sq,
                     width=4 + self.r / 14)
            self.spawned = True
        self.dead = self.t >= self.life + self.delay + self.lag * (self.rings - 1)

    def draw(self, L):
        for k in range(self.rings):
            a_ = self.t - self.delay - k * self.lag
            if a_ <= 0 or a_ >= self.life:
                continue
            u = a_ / self.life
            r = self.r * (1 - (1 - u) ** 2.2) * (1 - 0.18 * k)
            al = 255 * (1 - u) ** 0.8 * (1 - 0.22 * k)
            ring_px(L.front, self.x, self.y, r, self.sq, WHITE, al)
            if self.bold or k == 0:
                ring_px(L.front, self.x, self.y, r + 1, self.sq, WHITE, al * 0.7)
            ring_px(L.front, self.x, self.y, r - 1.5, self.sq, PALE, al * 0.9)
            ring_px(L.front, self.x, self.y, r - 3.5, self.sq, SKYB, al * 0.8, dotted=1)
        if self.t - self.delay < 5:
            L.glows.append((self.x, self.y, self.r * 0.4, 0.35))


class VibeWall(fx5.Effect):
    """円形の振動障壁。中心 (x, y)、半径 rx・ry。縁がふるえ、中から波紋が広がり続ける"""

    def __init__(self, x, y, rx, ry, life, rng):
        self.x, self.y, self.rx, self.ry, self.life, self.rng = x, y, rx, ry, life, rng
        self.spawn = [Ripple(x, y, max(rx, ry) * 1.6, life=16, sq=ry / max(rx, ry), rings=2, warp=1.0)]
        self.dent = None                       # (角度, 受けたフレーム)

    def block(self, px, py, size=1.0):
        an = math.atan2((py - self.y) / self.ry, (px - self.x) / self.rx)
        self.dent = (an, self.t)
        self.spawn.append(Ripple(px, py, 22 * size, life=14, sq=1.3, rings=3, lag=2, warp=1.2, bold=True))
        self.spawn.append(fx5.Particles(fx5.burst(self.rng, px, py, int(14 * size), 2.6, [WHITE, PALE, SKYB], (8, 16),
                                                  dir=math.pi if px < self.x else 0.0, spread=1.0)))

    def break_(self):
        r = max(self.rx, self.ry)
        self.spawn.append(Ripple(self.x, self.y, r * 3.2, life=22, sq=0.9, rings=4, lag=3, warp=2.0, bold=True))
        pts = []
        for j in range(36):
            an = j / 36 * math.tau
            x, y = self.x + math.cos(an) * self.rx, self.y + math.sin(an) * self.ry
            s = self.rng.uniform(1.5, 3.5)
            pts.append((x, y, math.cos(an) * s, math.sin(an) * s, int(self.rng.uniform(12, 24)),
                        [WHITE, PALE, SKYB][j % 3], self.rng.uniform(1, 2)))
        self.spawn.append(fx5.Particles(pts, grav=0.03, drag=0.92))
        self.dead = True

    def update(self):
        self.t += 1
        if self.t % 9 == 0 and self.t < self.life - 8:          # 中から広がる波紋（空間がふるえる）
            self.spawn.append(Ripple(self.x, self.y, max(self.rx, self.ry), life=14, sq=self.ry / max(self.rx, self.ry),
                                     rings=1, warp=0.0))
        self.dead = self.dead or self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / 7)) ** 3
        fade = min(1.0, (self.life - self.t) / 8)
        n = 64
        pts = []
        for j in range(n):
            an = j / n * math.tau
            jit = 0.9 * math.sin(an * 9 + self.t * 1.7) + 0.6 * math.sin(an * 5 - self.t * 2.3)
            if self.dent is not None:
                age = self.t - self.dent[1]
                if age < 10:
                    da = math.atan2(math.sin(an - self.dent[0]), math.cos(an - self.dent[0]))
                    jit -= 4 * math.exp(-(da / 0.45) ** 2) * math.cos(age * 1.3) * (1 - age / 10)
            pts.append((round(self.x + math.cos(an) * (self.rx * g + jit)), round(self.y + math.sin(an) * (self.ry * g + jit))))
        hit = self.dent is not None and self.t - self.dent[1] < 4
        # 中：ディザの薄い膜（市松の点）
        x0, x1 = int(self.x - self.rx * g), int(self.x + self.rx * g)
        for yy in range(int(self.y - self.ry * g), int(self.y + self.ry * g) + 1):
            for xx in range(x0, x1 + 1):
                if (xx + yy + self.t // 3) % 4 == 0:
                    ex, ey = (xx - self.x) / max(1, self.rx * g), (yy - self.y) / max(1, self.ry * g)
                    if ex * ex + ey * ey < 0.9:
                        L.front.point((xx, yy), fill=fx5.rgba(PALE, (90 if hit else 46) * fade))
        L.front.line(pts + [pts[0]], fill=fx5.rgba(WHITE, 255 * fade), width=1)
        inner = [(round(self.x + (p[0] - self.x) * 0.9), round(self.y + (p[1] - self.y) * 0.9)) for p in pts]
        L.front.line(inner + [inner[0]], fill=fx5.rgba(SKYB, 200 * fade), width=1)
        L.glows.append((self.x, self.y, max(self.rx, self.ry) * 1.1, (0.25 + (0.35 if hit else 0)) * fade))


class SonicWave(fx5.Effect):
    """敵へ伝わる衝撃波。x0 → x1 を frames で進み、着くと波紋。size で大きさ"""

    def __init__(self, x0, x1, y, frames, size, rng, ground=GROUND):
        self.x0, self.x1, self.y, self.n, self.s, self.rng, self.ground = x0, x1, y, frames, size, rng, ground
        self.dir = 1 if x1 > x0 else -1
        self.spawn = [Ripple(x0, y, 12 + 8 * size, life=12, sq=1.25, rings=2, lag=2, warp=0.6 * size)]
        self.head = x0
        self.wp = add_warp(x0, y, 0, 1.0 + 0.8 * size, frames + 2, width=5 + 4 * size, kind="point",
                           follow=lambda: (self.head, self.y))

    def update(self):
        self.t += 1
        u = min(1.0, self.t / self.n)
        self.head = self.x0 + (self.x1 - self.x0) * u ** 1.15
        if self.t % 2 == 0 and self.t < self.n:                  # 通り道の床の塵
            self.spawn.append(fx5.Particles(fx5.burst(self.rng, self.head, self.ground - 1, int(2 + self.s), 1.2,
                                                      [ROCK[1], ROCK[2], PALE], (8, 16), dir=-math.pi / 2, spread=0.9,
                                                      up=0.3), grav=0.03, front=False))
        if self.t == self.n:
            self.spawn.append(Ripple(self.x1, self.y, 14 + 12 * self.s, life=14 + int(4 * self.s), sq=1.2,
                                     rings=2 + int(self.s >= 1.5), lag=3, warp=0.8 * self.s, bold=self.s >= 1.5))
        self.dead = self.t >= self.n + 1

    def draw(self, L):
        if self.t >= self.n:
            return
        x, s = self.head, self.s
        for k, col in enumerate((WHITE, PALE, SKYB, DEEP)):     # 「)))」の波面
            cx = x - self.dir * k * 3.2 * s
            rx, ry = 5 * s + 1, (9 + 2.5 * k) * s
            a0, a1 = (-62, 62) if self.dir > 0 else (118, 242)
            al = 255 * (1 - 0.16 * k)
            L.front.arc([round(cx - rx), round(self.y - ry), round(cx + rx), round(self.y + ry)], a0, a1,
                        fill=fx5.rgba(col, al), width=1)
            if k == 0:
                L.front.arc([round(cx - rx - 1), round(self.y - ry - 1), round(cx + rx - 1), round(self.y + ry + 1)], a0, a1,
                            fill=fx5.rgba(WHITE, 180), width=1)
        trail = abs(x - self.x0)
        for j in range(3):                                       # 後ろに残る空気の筋（点線）
            yy = round(self.y + (j - 1) * 5 * s)
            for q in range(0, int(min(trail, 40 * s)), 3):
                xx = round(x - self.dir * (4 + q))
                if (q // 3 + j + self.t) % 2 == 0:
                    L.front.point((xx, yy), fill=fx5.rgba(PALE if j != 1 else WHITE, 170 * (1 - q / (40 * s))))
        L.glows.append((x, self.y, 10 * s, 0.35))


class GroundCrack(fx5.Effect):
    """床を走る亀裂。x から左右へ伸びる（grow フレーム）。床の面に、暗い溝＋内側の淡い光"""

    def __init__(self, x, rng, grow=24, life=220, n=6, reach=70):
        self.life, self.grow = life, grow
        self.lines = []
        for k in range(n):
            sgn = -1 if k % 3 == 2 else 1                        # 多くはしずく側（右）へ走る
            pts = [(x + rng.uniform(-3, 3), GROUND + 1)]
            ln = reach * rng.uniform(0.5, 1.0)
            while abs(pts[-1][0] - x) < ln:
                pts.append((pts[-1][0] + sgn * rng.uniform(3, 7), GROUND + 1 + min(10, abs(pts[-1][0] - x) * 0.12)
                            * rng.uniform(0.0, 1.0)))
            self.lines.append(pts)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = min(1.0, self.t / self.grow)
        f = min(1.0, (self.life - self.t) / 40)
        glow = max(0.0, 1 - self.t / 60)
        for pts in self.lines:
            m = max(2, int(len(pts) * g))
            seg = [(round(p[0]), round(p[1])) for p in pts[:m]]
            L.back.line(seg, fill=fx5.rgba((14, 10, 26), 250 * f), width=2)
            L.back.line([(p[0], p[1] - 1) for p in seg], fill=fx5.rgba(WHITE if glow > 0.5 else PALE,
                                                                    230 * f * (0.45 + 0.55 * glow)), width=1)
            if g < 1:
                L.glows.append((seg[-1][0], seg[-1][1], 5, 0.4))


class Levitate(fx5.Effect):
    """振動で浮き上がる破片。地面から浮き、震え続ける。release() で外へ弾け飛ぶ"""

    def __init__(self, x, rng, n=16, spread=40, life=240):
        self.rng, self.life = rng, life
        self.p = []
        for _ in range(n):
            px = x + rng.uniform(-spread, spread)
            self.p.append(dict(x=px, y=GROUND - 1, top=GROUND - rng.uniform(6, 46), w=int(rng.integers(1, 4)),
                               h=int(rng.integers(1, 3)), col=ROCK[int(rng.integers(3))], vx=0.0, vy=0.0,
                               ph=rng.uniform(0, 6), delay=int(rng.integers(0, 10))))
        self.cx = x
        self.free = False

    def release(self):
        self.free = True
        for q in self.p:
            an = math.atan2(q["y"] - (GROUND - 20), q["x"] - self.cx)
            s = self.rng.uniform(2.0, 4.5)
            q["vx"], q["vy"] = math.cos(an) * s, math.sin(an) * s - 1.5

    def update(self):
        self.t += 1
        for q in self.p:
            if self.free:
                q["x"] += q["vx"]
                q["y"] += q["vy"]
                q["vy"] += 0.18
                q["vx"] *= 0.97
                if q["y"] > GROUND - 1:
                    q["y"], q["vy"] = GROUND - 1, -q["vy"] * 0.3
            elif self.t > q["delay"]:
                q["y"] += (q["top"] - q["y"]) * 0.08
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 30)
        for q in self.p:
            jx = 0 if self.free else (1 if (self.t + int(q["ph"] * 3)) % 4 < 2 else -1)   # 振動で小刻みにふるえる
            x, y = round(q["x"]) + jx, round(q["y"])
            L.front.rectangle([x, y - q["h"], x + q["w"], y], fill=fx5.rgba(q["col"], 255 * f))
            L.front.point((x, y - q["h"]), fill=fx5.rgba(PALE, 230 * f))
            if not self.free and self.t % 6 < 2:
                L.front.point((x + q["w"] + 1, y - q["h"]), fill=fx5.rgba(WHITE, 160 * f))


class Hush(fx5.Effect):
    """無響：外から内へ吸い込まれる輪（音が奪われる）"""

    def __init__(self, x, y, r, life):
        self.x, self.y, self.r, self.life = x, y, r, life
        add_warp(x, y, -r / life, 1.4, life, r0=r, width=5)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        for k in range(3):
            u = (self.t + k * 5) / self.life
            if u >= 1:
                continue
            r = self.r * (1 - u) ** 1.4
            al = 220 * min(1.0, u * 4) * (1 - u)
            ring_px(L.front, self.x, self.y, r, 1.0, WHITE if k == 0 else PALE, al, dotted=k)
