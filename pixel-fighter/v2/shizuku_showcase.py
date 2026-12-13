# -*- coding: utf-8 -*-
"""鳴海 しずく 技紹介 — 60fps・横 1920×1080・効果音つき（相手は練習用の bot君）。

  python3 shizuku_showcase.py           → out/shizuku_showcase.mp4 と縦長版 out/shizuku_showcase_vertical.mp4
  python3 shizuku_showcase.py --sheet   → out/shizuku_showcase_sheet.png（確認用のコマ一覧）

  0.0–2.2    登場：音が一点に集まり、白い光から浮いて現れ、爪先から着地
  2.5–3.5    音壁：bot君の光弾 2 発を振動の壁で受け止める
  3.6–4.3    響刃：音の刃を飛ばす
  4.4–5.8    音の探知：bot君が 3 体の立体映像に分かれる → 目を閉じて波紋を放つと偽物だけが崩れる
  5.8–6.6    響刃・三連：本物へ三連撃
  7.0–8.3    無響：bot君の溜め撃ちが音のない球に触れ、色も音も失って崩れる
  8.4–9.9    共鳴状態：オーラ・浮く髪・白く光る瞳
  10.1–      必殺カットイン「共鳴崩」→ 共振でひび → 舞台の端まで吹き飛ばす（土煙）
  12.6–      決め：イヤリングに指を添え、小さな音の波紋
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot
import fx5
import motion
import shizuku
import speedfx
import stage
import ui_kit
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, silhouette, SHAKE, OUT_W, OUT_H
from cutin import CutIn, N as CUT_N
from fight3 import STANCE, WINDUP, CHARGE_UP, GUARD, CROUCH, PALM, PALM2, W
from fight5 import ksample, draw_char, LEGS, CX, fr
from fight8 import Collapse, aura                      # reso の顔もここで用意される
from fight9 import Sphere, Ping, Z_FLOAT, Z_LAND, S_WALL, S_RESO, SKY, CORAL, GOLDC
from fxconf import FX
from knockfx import KnockFX
from legs import LegSolver
from motion import Strike
from sound_title import SoundTitle

HERE = os.path.dirname(os.path.abspath(__file__))
RED = [(150, 26, 36), (238, 64, 64), (255, 150, 140), (255, 230, 220)]
HOLO = (90, 240, 214)
END = 14.40

SX = 44                                      # しずくの位置（舞台の中央から）
XB = -40                                     # bot君の位置
# ---- 時刻
S_PING, S_CONV, S_APPEAR, S_LAND, S_OPEN = 0.40, (0.50, 0.92), 0.92, 1.62, 1.80
WALL = (2.58, 3.50)
SHOTS = [(2.72, 2.92), (3.02, 3.22)]          # bot君の光弾：(撃つ, 音壁に当たる)
BLADE1 = (3.82, 4.04)
SPLIT, SPLIT_END = 4.42, 4.66                # 立体映像に分かれる
DECOYS = [(-12, 5.32), (-68, 5.62)]          # (位置, 波紋で崩れる)
PING = 5.00
REVEAL = 5.47
BLADES = [(5.82, 6.00, 0.85), (5.98, 6.16, 1.2), (6.14, 6.34, 1.9)]
CHARGE, FIRE = (7.02, 7.56), 7.56
MUKYO = (7.40, 8.30)
SILENCE = (7.82, 8.16)
AWAKE = 8.85
CUT_S = 10.10
COL = dict(start=10.20, crack=10.70, final=11.20)
KNOCK_D = -80                                # 共鳴崩で舞台の左端まで
REBOOT = 12.55
V_POSE, V_RING = 12.80, 13.02

# ---- しずくのポーズ
S_VICT = W(STANCE, lean=-3, f_up=205, f_low=300, face="normal")
S_VICT2 = W(S_VICT, face="closed")


def s_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Z_FLOAT, (SX, -12))
    add(S_APPEAR, Z_FLOAT, (SX, -12))
    add(S_LAND - 0.06, Z_FLOAT, (SX, -0.5), ease="out")
    add(S_LAND, Z_LAND, (SX, 0), ease="in")
    add(S_OPEN, W(Z_LAND, face="normal", lean=4, hip=(0, -26.0)), (SX, 0), ease="out")
    add(2.25, STANCE, (SX, 0), ease="io")
    add(WALL[0] - 0.08, STANCE, (SX, 0))
    add(WALL[0], S_WALL, (SX, 0), ease="out")                     # 音壁
    add(SHOTS[0][1], W(S_WALL, lean=4), (SX + 2, 0), ease="out")
    add(SHOTS[1][0], S_WALL, (SX + 1, 0), ease="out")
    add(SHOTS[1][1], W(S_WALL, lean=5), (SX + 3, 0), ease="out")
    add(3.60, STANCE, (SX + 2, 0), ease="out")
    add(BLADE1[0] - 0.12, WINDUP, (SX + 2, 0), ease="out")       # 響刃
    add(BLADE1[0], PALM, (SX, 0), ease="in")
    add(4.30, STANCE, (SX, 0), ease="out")
    add(4.70, W(STANCE, face="shout"), (SX, 0), ease="out")       # 分かれた！
    add(PING - 0.14, W(CHARGE_UP, face="closed"), (SX, 0), ease="out")   # 目を閉じて音を聴く
    add(PING + 0.30, W(CHARGE_UP, face="closed"), (SX, 0))
    add(5.62, STANCE, (SX, 0), ease="out")
    for j, (tb, _, _) in enumerate(BLADES):                       # 響刃・三連
        add(tb - 0.10, WINDUP, (SX - j, 0), ease="out")
        add(tb, PALM if j != 1 else PALM2, (SX - 2 - 2 * j, 0), ease="in")
    add(6.70, STANCE, (SX - 6, 0), ease="out")
    add(7.10, W(STANCE, face="normal"), (SX - 6, 0))
    add(MUKYO[0] - 0.12, W(GUARD, face="normal"), (SX - 6, 0), ease="out")
    add(MUKYO[0], W(PALM, face="normal"), (SX - 6, 0), ease="out")   # 無響
    add(SILENCE[1] + 0.1, W(PALM, face="closed"), (SX - 6, 0))
    add(8.42, W(CROUCH, face="closed"), (SX - 6, 0), ease="out")
    add(AWAKE - 0.20, W(CROUCH, face="reso"), (SX - 6, 0), ease="io")   # 共鳴状態
    add(AWAKE, W(CHARGE_UP, face="reso"), (SX - 8, 0), ease="out")
    add(9.55, W(CHARGE_UP, face="reso"), (SX - 8, 0))
    add(9.80, S_RESO, (SX - 10, 0), ease="out")
    add(COL["start"] - 0.06, W(PALM, face="reso"), (SX - 12, 0), ease="out")   # 共鳴崩
    add(COL["final"] - 0.10, W(PALM2, face="reso"), (SX - 14, 0), ease="out")
    add(COL["final"], W(PALM, face="reso", lean=18), (SX - 16, 0), ease="in")
    add(11.90, S_RESO, (SX - 16, 0), ease="out")
    add(12.40, S_RESO, (SX - 16, 0))
    add(12.60, STANCE, (SX - 16, 0), ease="out")
    add(V_POSE, S_VICT, (SX - 16, 0), ease="out")                 # 決め：イヤリングに指を添える
    add(V_RING + 0.35, S_VICT2, (SX - 16, 0), ease="out")
    add(END + 1, S_VICT2, (SX - 16, 0))
    return k


def s_reso(t):
    return AWAKE - 0.05 <= t < 12.55


# 当たり：(時刻, 種類, 光, ヒットストップ)
HITS = [(SHOTS[0][1], "block", 0, 3), (SHOTS[1][1], "block", 0, 3), (BLADE1[1], "blade", 1, 3)] + \
       [(th, "gblade", 1, 2) for _, th, _ in BLADES[:2]] + [(BLADES[2][1], "blade3", 2, 6),
                                                              (COL["crack"], "crack", 1, 3), (COL["final"], "col", 3, 10)]
STRIKES = [Strike(BLADE1[0], "punch", 1.0, 0.06)] + [Strike(tb, "punch", 1.0, 0.06) for tb, _, _ in BLADES] + \
          [Strike(COL["final"], "punch", 1.2, 0.08)]
TITLES = [(2.46, "音術", "音壁", 60), (3.66, "音術", "響刃", 44), (4.86, "音術", "音の探知", 56),
          (5.66, "音術", "響刃・三連", 50), (7.26, "音術", "無響", 70), (AWAKE + 0.05, "覚醒", "共鳴状態", 66)]


# ------------------------------------------------------------------ bot君
def _seg(pts, t):
    """(時刻, 値) の折れ線を区間ごとに ease で"""
    for (t0, v0, e), (t1, v1, _) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ease(e, (t - t0) / max(1e-6, t1 - t0))
    return pts[-1][1]


BX = [(0, XB, "lin"), (BLADE1[1], XB, "out"), (BLADE1[1] + 0.2, XB - 6, "out"), (4.20, XB - 6, "io"), (4.40, XB, "lin"),
      (BLADES[0][1], XB, "out"), (BLADES[0][1] + 0.1, XB - 3, "lin"), (BLADES[1][1], XB - 3, "out"),
      (BLADES[1][1] + 0.1, XB - 7, "lin"), (BLADES[2][1], XB - 7, "out"), (BLADES[2][1] + 0.34, XB - 24, "lin"),
      (99, XB - 24, "lin")]
X_COL = XB - 24


def knock_path(u, d, h=22):
    """吹き飛び（共鳴崩）：u は経過秒。戻り値 (x のずれ, 高さ, 状態)"""
    P = [(0.00, 0.0, 0.0), (0.09, 0.42, -h * 0.55), (0.20, 0.60, -h * 0.8), (0.29, 0.70, 0.0), (0.42, 0.82, -h * 0.45),
         (0.52, 0.90, 0.0), (0.96, 1.0, 0.0)]
    for (t0, x0, y0), (t1, x1, y1) in zip(P, P[1:]):
        if t0 <= u <= t1:
            v = (u - t0) / (t1 - t0)
            if y1 == 0.0:                                  # 落ちる：加速
                vy = v * v
            elif y0 == 0.0:                                # 跳ねる：減速
                vy = 1 - (1 - v) ** 2
            else:
                vy = v
            vx_ = 1 - (1 - v) ** 2 if t0 >= 0.52 else v
            state = "fly" if u < 0.29 else ("bounce" if u < 0.52 else "skid")
            return d * (x0 + (x1 - x0) * vx_), y0 + (y1 - y0) * vy, state
    return d, 0.0, "down"


def bot_state(t):
    """(ポーズ, x（中央から）, 高さ, 立体映像か, 回転)"""
    x = _seg(BX, t)
    y = 0.0
    holo = False
    P = bot.pose("idle", t)
    if S_LAND + 0.1 <= t < 2.45:
        P = bot.pose("taunt", t)
    for ts, th in SHOTS:                                          # 光弾を撃つ反動
        if ts - 0.06 <= t < ts + 0.12:
            P = bot.pose("getup", t)
            P["face"] = "smug"
    for th, name, dur in ((BLADE1[1], "hit", 0.30), (BLADES[0][1], "hit", 0.18), (BLADES[1][1], "hit2", 0.18)):
        if th <= t < th + dur:
            P = bot.pose(name, t)
            P["flash"] = t - th < 3 / FPS
    if SPLIT - 0.1 <= t < REVEAL:                                 # 立体映像になって分かれる
        holo = True
        P = bot.pose("taunt" if t >= SPLIT_END else "idle", t)
        if t >= PING:
            P["face"] = "hit"
    if REVEAL <= t < REVEAL + 0.25:
        P = bot.pose("guard", t)
        P["flash"] = t - REVEAL < 4 / FPS
    elif REVEAL + 0.25 <= t < BLADES[0][1]:
        P = bot.pose("guard", t)
    b3 = BLADES[2][1]
    if b3 <= t < b3 + 0.34:                                        # 三連の 3 撃目：後ろへ跳ねる
        u = (t - b3) / 0.34
        P = bot.pose("launch" if u < 0.5 else "hit", t)
        P["flash"] = u < 0.06
        y = -10 * 4 * u * (1 - u)
    elif b3 + 0.34 <= t < CHARGE[0]:
        P = bot.pose("idle", t)
        P["face"] = "dizzy" if t < 6.80 else "normal"
    if CHARGE[0] <= t < FIRE + 0.2:                                # 溜め撃ち
        P = bot.pose("getup", t)
        P["face"] = "smug"
        if t >= FIRE:
            P = bot.pose("hit2", t)
            P["face"] = "smug"
    if FIRE + 0.2 <= t < SILENCE[1]:
        P = bot.pose("idle", t)
        P["face"] = "smug"
    if SILENCE[1] <= t < COL["start"]:                             # 撃った弾が消えてうろたえる
        P = bot.pose("guard", t)
        P["face"] = "hit" if t < AWAKE else "ouch"
        if t >= AWAKE:
            x += 0.6 * math.sin(t * 80)
    if COL["start"] <= t < COL["final"]:                           # 共振：震えて少し浮く
        u = (t - COL["start"]) / (COL["final"] - COL["start"])
        k = int(t * FPS) // 2
        P = bot.pose("hit" if k % 2 else "hit2", t)
        P["face"] = "dizzy"
        P["flash"] = u > 0.5 and k % 3 == 0
        x += (1 if int(t * FPS) % 2 else -1) * (0.6 + 1.6 * u)
        y = -6 * ease("out", min(1.0, u * 2)) if t >= COL["crack"] else 0.0
    rot = 0
    if t >= COL["final"]:
        u = t - COL["final"]
        dx, y, state = knock_path(u, KNOCK_D)
        x = X_COL + dx
        if state == "fly":
            P = bot.pose("launch", t)
            P["flash"] = u < 0.06
            y -= 6 * (1 - u / 0.29)
        elif state == "bounce":
            P = bot.pose("tumble", t)
            rot = int(-360 * (u - 0.29) / 0.23)
        else:
            P = bot.pose("down", t)
            if t >= REBOOT:
                P = bot.pose("reboot", t) if t < REBOOT + 0.7 else bot.pose("off", t)
    P["rot"] = P.get("rot", 0) + rot
    return P, x, y, holo, rot


def holo_im(im, n, seed):
    """bot君の立体映像：青緑に透け、走査線とちらつき"""
    a = np.array(speedfx.tint(im, HOLO, 0.75, 0.7))
    a[1::2, :, 3] = (a[1::2, :, 3] * 0.45).astype(np.uint8)
    if (n + seed) % 11 == 0:
        a = np.roll(a, 1 + seed % 2, axis=1)
    return Image.fromarray(a, "RGBA")


# ------------------------------------------------------------------ bot君の光弾
class Orb(fx5.Effect):
    """赤い光弾。p0 → p1 を frames で飛ぶ。charge>0 なら最初の charge フレームはその場で大きくなる（溜め撃ち）。
    mute_at（フレーム）を過ぎると色が抜けて止まり、灰になって崩れる"""

    def __init__(self, p0, p1, frames, r, rng, charge=0, mute_at=None, follow=None):
        self.p0, self.p1, self.n, self.r, self.rng = p0, p1, frames, r, rng
        self.charge, self.mute_at, self.follow = charge, mute_at, follow
        self.spawn = []
        self.x, self.y = p0
        self.life = charge + frames + 1 if mute_at is None else 10 ** 6

    def update(self):
        self.t += 1
        if self.mute_at is not None and self.t >= self.mute_at:
            if self.t == self.mute_at + 14:                        # 音もなく灰に崩れる
                self.spawn.append(fx5.Particles(fx5.burst(self.rng, self.x, self.y, 26, 0.9,
                                                          [(120, 120, 126), (150, 150, 156), (96, 96, 102)], (24, 50),
                                                          size=(1, 2)), grav=0.05, drag=0.95))
                self.dead = True
            return
        if self.t <= self.charge:
            if self.follow is not None:
                self.p0 = self.follow()
            self.x, self.y = self.p0
            if self.t % 3 == 0:                                    # 集まってくる光の粒
                an = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(14, 22)
                self.spawn.append(fx5.Particles([(self.x + math.cos(an) * rr, self.y + math.sin(an) * rr,
                                                  -math.cos(an) * rr / 10, -math.sin(an) * rr / 10, 10,
                                                  RED[int(self.rng.integers(1, 4))], 1)], drag=1.0))
            return
        u = min(1.0, (self.t - self.charge) / self.n)
        self.x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        self.y = self.p0[1] + (self.p1[1] - self.p0[1]) * u
        if self.t % 2 == 0:
            self.spawn.append(fx5.Particles([(self.x, self.y + self.rng.uniform(-1, 1), 0, 0, 8, RED[1], 1)], drag=1.0))
        self.dead = self.mute_at is None and self.t >= self.charge + self.n

    def draw(self, L):
        grey = self.mute_at is not None and self.t >= self.mute_at
        r = self.r * (min(1.0, self.t / max(1, self.charge)) if self.charge and self.t <= self.charge else 1.0)
        if grey:
            r *= 1 - 0.25 * min(1.0, (self.t - self.mute_at) / 14)
        cols = [(70, 70, 76), (130, 130, 136), (170, 170, 176), (200, 200, 204)] if grey else RED
        if not grey and self.t > self.charge:                    # 尾
            d = 1 if self.p1[0] > self.p0[0] else -1
            for q in range(int(r * 3)):
                L.front.point((self.x - d * (r + q), self.y + (q % 3 - 1) * 0.6), fill=fx5.rgba(RED[2], 200 * (1 - q / (r * 3))))
        for k, col in enumerate(cols):
            rr = r * (1 - 0.24 * k)
            if rr <= 0.3:
                continue
            L.front.ellipse([self.x - rr, self.y - rr, self.x + rr, self.y + rr], fill=fx5.rgba(col, 255))
        if not grey:
            L.glows.append((self.x, self.y, r * 3, 0.5))


# ------------------------------------------------------------------ カメラ
def cam_target(t, sx, bx):
    if t < 2.2:
        return sx - 4, GROUND - 40, 2.0
    if t < COL["start"] - 0.2:
        mid = (sx + bx) / 2
        z = max(1.15, min(1.7, 300 / (abs(sx - bx) + 110)))
        return mid, GROUND - 46, z
    if t < COL["final"]:
        return (sx + bx) / 2 - 10, GROUND - 46, 1.6
    if t < 12.45:
        return (sx + bx) / 2, GROUND - 50, 1.12
    return sx - 2, GROUND - 38, 1.9


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    sk = s_keys()
    hits = {fr(t): (kind, fl, stop) for t, kind, fl, stop in HITS}
    bg = stage.background_ruins(TOP).convert("RGBA")
    SW, SH = bg.size
    rng = np.random.default_rng(23)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    solver = LegSolver(LEGS, False)
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    zoom = Spring(0.12, 0.35, 2.0)
    camx, camy = float(CX + SX), float(GROUND - 40)
    prev_lean = prev_hip = prev_b = None
    hist = []
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    shocks = []
    live, obj = {}, {}
    track, events = [], []
    titles = [(t0, SoundTitle(nm, at, q=4), hold) for t0, at, nm, hold in TITLES]
    cut = CutIn("shizuku", "必殺", "共鳴崩", SKY, side=1)
    cut_left, cut_done = 0, False
    plate = ui_kit.name_plate("shizuku", "鳴海 しずく", -1, size=120)
    f_src, stop_left, n_out = 0, 0, 0
    flash = 0
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        invert = False
        if not cut_done and f_src == fr(CUT_S) and stop_left == 0:
            cut_left, cut_done = CUT_N, True
            events.append(("cut", n_out))
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[2] if FX["hitstop"] else 0
            if new_hit[1] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[1])
            A_ = 1.0 + 1.0 * new_hit[1]
            hshake = [-A_, 0.4 * A_, 0, int(6 + 4 * new_hit[1])]
            invert = new_hit[1] >= 3
        stopped = stop_left > 0 or cut_left > 0
        reso = s_reso(t)

        # ---- しずく
        p, pos, rot, sq = ksample(sk, t)
        p = dict(p)
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        p = solver.step(p, pos, rot, stopped)
        for ev in solver.events:
            if t >= S_APPEAR:
                events.append((n_out, "s", ev, 0))
        solver.events.clear()
        dl = p["lean"] - prev_lean if prev_lean is not None and not stopped else 0.0
        prev_lean = p["lean"]
        hip_w = (pos[0] + p["hip"][0], pos[1] + p["hip"][1])
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = hip_w[0] - prev_hip[0], hip_w[1] - prev_hip[1]
        prev_hip = hip_w
        if not stopped:
            hsp.step(max(-4, min(9, -vx * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
            csp.step(max(-3, min(9, -vx * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
        p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + 2)
        if reso:
            p["hair"] += 3.5 + 1.2 * math.sin(n_out * 0.22)
        if S_APPEAR <= t < S_LAND:
            p["hair"] += -2.0 + 0.8 * math.sin(t * 7)
        p["cape"] = csp.x
        im, xy, hip, hand, chest = draw_char(shizuku, p, pos, rot, 1 + sq * 0.6, 1 - sq, False, flash > 0)
        hist.append((im, xy, math.hypot(vx, vy)))
        hist = hist[-6:]
        live["hand"], live["chest"], live["hip"] = hand, chest, hip
        sc = chest

        # ---- bot君
        bP, bxr, by, holo, brot = bot_state(t)
        bx = CX + bxr
        bhip = (bx, GROUND + by - 12)
        bvx = bvy = 0.0
        if prev_b is not None and not stopped:
            bvx, bvy = bhip[0] - prev_b[0], bhip[1] - prev_b[1]
        prev_b = bhip
        live["bot"] = (bx, GROUND + by - 22)
        live["botv"] = (bvx, bvy)
        bc = live["bot"]

        # ---- 当たり
        if new_hit:
            kind, fl, stop = new_hit
            if kind == "block":
                w_ = obj.get("wall")
                if w_ is not None:
                    w_.block(w_.x - w_.rx, sc[1] - 2)
                shake_left, shake_amp = 6, 1.0
            else:
                big = fl >= 2
                hp_ = (bc[0] + 4, bc[1])
                fx.add(fx5.Particles(fx5.burst(rng, *hp_, 30 if big else 14, 3.8 if big else 2.6,
                                               [vb.WHITE, vb.PALE, vb.SKYB], (10, 24), dir=math.pi, spread=1.1), grav=0.03))
                if big:
                    shocks.append([hp_[0], hp_[1], 0, 0.7, SKY])
                if kind == "col":
                    for j in range(3):
                        fx.add(vb.Ripple(hp_[0], hp_[1], 70 + 50 * j, life=20 + 6 * j, sq=0.85, rings=3, lag=3,
                                         warp=1.4 - 0.5 * j, delay=4 * j, bold=True))
                    if "lev" in obj:
                        obj.pop("lev").release()
                    fx.add(fx5.Particles(fx5.burst(rng, *hp_, 80, 5.5, [vb.WHITE, vb.PALE, vb.SKYB, CORAL, RED[1]],
                                                   (18, 40)), grav=0.05))
                    shake_left, shake_amp = 30, 3.5
                if kind in ("blade3", "col"):
                    kfx.launch("b", lambda: (live["bot"][0], live["bot"][1] + 4, *live["botv"]))

        if not stopped:
            for kind, k in kfx.step("b", bhip, (bxr, by), bvx, bvy, t >= COL["final"] + 0.52 and t < COL["final"] + 1.0,
                                    False):
                events.append(("kfx", n_out, "b", kind, k))
                if kind == "crash":
                    shake_left, shake_amp = max(shake_left, int(10 + 6 * k)), max(shake_amp, 1.2 + 1.0 * k)
                    zpunch = max(zpunch, 0.04 * k)
                elif kind == "settle":
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1.0 * k)
            x_s = CX + SX
            # ==== 登場：音が一点に集まって現れる
            if f_src == fr(S_PING):
                fx.add(vb.Ripple(x_s, GROUND - 26, 16, life=26, rings=1, warp=0.0))
            if f_src == fr(S_CONV[0]):
                fx.add(vb.Hush(x_s, GROUND - 26, 40, fr(S_CONV[1] - S_CONV[0])))
            if f_src == fr(S_APPEAR):
                fx.add(vb.Ripple(x_s, GROUND - 26, 30, life=24, rings=3, warp=0.0, bold=True))
                fx.add(fx5.Particles(fx5.burst(rng, x_s, GROUND - 26, 22, 1.6, [vb.WHITE, vb.PALE, SKY, CORAL],
                                               (16, 30), size=(1, 2)), drag=0.93))
            if f_src == fr(S_LAND):
                fx.add(vb.Ripple(x_s, GROUND - 1, 26, life=24, sq=0.25, rings=2, warp=0.0))
            # ==== 音壁 ← 光弾
            if f_src == fr(WALL[0]):
                obj["wall"] = fx.add(vb.VibeWall(sc[0] - 13, sc[1] + 1, 10, 25, life=fr(WALL[1] - WALL[0]) + 10, rng=rng))
            if f_src == fr(WALL[1]):
                obj.pop("wall", None)
            for ts, th in SHOTS:
                if f_src == fr(ts):
                    w_ = obj.get("wall")
                    tx = (w_.x - w_.rx) if w_ is not None else sc[0] - 20
                    fx.add(Orb((bc[0] + 8, bc[1] - 6), (tx, sc[1] - 2), fr(th) - fr(ts), 2.6, rng))
                    fx.add(fx5.Ring(bc[0] + 8, bc[1] - 6, 8, RED[2], 8, sq=1.0))
            # ==== 響刃
            if f_src == fr(BLADE1[0]):
                fx.add(vb.SonicWave(hand[0] - 4, bc[0] + 6, hand[1] - 2, fr(BLADE1[1]) - fr(BLADE1[0]), 1.0, rng))
            # ==== 立体映像に分かれる → 音の探知
            if f_src == fr(SPLIT):
                for dx_, _ in DECOYS:
                    fx.add(fx5.Particles(fx5.burst(rng, bc[0], bc[1], 16, 2.0, [HOLO, (200, 255, 240)], (10, 20),
                                                   size=(1, 1)), drag=0.9))
            if f_src == fr(PING):
                fx.add(Ping(sc[0], sc[1], 3.0, life=50))
                fx.add(vb.Ripple(sc[0], sc[1], 18, life=18, rings=2, warp=0.6))
            for dx_, tp in DECOYS:
                if f_src == fr(tp):                                     # 偽物は波紋に触れて崩れる
                    c0 = (CX + dx_, GROUND - 22)
                    fx.add(fx5.Particles(fx5.burst(rng, *c0, 40, 2.2, [HOLO, (200, 255, 240), (40, 160, 150)], (14, 30),
                                                   size=(1, 2)), grav=-0.01, drag=0.93))
                    fx.add(vb.Ripple(c0[0], c0[1], 14, life=14, rings=1, warp=0.6))
            if f_src == fr(REVEAL):                                     # 本物だけが音を返す
                fx.add(vb.Ripple(bc[0], bc[1], 22, life=20, rings=2, warp=0.4, bold=True))
                fx.add(fx5.Ring(bc[0], bc[1], 20, CORAL, 14, sq=1.0))
            for tb, th, s in BLADES:                                     # 響刃・三連
                if f_src == fr(tb):
                    fx.add(vb.SonicWave(hand[0] - 4, bc[0] + 6, hand[1] - 2, fr(th) - fr(tb), s, rng))
            # ==== 溜め撃ち → 無響
            if f_src == fr(CHARGE[0]):
                obj["orb"] = fx.add(Orb((bc[0], bc[1] - 26), (CX + SX - 6 - 2 - 36, sc[1] - 4),
                                        fr(SILENCE[0]) - fr(FIRE), 7.5, rng, charge=fr(FIRE) - fr(CHARGE[0]),
                                        mute_at=fr(SILENCE[0]) - fr(CHARGE[0]),
                                        follow=lambda: (live["bot"][0], live["bot"][1] - 26)))
            if f_src == fr(FIRE):
                fx.add(fx5.Ring(bc[0], bc[1] - 26, 16, RED[2], 10, sq=1.0))
                shake_left, shake_amp = 8, 1.2
            if f_src == fr(MUKYO[0]):
                fx.add(Sphere(sc[0] - 2, sc[1] - 4, 36, fr(MUKYO[1] - MUKYO[0])))
                fx.add(vb.Hush(sc[0] - 2, sc[1] - 4, 90, 16))
            # ==== 共鳴状態
            if f_src == fr(AWAKE):
                for j in range(3):
                    fx.add(vb.Ripple(sc[0], sc[1], 50 + 30 * j, life=18 + 4 * j, sq=0.85, rings=2, warp=1.2, delay=3 * j))
                fx.add(fx5.Particles(fx5.burst(rng, *sc, 70, 4.5, [vb.PALE, vb.WHITE, SKY, CORAL, GOLDC],
                                               (20, 44), up=0.5), grav=-0.02))
                shocks.append([sc[0], sc[1], 0, 0.9, SKY])
                shake_left, shake_amp = 22, 2.4
                zpunch = max(zpunch, 0.16)
            if reso and t < 12.3:
                if f_src % 2 == 0:
                    x_ = hip[0] + rng.uniform(-10, 10)
                    fx.add(fx5.Particles([(x_, GROUND - rng.uniform(0, 40), rng.uniform(-0.2, 0.2), -rng.uniform(0.6, 1.4),
                                           int(rng.uniform(18, 34)), [SKY, vb.PALE, CORAL, GOLDC][int(rng.integers(4))],
                                           rng.uniform(1, 1.8))], drag=0.99))
                if (f_src - fr(AWAKE)) % 36 == 0:
                    fx.add(vb.Ripple(hip[0], GROUND - 1, 26, life=20, sq=0.25, rings=1, warp=0.0))
            # ==== 共鳴崩
            if f_src == fr(COL["start"]):
                fx.add(Collapse(lambda: live["bot"], fr(COL["final"] - COL["start"]) + 6,
                                fr(COL["crack"] - COL["start"]), rng))
                fx.add(vb.SonicWave(hand[0] - 4, bc[0] + 10, hand[1] - 2, 14, 2.0, rng))
            if fr(COL["start"]) <= f_src < fr(COL["final"]) and (f_src - fr(COL["start"])) % 10 == 0:
                vb.add_warp(bc[0], bc[1], -1.6, 1.3, 40, sq=0.8, r0=84, width=5)
            if f_src == fr(COL["crack"]):
                fx.add(vb.GroundCrack(bc[0], rng, grow=20, n=9, reach=110))
                obj["lev"] = fx.add(vb.Levitate(bc[0], rng, n=18, spread=42))
                fx.add(vb.Ripple(bc[0], GROUND - 1, 60, life=18, sq=0.25, rings=2, warp=1.0))
            if fr(REBOOT) <= f_src < fr(REBOOT + 0.7) and f_src % 6 == 0:      # 倒れたまま煙
                fx.add(fx5.Particles([(bx + rng.uniform(-6, 6), GROUND - 6, rng.uniform(-0.15, 0.15),
                                       -rng.uniform(0.3, 0.6), 40, (110, 112, 124), 2.0)], drag=0.99))
            # ==== 決め：イヤリングから小さな音の波紋
            if f_src == fr(V_RING):
                ex, ey = hand[0], hand[1] - 2
                fx.add(vb.Ripple(ex, ey, 20, life=26, rings=3, lag=4, warp=0.0, bold=True))
                fx.add(fx5.Particles(fx5.burst(rng, ex, ey, 18, 1.2, [GOLDC, vb.WHITE, CORAL], (24, 44), size=(1, 1)),
                                     grav=-0.01, drag=0.95))
            if fr(V_RING) < f_src and f_src % 30 == 0:
                fx.add(vb.Ripple(hand[0], hand[1] - 2, 14, life=22, rings=1, warp=0.0))
            fx.update()
            vb.step_warps()

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip[0], bx)
        camx += (tx_ - camx) * (0.25 if t < 0.5 else 0.12)
        camy += (ty_ - camy) * 0.15
        z = max(1.0, zoom.step(tz_ + (0.06 if stopped else 0.0) + (0.1 if CUT_S < t < COL["final"] + 0.3 else 0)) + zpunch)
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
            bim, (bax, bay) = bot.sprite(bP)
            by_draw = int(round(GROUND + by - bay - 2 + bot.lying_offset(bP)))
            if holo:
                k_ = min(1.0, max(0.0, (t - SPLIT) / (SPLIT_END - SPLIT)))
                for dx_, tp in DECOYS:                               # 偽物（波紋が触れるまで）
                    if t < tp and t >= SPLIT:
                        xx = bx + (CX + dx_ - bx) * ease("out", k_)
                        st.alpha_composite(holo_im(bim, n_out, int(dx_)), (int(round(xx - bax)), by_draw))
                st.alpha_composite(holo_im(bim, n_out, 3) if t < SPLIT or (n_out // 2) % 5 else bim,
                                   (int(round(bx - bax)), by_draw))
            else:
                if t >= COL["final"] and 0 < abs(brot):
                    bim = bim.rotate(brot, resample=Image.NEAREST, center=(bax, bay - 12))
                st.alpha_composite(bim, (int(round(bx - bax)), by_draw))
            if t >= S_APPEAR:
                if hist and hist[-1][2] > 2.2 and not stopped:
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist) > j:
                            gim, gxy, _ = hist[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, SKY, 0.6, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = im
                if reso:
                    pw = 1.0 + 0.5 * max(0.0, 1 - (t - AWAKE) / 0.4) if t >= AWAKE else 0.6
                    pw *= max(0.0, min(1.0, (12.55 - t) / 0.4))
                    a_im, pad = aura(im, n_out, min(1.4, pw))
                    st.alpha_composite(a_im, (int(round(xy[0])) - pad, int(round(xy[1])) - pad))
                if S_APPEAR <= t < S_APPEAR + 0.4:                       # 白い光から色が戻る
                    body = Image.blend(im, silhouette(im, (255, 255, 255, 255)), 1 - (t - S_APPEAR) / 0.4)
                st.alpha_composite(body, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bg, st)
            st = vb.apply_warps(st)
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            sc_ = OUT_W / vw
            to_scr = lambda q: ((q[0] - box[0]) * sc_, (q[1] - box[1]) * sc_)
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
                w_ = int(8 + 30 * sk_[3] * (1 - ux))
                ImageDraw.Draw(lay).ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62],
                                            outline=tuple(sk_[4]) + (a_ // 2,), width=max(2, w_ // 2))
                frame.alpha_composite(lay)
            if fr(SILENCE[0]) <= f_src < fr(SILENCE[1]):            # 無響：色が抜ける
                u = (t - SILENCE[0]) / (SILENCE[1] - SILENCE[0])
                k = min(1.0, u / 0.12) * min(1.0, (1 - u) / 0.25)
                g = ImageOps.grayscale(frame.convert("RGB")).convert("RGBA")
                frame = Image.blend(frame, g, 0.92 * k)
                frame.alpha_composite(Image.new("RGBA", frame.size, (8, 10, 20, int(60 * k))))
            if invert:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            if 0.25 <= t < 2.30:                                     # 名前の板（登場の間・左下）
                u = min(1.0, (t - 0.25) / 0.2)
                ox = int(-plate.width + (plate.width + 50) * (1 - (1 - u) ** 3))
                pl = plate
                if t >= 2.1:
                    pl = plate.copy()
                    pl.putalpha(Image.fromarray((np.asarray(plate.getchannel("A")) * (1 - (t - 2.1) / 0.2)).astype(np.uint8)))
                frame.alpha_composite(pl, (ox, OUT_H - plate.height - 50))
            for t0, tt, hold in titles:
                tt.draw(frame, int(round((t - t0) * FPS)), hold, side=1, y=178, margin=40)
            if cut_left > 0:
                frame.alpha_composite(cut.frame(CUT_N - cut_left))
            fade = max(0.0, min(1.0, (t - (END - 0.5)) / 0.5)) + max(0.0, 1 - t / 0.25)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            if only is None:
                write(frame.convert("RGB").tobytes())
            else:
                write((f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src + (0.5 if stop_left > 0 else 0), frame))
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, hip[0], bx, cx_, vw))
        flash = max(0, flash - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track, events


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(S_PING, "s.ping", "s", 0.9)
    add(S_APPEAR, "s.mukyo.in", "s", 0.8)
    add(S_APPEAR, "s.wall.up", "s", 0.9)
    add(S_APPEAR + 0.02, "s.tail", "s", 0.9)
    add(S_LAND, "s.ping", "s", 0.6)
    add(WALL[0], "s.wall.up", "s", 1.0)
    add(WALL[0] + 0.08, "s.wall.hum", "s", 1.0, WALL[1])
    for ts, th in SHOTS:
        add(ts, "r.laser.fire", "b", 0.7)
    add(BLADE1[0] - 0.06, "c.swing", "s", 0.8)
    add(BLADE1[0], "s.cast", "s", 1.0)
    add(BLADE1[1], "s.tail", "b", 0.7)
    add(SPLIT, "r.clone", "b", 0.9)
    add(SPLIT + 0.1, "r.clone", "b", 0.6)
    add(PING, "s.ping", "s", 1.2)
    add(PING + 0.03, "s.tail", "s", 0.8)
    for _, tp in DECOYS:
        add(tp, "illusion.pierce", "b", 0.7)
    add(REVEAL, "s.ping", "b", 0.6)
    for j, (tb, th, s) in enumerate(BLADES):
        add(tb - 0.06, "c.swing", "s", 0.9)
        add(tb, ("s.cast", "s.cast2", "s.cast3")[j], "s", (0.9, 1.0, 1.2)[j])
        add(th + 0.12, "s.tail", "b", (0.6, 0.75, 1.1)[j])
    add(BLADES[2][1] + 0.34, "c.land", "b", 0.7)
    add(CHARGE[0], "r.laser.charge", "b", 0.9, FIRE)
    add(FIRE, "r.laser.fire", "b", 1.1)
    add(MUKYO[0], "s.wall.up", "s", 0.8)
    add(SILENCE[0], "s.mukyo.in", "s", 1.0)
    add(SILENCE[1], "s.mukyo.out", "s", 1.0)
    add(AWAKE - 0.5, "r.ult.riser", "s", 0.8)
    add(AWAKE, "s.wall.up", "s", 1.2)
    add(AWAKE, "s.hit3", "s", 0.8)
    add(AWAKE + 0.05, "s.tail", "s", 1.2)
    add(COL["start"], "s.cast3", "s", 1.2)
    add(COL["start"] + 0.05, "s.col.rumble", "b", 1.0, COL["final"])
    add(COL["start"] + 0.05, "s.col.rise", "b", 1.0, COL["final"])
    add(COL["start"] + 0.1, "r.ult.riser", "b", 0.7)
    add(COL["crack"] + 0.12, "s.col.float", "b", 1.0)
    add(COL["final"] + 0.15, "s.col.tail", "b", 1.0)
    add(REBOOT, "hit.light", "b", 0.4)
    add(REBOOT + 0.7, "r.laser.fade", "b", 0.6)
    add(V_RING, "s.ping", "s", 0.8)
    add(V_RING + 0.03, "s.tail", "s", 0.7)
    return C


HIT_SOUNDS = {
    "block": [("s.wall.block", 1.1), ("r.laser.block", 0.5)],
    "blade": [("s.hit", 1.0)], "gblade": [("s.hit", 0.8), ("k.guard", 0.5)], "blade3": [("s.hit3", 1.2), ("k.palm.hit", 0.6)],
    "crack": [("s.col.crack", 1.1)], "col": [("s.col.final", 1.2), ("r.final", 0.8)],
}


def make_audio(track, n, events, wav):
    import importlib.util
    import wave as _w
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
        _, xs_, xb_, cam, vw = track[min(i, len(track) - 1)]
        x = {"s": xs_, "b": xb_}.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, pan_at(i, who), s, dur)
    for t, kind, fl, stop in HITS:
        i = out_frame(t)
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, i / FPS, pan_at(i, "b"), s)
    last = -99
    for ev in events:
        if len(ev) == 4:
            i, who, kind, _ = ev
            if kind == "step":
                if i - last >= 6:
                    mix.play("c.step", i / FPS, pan_at(i, who), 0.35)
                    last = i
            else:
                mix.play("c.land", i / FPS, pan_at(i, who), 0.8)
        elif len(ev) == 5:
            _, i, who, kind, k = ev
            if kind == "crash":
                mix.play("c.crash", i / FPS, pan_at(i, who), min(1.3, 0.6 + 0.35 * k))
            elif kind == "skid":
                mix.play("c.skid", i / FPS, pan_at(i, who), min(1.2, 0.5 + 0.2 * k))
            elif kind == "settle":
                mix.play("c.rubble", i / FPS, pan_at(i, who), 0.6 * k)
        elif len(ev) == 2:
            ic = ev[1]
            mix.play("ui.seam", ic / FPS, 0.0, 1.0)
            mix.play("ui.whoosh", (ic + 2) / FPS, 0.0, 0.9)
            mix.play("ui.name", (ic + 12) / FPS, 0.0, 1.1)
            mix.play("ui.whoosh", (ic + CUT_N - 8) / FPS, 0.0, 0.7)
    res = mix.render(wav, n / FPS)
    with _w.open(wav) as w_:                                 # 無響：その間は全体の音をほぼ無音に
        sr_ = w_.getframerate()
        x_ = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, 2).astype(np.float32)
    a_ = int(out_frame(SILENCE[0]) / FPS * sr_)
    b_ = int(out_frame(SILENCE[1]) / FPS * sr_)
    g_ = np.ones(len(x_), np.float32)
    fa, fb = int(0.03 * sr_), int(0.15 * sr_)
    g_[a_:b_] = 0.02
    g_[max(0, a_ - fa):a_] = np.linspace(1, 0.02, a_ - max(0, a_ - fa))
    g_[b_:b_ + fb] = np.linspace(0.02, 1, len(g_[b_:b_ + fb]))
    with _w.open(wav, "wb") as w_:
        w_.setnchannels(2)
        w_.setsampwidth(2)
        w_.setframerate(sr_)
        w_.writeframes(np.clip(x_ * g_[:, None], -32768, 32767).astype(np.int16).tobytes())
    return res


def sheet(times, path):
    want = {fr(t) for t in times}
    got = {}
    build(lambda x: got.__setitem__(x[0], x[1]), only=want)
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
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.7, 1.0, 1.4, 1.9, 2.75, 2.93, 3.23, 3.95, 4.05, 4.55, 4.8,
                                                      5.2, 5.4, 5.5, 5.9, 6.17, 6.36, 7.3, 7.6, 7.9, 8.05, 8.9, 9.4,
                                                      10.4, 10.9, 11.21, 11.4, 11.6, 11.9, 12.4, 12.9, 13.3]
        sheet(ts, os.path.join(out, "shizuku_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_shizuku_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "shizuku_showcase_sfx.wav")
    print("音：", make_audio(track, n, events, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "shizuku_showcase.mp4")], check=True)
    os.remove(silent)
    subprocess.run([sys.executable, os.path.join(HERE, "vertical.py"), os.path.join(out, "shizuku_showcase.mp4"),
                    os.path.join(out, "shizuku_showcase_vertical.mp4"), "--top", "shizuku", "--bottom", "shizuku"],
                   check=True)


if __name__ == "__main__":
    main()
