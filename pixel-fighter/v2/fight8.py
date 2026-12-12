# -*- coding: utf-8 -*-
"""第8戦：天ヶ瀬 夕斗（あまがせ ゆうと）vs 鳴海 しずく（なるみ しずく）— 60fps・横 1920×1080・効果音つき。

  python3 fight8.py                 → out/fight8.mp4 と縦長版 out/fight8_vertical.mp4
  python3 fight8.py --sheet [時刻…] → out/fight8_sheet.png（確認用のコマ一覧）

左：夕斗（雷・刀。雷閃＝稲妻になって踏み込む斬撃、瞬雷＝瞬間移動、雷連斬、雷鳴の陣、必殺 天雷一閃）。
右：しずく（音・振動。音壁、響刃、響刃・三連、共鳴状態、必殺 共鳴崩）。互角の打ち合いの末、しずくが勝つ。

  0.0–2.6    VS → FIGHT（雷雲の夜の舞台）
  2.8–3.4    夕斗「雷閃」→ しずく「音壁」が受け止める（刃が弾かれて夕斗が下がる）
  3.5–4.6    しずく「響刃」→ 夕斗「瞬雷」で消えてかわし、目の前に現れて「雷連斬」3 連撃
  4.7–5.6    しずく「響刃・三連」で押し返す → 夕斗は左へ吹き飛ぶ
  6.2–7.6    夕斗「雷鳴の陣」：床を雷が走り、しずくの足もとに陣 → 雷の柱 → しずくは右へ吹き飛ぶ（互角）
  8.4–9.3    しずくが立ち上がり「共鳴状態」。夕斗は刀を掲げ、空が暗くなる
  9.4–10.9   夕斗の必殺カットイン「天雷一閃」→ 天の雷を刀に受けて一閃 → しずくの「音壁」と激突（時が止まる）
             → 雷が波紋に散らされ、夕斗が弾かれる
  10.9–      しずくの必殺カットイン「共鳴崩」→ 波紋が夕斗を包んで共振 → 床に亀裂、破片が浮く → 決着・勝者 しずく
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import hud
import motion
import shizuku
import speedfx
import stage
import ui_kit
import vs_intro
import yuto
import vibe_fx as vb
from cutin import CutIn, N as CUT_N
from fxconf import FX
from motion import Strike
from sound_title import SoundTitle
from thunder_title import ThunderTitle
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, silhouette, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, WINDUP, CHARGE_UP, GUARD, HIT, SLIDE, CROUCH, PALM, PALM2, BLOWN, LIE, W, LIE_Y
from fight4 import KNEEL
from fight5 import ksample, draw_char, LEGS, CX, fr
from legs import LegSolver
from yuto_showcase import (thunder_stage, Bolt, Crackle, GroundRune, Pillar, sparks, BLUE, CORE, GOLD, PETAL,
                           Y_KAMAE, Y_PRE, Y_SLASH, Y_UPCH, Y_UP, Y_HIGH, Y_KESA, Y_LOW, Y_RUN, Y_STAB, Y_FIN)

HERE = os.path.dirname(os.path.abspath(__file__))
SKY = (150, 196, 250)
CORAL = (246, 150, 168)
GOLDC = (255, 214, 110)
YBLUE = (84, 140, 255)

# 共鳴状態の顔（瞳が白く光る）
_n = shizuku.HEADS["normal"].strip("\n").split("\n")
_n[11] = "SLSSLL" + _n[11][6:]
_n[10] = "NNSSNN" + _n[10][6:]
shizuku.HEADS["reso"] = "\n" + "\n".join(_n) + "\n"
shizuku.PAL.setdefault("L", (255, 255, 255))

INTRO_END = vs_intro.N / FPS

# ------------------------------------------------------------------ 時刻
WALL1 = (2.82, 3.40)                     # 音壁（雷閃を受ける）
DASH1 = (2.90, 2.98)                     # 雷閃：消える → 斬る（音壁に当たる）
BLADE1 = (3.58, 3.84)                    # 響刃：放つ → 夕斗のいた所に着く
BLINK = (3.72, 3.80)                     # 瞬雷：消える → しずくの目の前に現れる
COMBO = [(3.98, "flat"), (4.22, "up"), (4.48, "kesa")]
BLADES = [(4.86, 5.04, 0.85), (5.02, 5.20, 1.2), (5.18, 5.38, 1.9)]   # 響刃・三連（3 発目をいちばん大きく）
STAB = 6.52
RUNE = 6.66
PILLARS = [6.92, 7.06, 7.20, 7.38]
AWAKE = 8.90                              # 共鳴状態
RAISE = 9.05
CUT_Y = 9.40                              # 夕斗のカットイン
SKYBOLT = 9.55
WALL2 = 10.00
DASH2 = (10.24, 10.32)                    # 天雷一閃：消える → 音壁に激突
CLASH_STOP = 28                           # 激突で時が止まるフレーム数
RECOIL = 10.40
CUT_S = 10.86                             # しずくのカットイン
COL = dict(start=10.95, crack=11.45, final=11.95)
END_CLOCK = 15.2

CALLOUTS = [(2.76, "雷術", "雷閃", -1, "y"), (2.80, "音術", "音壁", 1, "s"), (3.50, "音術", "響刃", 1, "s"),
            (3.66, "雷術", "瞬雷", -1, "y"), (3.92, "雷術", "雷連斬", -1, "y"), (4.74, "音術", "響刃・三連", 1, "s"),
            (6.30, "雷術", "雷鳴の陣", -1, "y"), (AWAKE + 0.05, "覚醒", "共鳴状態", 1, "s")]
HOLD = {"雷連斬": 40, "共鳴状態": 60, "響刃・三連": 44, "雷鳴の陣": 70}
CUTS = [(CUT_Y, "yuto", "天雷一閃", YBLUE, -1), (CUT_S, "shizuku", "共鳴崩", SKY, 1)]

# ------------------------------------------------------------------ ポーズ
Y_HIT = W(HIT, skid=True, sw=200)
Y_SLIDE = W(SLIDE, skid=True, sw=200)
Y_SKID = W(CROUCH, lean=22, skid=True, sw=150)
S_HIT = W(HIT, skid=True)
S_SLIDE = W(SLIDE, skid=True)
S_SKID = W(CROUCH, lean=22, skid=True)
PY = dict(blown=W(BLOWN, sw=230), slide=Y_SLIDE, skid=Y_SKID, stand=Y_KAMAE)
PS = dict(blown=BLOWN, slide=S_SLIDE, skid=S_SKID, stand=STANCE)
S_WALL = W(PALM, face="normal")
S_RESO = W(STANCE, face="reso")


def knock(add, t0, x0, d, P, h=22, end=None):
    """吹き飛ぶ：低い放物線 → 床で跳ねる → もう一度跳ねる → 床を削って滑り止まる"""
    add(t0 + 0.16, P["blown"], (x0 + 0.40 * d, -h), ease="out2")
    add(t0 + 0.30, W(P["blown"], lean=-14), (x0 + 0.66 * d, -h * 0.5))
    add(t0 + 0.38, P["slide"], (x0 + 0.76 * d, 0), ease="in2")
    add(t0 + 0.48, P["blown"], (x0 + 0.86 * d, -h * 0.3), ease="out2")
    add(t0 + 0.56, P["slide"], (x0 + 0.93 * d, 0), ease="in2")
    add(t0 + 0.86, P["skid"], (x0 + d, 0), ease="out")
    add(t0 + 1.12, end or P["stand"], (x0 + d, 0), ease="out")


def y_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_KAMAE, (-56, 0))
    add(2.60, Y_KAMAE, (-56, 0))
    add(DASH1[0] - 0.08, Y_LOW, (-54, 0), ease="out")                  # 雷閃
    add(DASH1[0], Y_RUN, (-50, 0), ease="in")
    add(DASH1[1] - 0.01, Y_RUN, (20, 0), ease="lin")
    add(DASH1[1], Y_SLASH, (22, 0), ease="out2")
    add(DASH1[1] + 0.10, W(Y_SLASH, lean=-6, face="shout"), (18, 0), ease="out")   # 弾かれる
    add(3.30, Y_KAMAE, (-2, 0), ease="out")
    add(BLINK[0], Y_KAMAE, (-2, 0))                                     # 瞬雷：響刃をかわして目の前へ
    add(BLINK[1] - 0.01, Y_KAMAE, (-2, 0))
    add(BLINK[1], Y_PRE, (24, 0), ease="lin")
    add(COMBO[0][0], Y_SLASH, (26, 0), ease="in")                      # 雷連斬
    add(4.10, Y_UPCH, (26, 0), ease="out")
    add(COMBO[1][0], Y_UP, (28, 0), ease="in")
    add(4.34, Y_HIGH, (28, 0), ease="out")
    add(COMBO[2][0], Y_KESA, (30, 0), ease="in")
    add(4.66, W(Y_KESA, lean=10), (30, 0))
    add(4.80, Y_KAMAE, (28, 0), ease="out")
    for j, (_, th, _) in enumerate(BLADES):                            # 響刃・三連を受ける
        if j < 2:
            add(th, W(Y_HIT, face="shout"), (28 - 3 * j, 0), ease="in")
            add(th + 0.10, W(GUARD, lean=-12, sw=120), (27 - 3 * j, 0), ease="out")
    add(BLADES[2][1], W(Y_HIT, face="shout"), (22, 0), ease="in")
    knock(add, BLADES[2][1], 22, -84, PY, h=24)
    add(6.20, W(Y_KAMAE, face="shout"), (-62, 0))
    add(6.32, Y_HIGH, (-62, 0), ease="out")                             # 雷鳴の陣
    add(STAB, Y_STAB, (-60, 0), ease="in")
    add(7.60, Y_STAB, (-60, 0))
    add(7.95, Y_KAMAE, (-62, 0), ease="out")
    add(RAISE - 0.05, Y_KAMAE, (-62, 0))
    add(RAISE + 0.25, Y_HIGH, (-62, 0), ease="out")                    # 天雷一閃
    add(DASH2[0] - 0.12, Y_HIGH, (-62, 0))
    add(DASH2[0], Y_LOW, (-60, 0), ease="out")
    add(DASH2[1] - 0.01, Y_RUN, (52, 0), ease="lin")
    add(DASH2[1], W(Y_SLASH, lean=18, face="shout"), (54, 0), ease="out2")   # 音壁に激突
    add(RECOIL, W(Y_SLASH, lean=18, face="shout"), (54, 0))
    add(RECOIL + 0.16, W(Y_HIT, face="shout"), (36, -6), ease="out2")       # 弾かれる
    add(RECOIL + 0.30, Y_SKID, (28, 0), ease="in2")
    add(COL["start"], W(Y_HIT, face="shout"), (26, -4), ease="out")      # 共鳴崩：波紋に捕まって浮く
    add(COL["final"] - 0.02, W(Y_HIT, face="closed", lean=-22), (28, -10))
    add(COL["final"], W(Y_HIT, face="shout"), (28, -10), ease="in")
    add(COL["final"] + 0.14, PY["blown"], (8, -30), rot=40, ease="out2")
    add(COL["final"] + 0.30, W(PY["blown"], lean=-14), (-30, -16), rot=80)
    add(COL["final"] + 0.40, W(LIE, sw=200), (-52, LIE_Y), rot=90, squash=0.25, ease="in2")
    add(COL["final"] + 0.52, W(LIE, f_up=220, f_low=240, sw=200), (-58, LIE_Y - 5), rot=92, squash=-0.08, ease="out2")
    add(COL["final"] + 0.64, W(LIE, sw=200), (-62, LIE_Y), rot=90, squash=0.1, ease="in2")
    add(END_CLOCK + 1, W(LIE, sw=200), (-64, LIE_Y), rot=90)
    return k


def s_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (52, 0))
    add(2.60, STANCE, (52, 0))
    add(WALL1[0], S_WALL, (52, 0), ease="out")                          # 音壁
    add(DASH1[1], W(S_WALL, lean=4), (55, 0), ease="out")
    add(3.30, STANCE, (54, 0), ease="out")
    add(BLADE1[0] - 0.12, WINDUP, (54, 0), ease="out")                   # 響刃
    add(BLADE1[0], PALM, (52, 0), ease="in")
    add(BLINK[1] + 0.02, W(GUARD, face="shout"), (54, 0), ease="out")    # 目の前に現れた
    for j, (th, _) in enumerate(COMBO):                                  # 雷連斬を受ける
        add(th, W(S_HIT, face="shout"), (56 + 4 * j, 0), ease="in")
        add(th + 0.12, W(GUARD, lean=-10), (57 + 4 * j, 0), ease="out")
    for j, (tb, _, _) in enumerate(BLADES):                              # 響刃・三連で押し返す
        add(tb - 0.10, WINDUP, (66 - j, 0), ease="out")
        add(tb, PALM if j != 1 else PALM2, (64 - 2 * j, 0), ease="in")
    add(5.70, STANCE, (60, 0), ease="out")
    add(6.40, W(GUARD, face="shout"), (60, 0), ease="out")               # 足もとに陣
    for tp in PILLARS[:-1]:
        add(tp, W(S_HIT, face="shout"), (60, 0), ease="in")
        add(tp + 0.08, W(GUARD, lean=-12), (60, 0), ease="out")
    add(PILLARS[-1], W(S_HIT, face="shout"), (60, 0), ease="in")
    knock(add, PILLARS[-1], 60, 34, PS, h=20, end=W(KNEEL, lean=10))
    add(8.60, W(KNEEL, lean=10), (94, 0))
    add(AWAKE - 0.20, W(CROUCH, face="reso"), (92, 0), ease="io")         # 共鳴状態
    add(AWAKE, W(CHARGE_UP, face="reso"), (90, 0), ease="out")
    add(9.30, W(CHARGE_UP, face="reso"), (90, 0))
    add(9.55, S_RESO, (88, 0), ease="out")
    add(WALL2 - 0.04, W(PALM, face="reso"), (86, 0), ease="out")        # 音壁（天雷一閃を受ける）
    add(DASH2[1], W(PALM, face="reso", lean=6), (88, 0), ease="out")
    add(RECOIL + 0.2, W(PALM, face="reso"), (86, 0), ease="out")
    add(CUT_S, W(PALM, face="reso"), (82, 0), ease="out")                # 共鳴崩
    add(COL["final"] - 0.10, W(PALM2, face="reso"), (80, 0), ease="out")
    add(COL["final"], W(PALM, face="reso", lean=18), (78, 0), ease="in")
    add(12.60, S_RESO, (80, 0), ease="out")
    add(13.20, W(STANCE, face="closed"), (80, 0), ease="out")
    add(END_CLOCK + 1, W(STANCE, face="closed"), (80, 0))
    return k


def y_hidden(t):
    return any(a <= t < b for a, b in (DASH1, BLINK, DASH2))


# (時刻, 当たる側, 種類, 光の強さ, ヒットストップ, 揺れ)
HITS = [(DASH1[1], "s", "block", 1, 4, 1)] + \
       [(th, "s", "slash", 1, 3, 1) for th, _ in COMBO[:2]] + [(COMBO[2][0], "s", "slash2", 2, 5, 2)] + \
       [(th, "y", "blade" if j < 2 else "blade3", 1 if j < 2 else 2, 3 if j < 2 else 6, 1 if j < 2 else 2)
        for j, (_, th, _) in enumerate(BLADES)] + \
       [(tp, "s", "pillar" if j < 3 else "pillar2", 1 if j < 3 else 2, 2 if j < 3 else 6, 1 if j < 3 else 2)
        for j, tp in enumerate(PILLARS)] + \
       [(RECOIL, "y", "recoil", 2, 4, 2), (COL["crack"], "y", "crack", 1, 3, 1), (COL["final"], "y", "final", 3, 11, 3)]
HP_DMG = {"block": 0.0, "slash": 0.07, "slash2": 0.1, "blade": 0.12, "blade3": 0.2, "pillar": 0.03, "pillar2": 0.16,
          "recoil": 0.06, "crack": 0.08, "final": 1.0}
HP0 = {"y": 1.0, "s": 1.0}
REACTS = {"y": [], "s": []}
for _t, _w, _k, _fl, _st, _amp in HITS:
    REACTS[_w].append((_t, {"block": 0.3, "pillar": 0.4}.get(_k, 0.55 * _amp)))
STRIKES = {"y": [Strike(DASH1[1], "punch", 1.1, 0.08)] + [Strike(th, "punch", 1.0, 0.07) for th, _ in COMBO] +
                [Strike(STAB, "cast2", 1.0, 0.10), Strike(DASH2[1], "punch", 1.3, 0.10)],
           "s": [Strike(BLADE1[0], "throw", 1.1, 0.10)] + [Strike(tb, "throw", 1.1, 0.10) for tb, _, _ in BLADES] +
                [Strike(COL["final"], "punch", 1.3, 0.10)]}
HUD_ = hud.HUD(dict(name="天ヶ瀬 夕斗", mod=yuto, color=YBLUE, flip=True,
                    art=Image.open(os.path.join(HERE, "ref", "yuto_vs_art.png")), face=(390, 280, 330)),
               dict(name="鳴海 しずく", mod=shizuku, color=SKY,
                    art=Image.open(os.path.join(HERE, "ref", "shizuku_vs_art.png")), face=(535, 320, 300)))


# ================================================================== エフェクト
class Collapse(fx5.Effect):
    """共鳴崩：相手を中心に巨大な波紋が寄せては返して共振し、ひびが走る"""

    def __init__(self, at, frames, crack_at, rng):
        self.at, self.n, self.crack_at, self.rng = at, frames, crack_at, rng
        self.cracks = []

    def update(self):
        self.t += 1
        if self.t >= self.crack_at and self.t % 4 == 0 and len(self.cracks) < 9:
            x, y = self.at()
            an = self.rng.uniform(0, math.tau)
            pts = [(x, y)]
            for k in range(5):
                an += self.rng.uniform(-0.6, 0.6)
                ln = self.rng.uniform(4, 9)
                pts.append((pts[-1][0] + math.cos(an) * ln, pts[-1][1] + math.sin(an) * ln))
            self.cracks.append(pts)
        self.dead = self.t >= self.n

    def draw(self, L):
        x, y = self.at()
        u = self.t / self.n
        for k in range(6):                                       # 外から内へ寄せる輪
            ph = (self.t * 1.6 + k * 14) % 84
            r = 84 - ph
            a = 200 * min(1.0, ph / 10) * min(1.0, self.t / 10)
            vb.ring_px(L.front, x, y, r, 0.8, [vb.WHITE, vb.PALE, vb.SKYB][k % 3], a, dotted=1 if k % 3 == 2 else 0)
        sh = 1 + 2 * u
        for pts in self.cracks:
            jit = [(px + self.rng.uniform(-0.4, 0.4) * sh, py) for px, py in pts]
            L.front.line(jit, fill=fx5.rgba((255, 255, 255), 255), width=1)
            L.glows.append((jit[-1][0], jit[-1][1], 6, 0.3))
        L.glows.append((x, y, 30 + 30 * u, 0.25 + 0.4 * u))


class Scrape(fx5.Effect):
    def __init__(self, x0, x1, y, life=150):
        self.x0, self.x1, self.y, self.life = x0, x1, y, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 50)
        L.back.line([(self.x0, self.y), (self.x1, self.y)], fill=fx5.rgba((120, 116, 130), 200 * f), width=1)


class ClashSpark(fx5.Effect):
    """激突：刃と音壁の接点で、稲妻と波紋が交互にせめぎ合う（時が止まっている間も描く）"""

    def __init__(self, x, y, frames, rng):
        self.x, self.y, self.n, self.rng = x, y, frames, rng
        self.k = 0

    def tick(self):
        self.k += 1

    def update(self):
        self.t += 1
        self.dead = self.t >= self.n

    def draw(self, L):
        k = self.k + self.t
        rng = np.random.default_rng(900 + k // 2)
        for j in range(4):                                       # 接点から放たれる短い稲妻（左側＝夕斗の雷）
            an = math.pi + rng.uniform(-1.3, 1.3)
            ln = rng.uniform(10, 26)
            p1 = (self.x + math.cos(an) * ln, self.y + math.sin(an) * ln)
            from yuto_showcase import zigzag
            pts = zigzag(rng, self.x, self.y, *p1, step=3, jit=2)
            L.front.line(pts, fill=fx5.rgba(BLUE[2], 230), width=2)
            L.front.line(pts, fill=fx5.rgba(CORE, 255), width=1)
        for j in range(3):                                       # 右側へは音の波紋が押し返す
            r = ((k * 2 + j * 7) % 21) + 3
            vb.ring_px(L.front, self.x + 2, self.y, r, 1.3, [vb.WHITE, vb.PALE, vb.SKYB][j], 230 * (1 - r / 24))
        L.glows.append((self.x, self.y, 22, 0.8))


def aura(im, n, power):
    """共鳴状態のオーラ（第7戦と同じ）"""
    pad = 10
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = (np.asarray(im)[..., 3] > 0) * 255
    m = Image.fromarray(a)
    outer = np.asarray(m.filter(ImageFilter.MaxFilter(7))) > 0
    inner = np.asarray(m.filter(ImageFilter.MaxFilter(3))) > 0
    H, Wd = outer.shape
    out = np.zeros((H, Wd, 4), np.uint8)
    xs = np.arange(Wd)
    lift = (2.5 + 2.5 * np.sin(xs * 0.9 + n * 0.45) + 2 * np.sin(xs * 0.37 - n * 0.3)).clip(0, None) * power
    tongue = outer.copy()
    for x in range(Wd):
        col = outer[:, x]
        if col.any():
            top = int(np.argmax(col))
            tongue[max(0, top - int(lift[x])):top, x] = True
    flick = 0.75 + 0.25 * math.sin(n * 0.6)
    body = tongue & ~inner
    out[body] = SKY + (max(0, min(255, int(150 * power * flick))),)
    tips = tongue & ~outer
    out[tips] = CORAL + (max(0, min(255, int(170 * power * flick))),)
    rim = inner & ~(np.asarray(m) > 0)
    out[rim] = (255, 255, 255, max(0, min(255, int(200 * power))))
    rng = np.random.default_rng(n)
    ys_, xs_ = np.nonzero(body)
    if len(xs_):
        for i in rng.choice(len(xs_), size=min(6, len(xs_)), replace=False):
            out[ys_[i], xs_[i]] = GOLDC + (255,)
    return Image.fromarray(out, "RGBA"), pad


def make_intro():
    ref = os.path.join(HERE, "ref")
    yu = ImageOps.mirror(Image.open(os.path.join(ref, "yuto_vs_art.png")).convert("RGB"))   # 左に立つので右を向かせる
    sz = Image.open(os.path.join(ref, "shizuku_vs_art.png")).convert("RGB")
    sz = sz.crop((79, 0, 79 + 720, 696))
    yu = yu.crop((1254 - 390 - 430, 0, 1254 - 390 - 430 + 860, 830))
    return vs_intro.VSIntro(yu, "天ヶ瀬 夕斗", YBLUE, sz, "鳴海 しずく", SKY, left_focus=(0.5, 0.5), right_focus=(0.5, 0.5),
                            plates=(ui_kit.name_plate("yuto", "天ヶ瀬 夕斗", -1), ui_kit.name_plate("shizuku", "鳴海 しずく", 1)),
                            vs_img=ui_kit.vs_text())


FINISH = None


def overlay(frame, t, t_ko):
    global FINISH
    if INTRO_END - 0.05 <= t < INTRO_END + 0.55:
        ui_kit.fight_card(frame, t - (INTRO_END - 0.05))
    if t >= t_ko:
        if FINISH is None:
            FINISH = ui_kit.Finish("shizuku", "鳴海 しずく")
        FINISH.draw(frame, t - t_ko)


# ================================================================== 組み立て
def build(write, only=None):
    yk, sk = y_keys(), s_keys()
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    intro = make_intro()
    bg = thunder_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(88)
    fx = fx5.FXSet()
    vb.reset()
    solvers = {"y": LegSolver(LEGS, True), "s": LegSolver(LEGS, False)}
    springs = {c: (Spring(0.12, 0.10), Spring(0.09, 0.09)) for c in "ys"}
    prev_lean = {"y": None, "s": None}
    prev = {"y": None, "s": None}
    hist = {"y": [], "s": []}
    zoom = Spring(0.10, 0.30, 1.2)
    hp, lag = dict(HP0), dict(HP0)
    lag_wait = {"y": 0, "s": 0}
    flash = {"y": 0, "s": 0}
    kb_w, kb_amp = None, 0
    hshake = None
    shake_left = shake_amp = sh_i = 0
    invert = False
    zpunch = 0.0
    shocks = []
    impact_now = None
    camx, camy = float(CX), float(GROUND - 52)
    live, obj = {}, {}
    t_final_out = None
    track, events = [], []
    f_src, stop_left, n_out = 0, 0, 0
    cut_ims = {fr(tc): CutIn(nm, "必殺", ti, col, side=sd) for tc, nm, ti, col, sd in CUTS}
    cut, cut_left = None, 0
    plates_ = {}
    total_src = fr(END_CLOCK)
    clash = None
    clash_done = False

    while f_src <= total_src:
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if FX["hitstop"] else 0
            kb_w, kb_amp = new_hit[0], new_hit[4]
            zoom.v += 0.010 * kb_amp
            if new_hit[2] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[2])
            hd_ = math.pi if kb_w == "y" else 0.0
            A_ = 1.0 + 1.2 * kb_amp
            hshake = [math.cos(hd_) * A_, 0.4 * A_, 0, int(6 + 4 * kb_amp)]
            invert = new_hit[2] >= 3
        if f_src == fr(DASH2[1]) and not clash_done and stop_left == 0:       # 激突：時が止まる
            stop_left, clash_done = CLASH_STOP, True
        if f_src in cut_ims and cut_left == 0 and stop_left == 0:
            cut, cut_left = cut_ims.pop(f_src), CUT_N
            events.append(("cut", n_out))
        stopped = stop_left > 0 or cut_left > 0
        reso = t >= AWAKE - 0.05

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("y", yk, yuto, True), ("s", sk, shizuku, False)):
            p, pos, rot, sq = ksample(ks, t)
            rot = (rot + 180) % 360 - 180
            p = dict(p)
            sw_ = p.get("sw")
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, []), LEGS)
            if sw_ is not None:
                p["sw"] = sw_
            p = solvers[c].step(p, pos, rot, stopped)
            for ev in solvers[c].events:
                events.append((n_out, c, ev, 0))
                if ev == "land":
                    fx.add(fx5.Particles(fx5.burst(rng, CX + pos[0], GROUND - 1, 12, 1.5, [(160, 150, 170), (128, 120, 140)],
                                                   (14, 26), dir=-math.pi / 2, spread=1.4, up=0.2), grav=0.02, front=False))
            solvers[c].events.clear()
            dl = p["lean"] - prev_lean[c] if prev_lean[c] is not None and not stopped else 0.0
            prev_lean[c] = p["lean"]
            if stop_left > 0 and c == kb_w:
                pos = (pos[0] + (1 if n_out % 2 else -1) * min(2, kb_amp), pos[1])
            if c == "y" and COL["start"] <= t < COL["final"]:                    # 共振で震える
                pos = (pos[0] + (1 if n_out % 2 else -1) * (0.6 + 1.4 * (t - COL["start"])), pos[1])
            hip_w = (pos[0] + (-1 if flipped else 1) * p["hip"][0], pos[1] + p["hip"][1])
            vx = vy = 0.0
            if prev[c] is not None and not stopped:
                vx, vy = hip_w[0] - prev[c][0], hip_w[1] - prev[c][1]
            prev[c] = hip_w
            fwd = vx if flipped else -vx
            hsp, csp = springs[c]
            if not stopped:
                hsp.step(max(-4, min(9, fwd * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
                csp.step(max(-3, min(9, fwd * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
            storm = 2.5 + math.sin(n_out * 0.4) if (c == "y" and SKYBOLT <= t < DASH2[0]) else 0
            p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + (0 if c == "y" else 2)) + storm
            if c == "s" and reso:
                p["hair"] += 3.5 + 1.2 * math.sin(n_out * 0.22)
            p["cape"] = csp.x + storm * 0.8
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, 1 + sq * 0.6, 1 - sq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-6:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, rot=rot, spd=spd, pos=pos, p=p, vx=vx)
            live[c + "hand"], live[c + "chest"], live[c + "hip"] = hand, chest, hip
        yh, shp = S["y"]["hip"], S["s"]["hip"]
        yc, sc = S["y"]["chest"], S["s"]["chest"]

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.03, hp[who] - HP_DMG.get(kind, 0.05))
            lag_wait[who] = 24
            at = S[who]["chest"]
            front = 1 if who == "y" else -1
            hit_pt = (at[0] + front * 5, at[1] - 1)
            hdir = math.pi if who == "y" else 0.0
            if kind == "block":
                w_ = obj.get("wall")
                if w_ is not None:
                    w_.block(w_.x - w_.rx, S["y"]["hand"][1])
                    fx.add(sparks(rng, w_.x - w_.rx, S["y"]["hand"][1], 24, 3.4, dir=math.pi, spread=1.0))
            elif who == "s":                                   # 夕斗の雷が当たった
                big = fl >= 2
                fx.add(sparks(rng, *hit_pt, 40 if big else 22, 4.4 if big else 3.4, dir=0.1, spread=1.3))
                fx.add(Crackle(lambda: live["schest"], 24 if big else 14, r=10, n=2, seed=f_src, h=12))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.6, YBLUE])
            else:                                              # しずくの音が当たった
                big = fl >= 2
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 30 if big else 14, 3.8 if big else 2.6,
                                               [vb.WHITE, vb.PALE, vb.SKYB], (10, 24), dir=hdir, spread=1.1), grav=0.03))
                if kind not in ("blade", "blade3"):
                    fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 30 if big else 20, life=16, sq=1.1, rings=2 + big, warp=1.0 + big))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.7, SKY])
                if kind == "final":
                    for j in range(3):
                        fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 70 + 50 * j, life=20 + 6 * j, sq=0.85, rings=3, lag=3,
                                         warp=1.4 - 0.5 * j, delay=4 * j, bold=True))
                    if "lev" in obj:
                        obj.pop("lev").release()
                    fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 90, 5.5, [CORE, BLUE[3], vb.WHITE, vb.PALE, vb.SKYB],
                                                   (18, 40)), grav=0.05))
                    shake_left, shake_amp = 30, 3.5
                    t_final_out = n_out / FPS
            if kind in ("slash2", "pillar2", "blade3", "recoil", "final"):
                ag = "y" if who == "s" else "s"
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if kind != "block":
                flash[who] = 2 if fl > 1 else 1

        if not stopped:
            for c in "ys":                                     # 床を削る
                pc = S[c]
                if pc["p"].get("skid") and pc["pos"][1] > -0.5 and abs(pc["vx"]) > 0.5:
                    x = pc["hip"][0]
                    fx.add(Scrape(x - pc["vx"], x, GROUND + 1 + (f_src % 3)))
                    if f_src % 2 == 0:
                        fx.add(fx5.Particles(fx5.burst(rng, x, GROUND - 1, 3, 1.0 + abs(pc["vx"]) * 0.3,
                                                       [(160, 150, 170), (128, 120, 140)], (12, 22), dir=-math.pi / 2,
                                                       spread=1.2, up=0.2), grav=0.02, front=False))
            do_fx(f_src, t, fx, obj, live, rng, S)
            if f_src == fr(AWAKE):                                # 共鳴状態へ
                vb_c = sc
                for j in range(3):
                    fx.add(vb.Ripple(vb_c[0], vb_c[1], 50 + 30 * j, life=18 + 4 * j, sq=0.85, rings=2, warp=1.2, delay=3 * j))
                fx.add(fx5.Particles(fx5.burst(rng, *sc, 70, 4.5, [vb.PALE, vb.WHITE, SKY, CORAL, GOLDC],
                                               (20, 44), up=0.5), grav=-0.02))
                shocks.append([sc[0], sc[1], 0, 0.9, SKY])
                shake_left, shake_amp = 22, 2.4
                zpunch = max(zpunch, 0.16)
            if f_src == fr(SKYBOLT):
                shake_left, shake_amp = 22, 3.0
            if f_src == fr(COL["crack"]):
                shake_left, shake_amp = 14, 1.8
            if f_src == fr(RECOIL):
                shake_left, shake_amp = 18, 2.6
            if reso:                                              # 共鳴状態：立ちのぼる粒と足もとの脈動
                if f_src % 2 == 0:
                    x_ = shp[0] + rng.uniform(-10, 10)
                    fx.add(fx5.Particles([(x_, GROUND - rng.uniform(0, 40), rng.uniform(-0.2, 0.2), -rng.uniform(0.6, 1.4),
                                           int(rng.uniform(18, 34)), [SKY, vb.PALE, CORAL, GOLDC][int(rng.integers(4))],
                                           rng.uniform(1, 1.8))], drag=0.99))
                if (f_src - fr(AWAKE)) % 36 == 0:
                    fx.add(vb.Ripple(shp[0], GROUND - 1, 26, life=20, sq=0.25, rings=1, warp=0.0))
            if f_src % 9 == 0:                                    # 舞う白い花びら
                fx.add(fx5.Particles([(rng.uniform(0, SW), -4, rng.uniform(0.2, 0.6), rng.uniform(0.25, 0.5), 400,
                                       PETAL, 1)], drag=1.0, front=False))
            fx.update()
            vb.step_warps()
        elif clash is not None and stop_left > 0:
            clash.tick()                                          # 時が止まっている間も、接点だけはせめぎ合う
        # 激突（止まる最初のフレーム）
        if f_src == fr(DASH2[1]) and clash is None:
            w_ = obj.get("wall2")
            cx_c = (w_.x - w_.rx) if w_ is not None else sc[0] - 16
            clash = fx.add(ClashSpark(cx_c, S["y"]["hand"][1], 40, rng))
            obj["clash_pt"] = (cx_c, S["y"]["hand"][1])
            shake_left, shake_amp = CLASH_STOP + 6, 2.2
            zpunch = max(zpunch, 0.2)

        # ---- カメラ
        tx_ = (yh[0] + shp[0]) / 2
        ty_ = GROUND - 50
        dd = abs(shp[0] - yh[0])
        zt = max(1.0, min(1.6, 300 / (dd + 130)))
        if RAISE <= t < DASH2[0]:                                  # 刀を掲げる夕斗に寄る
            k_ = min(1.0, (t - RAISE) / 0.4)
            tx_ += (yh[0] + 20 - tx_) * k_ * 0.3
            zt += 0.10 * k_
        if DASH2[1] <= t < RECOIL + 0.3:                           # 激突に寄る
            tx_ = obj.get("clash_pt", (shp[0] - 16, 0))[0]
            zt = 1.9
        camx += (tx_ - camx) * 0.12
        camy += (ty_ - camy) * 0.15
        intro_z = max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0
        z = zoom.step(zt - 0.1 * intro_z + (0.07 if stopped else 0.0))
        z = max(1.0, z + zpunch)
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
        for c in "ys":
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12

        if only is None or f_src in only:
            # 空：天雷一閃の前に暗くなり、雷で白く光る
            dark = 0.0
            if RAISE <= t < RECOIL + 0.4:
                dark = min(1.0, (t - RAISE) / 0.3) * (1 - max(0.0, (t - RECOIL - 0.1) / 0.3))
            fl_ = 0.0
            for tb, s_ in ((SKYBOLT, 1.0), (DASH2[1], 0.9), (PILLARS[-1], 0.5), (DASH1[1], 0.4)):
                if tb <= t < tb + 0.2:
                    fl_ = max(fl_, s_ * (1 - (t - tb) / 0.2))
            bgf = bg
            if dark > 0 or fl_ > 0:
                a = np.asarray(bg).astype(np.float32)
                a[..., :3] *= (1 - 0.55 * dark)
                a[..., :3] += (np.array([150, 170, 255]) - a[..., :3]) * (0.5 * fl_)
                bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            for c in ("y", "s"):
                if c == "y" and y_hidden(t):
                    continue
                H_ = hist[c]
                if H_ and H_[-1][2] > 2.2 and not stopped:
                    col = BLUE[1] if c == "y" else SKY
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(H_) > j:
                            gim, gxy, _ = H_[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, col, 0.6, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                im, xy = S[c]["im"], S[c]["xy"]
                if c == "s" and reso:
                    pw = 1.0 + 0.5 * max(0.0, 1 - (t - AWAKE) / 0.4) if t >= AWAKE else 0.6
                    a_im, pad = aura(im, n_out, min(1.4, pw))
                    st.alpha_composite(a_im, (int(round(xy[0])) - pad, int(round(xy[1])) - pad))
                if c == "y" and SKYBOLT <= t < DASH2[0] and (n_out // 3) % 4 == 0:   # 雷をまとって明滅
                    im = Image.blend(im, silhouette(im, (210, 230, 255, 255)), 0.6)
                st.alpha_composite(im, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bgf, st)
            st = vb.apply_warps(st)
            if impact_now is not None:
                st = speedfx.impact_frame(st.size, impact_now[0], impact_now[1], impact_now[2], impact_now[3])
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            sc_ = OUT_W / vw
            to_scr = lambda q: ((q[0] - box[0]) * sc_, (q[1] - box[1]) * sc_)
            if impact_now is None:
                for gx, gy, rad, strength in L.glows:
                    if strength > 0.04 and rad > 0:
                        frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc_, (gy - box[1]) * sc_, rad * sc_,
                                                    min(0.5, strength * 0.5)))
            for sk_ in shocks:
                ux = sk_[2] / 14
                sx_, sy_ = to_scr((sk_[0], sk_[1]))
                rad = 60 + OUT_W * 1.1 * (1 - (1 - ux) ** 2.2)
                a_ = int(255 * sk_[3] * (1 - ux) ** 1.4)
                lay = Image.new("RGBA", frame.size)
                ImageDraw.Draw(lay).ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62],
                                            outline=tuple(sk_[4]) + (a_ // 2,), width=max(2, int(8 + 30 * sk_[3] * (1 - ux)) // 2))
                frame.alpha_composite(lay)
            if clash is not None and stop_left > 0 and cut_left == 0:     # 激突：画面の左右が雷の青と音の白に分かれる
                cxs = to_scr(obj["clash_pt"])[0]
                lay = Image.new("RGBA", frame.size)
                d_ = ImageDraw.Draw(lay)
                d_.rectangle([0, 0, cxs, OUT_H], fill=(40, 70, 200, 60))
                d_.rectangle([cxs, 0, OUT_W, OUT_H], fill=(230, 240, 255, 50))
                frame.alpha_composite(lay)
            if invert and impact_now is None:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            for t0, attr, name, side, who in CALLOUTS:
                key = (t0, name)
                if key not in plates_:
                    plates_[key] = (ThunderTitle(name, attr, q=4) if who == "y" else SoundTitle(name, attr, q=4))
                plates_[key].draw(frame, int(round((t - t0) * FPS)), HOLD.get(name, 48), side=side, y=178, margin=40)
            t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
            t_out = n_out / FPS
            hud_t0 = INTRO_END + 0.4
            HUD_.draw(frame, hp["y"], hp["s"], lag["y"], lag["s"], 99 - max(0.0, t_out - hud_t0),
                      alpha=max(0.0, min(1.0, (t_out - hud_t0) / 0.2)))
            if cut_left > 0:
                frame.alpha_composite(cut.frame(CUT_N - cut_left))
            if n_out < vs_intro.N:
                frame.alpha_composite(intro.frame(n_out))
            overlay(frame, t_out, t_ko)
            fade = max(0.0, min(1.0, (f_src - (total_src - 36)) / 36))
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * fade))))
            if only is None:
                write(frame.convert("RGB").tobytes())
            else:
                write((f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src + (0.5 if stop_left > 0 else 0), frame))
        impact_now = None
        invert = False
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, yh[0], shp[0], cx_, vw))
        for c in "ys":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    t_ko = (t_final_out + 1.2) if t_final_out is not None else None
    return n_out, track, t_ko, events


def do_fx(f_src, t, fx, obj, live, rng, S):
    yh, yhand, yc = live["yhip"], live["yhand"], live["ychest"]
    shand, sc = live["shand"], live["schest"]
    # ---- 音壁（雷閃を受ける）
    if f_src == fr(WALL1[0]):
        obj["wall"] = fx.add(vb.VibeWall(sc[0] - 13, sc[1] + 1, 10, 25, life=fr(WALL1[1] - WALL1[0]) + 10, rng=rng))
    if f_src == fr(WALL1[1]):
        obj.pop("wall", None)
    # ---- 雷閃
    if f_src == fr(DASH1[0]):
        fx.add(Bolt((yh[0], yh[1] - 8), (CX + 22, yh[1] - 8), life=16, w=2, seed=3, branches=3, jit=4))
        fx.add(sparks(rng, yh[0], GROUND - 2, 16, 2.2, dir=-math.pi / 2 - 0.5, spread=0.6))
    if f_src == fr(DASH1[1]) - 2:
        fx.add(fx5.Arc(yc[0] + 4, yc[1] + 2, 30, -150, 250, 6, BLUE[1:], life=18, grow=5, squash=0.42))
    # ---- 響刃 → 瞬雷でかわす
    if f_src == fr(BLADE1[0]):
        fx.add(vb.SonicWave(shand[0] - 4, CX - 2 + 6, shand[1] - 2, fr(BLADE1[1]) - fr(BLADE1[0]), 1.0, rng))
    if f_src == fr(BLINK[0]):
        fx.add(Bolt((yh[0], yh[1] - 30), (yh[0] + 2, -10), life=10, w=2, seed=11, branches=2))
        fx.add(sparks(rng, yh[0], yh[1] - 12, 18, 2.6))
    if f_src == fr(BLINK[1]):
        fx.add(Bolt((yh[0] - 2, -10), (yh[0], yh[1] - 6), life=10, w=2, seed=12, branches=2))
        fx.add(fx5.Ring(yh[0], GROUND, 24, BLUE[3], 12, sq=0.25))
        fx.add(sparks(rng, yh[0], GROUND - 2, 14, 2.4, dir=-math.pi / 2, spread=0.9))
    # ---- 雷連斬
    for th, kind in COMBO:
        if f_src == fr(th) - 3:
            c_ = yc
            if kind == "flat":
                fx.add(fx5.Arc(c_[0] + 4, c_[1] + 2, 30, -150, 250, 6, BLUE[1:], life=18, grow=5, squash=0.42))
            elif kind == "up":
                fx.add(fx5.Arc(c_[0] + 6, c_[1] - 2, 28, 70, -170, 6, BLUE[1:], life=18, grow=5))
            else:
                fx.add(fx5.Arc(c_[0] + 2, c_[1] - 6, 36, -100, 150, 7, BLUE[1:], life=20, grow=5, squash=0.9))
    # ---- 響刃・三連
    for tb, th, s in BLADES:
        if f_src == fr(tb):
            fx.add(vb.SonicWave(shand[0] - 4, yc[0] + 6, shand[1] - 2, fr(th) - fr(tb), s, rng))
    # ---- 雷鳴の陣
    if f_src == fr(STAB):
        fx.add(fx5.Ring(yhand[0] + 8, GROUND, 20, BLUE[3], 12, sq=0.3))
        fx.add(sparks(rng, yhand[0] + 6, GROUND - 1, 30, 3.0, dir=-math.pi / 2, spread=1.4))
        fx.add(Bolt((yhand[0] + 8, GROUND - 1), (sc[0], GROUND - 1), life=22, w=1, seed=30, branches=3, jit=2.5))
    if f_src == fr(RUNE):
        obj["rune_x"] = live["ship"][0]
        fx.add(GroundRune(obj["rune_x"], 40, fr(7.70) - fr(RUNE), seed=5))
    for j, tp in enumerate(PILLARS):
        if f_src == fr(tp):
            big = j == len(PILLARS) - 1
            xx = live["ship"][0] + (0 if big else (-22, 20, -8)[j])
            fx.add(Pillar(xx, 4 if big else 2, life=20 if big else 14, seed=40 + j))
            fx.add(sparks(rng, xx, GROUND - 2, 30 if big else 16, 3.4, dir=-math.pi / 2, spread=1.2))
    if fr(PILLARS[0]) <= f_src < fr(7.70) and f_src % 6 == 0:
        fx.add(Crackle(lambda: live["ship"], 6, r=12, n=3, seed=f_src))
    # ---- 天雷一閃
    if fr(RAISE) <= f_src < fr(SKYBOLT) and f_src % 8 == 0:
        xx = rng.uniform(CX - 140, CX + 140)
        fx.add(Bolt((xx, -20), (xx + rng.uniform(-20, 20), GROUND - 60 - rng.uniform(0, 30)), life=8, w=1, seed=f_src,
                    front=False))
    if f_src == fr(SKYBOLT):
        tip = (yhand[0] + 2, yhand[1] - 20)
        fx.add(Bolt((tip[0] + 10, -30), tip, life=22, w=5, seed=50, branches=6, jit=6))
        fx.add(fx5.Ring(tip[0], tip[1], 30, CORE, 16, sq=1.0))
        fx.add(sparks(rng, tip[0], tip[1], 60, 4.4))
        fx.add(Crackle(lambda: (live["yhip"][0], live["yhip"][1] + 4), fr(DASH2[0]) - f_src, r=12, n=4, seed=51, h=44))
    if f_src == fr(WALL2):                                         # しずくの音壁（大きく）
        obj["wall2"] = fx.add(vb.VibeWall(sc[0] - 14, sc[1] + 1, 12, 28, life=fr(RECOIL + 0.3) - f_src, rng=rng))
    if f_src == fr(DASH2[0]):
        fx.add(Bolt((yh[0], yh[1] - 8), (CX + 52, yh[1] - 10), life=22, w=4, seed=60, branches=6, jit=5))
        fx.add(sparks(rng, yh[0], GROUND - 2, 30, 3.0, dir=-math.pi / 2 - 0.4, spread=0.8))
    if f_src == fr(RECOIL):                                        # 雷が波紋に散らされる
        w_ = obj.get("wall2")
        px, py = obj.get("clash_pt", (sc[0] - 24, sc[1]))
        fx.add(vb.Ripple(px, py, 80, life=22, sq=0.9, rings=4, lag=3, warp=1.6, bold=True))
        fx.add(sparks(rng, px, py, 60, 5.0, dir=math.pi, spread=1.2, life=(14, 30)))
        if w_ is not None:
            w_.block(px, py, 1.4)
    # ---- 共鳴崩
    if f_src == fr(COL["start"]):
        fx.add(Collapse(lambda: live["ychest"], fr(COL["final"] - COL["start"]) + 6, fr(COL["crack"] - COL["start"]), rng))
        fx.add(vb.SonicWave(shand[0] - 4, yc[0] + 10, shand[1] - 2, 14, 2.0, rng))
    if fr(COL["start"]) <= f_src < fr(COL["final"]) and (f_src - fr(COL["start"])) % 10 == 0:
        vb.add_warp(yc[0], yc[1], -1.6, 1.3, 40, sq=0.8, r0=84, width=5)
    if f_src == fr(COL["crack"]):
        fx.add(vb.GroundCrack(yc[0], rng, grow=20, n=9, reach=110))
        obj["lev"] = fx.add(vb.Levitate(yc[0], rng, n=18, spread=42))
        fx.add(vb.Ripple(yc[0], GROUND - 1, 60, life=18, sq=0.25, rings=2, warp=1.0))


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(WALL1[0], "s.wall.up", "s", 1.0)                              # 音壁
    add(WALL1[0] + 0.08, "s.wall.hum", "s", 1.0, WALL1[1])
    add(DASH1[0], "r.windstep", "y", 1.2)                             # 雷閃
    add(DASH1[0], "k.dash", "y", 0.9)
    add(DASH1[1] - 0.03, "k.slash.swing", "y", 1.0)
    add(DASH1[1], "r.laser.impact", "s", 0.7)
    add(BLADE1[0] - 0.06, "c.swing", "s", 0.8)                        # 響刃
    add(BLADE1[0], "s.cast", "s", 1.0)
    add(BLADE1[1], "s.tail", "c", 0.6)
    add(BLINK[0], "r.vanish", "y", 0.9)                                # 瞬雷
    add(BLINK[1], "r.laser.impact", "y", 0.45)
    for th, kind in COMBO:                                             # 雷連斬
        add(th - 0.04, "k.slash.swing", "y", 1.0)
        add(th, "k.barrier.break", "s", 0.35)
    for j, (tb, th, s) in enumerate(BLADES):                           # 響刃・三連
        add(tb - 0.06, "c.swing", "s", 0.9)
        add(tb, ("s.cast", "s.cast2", "s.cast3")[j], "s", (0.9, 1.0, 1.2)[j])
        add(th + 0.12, "s.tail", "y", (0.6, 0.75, 1.1)[j])
    add(BLADES[2][1] + 0.40, "c.bodyfall", "y", 1.0)
    add(BLADES[2][1] + 0.56, "c.bounce", "y", 0.7)
    add(STAB, "c.land", "y", 1.0)                                      # 雷鳴の陣
    add(STAB, "k.barrier.break", "y", 0.6)
    add(RUNE, "r.circle.spin", "s", 0.9, 7.60)
    add(PILLARS[-1] + 0.40, "c.bodyfall", "s", 1.0)
    add(AWAKE - 0.5, "r.ult.riser", "s", 0.8)                          # 共鳴状態
    add(AWAKE, "s.wall.up", "s", 1.2)
    add(AWAKE, "s.hit3", "s", 0.8)
    add(AWAKE + 0.05, "s.tail", "s", 1.2)
    add(RAISE, "r.laser.charge", "y", 0.8, SKYBOLT)                    # 天雷一閃
    add(SKYBOLT, "r.final", "y", 0.8)
    add(SKYBOLT, "r.laser.impact", "y", 1.2)
    add(SKYBOLT + 0.05, "r.ult.charge", "y", 0.5, DASH2[0])
    add(WALL2, "s.wall.up", "s", 1.1)
    add(WALL2 + 0.08, "s.wall.hum", "s", 1.2, RECOIL + 0.3)
    add(DASH2[0], "r.windstep", "y", 1.4)
    add(DASH2[0], "k.dash", "y", 1.0)
    add(DASH2[1], "k.slash.heavy", "c", 1.3)                            # 激突
    add(DASH2[1], "s.wall.block", "c", 1.4)
    add(DASH2[1], "r.laser.charge", "c", 0.6, DASH2[1] + 0.05)
    add(COL["start"], "s.cast3", "s", 1.2)                             # 共鳴崩
    add(COL["start"] + 0.05, "s.col.rumble", "y", 1.0, COL["final"])
    add(COL["start"] + 0.05, "s.col.rise", "y", 1.0, COL["final"])
    add(COL["start"] + 0.1, "r.ult.riser", "y", 0.7)
    add(COL["crack"] + 0.12, "s.col.float", "y", 1.0)
    add(COL["final"] + 0.15, "s.col.tail", "y", 1.0)
    add(COL["final"] + 0.40, "c.bodyfall", "y", 1.2)
    add(COL["final"] + 0.52, "c.bounce", "y", 0.8)
    return C


HIT_SOUNDS = {
    "block": [("s.wall.block", 1.1), ("k.slash.hit", 0.6)],
    "slash": [("k.slash.hit", 1.0)], "slash2": [("k.slash.hit", 1.2), ("r.laser.impact", 0.7)],
    "blade": [("s.hit", 1.0)], "blade3": [("s.hit3", 1.2), ("k.palm.hit", 0.6)],
    "pillar": [("r.laser.impact", 0.8)], "pillar2": [("r.laser.impact", 1.2), ("r.final", 0.6)],
    "recoil": [("s.wall.break", 1.0), ("s.hit3", 1.0), ("r.laser.impact", 0.8)],
    "crack": [("s.col.crack", 1.1)],
    "final": [("s.col.final", 1.2), ("r.final", 1.0), ("k.star.shatter", 0.7)],
}


def make_audio(track, t_ko, n, events, wav):
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(HERE, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    last_src = max(first)

    def out_frame(t):
        return first.get(min(fr(t), last_src), len(track) - 1)

    def pan_at(i, who):
        _, xy, xs, cam, vw = track[min(i, len(track) - 1)]
        x = {"y": xy, "s": xs}.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, pan_at(i, who), s, dur)
    for t, who, kind, fl, stop, amp in HITS:
        i = out_frame(t)
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, i / FPS, pan_at(i, who), s)
    # 激突：時が止まっている間、雷と共鳴のせめぎ合いが続く → 弾けて夕斗が弾かれる
    i = out_frame(DASH2[1])
    mix.play("s.col.rise", i / FPS + 0.05, 0.0, 0.9, CLASH_STOP / FPS)
    mix.play("r.ult.charge", i / FPS + 0.05, -0.3, 0.6, CLASH_STOP / FPS)
    last = {}
    for ev in events:
        if len(ev) != 4:
            continue
        i, who, kind, _ = ev
        if kind == "step":
            if i - last.get(who, -99) >= 6:
                mix.play("c.step", i / FPS, pan_at(i, who), 0.35)
                last[who] = i
        else:
            mix.play("c.land", i / FPS, pan_at(i, who), 0.8)
    vf = lambda k: k / FPS
    mix.play("ui.whoosh", 0.0, 0.0, 1.0)
    mix.play("ui.seam", vf(vs_intro.F_SEAM), 0.1, 1.0)
    mix.play("ui.name", vf(vs_intro.F_NAME), -0.6, 1.0)
    mix.play("ui.name", vf(vs_intro.F_NAME + 5), 0.6, 1.0)
    mix.play("ui.vs", vf(vs_intro.F_VS), 0.0, 1.2)
    mix.play("ui.whoosh", vf(vs_intro.F_OUT), 0.0, 1.0)
    mix.play("ui.fight", INTRO_END - 0.05, 0.0, 1.0)
    for ev in events:
        if len(ev) == 2:
            ic = ev[1]
            mix.play("ui.seam", vf(ic), 0.0, 1.0)
            mix.play("ui.whoosh", vf(ic + 2), 0.0, 0.9)
            mix.play("ui.name", vf(ic + 12), 0.0, 1.1)
            mix.play("ui.whoosh", vf(ic + CUT_N - 8), 0.0, 0.7)
    if t_ko is not None:
        mix.play("ko", t_ko, 0.0, 1.0)
    return mix.render(wav, n / FPS)


def sheet(times, path):
    want = {fr(t): t for t in times}
    got = {}
    build(lambda x: got.__setitem__(x[0], x[1]), only=set(want))
    cols = 5
    keys = sorted(got)
    rows = (len(keys) + cols - 1) // cols
    out = Image.new("RGB", (480 * cols, 290 * rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, k in enumerate(keys):
        out.paste(got[k].resize((480, 270)).convert("RGB"), ((i % cols) * 480, (i // cols) * 290 + 20))
        d.text(((i % cols) * 480 + 4, (i // cols) * 290 + 4), f"t={int(k) / FPS:.2f}", fill=(255, 255, 255))
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [1.5, 2.7, 2.98, 3.1, 3.6, 3.78, 4.0, 4.5, 4.9, 5.2, 5.4, 5.8,
                                                      6.6, 7.0, 7.4, 7.8, 8.6, 8.95, 9.3, 9.7, 10.1, 10.32, 10.45,
                                                      11.2, 11.6, 11.97, 12.4, 13.5, 14.5]
        sheet(ts, os.path.join(out, "fight8_sheet.png"))
        return
    silent = os.path.join(out, "_fight8_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, t_ko, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, "fight8_sfx.wav")
    print("音：", make_audio(track, t_ko, n, events, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "fight8.mp4")], check=True)
    os.remove(silent)
    subprocess.run([sys.executable, os.path.join(HERE, "vertical.py"), os.path.join(out, "fight8.mp4"),
                    os.path.join(out, "fight8_vertical.mp4"), "--top", "yuto", "--bottom", "shizuku"], check=True)


if __name__ == "__main__":
    main()
