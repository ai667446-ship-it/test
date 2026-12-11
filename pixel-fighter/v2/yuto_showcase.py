# -*- coding: utf-8 -*-
"""天ヶ瀬 夕斗（あまがせ ゆうと）の技紹介 — やられ役は bot君。約14秒・60fps・1920×1080・効果音つき。

  python3 yuto_showcase.py           → out/yuto_showcase.mp4
  python3 yuto_showcase.py --sheet   → out/yuto_showcase_sheet.png（確認用のコマ）

夜の雷雲の舞台で、技を順に見せる（技名は雷属性の専用演出 thunder_title）：
  0.0–1.4   登場：目を閉じて立つ → 空から稲妻が夕斗に落ち、目を開いて構える。bot君は手招きで挑発
  1.4–2.4   雷閃：雷をまとった高速の斬撃。稲妻の筋になって踏み込み、bot君を斬る
  2.5–3.4   瞬雷：一瞬で bot君の背後へ回り込んで斬る → また消えて元の位置へ
  3.5–5.4   雷連斬：連続斬り。当てるたびに bot君の頭上に「雷光の刻印」が溜まり、4 撃目でまとめて炸裂
  5.6–7.6   雷鳴の陣：刀を床に突き立てる → 床を雷が走り、bot君の足もとに陣が開いて雷の柱が立つ（しびれる）
  7.8–11.0  必殺 天雷一閃：（カットイン）→ 刀を掲げて天の雷を受ける → 一閃で駆け抜け、bot君は舞台の端まで吹っ飛ぶ
            → 刀を納めた瞬間、bot君に天雷が落ちる
  11.0–     bot君、目を回して倒れる → 再起動して立ち上がり挑発 → 夕斗が振り向かずに指先の雷で黙らせる → 暗転
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot
import fx5
import motion
import speedfx
import stage
import ui_kit
import yuto
from motion import Strike
from fxconf import FX
from anim import FPS, GROUND, TOP, MKey, Spring, silhouette, compose_stage, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, WINDUP, CROUCH, DASH, PALM, CHARGE_UP, W
from fight4 import UPSLASH
from fight5 import LEGS, CX, ksample, draw_char, fr
from thunder_title import ThunderTitle

HERE = os.path.dirname(os.path.abspath(__file__))
END = 14.30
CORE = (255, 255, 255)
BLUE = [(30, 50, 150), (64, 110, 240), (120, 170, 255), (200, 225, 255)]
GOLD = (240, 200, 90)
PETAL = (250, 246, 255)

# ---- 夕斗のポーズ（sw：刃の向き。0＝後ろ 90＝下 180＝前 270＝上）
Y_CALM = W(STANCE, f_up=100, f_low=120, sw=110, face="closed")
Y_KAMAE = W(STANCE, lean=6, hip=(0, -25.5), f_up=115, f_low=150, sw=150)
Y_PRE = W(WINDUP, f_up=60, f_low=160, sw=15, face="normal")
Y_SLASH = W(PALM, lean=12, f_up=178, f_low=182, b_up=40, b_low=60, sw=180, face="shout")
Y_UPCH = W(CROUCH, lean=20, hip=(0, -21), f_up=75, f_low=95, sw=115)
Y_UP = W(UPSLASH, sw=262)
Y_HIGH = W(CHARGE_UP, f_up=225, f_low=245, sw=280, face="normal")
Y_KESA = W(PALM, lean=18, hip=(-3, -23), f_up=150, f_low=165, sw=115, face="shout")
Y_LOW = W(CROUCH, lean=26, hip=(-1, -19), f_up=60, f_low=80, sw=20)
Y_RUN = W(DASH, lean=32, f_up=50, f_low=60, sw=10)
Y_STAB = W(Y_UPCH, sw=92, face="shout")
Y_FIN = W(STANCE, f_up=100, f_low=130, sw=100, face="closed")
Y_FLICK = W(STANCE, lean=-2, f_up=170, f_low=175, sw=100, face="normal")

# ---- 時刻
BOLT_IN = 1.00                       # 登場の落雷
DASH1 = (1.68, 1.76)                 # 雷閃：消える → 斬る
BLINK = [(2.72, 2.80), (3.25, 3.33), (5.70, 5.78)]   # 瞬雷・戻り・陣の前の瞬間移動
COMBO = [(3.80, "flat"), (4.12, "up"), (4.42, "kesa"), (4.80, "thrust")]
STAB = 6.20
PILLARS = [6.52, 6.66, 6.80, 6.95]
CUT_T = 7.86
RAISE, SKYBOLT = 8.05, 8.50
DASH2 = (9.20, 9.27)                 # 天雷一閃：消える → 駆け抜けて斬り終わる
SHEATHE, TENRAI = 10.70, 10.86
ZAP = 13.45

SHIFT = -14
X0, XB = -112, 0                     # 夕斗と bot君の最初の位置（舞台の中央からのずれ）


def keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_CALM, (X0, 0))
    add(0.95, Y_CALM, (X0, 0))
    add(1.02, W(Y_CALM, face="normal"), (X0, 0))
    add(1.25, Y_KAMAE, (X0, 0), ease="out")
    add(1.50, Y_KAMAE, (X0, 0))
    add(DASH1[0] - 0.08, Y_LOW, (X0 + 2, 0), ease="out")              # 雷閃
    add(DASH1[0], Y_RUN, (X0 + 6, 0), ease="in")
    add(DASH1[1] - 0.01, Y_RUN, (-36, 0), ease="lin")
    add(DASH1[1], Y_SLASH, (-34, 0), ease="out2")
    add(2.05, W(Y_SLASH, lean=16), (-33, 0))
    add(2.35, Y_KAMAE, (-34, 0), ease="out")
    add(2.62, Y_LOW, (-34, 0), ease="out")                            # 瞬雷：背後へ
    add(BLINK[0][1] - 0.01, Y_LOW, (-34, 0))
    add(BLINK[0][1], Y_SLASH, (36, 0), ease="lin")
    add(3.10, W(Y_SLASH, lean=16), (37, 0))
    add(BLINK[1][0], Y_KAMAE, (36, 0), ease="out")
    add(BLINK[1][1] - 0.01, Y_KAMAE, (36, 0))
    add(BLINK[1][1], Y_KAMAE, (-34, 0), ease="lin")                    # 元の位置へ
    add(3.62, Y_PRE, (-34, 0), ease="out")                             # 雷連斬
    add(3.80, Y_SLASH, (-30, 0), ease="in")
    add(3.98, Y_UPCH, (-30, 0), ease="out")
    add(4.12, Y_UP, (-27, 0), ease="in")
    add(4.28, Y_HIGH, (-27, 0), ease="out")
    add(4.42, Y_KESA, (-24, 0), ease="in")
    add(4.62, Y_PRE, (-24, 0), ease="out")
    add(4.80, W(Y_SLASH, lean=20), (-16, 0), ease="in")
    add(5.15, W(Y_SLASH, lean=20), (-16, 0))
    add(5.50, Y_KAMAE, (-18, 0), ease="out")
    add(BLINK[2][0], Y_KAMAE, (-18, 0))
    add(BLINK[2][1] - 0.01, Y_KAMAE, (-18, 0))
    add(BLINK[2][1], Y_KAMAE, (-80, 0), ease="lin")                    # 雷鳴の陣
    add(6.02, Y_HIGH, (-80, 0), ease="out")
    add(STAB, Y_STAB, (-78, 0), ease="in")
    add(7.20, Y_STAB, (-78, 0))
    add(7.55, Y_KAMAE, (-80, 0), ease="out")
    add(RAISE - 0.1, Y_KAMAE, (-80, 0))
    add(RAISE + 0.2, Y_HIGH, (-80, 0), ease="out")                     # 天雷一閃
    add(9.00, Y_HIGH, (-80, 0))
    add(DASH2[0], Y_LOW, (-78, 0), ease="out")
    add(DASH2[1] - 0.01, Y_RUN, (52, 0), ease="lin")
    add(DASH2[1], W(Y_SLASH, lean=18), (56, 0), ease="out2")
    add(10.20, W(Y_SLASH, lean=18), (57, 0))
    add(10.50, Y_KAMAE, (57, 0), ease="out")
    add(SHEATHE, Y_FIN, (57, 0), ease="out")                           # 刀を納める
    add(ZAP - 0.25, Y_FIN, (57, 0))
    add(ZAP - 0.05, Y_FLICK, (57, 0), ease="out")                      # 振り向かずに指先の雷
    add(ZAP + 0.40, W(Y_FLICK, face="closed"), (57, 0))
    add(ZAP + 0.70, Y_FIN, (57, 0), ease="out")
    add(END + 1, Y_FIN, (57, 0))
    return k


def facing_right(t):
    if BLINK[0][1] <= t < BLINK[1][1]:
        return False                                  # 背後に回った間は左向き
    if t >= SHEATHE - 0.25:
        return False                                  # 最後は bot君に背を向ける
    return True


def hidden(t):
    spans = [DASH1, DASH2] + BLINK
    return any(a <= t < b for a, b in spans)


HITS = [(DASH1[1], 1, 4), (BLINK[0][1] + 0.02, 1, 4)] + [(t, 1, 3) for t, _ in COMBO[:3]] + [(COMBO[3][0], 2, 7)] + \
       [(PILLARS[-1], 2, 5), (DASH2[1], 3, 11), (TENRAI, 3, 8), (ZAP, 1, 3)]
STRIKES = [Strike(DASH1[1], "punch", 1.1, 0.08), Strike(3.80, "punch", 1.0, 0.07), Strike(4.12, "upslash", 1.0, 0.07),
           Strike(4.42, "punch", 1.1, 0.08), Strike(4.80, "punch", 1.3, 0.09), Strike(STAB, "cast2", 1.0, 0.10)]


# ------------------------------------------------------------------ bot君
BX = [(0, XB), (DASH1[1], XB), (DASH1[1] + 0.1, XB + 5), (2.5, XB + 2), (BLINK[0][1] + 0.02, XB + 2),
      (BLINK[0][1] + 0.12, XB - 3), (3.5, XB), (3.80, XB), (3.88, XB + 5), (4.12, XB + 5), (4.20, XB + 9),
      (4.42, XB + 9), (4.50, XB + 13), (4.80, XB + 13), (4.95, XB + 22), (99, XB + 22)]
BX_FLY0 = XB + 22
BX_END = BX_FLY0 + 120                       # 大技で舞台の端まで（120 ドット）
FLY = (DASH2[1], 10.12, 10.45)                # 飛ぶ → はねて床 → 滑って止まる


def _interp(pts, t):
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            u = 1 - (1 - u) ** 2
            return v0 + (v1 - v0) * u
    return pts[-1][1]


def bot_state(t):
    """(ポーズ dict, x（舞台の中央から）, 高さ（上がマイナス）)"""
    x = _interp(BX, t)
    y = 0.0
    # 当たり：(時刻, ポーズ, 攻撃が左から来たか)
    hits = [(DASH1[1], "hit", True), (BLINK[0][1] + 0.02, "hit2", False), (3.80, "hit", True), (4.12, "hit2", True),
            (4.42, "hit", True), (4.80, "hit2", True)]
    P = bot.pose("idle", t)
    if 0.85 <= t < 1.45:
        P = bot.pose("taunt", t)
    for th, name, left in hits:
        if th <= t < th + (0.34 if th == 4.80 else 0.24):
            P = bot.pose(name, t)
            lean_left = name == "hit"
            P["flip"] = (lean_left == left)            # 打たれた側と反対へのけぞる
            P["flash"] = t - th < 3 / FPS
    if PILLARS[0] <= t < 7.45:                         # 雷の柱でしびれる
        k = int(t * FPS) // 3
        P = bot.pose("hit" if k % 2 else "hit2", t)
        P["face"] = "dizzy"
        P["flash"] = k % 2 == 0
        y = -3 - 2 * (k % 2)
        x += (k % 2) * 1.5 - 0.75
    elif 7.45 <= t < FLY[0]:
        P = bot.pose("idle", t)
        P["face"] = "dizzy" if t < 8.0 else "hit"
        if t >= 8.0:                                   # 空が暗くなって震える
            x += 0.6 * math.sin(t * 90)
    if FLY[0] <= t < FLY[1]:                           # 回りながら低く速く飛ぶ → 床ではねる
        u = (t - FLY[0]) / (FLY[1] - FLY[0])
        P = bot.pose("launch" if u < 0.12 else "tumble", t)
        P["flip"] = True
        P["flash"] = u < 0.04
        x = BX_FLY0 + (BX_END - 14 - BX_FLY0) * (1 - (1 - u) ** 1.6)
        arc = 36 * 4 * u * (1 - u)
        if u > 0.74:
            v = (u - 0.74) / 0.26
            arc = 9 * 4 * v * (1 - v)
        y = -arc
        P["rot"] = -int(u * 900)
    elif t >= FLY[1]:
        x = BX_END
        P = bot.pose("down", t)
        if t < FLY[2]:                                 # 床を削って滑る
            u = (t - FLY[1]) / (FLY[2] - FLY[1])
            x = BX_END - 14 * (1 - u) ** 2
        if TENRAI <= t < TENRAI + 0.3:                 # 天雷が落ちて跳ねる
            u = (t - TENRAI) / 0.3
            y = -10 * 4 * u * (1 - u)
            P["flash"] = int(t * FPS) % 4 < 2
        if 12.00 <= t < 12.70:
            P = bot.pose("reboot", t)
        elif 12.70 <= t < ZAP:
            u = t - 12.70
            P = bot.pose("getup", t) if u < 0.3 else bot.pose("taunt", t)
            y = -12 * 4 * min(1, u / 0.3) * (1 - min(1, u / 0.3)) if u < 0.3 else 0
        elif t >= ZAP:
            P = bot.pose("off", t)
            P["flash"] = t - ZAP < 4 / FPS
            u = min(1.0, (t - ZAP) / 0.25)
            y = -6 * 4 * u * (1 - u)
    return P, x, y


def marks(t):
    """雷光の刻印の数（雷連斬で溜まり、4 撃目で炸裂）"""
    if t < COMBO[0][0] or t >= COMBO[3][0]:
        return 0
    return sum(1 for th, _ in COMBO[:3] if t >= th)


# ------------------------------------------------------------------ 夜の雷雲の舞台
def thunder_stage(size, seed=8):
    w, h = size
    rng = np.random.default_rng(seed)
    yy = np.arange(h)[:, None, None].astype(np.float32)
    top, hor = np.array([8, 10, 26], np.float32), np.array([40, 46, 96], np.float32)
    u = np.clip(yy / (GROUND - 10), 0, 1)
    base = top + (hor - top) * u ** 1.4
    base = np.broadcast_to(base, (h, w, 3)).copy()
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    a = np.array(img)
    dith = (np.add.outer(np.arange(h), np.arange(w)) % 2 == 0)
    for k in range(4):                                       # 雷雲の帯（市松でにじませる）
        cy = 20 + k * 24
        ph = rng.uniform(0, 6)
        xs = np.arange(w)
        edge = cy + 6 * np.sin(xs * 0.045 + ph) + 3 * np.sin(xs * 0.13 + ph * 2)
        col = np.array([30 + k * 6, 34 + k * 7, 70 + k * 10])
        for x in range(w):
            y0, y1 = int(edge[x] - 9), int(edge[x])
            a[max(0, y0):y1, x, :3] = col
            if 0 <= y1 < h and dith[y1, x]:
                a[y1, x, :3] = col
            if 0 <= y0 - 1 < h:
                a[y0 - 1, x, :3] = col + 30                    # 雲の縁が月明かりで光る
    img = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(img)
    for layer, (col, by, amp, fq) in enumerate((((26, 30, 58), GROUND - 46, 22, 0.028),
                                                ((16, 18, 38), GROUND - 22, 12, 0.05))):
        ph = rng.uniform(0, 6)
        pts = [(0, h)] + [(x, by - amp * abs(math.sin(x * fq + ph)) - 4 * math.sin(x * fq * 3 + ph))
                          for x in range(0, w + 4, 2)] + [(w, h)]
        d.polygon(pts, fill=col + (255,))
    # 左奥の桜の木（影）と白い花
    tx = 26
    d.line([(tx, GROUND), (tx + 4, GROUND - 40), (tx + 14, GROUND - 62)], fill=(12, 12, 26, 255), width=4)
    d.line([(tx + 4, GROUND - 40), (tx - 10, GROUND - 58)], fill=(12, 12, 26, 255), width=2)
    for _ in range(70):
        r_, an = rng.uniform(0, 22), rng.uniform(0, math.tau)
        x, y = tx + 6 + math.cos(an) * r_ * 1.4, GROUND - 62 + math.sin(an) * r_ * 0.7
        d.point((x, y), fill=(224, 222, 240, 255) if rng.random() < 0.6 else (150, 150, 190, 255))
    # 床：黒い石畳、青い縁
    d.rectangle([0, GROUND, w, h], fill=(22, 24, 40, 255))
    d.line([(0, GROUND), (w, GROUND)], fill=(84, 110, 210, 255))
    for x in range(-40, w, 26):
        d.line([(x, GROUND + 1), (x - 16, h)], fill=(30, 32, 52, 255))
    for y in (GROUND + 9, GROUND + 22, GROUND + 40):
        d.line([(0, y), (w, y)], fill=(30, 32, 52, 255))
    return img


# ------------------------------------------------------------------ 雷のエフェクト（ドット）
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
    """稲妻：白い芯＋青い縁。2 フレームごとに形が変わり、枝が出る。w＝太さ"""

    def __init__(self, p0, p1, life=12, w=1, seed=0, branches=2, jit=3.0, front=True, delay=0):
        self.p0, self.p1, self.life, self.w, self.seed = p0, p1, life, w, seed
        self.br, self.jit, self.front, self.delay = branches, jit, front, delay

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
        d.line(pts, fill=fx5.rgba(BLUE[1], a * 0.8), width=self.w + 2)
        d.line(pts, fill=fx5.rgba(BLUE[3], a), width=self.w + 1)
        d.line(pts, fill=fx5.rgba(CORE, a), width=self.w)
        for _ in range(self.br):
            j = int(rng.integers(1, max(2, len(pts) - 1)))
            bx, by = pts[j]
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
            ln = rng.uniform(6, 16)
            bp = zigzag(rng, bx, by, bx + math.cos(ang) * ln, by + math.sin(ang) * ln, step=3, jit=1.5)
            d.line(bp, fill=fx5.rgba(BLUE[2], a * 0.9), width=1)


class Crackle(fx5.Effect):
    """体のまわりにまとわりつく小さな電撃（中心 fn() のまわりにランダムな短い稲妻）"""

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
            L.front.line(pts, fill=fx5.rgba(BLUE[3], 230), width=1)
            L.front.point(pts[len(pts) // 2], fill=fx5.rgba(CORE, 255))


class GroundRune(fx5.Effect):
    """雷鳴の陣：床に寝かせた雷の輪。輪の上を電撃が回り、外側にギザギザの光"""

    def __init__(self, x, r, frames, seed=0):
        self.x, self.r, self.frames, self.seed = x, r, frames, seed

    def update(self):
        self.t += 1
        self.dead = self.t >= self.frames

    def draw(self, L):
        g = 1 - (1 - min(1, self.t / 12)) ** 3
        fade = min(1.0, (self.frames - self.t) / 12)
        r = self.r * g
        y, sq = GROUND - 1, 0.26
        a = 255 * fade
        L.back.ellipse([self.x - r, y - r * sq, self.x + r, y + r * sq], fill=fx5.rgba(BLUE[0], 90 * fade))
        for rr, col in ((r, BLUE[3]), (r * 0.7, BLUE[2]), (r * 0.35, BLUE[2])):
            L.back.ellipse([self.x - rr, y - rr * sq, self.x + rr, y + rr * sq], outline=fx5.rgba(col, a))
        rng = np.random.default_rng(self.seed + self.t // 2)
        for k in range(6):                                   # 輪の上を走る電撃
            an = self.t * 0.12 + k * math.tau / 6
            p0 = (self.x + math.cos(an) * r, y + math.sin(an) * r * sq)
            p1 = (self.x + math.cos(an + 0.5) * r, y + math.sin(an + 0.5) * r * sq)
            L.front.line(zigzag(rng, *p0, *p1, step=3, jit=1.5), fill=fx5.rgba(CORE, a), width=1)


class Pillar(fx5.Effect):
    """雷の柱：上から落ちる太い稲妻 → 床で白く弾ける"""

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
        for w_, col in ((self.w + 4, BLUE[1]), (self.w + 2, BLUE[3]), (self.w, CORE)):
            L.front.line(pts, fill=fx5.rgba(col, a * (0.7 if col == BLUE[1] else 1)), width=w_)
        r = 6 + self.w * 3 * (1 - fade)
        L.front.ellipse([self.x - r * 1.6, GROUND - r * 0.4, self.x + r * 1.6, GROUND + r * 0.4],
                        fill=fx5.rgba(CORE, a * 0.8))


def sparks(rng, x, y, n, speed, life=(10, 24), dir=None, spread=math.pi, up=0.0):
    cols = [CORE, BLUE[3], BLUE[2], GOLD]
    return fx5.Particles(fx5.burst(rng, x, y, n, speed, cols, life, dir=dir, spread=spread, size=(1, 2), up=up),
                         grav=0.12, drag=0.95)


def draw_marks(d, x, y, n, t):
    """bot君の頭上の雷光の刻印（小さな稲妻のドット）"""
    g = [".##", ".#.", "###", ".#.", "##."]
    for k in range(n):
        ox = x - (n - 1) * 4 + k * 8
        oy = y + (1 if (int(t * 8) + k) % 2 else 0)
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "#":
                    d.point((ox + i - 1, oy + j), fill=(255, 230, 120, 255) if j == 2 else (120, 170, 255, 255))
        d.point((ox - 2, oy + 2), fill=(20, 22, 40, 255))


# ------------------------------------------------------------------ 組み立て
TITLES = [(1.46, "雷閃", "雷術", 50), (2.56, "瞬雷", "雷術", 44), (3.56, "雷連斬", "雷術", 100),
          (5.86, "雷鳴の陣", "雷術", 100)]


def cam_target(t, yx, bx):
    if t < 1.4:
        return yx + 10, GROUND - 40, 2.0
    if t < 5.6:
        return (yx + bx) / 2, GROUND - 44, 1.75
    if t < 7.7:
        return (yx + bx) / 2, GROUND - 52, 1.3
    if t < 9.1:
        return yx + 14, GROUND - 50, 1.6
    if t < 10.6:
        return (CX + 60), GROUND - 54, 1.06
    if t < 11.3:
        return CX + 70, GROUND - 52, 1.1
    if t < 13.2:
        return bx - 20, GROUND - 34, 1.9
    return (yx + bx) / 2, GROUND - 48, 1.25


def build(write, only=None):
    ks = keys()
    hits = {fr(t): (fl, stop) for t, fl, stop in HITS}
    bg0 = stage.background_ruins(TOP)
    bg = thunder_stage(bg0.size)
    SW, SH = bg.size
    rng = np.random.default_rng(41)
    fx = fx5.FXSet()
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    zoom = Spring(0.12, 0.35, 2.0)
    camx, camy = float(CX + X0 + SHIFT + 10), float(GROUND - 40)
    prev_lean = prev_hip = None
    hist = []
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    live = {}
    track = []
    titles = [(fr(t0), ThunderTitle(nm, at, q=4), hold) for t0, nm, at, hold in TITLES]
    t_start = {}
    cut = None
    cpath = os.path.join(HERE, "ref", "cutin", "cutin_yuto.png")
    if os.path.exists(cpath) and os.path.exists(cpath.replace(".png", "_bg.png")):
        from cutin import CutIn, N as CUT_N
        cut = CutIn("yuto", "必殺", "天雷一閃", (84, 140, 255), side=-1)
    else:
        CUT_N = 0
        titles.append((fr(CUT_T), ThunderTitle("天雷一閃", "必殺", q=5), 120))
    cut_left, cut_done = 0, False
    plate = ui_kit.name_plate("yuto", "天ヶ瀬 夕斗", -1, size=120)
    f_src, stop_left, n_out = 0, 0, 0
    events = []
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        if cut is not None and not cut_done and f_src == fr(CUT_T) and stop_left == 0:
            cut_left, cut_done = CUT_N, True
            events.append(("cut", n_out))
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[1]
            zpunch = max(zpunch, 0.05 * new_hit[0])
            A_ = 0.8 + 1.0 * new_hit[0]
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[0])]
        stopped = stop_left > 0 or cut_left > 0
        p, pos, rot, sq = ksample(ks, t)
        pos = (pos[0] + SHIFT, pos[1])               # 舞台の右端に bot君が倒れる場所を空けるため全体を左へ
        p = dict(p)
        sw_ = p.get("sw")
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        p["sw"] = sw_
        right = facing_right(t)
        dl = p["lean"] - prev_lean if prev_lean is not None and not stopped else 0.0
        prev_lean = p["lean"]
        hip_w = (pos[0] - p["hip"][0], pos[1] + p["hip"][1])
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = hip_w[0] - prev_hip[0], hip_w[1] - prev_hip[1]
        prev_hip = hip_w
        if not stopped:
            hsp.step(max(-4, min(9, abs(vx) * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
            csp.step(max(-3, min(9, abs(vx) * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
        storm = 2.5 + math.sin(n_out * 0.4) if SKYBOLT <= t < DASH2[0] else 0
        p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05) + storm
        p["cape"] = csp.x + storm * 0.8
        im, xy, hip, hand, chest = draw_char(yuto, p, pos, rot, 1 + sq * 0.6, 1 - sq, right)
        if not stopped:
            hist.append((im, xy, math.hypot(vx, vy)))
            hist = hist[-6:]
        live["hand"], live["chest"], live["hip"] = hand, chest, hip
        bP, bxr, by = bot_state(t)
        bx = CX + bxr + SHIFT
        live["bot"] = (bx, GROUND + by - 24)
        fwd = 1 if right else -1

        if not stopped:
            # ---- 登場：足もとに火花 → 落雷を受けて目を開く
            if f_src < fr(BOLT_IN) and f_src % 4 == 0:
                fx.add(fx5.Particles([(hip[0] + rng.uniform(-14, 14), GROUND - 1, rng.uniform(-0.2, 0.2),
                                       -rng.uniform(0.3, 0.8), int(rng.uniform(12, 26)),
                                       [BLUE[2], CORE][int(rng.integers(2))], 1)], drag=0.98))
            if f_src == fr(BOLT_IN):
                fx.add(Bolt((hip[0] + 6, -10), (hip[0], GROUND - 2), life=14, w=3, seed=1, branches=4, jit=5))
                fx.add(fx5.Ring(hip[0], GROUND, 34, BLUE[3], 16, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 4, 40, 3.6, dir=-math.pi / 2, spread=1.4))
                fx.add(Crackle(lambda: live["hip"], 26, r=10, n=3, seed=2))
                shake_left, shake_amp = 12, 2.0
            # ---- 雷閃：稲妻の筋になって踏み込む
            if f_src == fr(DASH1[0]):
                fx.add(Bolt((hip[0], hip[1] - 8), (CX - 34 + SHIFT, hip[1] - 8), life=16, w=2, seed=3, branches=3, jit=4))
                fx.add(sparks(rng, hip[0], GROUND - 2, 16, 2.2, dir=-math.pi / 2 - 0.5, spread=0.6))
            if f_src == fr(DASH1[1]) - 2:
                fx.add(fx5.Arc(chest[0] + 4, chest[1] + 2, 32, -150, 250, 6, BLUE[1:], life=20, grow=5, squash=0.42))
            if f_src == fr(DASH1[1]):
                fx.add(sparks(rng, bx, GROUND - 26, 30, 4.0, dir=0.0, spread=1.2))
                fx.add(Bolt((bx - 8, GROUND - 40), (bx + 16, GROUND - 14), life=8, w=1, seed=4))
            # ---- 瞬雷：消えて背後に現れる
            for a, b in BLINK:
                if f_src == fr(a):
                    fx.add(Bolt((hip[0], hip[1] - 30), (hip[0] + 2, -10), life=10, w=2, seed=int(a * 10), branches=2))
                    fx.add(sparks(rng, hip[0], hip[1] - 12, 18, 2.6))
                if f_src == fr(b):
                    fx.add(Bolt((hip[0] - 2, -10), (hip[0], hip[1] - 6), life=10, w=2, seed=int(b * 10), branches=2))
                    fx.add(fx5.Ring(hip[0], GROUND, 24, BLUE[3], 12, sq=0.25))
                    fx.add(sparks(rng, hip[0], GROUND - 2, 14, 2.4, dir=-math.pi / 2, spread=0.9))
            if f_src == fr(BLINK[0][1]) - 1:
                fx.add(fx5.Arc(chest[0] - 4, chest[1] + 2, 32, -30, -250, 6, BLUE[1:], life=20, grow=5, squash=0.42))
            if f_src == fr(BLINK[0][1] + 0.02):
                fx.add(sparks(rng, bx, GROUND - 26, 30, 4.0, dir=math.pi, spread=1.2))
            # ---- 雷連斬：青い弧と火花、刻印が溜まる → 炸裂
            for th, kind in COMBO:
                if f_src == fr(th) - 3:
                    c_ = chest
                    if kind == "flat":
                        fx.add(fx5.Arc(c_[0] + 4, c_[1] + 2, 30, -150, 250, 6, BLUE[1:], life=18, grow=5, squash=0.42))
                    elif kind == "up":
                        fx.add(fx5.Arc(c_[0] + 6, c_[1] - 2, 28, 70, -170, 6, BLUE[1:], life=18, grow=5))
                    elif kind == "kesa":
                        fx.add(fx5.Arc(c_[0] + 2, c_[1] - 6, 36, -100, 150, 7, BLUE[1:], life=20, grow=5, squash=0.9))
                    else:
                        fx.add(Bolt((c_[0] + 8, c_[1] + 2), (c_[0] + 70, c_[1] + 4), life=12, w=2, seed=9, branches=4))
                if f_src == fr(th):
                    big = kind == "thrust"
                    fx.add(sparks(rng, bx - 4, GROUND - 26, 50 if big else 24, 4.6 if big else 3.4, dir=0.1, spread=1.3))
                    fx.add(Crackle(lambda: live["bot"], 16 if not big else 30, r=10, n=2, seed=int(th * 10), h=10))
                    if big:                                    # 刻印がまとめて炸裂
                        for j in range(3):
                            fx.add(Bolt((bx - 8 + j * 8, GROUND - 74), (bx - 4 + j * 4, GROUND - 30), life=12, w=1,
                                        seed=20 + j, delay=j * 2))
                        fx.add(fx5.Ring(bx, GROUND - 30, 40, BLUE[3], 18, sq=0.8))
                        shake_left, shake_amp = 14, 2.4
                    else:
                        shake_left, shake_amp = 8, 1.3
            # ---- 雷鳴の陣
            if f_src == fr(STAB):
                fx.add(fx5.Ring(hand[0] + 8, GROUND, 20, BLUE[3], 12, sq=0.3))
                fx.add(sparks(rng, hand[0] + 6, GROUND - 1, 30, 3.0, dir=-math.pi / 2, spread=1.4))
                fx.add(Bolt((hand[0] + 8, GROUND - 1), (bx, GROUND - 1), life=22, w=1, seed=30, branches=3, jit=2.5))
                shake_left, shake_amp = 10, 1.6
            if f_src == fr(STAB + 0.14):
                fx.add(GroundRune(bx, 44, fr(7.40) - fr(STAB + 0.14), seed=5))
            for j, tp in enumerate(PILLARS):
                if f_src == fr(tp):
                    big = j == len(PILLARS) - 1
                    xx = bx + (0 if big else (-24, 22, -8)[j])
                    fx.add(Pillar(xx, 4 if big else 2, life=20 if big else 14, seed=40 + j))
                    fx.add(sparks(rng, xx, GROUND - 2, 30 if big else 16, 3.4, dir=-math.pi / 2, spread=1.2))
                    shake_left, shake_amp = (16, 2.6) if big else (8, 1.4)
            if fr(PILLARS[0]) <= f_src < fr(7.40) and f_src % 6 == 0:
                fx.add(Crackle(lambda: live["bot"], 6, r=12, n=3, seed=f_src))
            # ---- 天雷一閃：刀を掲げ、天の雷を受ける
            if f_src == fr(SKYBOLT):
                tip = (hand[0] + 2 * fwd, hand[1] - 20)
                fx.add(Bolt((tip[0] + 10, -30), tip, life=22, w=5, seed=50, branches=6, jit=6))
                fx.add(fx5.Ring(tip[0], tip[1], 30, CORE, 16, sq=1.0))
                fx.add(sparks(rng, tip[0], tip[1], 60, 4.4))
                fx.add(Crackle(lambda: (live["hip"][0], live["hip"][1] + 4), fr(DASH2[0]) - f_src, r=12, n=4, seed=51, h=44))
                shake_left, shake_amp = 22, 3.0
            if fr(RAISE) <= f_src < fr(SKYBOLT) and f_src % 8 == 0:     # 雷雲から細い稲妻
                xx = rng.uniform(CX - 140, CX + 140)
                fx.add(Bolt((xx, -20), (xx + rng.uniform(-20, 20), GROUND - 60 - rng.uniform(0, 30)), life=8, w=1,
                            seed=f_src, front=False))
            if f_src == fr(DASH2[0]):
                fx.add(Bolt((hip[0], hip[1] - 8), (CX + 60 + SHIFT, hip[1] - 10), life=22, w=4, seed=60, branches=6, jit=5))
                fx.add(sparks(rng, hip[0], GROUND - 2, 30, 3.0, dir=-math.pi / 2 - 0.4, spread=0.8))
            if f_src == fr(DASH2[1]):
                fx.add(sparks(rng, bx, GROUND - 26, 90, 5.4, dir=0.0, spread=1.6, life=(16, 34)))
                fx.add(fx5.Ring(bx, GROUND - 26, 60, CORE, 20, sq=0.9))
                shake_left, shake_amp = 24, 3.4
            if fr(FLY[0]) < f_src < fr(FLY[1]) and f_src % 2 == 0:     # 吹っ飛ぶ bot君の後ろに雷の筋
                fx.add(fx5.Particles([(bx, GROUND + by - 24, -rng.uniform(0.5, 1.5), rng.uniform(-0.4, 0.4), 16,
                                       [BLUE[2], CORE, BLUE[1]][int(rng.integers(3))], 1.6)], drag=0.94))
            if f_src == fr(FLY[0] + (FLY[1] - FLY[0]) * 0.74):         # 床ではねる
                fx.add(fx5.Ring(bx, GROUND, 22, BLUE[2], 12, sq=0.25))
                fx.add(sparks(rng, bx, GROUND - 4, 16, 2.6, dir=-math.pi / 2, spread=1.2))
                fx.add(fx5.Particles([(bx + rng.uniform(-4, 4), GROUND - 6, rng.uniform(-1.4, 1.8), -rng.uniform(1.2, 2.6),
                                       60, (130, 138, 150), 1.2) for _ in range(4)], grav=0.12, drag=0.99))
                shake_left, shake_amp = 10, 2.0
            if fr(FLY[1]) <= f_src < fr(FLY[2]) and f_src % 2 == 0:    # 床を削る火花
                fx.add(sparks(rng, bx + 8, GROUND - 1, 3, 2.2, dir=-math.pi / 2 + 0.8, spread=0.5, life=(8, 16)))
            if f_src == fr(SHEATHE):                                     # 納刀のきらめき
                fx.add(fx5.Ring(hip[0] + 6, hip[1] - 2, 8, GOLD, 10, sq=1.0))
            if f_src == fr(TENRAI):
                fx.add(Pillar(bx, 7, life=28, seed=70, top=-40))
                fx.add(fx5.Ring(bx, GROUND, 70, CORE, 22, sq=0.25))
                fx.add(sparks(rng, bx, GROUND - 4, 90, 5.0, dir=-math.pi / 2, spread=1.5, life=(18, 40)))
                shake_left, shake_amp = 28, 3.6
            if fr(TENRAI + 0.3) <= f_src < fr(12.0) and f_src % 5 == 0:  # 焦げた煙
                fx.add(fx5.Particles([(bx + rng.uniform(-10, 10), GROUND - 8, rng.uniform(-0.15, 0.15),
                                       -rng.uniform(0.3, 0.6), 40, (70, 72, 84), 2.4)], drag=0.99))
            if f_src == fr(ZAP) - 2:
                fx.add(Bolt((chest[0], chest[1]), (bx, GROUND - 10), life=10, w=1, seed=80, branches=2, jit=3))
            if f_src == fr(ZAP):
                fx.add(sparks(rng, bx, GROUND - 10, 20, 2.6))
            if f_src % 9 == 0:                                       # 舞う白い花びら
                fx.add(fx5.Particles([(rng.uniform(0, SW), -4, rng.uniform(0.2, 0.6), rng.uniform(0.25, 0.5), 400,
                                       PETAL, 1)], drag=1.0, front=False))
            fx.update()

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip[0], bx)
        k_ = 0.25 if t < 0.5 else 0.12
        camx += (tx_ - camx) * k_
        camy += (ty_ - camy) * k_
        z = max(1.0, zoom.step(tz_ + (0.05 if stop_left > 0 else 0.0)) + zpunch)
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

        for f0, tt, hold in titles:
            if f_src >= f0 and tt not in t_start:
                t_start[tt] = n_out
        if only is None or n_out in only or f_src in only:
            # 空：天雷一閃の前に暗くなり、雷で白く光る
            dark = 0.0
            if RAISE <= t < 10.6:
                dark = min(1.0, (t - RAISE) / 0.3) * (1 - max(0.0, (t - 10.3) / 0.3))
            flash = 0.0
            for tb, s_ in ((BOLT_IN, 0.6), (SKYBOLT, 1.0), (DASH2[1], 0.9), (TENRAI, 1.0), (PILLARS[-1], 0.5)):
                if tb <= t < tb + 0.2:
                    flash = max(flash, s_ * (1 - (t - tb) / 0.2))
            bgf = bg
            if dark > 0 or flash > 0:
                a = np.asarray(bg).astype(np.float32)
                a[..., :3] *= (1 - 0.55 * dark)
                a[..., :3] += (np.array([150, 170, 255]) - a[..., :3]) * (0.5 * flash)
                bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            bim, (bax, bay) = bot.sprite(bP)
            st.alpha_composite(bim, (int(round(bx - bax)), int(round(GROUND + by - bay - 2 + bot.lying_offset(bP)))))
            n_marks = marks(t)
            if n_marks:
                draw_marks(ImageDraw.Draw(st), int(bx), int(GROUND + by - 72), n_marks, t)
            if not hidden(t):
                if hist and hist[-1][2] > 2.2 and not stopped:          # 青い残像
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist) > j:
                            gim, gxy, _ = hist[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, BLUE[1], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = im
                if (SKYBOLT <= t < DASH2[0] and (n_out // 3) % 4 == 0) or (BOLT_IN <= t < BOLT_IN + 0.08):
                    body = Image.blend(im, silhouette(im, (210, 230, 255, 255)), 0.6)   # 雷をまとって明滅
                st.alpha_composite(body, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bgf, st)
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            if new_hit is not None and new_hit[0] >= 2:                 # 大きな当たり：白く光る 1 コマ
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (235, 242, 255, 255)), 0.55)
            # 名前の板（登場の間）
            if 0.25 <= t < 1.40:
                u = min(1.0, (t - 0.25) / 0.2)
                ox = int(-plate.width + (plate.width + 50) * (1 - (1 - u) ** 3))
                pl = plate if t < 1.2 else plate.copy()
                if t >= 1.2:
                    pl.putalpha(Image.fromarray((np.asarray(plate.getchannel("A")) * (1 - (t - 1.2) / 0.2)).astype(np.uint8)))
                frame.alpha_composite(pl, (ox, OUT_H - plate.height - 50))
            for f0, tt, hold in titles:
                if tt in t_start:
                    tt.draw(frame, n_out - t_start[tt], hold, side=-1, y=150, margin=40)
            if cut_left > 0:
                frame.alpha_composite(cut.frame(CUT_N - cut_left))
            fade = max(0.0, min(1.0, (t - (END - 0.5)) / 0.5)) + max(0.0, 1 - t / 0.25)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            write(frame if only is not None else frame.convert("RGB").tobytes(), f_src if cut_left == 0 else f_src + 0.5)
        track.append((f_src, hip[0], cx_, vw))
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track, events


def cues(has_cut):
    C = []
    add = lambda t, name, s=1.0, end=None: C.append((t, name, s, end))
    add(0.05, "r.ult.charge", 0.25, 0.95)
    add(BOLT_IN, "r.laser.impact", 1.0)
    add(BOLT_IN, "k.barrier.break", 0.5)
    add(DASH1[0], "r.windstep", 1.2)
    add(DASH1[0], "k.dash", 0.9)
    add(DASH1[1] - 0.03, "k.slash.swing", 1.0)
    add(DASH1[1], "k.slash.hit", 1.0)
    add(DASH1[1], "k.barrier.break", 0.4)
    for a, b in BLINK:
        add(a, "r.vanish", 0.9)
        add(b, "r.laser.impact", 0.45)
    add(BLINK[0][1], "k.slash.swing", 1.0)
    add(BLINK[0][1] + 0.02, "k.slash.hit", 1.0)
    for th, kind in COMBO:
        add(th - 0.04, "k.slash.swing", 1.0)
        add(th, "k.slash.heavy" if kind == "thrust" else "k.slash.hit", 1.1 if kind == "thrust" else 0.9)
        add(th, "k.barrier.break", 0.35)
    add(COMBO[3][0], "r.laser.impact", 0.8)
    add(STAB, "c.land", 1.0)
    add(STAB, "k.barrier.break", 0.6)
    add(STAB + 0.14, "r.circle.spin", 0.9, 7.40)
    for tp in PILLARS:
        add(tp, "r.laser.impact", 0.8 if tp != PILLARS[-1] else 1.2)
    add(RAISE, "r.laser.charge", 0.8, SKYBOLT)
    add(RAISE + 0.1, "r.ult.riser", 0.8)
    add(SKYBOLT, "r.final", 0.8)
    add(SKYBOLT, "r.laser.impact", 1.2)
    add(SKYBOLT + 0.05, "r.ult.charge", 0.5, DASH2[0])
    add(DASH2[0], "r.windstep", 1.4)
    add(DASH2[0], "k.dash", 1.0)
    add(DASH2[1], "k.slash.heavy", 1.3)
    add(DASH2[1], "r.final", 0.8)
    add(FLY[0] + (FLY[1] - FLY[0]) * 0.74, "c.bodyfall", 0.9)
    add(FLY[1], "c.land", 0.8)
    add(SHEATHE, "hit.light", 0.6)
    add(TENRAI, "r.laser.impact", 1.4)
    add(TENRAI, "r.final", 0.9)
    add(12.70, "c.land", 0.5)
    add(ZAP - 0.02, "k.barrier.break", 0.6)
    add(ZAP, "hit.light", 0.6)
    add(ZAP + 0.2, "c.bodyfall", 0.6)
    return C


def make_audio(track, n, wav, events):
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
    for t, name, s, end in cues(bool(events)):
        i = of(t)
        mix.play(name, i / FPS, pan(t), s, (of(end) - i) / FPS if end else None)
    for kind, ic in events:                               # カットイン
        mix.play("ui.seam", ic / FPS, 0.0, 1.0)
        mix.play("ui.whoosh", (ic + 2) / FPS, 0.0, 0.9)
        mix.play("ui.name", (ic + 12) / FPS, 0.0, 1.0)
    return mix.render(wav, n / FPS)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        ts = [0.6, 1.02, 1.30, 1.60, 1.78, 2.80, 3.00, 4.00, 4.45, 4.85, 6.3, 6.75, 6.97, 8.55, 9.30, 9.7, 10.2, 10.9,
              11.6, 12.4, 13.0, 13.6]
        got = {}
        build(lambda f_, k: got.setdefault(k, f_), only={fr(t) for t in ts})
        keys_ = sorted(k for k in got if isinstance(k, int))
        cols = 4
        sheet = Image.new("RGB", (480 * cols, 290 * ((len(keys_) + cols - 1) // cols)))
        d = ImageDraw.Draw(sheet)
        for j, k in enumerate(keys_):
            sheet.paste(got[k].resize((480, 270)).convert("RGB"), ((j % cols) * 480, (j // cols) * 290 + 20))
            d.text(((j % cols) * 480 + 4, (j // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        sheet.save(os.path.join(out, "yuto_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_yuto_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, events = build(lambda b, f: ff.stdin.write(b))
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "yuto_showcase_sfx.wav")
    print("音：", make_audio(track, n, wav, events))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "yuto_showcase.mp4")], check=True)


if __name__ == "__main__":
    main()
