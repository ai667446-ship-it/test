# -*- coding: utf-8 -*-
"""墨崎 結（すみさき ゆい）の動作見本 — 文字なし・約15秒・60fps・1920×1080・効果音つき。

  python3 yui_showcase.py           → out/yui_showcase.mp4
  python3 yui_showcase.py --sheet   → out/yui_showcase_sheet.png
  python3 yui_showcase.py --sprites → out/yui_sprites.png（ドット絵の一覧：構え・動作・表情）

能力「墨を操り、自身も墨になる」を、和紙の舞台で順に見せる：
  0.0–1.6   構え：目を閉じて立ち、墨の粒が立ちのぼる → 目を開いて刀を低く構える
  1.6–3.6   斬撃：横一文字 → 斬り上げ → 袈裟斬り。刃の軌跡が墨の筆の弧になって飛び散る
  3.6–6.2   墨の展開：足もとに墨が湧き、帯のような墨がらせんに体を巻き上がり → 外へ弾けて飛ぶ
  6.2–7.7   墨化・潜行：体が墨になって床へ沈み、墨だまりのまま床を滑って移動 → 別の場所で墨から体が立ち上がる
  7.7–8.9   墨の分身（幻術）：墨だまりから墨の分身が三体湧き、順に斬りかかっては墨に弾ける
  8.9–10.4  高速移動（墨化）：体が墨に溶け、墨の筋になって舞台を駆け抜け → 現れた後ろで十字の墨の斬線
  10.1–10.6 墨の置き土産：刀を後ろへ払い、墨の塊を舞台のあちこち（床と宙）へ飛ばして貼りつける
  11.3–     決め：背を向けたまま刀を払って納める → 墨の塊が脈打ちながら数秒待ち、順に連鎖して爆発 → 暗転
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import motion
import speedfx
import stage
import yui
from motion import Strike
from fxconf import FX
from anim import FPS, GROUND, TOP, MKey, Spring, ease, silhouette, compose_stage, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, WINDUP, CROUCH, DASH, PALM, CHARGE_UP, W
from fight4 import UPSLASH
from fight5 import LEGS, CX, ksample, draw_char, fr

HERE = os.path.dirname(os.path.abspath(__file__))
INK = [(8, 8, 12), (34, 34, 42), (78, 78, 90), (150, 150, 160)]
TEAL = (64, 196, 172)
END = 14.60

# 構え・技の構え（sw：刃の向き。0＝後ろ 90＝下 180＝前 270＝上）
Y_CALM = W(STANCE, f_up=100, f_low=120, sw=110, face="closed")
Y_KAMAE = W(STANCE, lean=6, hip=(0, -25.5), f_up=115, f_low=150, sw=150)
Y_PRE = W(WINDUP, f_up=60, f_low=160, sw=15, face="normal")
Y_SLASH = W(PALM, lean=12, f_up=178, f_low=182, b_up=40, b_low=60, sw=180, face="shout")
Y_UPCH = W(CROUCH, lean=20, hip=(0, -21), f_up=75, f_low=95, sw=115)
Y_UP = W(UPSLASH, sw=262)
Y_HIGH = W(CHARGE_UP, f_up=225, f_low=245, sw=280, face="normal")
Y_KESA = W(PALM, lean=18, hip=(-3, -23), f_up=150, f_low=165, sw=115, face="shout")
Y_SPREAD = W(STANCE, lean=-4, f_up=160, f_low=175, b_up=50, b_low=70, sw=200, face="closed")
Y_SPREAD2 = W(Y_SPREAD, f_up=170, f_low=190, b_up=40, b_low=60, face="shout")
Y_LOW = W(CROUCH, lean=26, hip=(-1, -19), f_up=60, f_low=80, sw=20)
Y_RUN = W(DASH, lean=32, f_up=50, f_low=60, sw=10)
Y_FIN = W(STANCE, f_up=100, f_low=130, sw=100, face="closed")
Y_FLICK = W(STANCE, lean=2, f_up=40, f_low=55, b_up=120, b_low=140, sw=15, face="shout")

SLASH_T = [(2.00, "flat"), (2.50, "up"), (2.95, "kesa")]
SPREAD = (3.80, 5.30)         # 墨が湧く → 弾ける
SINK = (6.25, 6.70, 7.25, 7.70)   # 沈み始め → 墨だまりになる → 床を滑って → 立ち上がり終わる
X_SINK, X_RISE = -12, -84
CLONES = [(7.80, -50, 8.25), (7.95, -4, 8.45), (8.10, 42, 8.65)]   # (湧く, 位置, 斬る → 弾ける)
MELT = (9.05, 9.17, 9.47)     # 溶け始め → 消える（墨の筋で走る）→ 現れる
CROSS = 9.75                  # 十字の墨の斬線
FIN = 11.30                   # 決め
THROW = 10.28                 # 墨の塊を飛ばす
BOMBS = [(-72, 0, 12.55), (-44, -46, 12.70), (-18, 0, 12.82), (8, -64, 12.94), (34, 0, 13.08)]  # (x, 高さ, 爆発)


def keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_CALM, (-30, 0))
    add(0.85, Y_CALM, (-30, 0))
    add(0.95, W(Y_CALM, face="normal"), (-30, 0))
    add(1.25, Y_KAMAE, (-32, 0), ease="out")
    add(1.75, Y_KAMAE, (-32, 0))
    add(1.88, Y_PRE, (-34, 0), ease="out")
    add(2.00, Y_SLASH, (-20, 0), ease="in")                  # 横一文字
    add(2.18, W(Y_SLASH, lean=16), (-18, 0), ease="out")
    add(2.40, Y_UPCH, (-18, 0), ease="out")
    add(2.50, Y_UP, (-14, 0), ease="in")                     # 斬り上げ
    add(2.68, W(Y_UP, lean=-4), (-14, 0), ease="out")
    add(2.82, Y_HIGH, (-14, 0), ease="out")
    add(2.95, Y_KESA, (-8, 0), ease="in")                    # 袈裟斬り
    add(3.25, W(Y_KESA, lean=22), (-8, 0))
    add(3.55, Y_KAMAE, (-10, 0), ease="out")
    add(3.80, Y_SPREAD, (-10, 0), ease="out")                # 墨の展開
    add(5.10, W(Y_SPREAD, lean=-8), (-10, 0))
    add(5.30, Y_SPREAD2, (-10, 0), ease="in")
    add(5.70, W(Y_SPREAD2, face="normal"), (-10, 0))
    add(6.05, Y_KAMAE, (X_SINK, 0), ease="out")
    add(SINK[0], Y_FIN, (X_SINK, 0), ease="out")             # 目を閉じて墨に沈む
    add(SINK[1], Y_FIN, (X_SINK, 0))
    add(SINK[2], Y_FIN, (X_RISE, 0), ease="io")              # 墨だまりのまま床を滑る（腰の位置＝墨だまり）
    add(SINK[3], W(Y_FIN, face="normal"), (X_RISE, 0))
    add(7.85, W(Y_SPREAD, face="normal"), (X_RISE, 0), ease="out")   # 分身を呼ぶ
    add(8.70, W(Y_SPREAD, face="normal", lean=-6), (X_RISE, 0))
    add(8.90, Y_LOW, (X_RISE - 4, 0), ease="out")            # 墨化
    add(MELT[1], Y_RUN, (X_RISE + 10, 0), ease="in")
    add(MELT[2], Y_RUN, (64, 0), ease="lin")
    add(MELT[2] + 0.10, W(Y_SLASH, lean=14), (72, 0), ease="out2")   # 駆け抜けた先で刀を振り抜いている
    add(9.95, W(Y_SLASH, lean=14), (72, 0))
    add(10.15, W(Y_KAMAE, f_up=140, f_low=170, sw=170), (70, 0), ease="out")   # 墨の塊を後ろへ払い飛ばす
    add(THROW + 0.03, Y_FLICK, (70, 0), ease="in")
    add(10.55, W(Y_FLICK, face="normal"), (70, 0))
    add(10.90, Y_KAMAE, (70, 0), ease="out")
    add(FIN, Y_FIN, (70, 0), ease="out")                     # 刀を払って決め
    add(END + 1, Y_FIN, (70, 0))
    return k


HITS = [(2.00, 1, 3), (2.50, 1, 3), (2.95, 2, 5), (5.30, 2, 6)] + [(ts, 0, 2) for _, _, ts in CLONES] + [(CROSS, 3, 9)] + \
    [(BOMBS[-1][2], 2, 4)]     # (時刻, 強さ, 止める)
STRIKES = [Strike(2.00, "punch", 1.1, 0.08), Strike(2.50, "upslash", 1.0, 0.07), Strike(2.95, "punch", 1.2, 0.08),
           Strike(5.30, "cast2", 1.0, 0.10), Strike(MELT[1], "dash", 1.0, 0.10)]


# ------------------------------------------------------------------ 和紙の舞台
def washi_stage(size, seed=4):
    w, h = size
    rng = np.random.default_rng(seed)
    yy = np.arange(h)[:, None]
    base = np.zeros((h, w, 3), np.float32)
    base[:] = (230, 226, 216)
    base -= np.clip((yy - 20) / h, 0, 1)[..., None] * np.array([18, 18, 14])
    base += rng.normal(0, 3.0, (h, w, 1))                                   # 紙のむら
    fib = rng.random((h, w)) < 0.006                                        # 繊維
    base[fib] -= 14
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    d.ellipse([w * 0.66, 34, w * 0.66 + 30, 64], fill=(206, 72, 78, 255))  # 朱の日
    for layer, (col, base_y, amp, freq) in enumerate((((196, 194, 190), GROUND - 70, 26, 0.020),
                                                      ((168, 166, 166), GROUND - 46, 20, 0.031),
                                                      ((128, 128, 134), GROUND - 22, 12, 0.047))):
        pts = [(0, h)]
        ph = rng.uniform(0, 6)
        for x in range(0, w + 4, 2):                                        # 墨の山並み（にじむ稜線）
            y = base_y - amp * (0.6 * math.sin(x * freq + ph) + 0.4 * math.sin(x * freq * 2.3 + ph * 2)) ** 2 * \
                (1 if math.sin(x * freq + ph) > -0.2 else 0.4)
            pts.append((x, y))
        pts.append((w, h))
        lay = Image.new("RGBA", size)
        ImageDraw.Draw(lay).polygon(pts, fill=col + (255,))
        a = np.array(lay)
        dith = (np.add.outer(np.arange(h), np.arange(w)) % 2 == 0)
        edge = np.zeros((h, w), bool)
        for x in range(w):                                                  # 稜線のすぐ下をまだらにしてにじませる
            ys = np.nonzero(a[:, x, 3])[0]
            if len(ys):
                edge[ys[0]:ys[0] + 3, x] = True
        a[edge & dith, 3] = 0
        img.alpha_composite(Image.fromarray(a, "RGBA"))
    d = ImageDraw.Draw(img)
    d.rectangle([0, GROUND, w, h], fill=(206, 202, 194, 255))               # 床（少し沈んだ紙）
    for x in range(0, w, 1):                                                # 床の線：筆で引いた墨
        th = 1 + (1 if math.sin(x * 0.07) > 0.3 else 0)
        d.line([(x, GROUND), (x, GROUND + th)], fill=(40, 40, 46, 255))
    for _ in range(26):                                                     # 床の墨の飛沫
        x, y = rng.uniform(0, w), rng.uniform(GROUND + 4, h - 2)
        r = rng.uniform(0.6, 2.2)
        d.ellipse([x - r * 1.6, y - r * 0.5, x + r * 1.6, y + r * 0.5], fill=(90, 90, 98, 255))
    return img


# ------------------------------------------------------------------ 墨のエフェクト
def drops(rng, x, y, n, speed, dir=None, spread=math.pi, life=(16, 34), up=0.0, size=(1, 2.4)):
    return fx5.Particles(fx5.burst(rng, x, y, n, speed, INK[:3] + [TEAL] * (1 if n > 8 else 0), life, dir=dir,
                                   spread=spread, size=size, up=up), grav=0.14, drag=0.97)


class Flung(fx5.Effect):
    """勢いよく振り飛ばされた墨：進む向きに伸びた筋で描き、床に落ちるとしみになる"""

    def __init__(self, rng, x, y, n, speed, dir=None, spread=math.pi, up=0.0, wmax=3):
        self.rng = rng
        self.p = []
        for _ in range(n):
            a = (dir if dir is not None else rng.uniform(0, math.tau)) + rng.uniform(-spread, spread)
            v = speed * rng.uniform(0.35, 1.25)
            self.p.append([x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), math.cos(a) * v, math.sin(a) * v - up,
                           int(rng.uniform(22, 50)), INK[int(rng.integers(0, 2))] if rng.random() > 0.05 else TEAL,
                           int(rng.integers(1, wmax + 1))])
        self.spawn = []

    def update(self):
        self.t += 1
        keep = []
        for q in self.p:
            q[0] += q[2]
            q[1] += q[3]
            q[2] *= 0.965
            q[3] = q[3] * 0.965 + 0.24
            q[4] -= 1
            if q[1] >= GROUND + 1 and q[3] > 0:
                if q[6] >= 2 or self.rng.random() < 0.4:
                    self.spawn.append(Splat(q[0], GROUND + self.rng.uniform(1, 6), q[6] * self.rng.uniform(1.2, 2.4), life=200))
                continue
            if q[4] > 0:
                keep.append(q)
        self.p = keep
        self.dead = not self.p

    def draw(self, L):
        for x, y, vx, vy, life, col, w in self.p:
            k = 1.5 + 0.1 * w
            L.front.line([(x - vx * k, y - vy * k), (x, y)], fill=fx5.rgba(col, 245), width=w)
            if w >= 2:
                L.front.ellipse([x - w * 0.6, y - w * 0.6, x + w * 0.6, y + w * 0.6], fill=fx5.rgba(col, 255))


class Spatter(fx5.Effect):
    """背景の和紙に飛び散って残る墨の跡（筆を振った飛沫）。ang の向きに尾を引く"""

    def __init__(self, rng, x, y, ang, size=1.0, life=240):
        self.life = life
        a = math.radians(ang)
        self.blobs = []
        for i in range(int(16 * size)):
            d = abs(rng.normal(0, 14 * size)) * (1 if rng.random() > 0.15 else -0.4)
            off = rng.normal(0, 4 * size)
            r = max(0.6, rng.uniform(0.6, 3.2) * size * (1 - min(0.8, abs(d) / (40 * size))))
            bx = x + math.cos(a) * d - math.sin(a) * off
            by = y + math.sin(a) * d + math.cos(a) * off
            tail = rng.uniform(1.5, 4.5) * r
            self.blobs.append((bx, by, r, tail, d))
        self.a = a

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 60)
        ux, uy = math.cos(self.a), math.sin(self.a)
        for bx, by, r, tail, d in self.blobs:
            if self.t < abs(d) / 10:                                   # 中心から外へ順に付く
                continue
            col = fx5.rgba(INK[0] if r > 1.4 else INK[1], 225 * f)
            L.back.ellipse([bx - r, by - r, bx + r, by + r], fill=col)
            L.back.line([(bx, by), (bx + ux * tail, by + uy * tail)], fill=col, width=max(1, int(r)))


class Splat(fx5.Effect):
    """床に落ちた墨のしみ（にじんで広がり、ゆっくり薄れる）"""

    def __init__(self, x, y, r, life=150):
        self.x, self.y, self.r, self.life = x, y, r, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1, self.t / 8)) ** 3
        f = min(1.0, (self.life - self.t) / 40)
        r = self.r * g
        L.back.ellipse([self.x - r, self.y - r * 0.28, self.x + r, self.y + r * 0.28], fill=fx5.rgba(INK[1], 230 * f))
        L.back.ellipse([self.x - r * 0.6, self.y - r * 0.16, self.x + r * 0.5, self.y + r * 0.12], fill=fx5.rgba(INK[0], 240 * f))


class Ribbons(fx5.Effect):
    """墨の展開：帯のような墨が体のまわりをらせんに巻き上がり（hold まで）、burst で外へ弾けて飛ぶ"""

    def __init__(self, x_fn, ground, hold, rng, n=4):
        self.x, self.g, self.hold, self.rng, self.n = x_fn, ground, hold, rng, n
        self.spawn = []
        self.life = hold + 40

    def update(self):
        self.t += 1
        if self.t == self.hold:
            x = self.x()
            for j in range(10):
                an = j * math.tau / 10
                self.spawn.append(fx5.Arc(x + math.cos(an) * 6, self.g - 26 + math.sin(an) * 10, 26 + 6 * (j % 3),
                                          math.degrees(an) - 40, 90, 6, INK[:3], life=22, grow=5))
            self.spawn.append(drops(self.rng, x, self.g - 26, 80, 5.0, life=(20, 44), size=(1, 3)))
        self.dead = self.t >= self.life

    def draw(self, L):
        if self.t >= self.hold + 2:
            return
        x = self.x()
        g = min(1.0, self.t / 30)
        for b in range(self.n):
            pts = []
            for i in range(40):
                u = i / 39
                hgt = u * 60 * g
                an = self.t * 0.16 + b * math.tau / self.n + u * 7
                rad = (14 - u * 5) * (0.6 + 0.4 * g) + 2 * math.sin(self.t * 0.1 + b)
                pts.append((x + math.cos(an) * rad, self.g - 2 - hgt + math.sin(an) * 3.5, math.sin(an), u))
            for i in range(1, len(pts)):
                x0, y0, s0, u0 = pts[i - 1]
                x1, y1, s1, u1 = pts[i]
                w = 3.4 * math.sin(math.pi * min(1, u0 * 1.1)) + 0.6
                d = L.front if s0 > 0 else L.back
                d.line([(x0, y0), (x1, y1)], fill=fx5.rgba(INK[0] if s0 > 0 else INK[1], 240), width=max(1, int(round(w))))
                if s0 > 0.6 and i % 3 == 0:
                    d.point((x0, y0 - 1), fill=fx5.rgba(INK[2], 255))


class InkPool(fx5.Effect):
    """足もとに湧く墨の溜まり（ふくらみ、縁が波打つ）"""

    def __init__(self, x_fn, ground, r, life):
        self.x, self.g, self.r, self.life = x_fn, ground, r, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        x = self.x()
        g = 1 - (1 - min(1, self.t / 20)) ** 3
        f = min(1.0, (self.life - self.t) / 20)
        pts = []
        for i in range(32):
            an = i * math.tau / 32
            r = self.r * g * (1 + 0.12 * math.sin(an * 5 + self.t * 0.2))
            pts.append((x + math.cos(an) * r, self.g + math.sin(an) * r * 0.26))
        L.back.polygon(pts, fill=fx5.rgba(INK[0], 235 * f))
        L.back.ellipse([x - self.r * g * 0.5, self.g - 1, x + self.r * g * 0.2, self.g + 1], fill=fx5.rgba(INK[2], 200 * f))


class InkBolt(fx5.Effect):
    """墨化した体：太い墨の筋が x0 → x1 へ走り、後ろに尾と飛沫を残す"""

    def __init__(self, x0, x1, y, frames, rng):
        self.x0, self.x1, self.y, self.n, self.rng = x0, x1, y, frames, rng
        self.spawn = []
        self.life = frames + 26

    def head(self):
        return self.x0 + (self.x1 - self.x0) * min(1.0, self.t / self.n)

    def update(self):
        self.t += 1
        if self.t <= self.n:
            self.spawn.append(drops(self.rng, self.head(), self.y + self.rng.uniform(-6, 6), 3, 1.6,
                                    dir=math.pi, spread=0.8, life=(14, 26)))
        self.dead = self.t >= self.life

    def draw(self, L):
        hx = self.head()
        f = 1.0 if self.t <= self.n else max(0.0, 1 - (self.t - self.n) / 26)
        tail = self.x0 + (hx - self.x0) * max(0.0, (self.t - self.n) / 26) if self.t > self.n else self.x0
        n = 30
        top, bot = [], []
        for i in range(n + 1):
            u = i / n
            x = tail + (hx - tail) * u
            w = (1.5 + 9 * u ** 1.6) * f
            wob = math.sin(x * 0.3 + self.t * 0.6) * 1.2 * u
            top.append((x, self.y - w + wob))
            bot.append((x, self.y + w * 0.8 + wob))
        L.front.polygon(top + bot[::-1], fill=fx5.rgba(INK[0], 240 * f))
        L.front.line([(p[0], p[1] + 2.5) for p in top[n // 2:]], fill=fx5.rgba(INK[2], 200 * f), width=1)
        L.glows.append((hx, self.y, 10, 0.15 * f))


class InkSlash(fx5.Effect):
    """画面を横切る墨の斬線（筆の入りと抜きで細くなる）"""

    def __init__(self, cx, cy, ang, length, delay=0, life=40, w=4.5):
        self.c, self.a, self.L, self.delay, self.w = (cx, cy), math.radians(ang), length, delay, w
        self.life = life + delay

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        k = self.t - self.delay
        if k < 0:
            return
        g = min(1.0, (k + 1) / 3)
        f = min(1.0, (self.life - self.t) / 16)
        ux, uy = math.cos(self.a), math.sin(self.a)
        nx, ny = -uy, ux
        top, bot = [], []
        for i in range(25):
            u = i / 24
            s = (u - 0.5) * self.L * g
            w = self.w * math.sin(math.pi * u) ** 0.6 * (0.6 + 0.4 * f)
            p = (self.c[0] + ux * s, self.c[1] + uy * s)
            top.append((p[0] + nx * w, p[1] + ny * w))
            bot.append((p[0] - nx * w * 0.6, p[1] - ny * w * 0.6))
        L.front.polygon(top + bot[::-1], fill=fx5.rgba(INK[0], 245 * f))
        L.front.line(top[6:19], fill=fx5.rgba(INK[2], 220 * f), width=1)


class InkBomb(fx5.Effect):
    """飛ばした墨の塊：弧を描いて飛び、床か宙に貼りつく → 青緑の芯が速まりながら脈打つ → boom で爆発"""

    def __init__(self, p0, p1, flight, boom, rng):
        self.p0, self.p1, self.n, self.boom, self.rng = p0, p1, flight, boom, rng
        self.spawn = []
        self.life = boom + 1
        self.air = p1[1] < GROUND - 4

    def pos(self):
        u = min(1.0, self.t / self.n)
        x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        y = self.p0[1] + (self.p1[1] - self.p0[1]) * u - 34 * math.sin(math.pi * u)
        return x, y

    def update(self):
        self.t += 1
        x, y = self.pos()
        if self.t < self.n and self.t % 2 == 0:
            self.spawn.append(drops(self.rng, x, y, 1, 0.5, life=(8, 14)))
        if self.t == self.n:
            self.spawn.append(drops(self.rng, x, y, 10, 1.8, life=(10, 20)))
            if not self.air:
                self.spawn.append(Splat(x, GROUND + 2, 7, life=self.boom - self.n + 60))
        if self.air and self.t > self.n and self.t % 14 == 0:          # 宙の塊から墨が垂れる
            self.spawn.append(fx5.Particles([(x + self.rng.uniform(-2, 2), y + 3, 0, 0.3, 30, INK[1], 1.2)], grav=0.1, drag=1.0))
        if self.t >= self.boom:
            self.spawn.append(InkBlast(x, y, self.rng, big=self.air))
            self.dead = True

    def draw(self, L):
        x, y = self.pos()
        k = self.t - self.n
        if k < 0:
            L.front.ellipse([x - 3, y - 3, x + 3, y + 3], fill=fx5.rgba(INK[0], 255))
            return
        left = self.boom - self.t
        rate = 0.12 + 0.9 * max(0.0, 1 - left / 110)                    # 爆発が近いほど速く脈打つ
        pul = 0.5 + 0.5 * math.sin(self.t * rate)
        sw = 1 + 0.08 * pul + (0.25 * (1 - left / 12) if left < 12 else 0)
        rx, ry = 5.5 * sw, (5.0 if self.air else 3.6) * sw
        cy = y - (0 if self.air else 2.5)
        pts = []
        for i in range(18):
            an = i * math.tau / 18
            r = 1 + 0.12 * math.sin(an * 3 + self.t * 0.15)
            pts.append((x + math.cos(an) * rx * r, cy + math.sin(an) * ry * r))
        L.front.polygon(pts, fill=fx5.rgba(INK[0], 250))
        L.front.point((x - rx * 0.4, cy - ry * 0.5), fill=fx5.rgba(INK[3], 255))
        c = 0.35 + 0.65 * pul if left > 12 else 1.0
        L.front.ellipse([x - 1.6, cy - 1.2, x + 1.6, cy + 1.2], fill=fx5.rgba(TEAL, 255 * c))
        if left < 30:
            L.front.point((x, cy), fill=fx5.rgba((230, 255, 250), 255))
        L.glows.append((x, cy, 6 + 4 * pul, 0.10 * c))


class InkBlast(fx5.Effect):
    """墨の爆発：青緑の閃光 → ぎざぎざの墨の球がふくらむ → 墨の棘に裂けて飛び散る"""

    def __init__(self, x, y, rng, big=False):
        self.x, self.y, self.rng = x, y, rng
        self.R = 30 if big else 24
        self.life = 34
        self.spikes = [(rng.uniform(0, math.tau), rng.uniform(0.9, 1.7)) for _ in range(11)]
        self.spawn = [drops(rng, x, y - 6, 60, 5.2, life=(20, 46), size=(1, 3), up=1.0),
                      fx5.Ring(x, y - 4, self.R * 1.7, INK[1], 16, sq=0.8),
                      fx5.Ring(x, y - 4, self.R * 1.2, TEAL, 10, sq=0.8)]
        if y > GROUND - 8:
            self.spawn += [Splat(x + rng.uniform(-14, 14), GROUND + rng.uniform(2, 9), rng.uniform(8, 16), life=160) for _ in range(3)]

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        k = self.t
        x, y = self.x, self.y - 4
        if k < 3:
            r = 10 + 6 * k
            L.front.ellipse([x - r, y - r, x + r, y + r], fill=fx5.rgba((236, 255, 250), 255))
            L.front.ellipse([x - r * 1.5, y - r * 1.5, x + r * 1.5, y + r * 1.5], outline=fx5.rgba(TEAL, 255), width=2)
            L.glows.append((x, y, 40, 0.8))
            return
        u = min(1.0, (k - 3) / 10)
        f = max(0.0, 1 - (k - 13) / 21) if k > 13 else 1.0
        R = self.R * (1 - (1 - u) ** 3)
        pts = []
        for i in range(28):
            an = i * math.tau / 28
            r = R * (1 + 0.22 * math.sin(an * 5 + k * 0.4) + 0.12 * math.sin(an * 9))
            pts.append((x + math.cos(an) * r, y + math.sin(an) * r * 0.85))
        if k < 20:
            L.front.polygon(pts, fill=fx5.rgba(INK[0], 245 * f))
            rr = R * 0.45 * (1 - u * 0.6)
            L.front.ellipse([x - rr, y - rr * 0.85, x + rr, y + rr * 0.85], fill=fx5.rgba(INK[1], 230 * f))
            if k < 9:
                L.front.ellipse([x - 3, y - 3, x + 3, y + 3], fill=fx5.rgba(TEAL, 255))
        for an, ln in self.spikes:                                      # 墨の棘
            g = min(1.0, (k - 3) / 7)
            r0, r1 = R * 0.6, R * (0.8 + ln * g)
            w = max(1, int(round(4 * f * (1 - g * 0.4))))
            L.front.line([(x + math.cos(an) * r0, y + math.sin(an) * r0 * 0.85),
                          (x + math.cos(an) * r1, y + math.sin(an) * r1 * 0.85)], fill=fx5.rgba(INK[0], 245 * f), width=w)
        L.glows.append((x, y, R * 1.4, 0.25 * f))


def clone_keys(t0, x, ts):
    k = [MKey(t0, Y_KAMAE, (x, 0)), MKey(ts - 0.14, Y_KAMAE, (x, 0)), MKey(ts - 0.06, Y_PRE, (x - 3, 0), ease="out"),
         MKey(ts, Y_SLASH, (x + 12, 0), ease="in"), MKey(ts + 1, Y_SLASH, (x + 12, 0))]
    return k


def sink_body(im, xy, m, ink_amt):
    """墨に沈む体：黒く塗りつぶし、m の分だけ床へ沈めて床より下を消す。返り値 (画像, 位置)"""
    body = Image.blend(im, silhouette(im, INK[0] + (255,)), min(1.0, ink_amt)) if ink_amt > 0 else im
    dy = m * (GROUND - xy[1])
    a = np.array(body)
    ys = np.arange(a.shape[0])[:, None] + xy[1] + dy
    a[(ys > GROUND + 1).repeat(a.shape[1], 1), 3] = 0
    if m > 0:                                                  # 床ぎわは墨が溶けてまだらに
        noise = np.random.default_rng(int(m * 1000)).random(a.shape[:2])
        a[(ys > GROUND - 6).repeat(a.shape[1], 1) & (noise < 0.5), 3] = 0
    return Image.fromarray(a, "RGBA"), (xy[0], xy[1] + dy)


def ink_figure(im):
    """墨の分身：墨一色の体に青緑の縁"""
    from PIL import ImageFilter
    rim = silhouette(im, TEAL + (255,)).filter(ImageFilter.MaxFilter(3))
    rim.alpha_composite(silhouette(im, INK[0] + (255,)))
    return rim


def sink_state(t):
    """(沈み具合 0–1, 墨の濃さ 0–1, 隠すか)"""
    if SINK[0] <= t < SINK[1]:
        u = ease("in2", (t - SINK[0]) / (SINK[1] - SINK[0]))
        return u, min(1.0, (t - SINK[0]) / 0.18), False
    if SINK[1] <= t < SINK[2]:
        return 1.0, 1.0, True
    if SINK[2] <= t < SINK[3]:
        u = (t - SINK[2]) / (SINK[3] - SINK[2])
        return 1 - ease("out", u), max(0.0, 1 - max(0.0, u - 0.6) / 0.4), False
    return 0.0, 0.0, False


# ------------------------------------------------------------------ 組み立て
def cam_target(t, hip):
    if t < 1.3:
        return hip[0] + 4, GROUND - 40, 2.2
    if t < 3.6:
        return hip[0] + 22, GROUND - 46, 1.65
    if t < 6.2:
        return hip[0], GROUND - 52, 1.35 + (0.25 if t < 5.25 else 0.0)
    if t < 7.75:
        return hip[0] + 6, GROUND - 40, 1.75
    if t < 8.95:
        return CX - 24, GROUND - 46, 1.25
    if t < 9.17:
        return hip[0] + 10, GROUND - 40, 1.8
    if t < 10.0:
        return CX + 26, GROUND - 50, 1.05
    if t < 10.7:
        return CX + 10, GROUND - 46, 1.2
    if t < 11.7:
        return hip[0] - 16, GROUND - 42, 1.75
    if t < 12.45:
        return CX - 2, GROUND - 46, 1.18
    return CX - 4, GROUND - 52, 1.05


def build(write, only=None):
    ks = keys()
    global CLONE_KS
    CLONE_KS = {(t0, x): clone_keys(t0, x, ts) for t0, x, ts in CLONES}
    hits = {fr(t): (fl, stop) for t, fl, stop in HITS}
    bg0 = stage.background_ruins(TOP)
    bg = washi_stage(bg0.size)
    SW, SH = bg.size
    rng = np.random.default_rng(31)
    fx = fx5.FXSet()
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    zoom = Spring(0.12, 0.35, 2.2)
    camx, camy = float(CX - 30), float(GROUND - 40)
    prev_lean = prev_hip = None
    hist = []
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    live = {}
    track = []
    f_src, stop_left, n_out = 0, 0, 0
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[1]
            zpunch = max(zpunch, 0.05 * new_hit[0])
            A_ = 0.8 + 1.0 * new_hit[0]
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[0])]
        stopped = stop_left > 0
        p, pos, rot, sq = ksample(ks, t)
        p = dict(p)
        sw_ = p.get("sw")
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        p["sw"] = sw_
        dl = p["lean"] - prev_lean if prev_lean is not None and not stopped else 0.0
        prev_lean = p["lean"]
        hip_w = (pos[0] - p["hip"][0], pos[1] + p["hip"][1])
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = hip_w[0] - prev_hip[0], hip_w[1] - prev_hip[1]
        prev_hip = hip_w
        if not stopped:
            hsp.step(max(-4, min(9, vx * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
            csp.step(max(-3, min(9, vx * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
        p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05) + (2.5 + math.sin(n_out * 0.35) if SPREAD[0] < t < SPREAD[1] + 0.3 else 0)
        p["cape"] = csp.x
        im, xy, hip, hand, chest = draw_char(yui, p, pos, rot, 1 + sq * 0.6, 1 - sq, True)
        hist.append((im, xy, math.hypot(vx, vy)))
        hist = hist[-6:]
        live["hand"], live["chest"], live["hip"] = hand, chest, hip

        if not stopped:
            # ---- 構え：墨の粒が立ちのぼる・目を開くと刃に光
            if f_src < fr(1.4) and f_src % 3 == 0:
                fx.add(fx5.Particles([(hip[0] + rng.uniform(-16, 16), GROUND - 1, rng.uniform(-0.1, 0.1),
                                       -rng.uniform(0.3, 0.7), int(rng.uniform(30, 60)), INK[int(rng.integers(3))],
                                       rng.uniform(1, 2))], drag=0.99))
            if f_src == fr(1.25):                               # 目を開いた瞬間、足もとの墨が弾け飛ぶ
                fx.add(Flung(rng, hip[0], GROUND - 2, 40, 4.2, dir=-math.pi / 2, spread=1.3, wmax=2))
                fx.add(fx5.Ring(hip[0], GROUND, 30, INK[1], 14, sq=0.25))
                for j in range(4):
                    fx.add(Splat(hip[0] + rng.uniform(-28, 28), GROUND + rng.uniform(2, 9), rng.uniform(3, 7), life=200))
                shake_left, shake_amp = 8, 1.2
            if f_src == fr(1.25) + 1:
                fx.add(fx5.Ring(hand[0] + 10, hand[1] + 6, 10, TEAL, 12, sq=0.9))
                fx.add(drops(rng, hand[0] + 8, hand[1] + 6, 10, 1.6, dir=0.3, spread=0.6))
            # ---- 斬撃：墨の筆の弧
            for th, kind in SLASH_T:                            # 当たりの瞬間：刃から墨が激しく振り飛ぶ
                if f_src == fr(th):
                    c_ = chest
                    big = kind == "kesa"
                    dir_, ang_ = {"flat": (0.05, 8), "up": (-1.15, -62), "kesa": (0.75, 38)}[kind]
                    fx.add(Flung(rng, c_[0] + 22, c_[1] + (10 if big else 0), 110 if big else 70, 7.5 if big else 6.2,
                                 dir=dir_, spread=0.75, wmax=3))
                    fx.add(Flung(rng, c_[0] + 10, c_[1], 30, 3.0, spread=math.pi, wmax=2))
                    fx.add(drops(rng, c_[0] + 26, c_[1], 50 if big else 30, 5.0, dir=dir_, spread=0.9, size=(1, 3.4)))
                    for j in range(3 if big else 2):                 # 背景の紙に飛沫の跡
                        fx.add(Spatter(rng, c_[0] + 40 + 28 * j + rng.uniform(-8, 8),
                                       c_[1] + math.tan(dir_) * (40 + 28 * j) * 0.5 + rng.uniform(-14, 14),
                                       ang_ + rng.uniform(-15, 15), size=1.3 if big else 1.0))
                    shake_left, shake_amp = (14, 2.4) if big else (9, 1.5)
            for th, kind in SLASH_T:
                if f_src == fr(th) - 3:
                    c_ = chest
                    if kind == "flat":
                        fx.add(fx5.Arc(c_[0] + 4, c_[1] + 2, 34, -150, 250, 9, INK[:3], life=26, grow=5, squash=0.42))
                        fx.add(fx5.Arc(c_[0] + 8, c_[1] + 4, 26, -140, 220, 4, INK[1:3], life=22, grow=5, squash=0.36))
                        fx.add(drops(rng, c_[0] + 34, c_[1] + 2, 26, 3.6, dir=0.0, spread=0.9))
                    elif kind == "up":
                        fx.add(fx5.Arc(c_[0] + 6, c_[1] - 2, 30, 70, -170, 9, INK[:3], life=26, grow=5))
                        fx.add(drops(rng, c_[0] + 20, c_[1] - 26, 22, 3.2, dir=-1.2, spread=0.8))
                    else:
                        fx.add(fx5.Arc(c_[0] + 2, c_[1] - 6, 40, -100, 150, 12, INK[:3], life=30, grow=5, squash=0.9))
                        fx.add(fx5.Arc(c_[0] + 8, c_[1] - 2, 30, -90, 140, 5, INK[1:3], life=26, grow=5, squash=0.9))
                        fx.add(drops(rng, c_[0] + 30, c_[1] + 20, 40, 4.0, dir=0.6, spread=1.0, size=(1, 3)))
                        fx.add(Splat(c_[0] + 40, GROUND + 3, 14))
                    if kind != "flat":
                        fx.add(Splat(c_[0] + 30, GROUND + 3, 9))
            # ---- 墨の展開
            if f_src == fr(SPREAD[0]):
                fx.add(InkPool(lambda: live["hip"][0], GROUND + 1, 26, fr(SPREAD[1] - SPREAD[0]) + 40))
                fx.add(Ribbons(lambda: live["hip"][0], GROUND, fr(SPREAD[1]) - fr(SPREAD[0]), rng))
            if fr(SPREAD[0]) < f_src < fr(SPREAD[1]):
                if f_src % 3 == 0:
                    fx.add(drops(rng, hip[0] + rng.uniform(-20, 20), GROUND, 2, 1.8, dir=-math.pi / 2, spread=0.4))
                shake_left, shake_amp = max(shake_left, 1), max(shake_amp, 0.5)
            if f_src == fr(SPREAD[1]):
                for j in range(5):
                    fx.add(Splat(hip[0] + rng.uniform(-60, 60), GROUND + rng.uniform(2, 10), rng.uniform(5, 12)))
                fx.add(fx5.Ring(hip[0], hip[1] - 18, 70, INK[1], 16, sq=0.7))
                shake_left, shake_amp = 14, 2
            # ---- 墨化・潜行：沈む → 墨だまりで滑る → 立ち上がる
            if f_src == fr(SINK[0]):
                fx.add(InkPool(lambda: live["hip"][0], GROUND + 1, 20, fr(SINK[3] - SINK[0]) + 10))
            if fr(SINK[0]) <= f_src < fr(SINK[1]) and f_src % 2 == 0:
                fx.add(drops(rng, hip[0] + rng.uniform(-8, 8), GROUND - rng.uniform(0, 30), 3, 0.8, life=(12, 22)))
            if fr(SINK[1]) <= f_src < fr(SINK[2]):
                if f_src % 2 == 0:                               # 滑る墨だまりの跡としぶき
                    fx.add(drops(rng, hip[0] + 14, GROUND - 1, 3, 1.4, dir=-math.pi / 2 + 0.6, spread=0.5, life=(10, 20)))
                if f_src % 5 == 0:
                    fx.add(Splat(hip[0] + rng.uniform(4, 12), GROUND + rng.uniform(1, 4), rng.uniform(3, 6), life=90))
            if f_src == fr(SINK[2]):
                fx.add(drops(rng, hip[0], GROUND - 4, 30, 3.0, dir=-math.pi / 2, spread=0.7, life=(18, 34)))
                fx.add(fx5.Ring(hip[0], GROUND, 26, INK[1], 14, sq=0.25))
            # ---- 墨の分身：墨だまりから湧き → 斬りかかって弾ける
            for t0, cx0, ts in CLONES:
                if f_src == fr(t0):
                    fx.add(InkPool(lambda x_=CX + cx0: x_, GROUND + 1, 12, fr(ts - t0) + 16))
                    fx.add(drops(rng, CX + cx0, GROUND - 4, 16, 2.4, dir=-math.pi / 2, spread=0.6))
                    fx.add(fx5.Particles([(hand[0], hand[1], (CX + cx0 - hand[0]) / 14, -1.2, 14, TEAL, 1.5)]))
                if f_src == fr(ts) - 3:
                    c_ = (CX + cx0 + 14, GROUND - 32)
                    fx.add(fx5.Arc(c_[0] + 4, c_[1] + 2, 26, -150, 250, 7, INK[:3], life=20, grow=5, squash=0.42))
                if f_src == fr(ts) + 7:
                    c_ = (CX + cx0 + 12, GROUND - 26)
                    fx.add(drops(rng, c_[0], c_[1], 46, 3.6, life=(16, 36), size=(1, 3)))
                    fx.add(fx5.Ring(c_[0], c_[1], 30, INK[1], 12, sq=0.8))
                    fx.add(Splat(c_[0], GROUND + 3, 12))
            # ---- 墨化：溶ける → 墨の筋で走る → 現れて十字の斬線
            if fr(MELT[0]) <= f_src < fr(MELT[1]) and f_src % 2 == 0:
                fx.add(drops(rng, hip[0] + rng.uniform(-6, 6), hip[1] - rng.uniform(0, 26), 4, 1.0, life=(14, 24)))
            if f_src == fr(MELT[1]):
                fx.add(InkBolt(hip[0], CX + 76, hip[1] - 6, fr(MELT[2]) - fr(MELT[1]), rng))
                fx.add(Splat(hip[0], GROUND + 2, 12))
            if f_src == fr(MELT[2]):
                fx.add(drops(rng, hip[0], hip[1] - 10, 40, 3.2, life=(16, 32)))
                fx.add(Splat(hip[0] + 4, GROUND + 2, 16))
            if f_src == fr(CROSS) - 6:
                cx_, cy_ = CX + 30, GROUND - 30
                fx.add(InkSlash(cx_, cy_, -24, 150, delay=0, life=60, w=6))
                fx.add(InkSlash(cx_, cy_, 28, 140, delay=4, life=56, w=5))
            if f_src == fr(CROSS):
                fx.add(drops(rng, CX + 30, GROUND - 30, 70, 5.0, life=(20, 46), size=(1, 3)))
                for j in range(4):
                    fx.add(Splat(CX + 30 + rng.uniform(-50, 50), GROUND + rng.uniform(2, 10), rng.uniform(6, 14)))
            if f_src == fr(THROW):                              # 墨の塊を後ろへ飛ばす
                fx.add(fx5.Arc(chest[0] - 4, chest[1] + 2, 22, -60, -200, 7, INK[:3], life=20, grow=4, squash=0.8))
                for j, (bx, by, tb) in enumerate(BOMBS):
                    fx.add(InkBomb((hand[0] - 6, hand[1] - 4), (CX + bx, GROUND + by), 18 + 3 * j, fr(tb) - f_src, rng))
            if f_src == fr(FIN) - 3:                             # 決め：刀を払う
                fx.add(fx5.Arc(chest[0] + 4, chest[1] + 4, 16, -40, 120, 4, INK[:3], life=18, grow=4))
                fx.add(drops(rng, hand[0] + 10, hand[1] + 8, 14, 2.4, dir=0.6, spread=0.5))
                fx.add(Splat(hand[0] + 20, GROUND + 3, 7))
            for bx, by, tb in BOMBS:
                if f_src == fr(tb):
                    shake_left, shake_amp = 16, 2.6 if (bx, by, tb) == BOMBS[-1] else 1.8
            if f_src > fr(FIN + 0.1) and f_src % 4 == 0:
                fx.add(fx5.Particles([(camx + rng.uniform(-80, 80), GROUND - 110, rng.uniform(-0.2, 0.2), rng.uniform(0.4, 0.8),
                                       200, INK[int(rng.integers(3))], rng.uniform(1, 1.8))], drag=1.0))
            fx.update()

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip)
        k_ = 0.25 if t < 1.0 else 0.12
        camx += (tx_ - camx) * k_
        camy += (ty_ - camy) * k_
        z = max(1.0, zoom.step(tz_ + (0.05 if stopped else 0.0)) + zpunch)
        if not stopped:
            zpunch *= 0.86
        vw, vh = stage.SW / z, stage.SH / z
        cx_, cy_ = camx, camy
        if hshake is not None:
            hx_, hy_, age_, len_ = hshake
            dec = math.exp(-age_ / (len_ / 2.6))
            ph = math.cos(age_ * math.pi * 0.85)
            cx_ += hx_ * dec * ph
            cy_ += hy_ * dec * ph * 0.6
            hshake[2] += 1
            if hshake[2] >= len_:
                hshake = None
        if shake_left > 0:
            dx, dy = SHAKE[sh_i % len(SHAKE)]
            sh_i += 1
            cx_ += dx * shake_amp * min(1, shake_left / 10)
            cy_ += dy * shake_amp * min(1, shake_left / 10)
            shake_left -= 1
        cx_ = min(max(cx_, vw / 2), SW - vw / 2)
        cy_ = min(max(cy_, vh / 2), SH - vh / 2)
        x0, y0 = max(0.0, cx_ - vw / 2), max(0.0, cy_ - vh / 2)
        box = (x0, y0, min(SW, x0 + vw), min(SH, y0 + vh))

        if only is None or f_src in only:
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            melt = 0.0
            if MELT[0] <= t < MELT[1]:
                melt = (t - MELT[0]) / (MELT[1] - MELT[0])
            elif MELT[1] <= t < MELT[2]:
                melt = 2.0
            elif MELT[2] <= t < MELT[2] + 0.12:
                melt = 1 - (t - MELT[2]) / 0.12
            sm, sink_ink, hidden = sink_state(t)
            for t0, cx0, ts in CLONES:                           # 墨の分身
                if t0 <= t < ts + 7 / FPS:
                    cp, cpos, crot, csq = ksample(CLONE_KS[(t0, cx0)], t)
                    cim, cxy, _, _, _ = draw_char(yui, dict(cp, hair=hsp.x, cape=csp.x), cpos, crot, 1, 1, True)
                    cim = ink_figure(cim)
                    cm = 1 - ease("out", min(1.0, (t - t0) / 0.28))
                    cim, cxy = sink_body(cim, cxy, cm, 0)
                    st.alpha_composite(cim, (int(round(cxy[0])), int(round(cxy[1]))))
            if hidden:
                melt = 2.0
            if melt < 2.0:
                if hist and hist[-1][2] > 2.2 and not stopped:
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist) > j:
                            gim, gxy, _ = hist[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, INK[1], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = im
                if melt > 0:                                    # 墨に溶ける：黒く塗りつぶし、下から崩れる
                    ink = silhouette(im, INK[0] + (255,))
                    body = Image.blend(im, ink, min(1.0, melt))
                    a = np.array(body)
                    ys = np.arange(a.shape[0])[:, None]
                    noise = np.random.default_rng(n_out).random(a.shape[:2])
                    cut = (noise < melt * 0.55) & (ys > a.shape[0] * (1 - melt * 0.6))
                    a[cut, 3] = 0
                    body = Image.fromarray(a, "RGBA")
                bxy = xy
                if sm > 0 or sink_ink > 0:
                    body, bxy = sink_body(body, xy, sm, sink_ink)
                st.alpha_composite(body, (int(round(bxy[0])), int(round(bxy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bg, st)
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            if new_hit is not None and new_hit[0] > 0:                              # 当たりの瞬間：白黒反転の 1 コマ
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            fade = max(0.0, min(1.0, (t - (END - 0.6)) / 0.6)) + max(0.0, 1 - t / 0.25)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            write(frame if only is not None else frame.convert("RGB").tobytes(), f_src)
        track.append((f_src, hip[0], cx_, vw))
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track


def cues():
    C = []
    add = lambda t, name, s=1.0, end=None: C.append((t, name, s, end))
    add(0.05, "r.ult.charge", 0.3, 0.95)
    add(1.20, "k.slash.swing", 0.5)
    add(1.25, "hit.light", 0.45)
    for th, _ in SLASH_T:
        add(th - 0.05, "k.slash.swing", 1.1)
        add(th, "k.slash.hit", 0.9)
    add(2.95, "k.slash.heavy", 1.0)
    add(SPREAD[0], "r.vanish", 1.0)
    add(SPREAD[0] + 0.05, "r.circle.spin", 1.0, SPREAD[1])
    add(SPREAD[0] + 0.2, "r.ult.riser", 0.8)
    add(SPREAD[1], "r.ring.hit", 1.1)
    add(SPREAD[1], "r.vanish", 1.2)
    add(SINK[0], "r.vanish", 1.0)
    add(SINK[0] + 0.3, "c.bodyfall", 0.4)
    add(SINK[1], "c.dash", 0.7)
    add(SINK[2], "r.vanish", 0.9)
    add(SINK[2] + 0.05, "r.clone", 0.8)
    for t0, _, ts in CLONES:
        add(t0, "r.clone", 0.9)
        add(ts - 0.05, "k.slash.swing", 0.9)
        add(ts, "k.slash.hit", 0.7)
        add(ts + 0.12, "r.vanish", 0.7)
    add(MELT[0], "r.vanish", 0.9)
    add(MELT[1], "r.windstep", 1.3)
    add(MELT[1], "k.dash", 1.0)
    add(MELT[2], "c.land", 0.9)
    add(CROSS - 0.1, "k.slash.heavy", 1.2)
    add(CROSS, "k.slash.hit", 1.3)
    add(CROSS, "r.final", 0.6)
    add(THROW - 0.04, "k.slash.swing", 1.0)
    add(THROW, "r.clone", 0.8)
    for j, (bx, by, tb) in enumerate(BOMBS):
        add(THROW + (18 + 3 * j) / FPS, "k.arrow.land", 0.5)
    add(BOMBS[0][2] - 0.9, "r.laser.charge", 0.5, BOMBS[0][2])
    for bx, by, tb in BOMBS:
        add(tb, "r.laser.impact", 1.0)
        add(tb, "k.barrier.break", 0.6)
    add(BOMBS[-1][2], "r.final", 0.8)
    add(FIN - 0.03, "k.slash.swing", 0.6)
    add(FIN + 0.10, "hit.light", 0.4)
    return C


def make_audio(track, n, wav):
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(HERE, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    last = max(first)
    of = lambda t: first.get(min(fr(t), last), len(track) - 1)

    def pan(t):
        _, x, cam, vw = track[of(t)]
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, s, end in cues():
        i = of(t)
        mix.play(name, i / FPS, pan(t), s, (of(end) - i) / FPS if end else None)
    return mix.render(wav, n / FPS)


def sprites(path):
    """ドット絵の一覧：上段＝構え・動作（右向き）、下段＝表情（通常・目を細める・驚き）と頭の寄り"""
    from poses import resolve
    row = [Y_CALM, Y_KAMAE, Y_PRE, Y_SLASH, Y_UP, Y_KESA, Y_SPREAD2, Y_LOW, Y_RUN, Y_FIN]
    out = Image.new("RGBA", (110 * len(row), 132 + 70), (226, 222, 214, 255))
    for i, p in enumerate(row):
        out.alpha_composite(yui.draw(resolve(p)).transpose(Image.FLIP_LEFT_RIGHT), (110 * i, 0))
    from hud import head_icon
    for j, face in enumerate(("normal", "closed", "shout")):
        out.alpha_composite(head_icon(yui, 3, face), (20 + 90 * j, 136))
    top = min(out.crop((0, 0, out.width, 132)).convert("RGB").point(lambda v: 0 if v in (226, 222, 214) else 255).getbbox()[1] - 6, 60)
    out = out.crop((0, top, out.width, out.height))
    out = out.resize((out.width * 3, out.height * 3), Image.NEAREST)
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sprites" in sys.argv:
        sprites(os.path.join(out, "yui_sprites.png"))
        return
    if "--sheet" in sys.argv:
        ts = [1.10, 1.30, 1.40, 1.60, 1.95, 2.03, 2.12, 2.30, 2.52, 2.60, 2.75, 2.97, 3.05, 3.15, 3.35, 3.70]
        got = {}
        build(lambda f_, k: got.setdefault(k, f_), only={fr(t) for t in ts})
        keys_ = sorted(got)
        cols = 4
        sheet = Image.new("RGB", (480 * cols, 290 * ((len(keys_) + cols - 1) // cols)))
        d = ImageDraw.Draw(sheet)
        for j, k in enumerate(keys_):
            sheet.paste(got[k].resize((480, 270)).convert("RGB"), ((j % cols) * 480, (j // cols) * 290 + 20))
            d.text(((j % cols) * 480 + 4, (j // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        sheet.save(os.path.join(out, "yui_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_yui_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track = build(lambda b, f: ff.stdin.write(b))
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "yui_showcase_sfx.wav")
    print("音：", make_audio(track, n, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "yui_showcase.mp4")], check=True)


if __name__ == "__main__":
    main()
