# -*- coding: utf-8 -*-
"""雷神 ノア 技紹介 — 60fps・横 1920×1080・効果音つき（相手は練習用の bot君）。全 10 技。

  python3 noa_showcase.py           → out/noa_showcase.mp4（縦長版は立ち絵 ref/noa_vs_art.png があれば作る）
  python3 noa_showcase.py --sheet   → out/noa_showcase_sheet.png（確認用のコマ一覧）

雷槍は能力（雷）で作るもの：ふだんは持たず、戦うときだけ手に雷を落として形にし、終わると光の粒に還す。

  0.0–2.2    登場：床に雷の陣 → 落雷の中から現れる（素手）→ 手に雷が落ちて雷槍が形を成す
  2.3        ① 雷迅突：雷になって一瞬で間合いを詰め、突く
  3.2        ② 雷槍連撃：素早い 4 連の突き → 5 撃目で押し飛ばす
  4.4        ③ 迅雷斬：横一閃の金の弧
  5.4        ④ 雷閃跳：高く跳び、急降下の突きで床ごと穿つ
  6.9        ⑤ 雷幕：槍を突き立てて雷の半球を張り、光弾を防ぐ
  8.0        ⑥ 雷鎖：雷の鎖で縛る
  8.6        ⑦ 雷化・瞬雷：雷になって背後へ → 一突きで鎖ごと打ち抜く → 元の位置へ
  9.7        ⑧ 雷鳴波：雷の衝撃波（3 重の輪）
  10.6       ⑨ 天雷召：雷雲を呼び、連続の落雷
  12.2       ⑩ 必殺 雷神ノ裁：空に巨大な雷槍 → 投げ下ろして突き立てる → 舞台の端まで吹き飛ばす（土煙）
  14.4–      決め：槍を床に突き立て、雷の陣 → 槍は光の粒に還る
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
import noa
import speedfx
import stage
import ui_kit
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, silhouette, SHAKE, OUT_W, OUT_H
from fight3 import G, STANCE, WINDUP, CHARGE_UP, GUARD, CROUCH, PALM, DASH, W
from fight5 import ksample, draw_char, LEGS, CX, fr
from fxconf import FX
from knockfx import KnockFX
from legs import LegSolver
from motion import Strike
from noa_fx import (city_stage, Bolt, Crackle, Rune, Pillar, Thrust, Sweep, Dome, Chains, Shock, GiantSpear, sparks,
                    GOLD, CORE)
from raijin_title import RaijinTitle
from shizuku_showcase import Orb, knock_path
from cutin import CutIn, N as CUT_N

HERE = os.path.dirname(os.path.abspath(__file__))
END = 16.40
X0 = -80                                     # ノアの最初の位置（舞台の中央から）

# ---- ポーズ（sw：槍の向き。90＝下・180＝前・270＝上）
N_LOW0 = W(CROUCH, face="closed")
# デフォルトは棒立ち（余裕のある立ち姿）：足をそろえ、背すじを伸ばしてわずかに反り、腕は下ろしたまま。
# 槍は片手で軽く持ち、穂先を上にまっすぐ立てる
N_REST = W(STANCE, lean=-3, hip=(0, -28.0), f_foot=(-3, G), b_foot=(3, G), f_up=96, f_low=104, b_up=86, b_low=96)
N_IDLE = W(N_REST, face="closed")
N_OPEN = W(N_REST, face="normal", f_up=140, f_low=170)
N_KAMAE = W(N_REST, sw=268, face="normal")
N_PRE = W(WINDUP, sw=200)
N_THRUST = W(PALM, sw=180, face="shout")
N_THRUST2 = W(PALM, sw=180, lean=18, face="shout")
N_DASH = W(DASH, sw=185, f_up=150, f_low=170)
N_LOW = W(CROUCH, sw=180)
N_HIGH = W(CHARGE_UP, sw=275, face="glow")
N_BACK = W(WINDUP, sw=250)
N_SWEEP = W(PALM, sw=140, face="shout")
N_DIVE = W(PALM, sw=120, face="shout")
N_LAND = W(CROUCH, sw=110, face="shout")
N_PLANT = W(N_REST, sw=92, f_up=110, f_low=130)
N_PLANT2 = W(N_PLANT, face="closed")

# ---- 時刻
RUNE0, STRIKE_IN = 0.20, 0.85
SPEAR_FORM, SPEAR_OFF = 1.45, 15.30
DASH1 = (2.45, 2.52)
COMBO = [3.30, 3.42, 3.54, 3.66]
COMBO_F = 3.86
SWEEP = 4.68
JUMP, DIVE, IMPACT = 5.55, 5.88, 6.02
SHOTS = [(7.00, 7.16), (7.15, 7.31), (7.30, 7.46)]
DOME = (6.92, 7.78)
CHAIN, CHAIN_HIT = 8.08, 8.20
BLINK1, STRIKE7, BLINK2 = (8.75, 8.83), 8.95, (9.30, 9.38)
WAVE = (9.95, 10.20)
SKY0, SKYB, SKY_BIG, SKY1 = 10.70, [11.05, 11.20, 11.35, 11.50], 11.70, 12.05
CUT_S = 12.20                                # 必殺のカットイン（この間は時間が止まる）
RISE = (12.32, 12.60)                        # 下半身を雷に変えて空へ昇る
ULT_FORM, THROW, ULT_LAND = 12.62, 13.12, 13.30
DESC = (13.72, 13.86)                        # 雷になって地上へ戻る
THUNDER_BODY = (12.28, 13.94)                # 下半身が雷になっている間
SPEAR_BACK = 13.96                           # 手に槍が戻る
SKY_POS = (10, -86)
V_PLANT = 14.55

HITS = [(DASH1[1], "thrust", 1, 3)] + [(t, "jab", 1, 2) for t in COMBO] + [(COMBO_F, "thrust2", 2, 5),
        (SWEEP, "sweep", 2, 5), (IMPACT, "dive", 2, 6)] + [(th, "block", 0, 2) for _, th in SHOTS] + \
       [(CHAIN_HIT, "chain", 1, 3), (STRIKE7, "blink", 2, 5), (WAVE[1], "wave", 2, 5)] + \
       [(t, "sky", 1, 1) for t in SKYB] + [(SKY_BIG, "sky2", 2, 5), (ULT_LAND, "ult", 3, 10)]
STRIKES = [Strike(DASH1[1], "punch", 1.1, 0.07)] + [Strike(t, "punch", 0.9, 0.05) for t in COMBO] + \
          [Strike(COMBO_F, "punch", 1.2, 0.08), Strike(SWEEP, "punch", 1.1, 0.08), Strike(STRIKE7, "punch", 1.1, 0.07),
           Strike(WAVE[0], "punch", 1.2, 0.08), Strike(THROW, "throw", 1.2, 0.10)]
TITLES = [(2.22, "雷迅突", 46), (3.12, "雷槍連撃", 60), (4.33, "迅雷斬", 50), (5.32, "雷閃跳", 58), (6.82, "雷幕", 60),
          (7.92, "雷鎖", 40), (8.55, "雷化・瞬雷", 52), (9.62, "雷鳴波", 54), (10.55, "天雷召", 80)]


def n_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, N_LOW0, (X0, 0))
    add(STRIKE_IN + 0.05, N_LOW0, (X0, 0))
    add(1.25, N_IDLE, (X0, 0), ease="out")                       # 落雷の中から立ち上がる
    add(SPEAR_FORM - 0.1, N_OPEN, (X0, 0), ease="out")           # 手を前へ（雷を受ける）
    add(SPEAR_FORM + 0.1, N_OPEN, (X0, 0))
    add(1.80, N_KAMAE, (X0, 0), ease="out")
    add(2.32, N_KAMAE, (X0, 0))
    add(2.40, N_LOW, (X0 + 2, 0), ease="out")                    # ① 雷迅突
    add(DASH1[0], N_DASH, (X0 + 6, 0), ease="in")
    add(DASH1[1] - 0.001, N_DASH, (-2, 0), ease="lin")
    add(DASH1[1], N_THRUST, (0, 0), ease="out2")
    add(2.80, N_THRUST2, (0, 0))
    add(3.02, N_KAMAE, (0, 0), ease="out")
    x = 0                                                          # ② 雷槍連撃
    for j, t in enumerate(COMBO):
        add(t - 0.07, N_PRE, (x, 0), ease="out")
        x += 2
        add(t, N_THRUST, (x, 0), ease="in")
    add(COMBO_F - 0.10, N_PRE, (x, 0), ease="out")
    add(COMBO_F, N_THRUST2, (x + 4, 0), ease="in")
    add(4.12, N_THRUST2, (x + 4, 0))
    add(4.30, N_KAMAE, (12, 0), ease="out")
    add(SWEEP - 0.18, N_BACK, (10, 0), ease="out")               # ③ 迅雷斬
    add(SWEEP, N_SWEEP, (18, 0), ease="in")
    add(4.95, N_SWEEP, (18, 0))
    add(5.20, N_KAMAE, (18, 0), ease="out")
    add(JUMP - 0.10, N_LOW, (18, 0), ease="out")                 # ④ 雷閃跳
    add(JUMP + 0.12, N_HIGH, (26, -64), ease="out")
    add(DIVE - 0.06, N_HIGH, (32, -88), ease="out")
    add(DIVE, N_DIVE, (34, -84), ease="io")
    add(IMPACT, N_LAND, (44, 0), ease="in2")
    add(6.40, N_LAND, (44, 0))
    add(6.58, N_KAMAE, (44, 0), ease="out")
    add(6.66, N_DASH, (40, 0), ease="out")                        # 後ろへ跳び退く
    add(6.84, N_DASH, (-6, 0), ease="out")
    add(DOME[0], N_PLANT, (-8, 0), ease="out")                    # ⑤ 雷幕：槍を突き立てる
    add(DOME[1], N_PLANT, (-8, 0))
    add(7.92, N_KAMAE, (-8, 0), ease="out")
    add(CHAIN - 0.08, N_PRE, (-8, 0), ease="out")                 # ⑥ 雷鎖
    add(CHAIN, N_THRUST, (-6, 0), ease="in")
    add(8.55, N_THRUST, (-6, 0))
    add(BLINK1[0] - 0.05, N_HIGH, (-6, 0), ease="out")            # ⑦ 雷化・瞬雷
    add(BLINK1[0], N_HIGH, (-6, 0))
    add(BLINK1[1] - 0.001, N_HIGH, (-6, 0))
    add(BLINK1[1], N_PRE, (92, 0), ease="lin")
    add(STRIKE7, N_THRUST, (86, 0), ease="in")
    add(BLINK2[0], N_THRUST, (86, 0))
    add(BLINK2[1] - 0.001, N_THRUST, (86, 0))
    add(BLINK2[1], N_KAMAE, (-6, 0), ease="lin")
    add(WAVE[0] - 0.20, N_PRE, (-6, 0), ease="out")               # ⑧ 雷鳴波
    add(WAVE[0], N_THRUST2, (-2, 0), ease="in")
    add(10.35, N_THRUST2, (-2, 0))
    add(10.50, N_KAMAE, (-4, 0), ease="out")
    add(SKY0 - 0.05, N_HIGH, (-4, 0), ease="out")                 # ⑨ 天雷召
    add(SKY1, N_HIGH, (-4, 0))
    add(12.15, N_KAMAE, (-4, 0), ease="out")
    add(CUT_S, N_KAMAE, (-4, 0), ease="out")                      # ⑩ 雷神ノ裁
    add(RISE[0], N_LOW, (-4, 0), ease="out")                      # 沈んで
    add(RISE[1], N_HIGH, SKY_POS, ease="out2")                    # 下半身を雷に変えて空へ
    add(THROW - 0.10, N_HIGH, SKY_POS)
    add(THROW, N_DIVE, (SKY_POS[0] + 4, SKY_POS[1]), ease="in")   # 振り下ろして大槍を落とす
    add(DESC[0], N_DIVE, (SKY_POS[0] + 4, SKY_POS[1]))
    add(DESC[1], N_LAND, (2, 0), ease="in2")                      # 雷になって地上へ
    add(14.08, N_LAND, (2, 0))
    add(14.28, N_KAMAE, (2, 0), ease="out")
    add(V_PLANT - 0.25, N_KAMAE, (2, 0))
    add(V_PLANT, N_PLANT, (2, 0), ease="in")                       # 決め
    add(SPEAR_OFF + 0.2, N_PLANT2, (2, 0), ease="out")
    add(END + 1, N_PLANT2, (2, 0))
    return k


def hidden(t):
    return t < STRIKE_IN or any(a <= t < b for a, b in (DASH1, BLINK1, BLINK2))


def facing_right(t):
    return not (BLINK1[1] <= t < BLINK2[1])


def spear_on(t):
    return SPEAR_FORM + 0.04 <= t < SPEAR_OFF and not (ULT_FORM <= t < SPEAR_BACK)


def thunder_cut(t):
    """下半身を雷に変える度合い（0＝脚あり・1＝腰から下がすべて雷）"""
    a, b = THUNDER_BODY
    if not a <= t < b:
        return 0.0
    return min(1.0, (t - a) / 0.08, (b - t) / 0.08)


def thunder_legs(im, waist, k):
    """腰（画像内の y＝waist）から下を k の割合で消し、切り口を金に光らせる"""
    a = np.array(im)
    h = a.shape[0]
    cut = int(round(h - k * (h - waist)))
    a[cut:, :, 3] = 0
    for j, s_ in ((1, 0.85), (2, 0.6), (3, 0.35)):
        y = cut - j
        if 0 <= y < h:
            m = a[y, :, 3] > 0
            a[y, m, :3] = (a[y, m, :3] * (1 - s_) + np.array(CORE if j == 1 else GOLD[3]) * s_).astype(np.uint8)
    return Image.fromarray(a, "RGBA"), cut


# ------------------------------------------------------------------ bot君
XB = 24
BX = [(0, XB), (DASH1[1], XB), (2.70, XB + 6), (COMBO[0], XB + 6), (COMBO[0] + 0.08, XB + 8), (COMBO[1], XB + 8),
      (COMBO[1] + 0.08, XB + 10), (COMBO[2], XB + 10), (COMBO[2] + 0.08, XB + 12), (COMBO[3], XB + 12),
      (COMBO[3] + 0.08, XB + 14), (COMBO_F, XB + 14), (COMBO_F + 0.26, XB + 22), (SWEEP, XB + 22),
      (SWEEP + 0.42, XB + 34), (IMPACT, XB + 34), (IMPACT + 0.3, XB + 40), (STRIKE7, XB + 40), (STRIKE7 + 0.22, XB + 34),
      (WAVE[1], XB + 34), (WAVE[1] + 0.42, XB + 48), (99, XB + 48)]
X_ULT = XB + 48
KNOCK_D = 72
HOPS = [(COMBO_F, 0.26, 8), (SWEEP, 0.42, 16), (IMPACT, 0.30, 10), (WAVE[1], 0.42, 12)]


def _interp(pts, t):
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return v0 + (v1 - v0) * (1 - (1 - u) ** 2)
    return pts[-1][1]


def bot_state(t):
    x = _interp(BX, t)
    y = 0.0
    rot = 0
    P = bot.pose("idle", t)
    if 1.9 <= t < 2.35:
        P = bot.pose("taunt", t)
    hits = [(DASH1[1], "hit", 0.28), (COMBO[0], "hit", 0.1), (COMBO[1], "hit2", 0.1), (COMBO[2], "hit", 0.1),
            (COMBO[3], "hit2", 0.16), (STRIKE7, "hit2", 0.30)]
    for th, name, dur in hits:
        if th <= t < th + dur:
            P = bot.pose(name, t)
            P["flip"] = th != STRIKE7
            P["flash"] = t - th < 3 / FPS
    for th, dur, h in HOPS:                                         # 押し飛ばされて小さく跳ねる
        if th <= t < th + dur:
            u = (t - th) / dur
            y = -h * 4 * u * (1 - u)
            P = bot.pose("launch" if u < 0.45 else "hit", t)
            P["flip"] = True
            P["flash"] = u < 0.06
            if h >= 16:
                P = bot.pose("tumble" if 0.2 < u < 0.8 else "launch", t)
                rot = int(360 * min(1.0, max(0.0, (u - 0.2) / 0.6))) if 0.2 < u < 0.8 else 0
    if SWEEP + 0.42 <= t < 5.1 or IMPACT + 0.3 <= t < 6.7:
        P = bot.pose("idle", t)
        P["face"] = "dizzy"
    for ts, th in SHOTS:                                            # 光弾を撃つ
        if ts - 0.06 <= t < ts + 0.10:
            P = bot.pose("getup", t)
            P["face"] = "smug"
    if SHOTS[-1][1] + 0.1 <= t < 7.9:
        P = bot.pose("guard", t)
        P["face"] = "hit"
    if CHAIN_HIT <= t < STRIKE7:                                    # 雷の鎖で縛られてもがく
        k = int(t * FPS) // 3
        P = bot.pose("hit" if k % 2 else "hit2", t)
        P["face"] = "dizzy"
        P["flash"] = k % 5 == 0
        x += (k % 2) * 1.0 - 0.5
    if WAVE[1] + 0.42 <= t < SKY0:
        P = bot.pose("idle", t)
        P["face"] = "dizzy"
    if SKY0 <= t < SKYB[0]:
        P = bot.pose("guard", t)
        P["face"] = "hit"
        x += 0.5 * math.sin(t * 80)
    if SKYB[0] <= t < SKY_BIG + 0.5:                                # 落雷でしびれる
        k = int(t * FPS) // 3
        P = bot.pose("hit" if k % 2 else "hit2", t)
        P["face"] = "dizzy"
        P["flash"] = any(0 <= t - tb < 4 / FPS for tb in SKYB + [SKY_BIG])
        y = -2 * (k % 2)
    if SKY_BIG + 0.5 <= t < ULT_LAND:                               # 空の巨大な槍を見上げて震える
        P = bot.pose("guard", t)
        P["face"] = "ouch"
        x += 0.7 * math.sin(t * 90)
    if t >= ULT_LAND:
        u = t - ULT_LAND
        dx, y, state = knock_path(u, KNOCK_D)
        x = X_ULT + dx
        if state == "fly":
            P = bot.pose("launch", t)
            P["flip"] = True
            P["flash"] = u < 0.06
            y -= 6 * (1 - u / 0.29)
        elif state == "bounce":
            P = bot.pose("tumble", t)
            rot = int(360 * (u - 0.29) / 0.23)
        else:
            P = bot.pose("down", t)
            if t >= 14.9:
                P = bot.pose("reboot", t) if t < 15.6 else bot.pose("off", t)
    P["rot"] = P.get("rot", 0) + rot
    return P, x, y, rot


# ------------------------------------------------------------------ カメラ
def cam_target(t, nx, bx, ny):
    if t < 2.2:
        return nx + 6, GROUND - 40, 2.0
    if JUMP <= t < IMPACT + 0.2:
        return (nx + bx) / 2, GROUND - 60, 1.25
    if RISE[0] <= t < DESC[1] + 0.1:
        return (nx + bx) / 2, 124, 1.0
    if SKY0 <= t < ULT_LAND:
        return (nx + bx) / 2, GROUND - 60, 1.05
    if ULT_LAND <= t < 14.3:
        return (nx + bx) / 2 + 10, GROUND - 52, 1.0
    if t >= 14.3:
        return nx + 4, GROUND - 40, 1.9
    z = max(1.25, min(1.9, 300 / (abs(nx - bx) + 100)))
    return (nx + bx) / 2, GROUND - 46, z


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    nk = n_keys()
    hits = {fr(t): (kind, fl, stop) for t, kind, fl, stop in HITS}
    bg = city_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(31)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    solver = LegSolver(LEGS, True)
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    zoom = Spring(0.12, 0.35, 2.0)
    camx, camy = float(CX + X0 + 6), float(GROUND - 40)
    prev_lean = prev_hip = prev_b = None
    hist = []
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    shocks = []
    live, obj = {}, {}
    track, events = [], []
    titles = [(t0, RaijinTitle(nm, "雷術", q=4), hold) for t0, nm, hold in TITLES]
    cut = CutIn("noa", "必殺", "雷神ノ裁", (240, 190, 60), side=-1)
    cut_left, cut_done = 0, False
    plate = ui_kit.name_plate("noa", "雷神 ノア", 1, size=120)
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
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[1])]
            invert = new_hit[1] >= 3
        stopped = stop_left > 0 or cut_left > 0
        right = facing_right(t)

        # ---- ノア
        p, pos, rot, sq = ksample(nk, t)
        p = dict(p)
        sw_ = p.get("sw")
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        p["sw"] = sw_
        p = solver.step(p, pos, rot, stopped)
        for ev in solver.events:
            if not hidden(t):
                events.append((n_out, "n", ev, 0))
        solver.events.clear()
        p["no_spear"] = not spear_on(t)
        dl = p["lean"] - prev_lean if prev_lean is not None and not stopped else 0.0
        prev_lean = p["lean"]
        sgn = 1 if right else -1
        hip_w = (pos[0] + sgn * p["hip"][0], pos[1] + p["hip"][1])
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = hip_w[0] - prev_hip[0], hip_w[1] - prev_hip[1]
        prev_hip = hip_w
        fwd = vx * sgn
        if not stopped:
            hsp.step(max(-4, min(9, fwd * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
            csp.step(max(-3, min(9, fwd * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
        power = 2.5 + math.sin(n_out * 0.3) if (SKY0 <= t < DESC[1] or STRIKE_IN <= t < 1.3) else 0.0
        p["hair"] = hsp.x + 0.8 * math.sin(n_out * 0.05) + power + (1.5 if t >= V_PLANT else 0)
        p["cape"] = csp.x + power * 0.7
        im, xy, hip, hand, chest = draw_char(noa, p, pos, rot, 1 + sq * 0.6, 1 - sq, right, flash > 0)
        tk = thunder_cut(t)
        legs_y = None
        if tk > 0:                                                    # 下半身が雷になる
            im, cut_y = thunder_legs(im, int(round(hip[1] - xy[1])) + 1, tk)
            legs_y = xy[1] + cut_y
        if not stopped:
            hist.append((im, xy, math.hypot(vx, vy)))
            hist = hist[-6:]
        live["hand"], live["chest"], live["hip"] = hand, chest, hip
        tip = (hand[0] + sgn * 20, hand[1])

        # ---- bot君
        bP, bxr, by, brot = bot_state(t)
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
                d_ = obj.get("dome")
                if d_ is not None:
                    d_.block(d_.x + d_.r * 0.8, GROUND - d_.r * 0.6)
                shake_left, shake_amp = 6, 1.0
            else:
                big = fl >= 2
                side = -1 if kind == "blink" else 1
                hp_ = (bc[0] - side * 4, bc[1])
                fx.add(sparks(rng, *hp_, 40 if big else 18, 4.2 if big else 3.0, dir=0.0 if side > 0 else math.pi,
                              spread=1.2))
                fx.add(Crackle(lambda: live["bot"], 18 if big else 10, r=10, n=2, seed=f_src, h=10))
                if big:
                    shocks.append([hp_[0], hp_[1], 0, 0.7, GOLD[2]])
                if kind == "ult":
                    shake_left, shake_amp = 30, 3.6
                    fx.add(Pillar(bc[0], 8, life=30, seed=90, top=-40))
                    fx.add(fx5.Ring(bc[0], GROUND, 80, CORE, 24, sq=0.25))
                    fx.add(sparks(rng, bc[0], GROUND - 6, 120, 5.5, dir=-math.pi / 2, spread=1.6, life=(18, 44)))
                    fx.add(vb.GroundCrack(bc[0], rng, grow=18, n=10, reach=130))
                elif big:
                    shake_left, shake_amp = 12, 2.0
                if kind in ("ult", "sweep", "wave"):
                    kfx.launch("b", lambda: (live["bot"][0], live["bot"][1] + 4, *live["botv"]))
                if kind == "blink" and "chains" in obj:
                    obj.pop("chains").break_()

        if not stopped:
            for kind, k in kfx.step("b", bhip, (bxr, by), bvx, bvy, ULT_LAND + 0.52 <= t < ULT_LAND + 1.0, False):
                events.append(("kfx", n_out, "b", kind, k))
                if kind == "crash":
                    shake_left, shake_amp = max(shake_left, int(10 + 6 * k)), max(shake_amp, 1.2 + 1.0 * k)
                    zpunch = max(zpunch, 0.04 * k)
                elif kind == "settle":
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1.0 * k)
            xn = CX + X0
            # ==== 登場：雷の陣 → 落雷 → 雷槍が形を成す
            if f_src == fr(RUNE0):
                fx.add(Rune(xn, 34, fr(2.2 - RUNE0), seed=3))
            if fr(RUNE0) <= f_src < fr(STRIKE_IN) and f_src % 5 == 0:
                fx.add(Bolt((xn + rng.uniform(-30, 30), GROUND - 1), (xn + rng.uniform(-10, 10), GROUND - rng.uniform(10, 30)),
                            life=6, w=1, seed=f_src, branches=0, jit=2))
            if f_src == fr(STRIKE_IN):
                fx.add(Pillar(xn, 5, life=22, seed=1, top=-30))
                fx.add(fx5.Ring(xn, GROUND, 40, GOLD[3], 18, sq=0.25))
                fx.add(sparks(rng, xn, GROUND - 4, 60, 4.0, dir=-math.pi / 2, spread=1.5))
                fx.add(Crackle(lambda: live["hip"], 40, r=10, n=3, seed=2))
                shake_left, shake_amp = 16, 2.6
            if f_src == fr(SPEAR_FORM - 0.12):
                fx.add(Bolt((hand[0] + 14, -20), (hand[0], hand[1]), life=10, w=2, seed=7, branches=3, jit=4))
            if f_src == fr(SPEAR_FORM):
                fx.add(sparks(rng, hand[0], hand[1], 40, 3.0))
                fx.add(fx5.Ring(hand[0], hand[1], 18, GOLD[3], 12, sq=1.0))
                fx.add(Crackle(lambda: live["hand"], 30, r=10, n=2, seed=8, h=20))
                shake_left, shake_amp = 8, 1.4
            # ==== ① 雷迅突
            if f_src == fr(DASH1[0]):
                fx.add(Bolt((hip[0], hip[1] - 10), (CX - 2, hip[1] - 10), life=14, w=2, seed=11, branches=3, jit=4))
                fx.add(sparks(rng, hip[0], GROUND - 2, 16, 2.2, dir=-math.pi / 2 - 0.5, spread=0.6))
            if f_src == fr(DASH1[1]) - 1:
                fx.add(Thrust(hand[0], hand[1], 1, length=50, life=10, w=4))
            # ==== ② 雷槍連撃
            for j, tc in enumerate(COMBO + [COMBO_F]):
                if f_src == fr(tc) - 1:
                    big = tc == COMBO_F
                    fx.add(Thrust(hand[0] + 4, hand[1] + (j % 2) * 3 - 1, 1, length=56 if big else 36, life=10 if big else 7,
                                  w=5 if big else 3))
                    if big:
                        fx.add(Bolt((hand[0], hand[1]), (hand[0] + 70, hand[1] + 2), life=10, w=2, seed=21, branches=4))
            # ==== ③ 迅雷斬
            if f_src == fr(SWEEP) - 3:
                fx.add(Sweep(chest[0] + 2, chest[1] + 4, 40, -150, 60, life=20, sq=0.45))
                fx.add(Bolt((chest[0] + 10, chest[1] + 14), (chest[0] + 70, chest[1] + 4), life=10, w=1, seed=31))
            # ==== ④ 雷閃跳
            if f_src == fr(JUMP):
                fx.add(fx5.Ring(hip[0], GROUND, 30, GOLD[3], 14, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 30, 3.0, dir=-math.pi / 2, spread=1.0))
                fx.add(Bolt((hip[0], GROUND), (hip[0] + 8, hip[1] - 40), life=10, w=2, seed=41))
            if fr(JUMP) < f_src < fr(IMPACT) and f_src % 2 == 0:
                fx.add(fx5.Particles([(hip[0] + rng.uniform(-3, 3), hip[1] + rng.uniform(-6, 6), 0, 0, 12,
                                       [GOLD[2], CORE][int(rng.integers(2))], 1)], drag=1.0))
            if f_src == fr(DIVE):
                fx.add(Bolt((tip[0], tip[1]), (bc[0] - 4, GROUND), life=8, w=2, seed=42, branches=2))
            if f_src == fr(IMPACT):
                fx.add(Pillar(hand[0] + 10, 5, life=22, seed=43, top=-40))
                fx.add(fx5.Ring(hand[0] + 10, GROUND, 60, CORE, 20, sq=0.25))
                fx.add(sparks(rng, hand[0] + 10, GROUND - 4, 70, 4.6, dir=-math.pi / 2, spread=1.5))
                fx.add(vb.GroundCrack(hand[0] + 10, rng, grow=14, n=7, reach=70))
                fx.add(vb.Levitate(hand[0] + 10, rng, n=10, spread=30, life=60))
                shake_left, shake_amp = 22, 3.0
            # ==== ⑤ 雷幕 ← 光弾
            if f_src == fr(DOME[0]):
                obj["dome"] = fx.add(Dome(hip[0] + 2, 36, fr(DOME[1] - DOME[0]), rng))
                fx.add(fx5.Ring(hip[0], GROUND, 40, GOLD[3], 14, sq=0.25))
                fx.add(sparks(rng, hand[0], GROUND - 2, 30, 3.0, dir=-math.pi / 2, spread=1.2))
            if f_src == fr(DOME[1]):
                obj.pop("dome", None)
            for ts, th in SHOTS:
                if f_src == fr(ts):
                    d_ = obj.get("dome")
                    tx = (d_.x + d_.r * 0.8) if d_ is not None else hip[0] + 30
                    fx.add(Orb((bc[0] - 8, bc[1] - 6), (tx, GROUND - (d_.r * 0.6 if d_ else 20)), fr(th) - fr(ts), 2.6, rng))
            # ==== ⑥ 雷鎖
            if f_src == fr(CHAIN):
                obj["chains"] = fx.add(Chains(lambda: (live["hand"][0] + 12, live["hand"][1]), lambda: (live["bot"][0], GROUND - 8),
                                              fr(CHAIN_HIT) - fr(CHAIN), fr(STRIKE7) - fr(CHAIN) + 4, rng))
                fx.add(sparks(rng, tip[0], tip[1], 20, 2.4))
            # ==== ⑦ 雷化・瞬雷
            if f_src == fr(BLINK1[0]):
                fx.add(Bolt((hip[0], hip[1] - 10), (bc[0] + 26, hip[1] - 14), life=12, w=3, seed=51, branches=4, jit=5))
                fx.add(Bolt((hip[0], hip[1] - 30), (hip[0] + 2, -10), life=8, w=2, seed=52))
                fx.add(sparks(rng, hip[0], hip[1] - 12, 24, 2.8))
            if f_src == fr(BLINK1[1]):
                fx.add(fx5.Ring(hip[0], GROUND, 26, GOLD[3], 12, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 16, 2.4, dir=-math.pi / 2, spread=0.9))
            if f_src == fr(STRIKE7) - 1:
                fx.add(Thrust(hand[0], hand[1], -1, length=50, life=10, w=4))
            if f_src == fr(BLINK2[0]):
                fx.add(Bolt((hip[0], hip[1] - 10), (CX - 6, hip[1] - 12), life=12, w=2, seed=53, branches=3, jit=5))
            if f_src == fr(BLINK2[1]):
                fx.add(fx5.Ring(hip[0], GROUND, 24, GOLD[3], 12, sq=0.25))
            if BLINK1[0] - 0.1 <= t < BLINK1[0] and f_src % 2 == 0:
                fx.add(Crackle(lambda: live["hip"], 4, r=8, n=3, seed=f_src, h=30))
            # ==== ⑧ 雷鳴波
            if f_src == fr(WAVE[0]):
                fx.add(Shock(tip[0], bc[0] - 6, hand[1], fr(WAVE[1]) - fr(WAVE[0]), rng))
                fx.add(fx5.Ring(tip[0], tip[1], 14, CORE, 10, sq=1.0))
                shake_left, shake_amp = 8, 1.4
            # ==== ⑨ 天雷召
            if fr(SKY0) <= f_src < fr(SKY1) and f_src % 7 == 0:             # 雷雲の中で光る稲妻
                xx = rng.uniform(CX - 150, CX + 150)
                fx.add(Bolt((xx, -10), (xx + rng.uniform(-20, 20), 30 + rng.uniform(0, 30)), life=8, w=1, seed=f_src,
                            front=False, branches=1))
            if f_src == fr(SKY0):
                fx.add(Bolt((tip[0], tip[1] - 10), (tip[0] + 6, -20), life=14, w=3, seed=61, branches=4))
                fx.add(Crackle(lambda: (live["hip"][0], live["hip"][1] + 4), fr(SKY1 - SKY0), r=12, n=3, seed=62, h=40))
            for j, tb in enumerate(SKYB):
                if f_src == fr(tb):
                    xx = bc[0] + (-26, 20, -10, 8)[j]
                    fx.add(Pillar(xx, 2, life=14, seed=70 + j))
                    fx.add(sparks(rng, xx, GROUND - 2, 20, 3.0, dir=-math.pi / 2, spread=1.2))
                    shake_left, shake_amp = 8, 1.4
            if f_src == fr(SKY_BIG):
                fx.add(Pillar(bc[0], 6, life=24, seed=79, top=-40))
                fx.add(fx5.Ring(bc[0], GROUND, 50, CORE, 20, sq=0.25))
                fx.add(sparks(rng, bc[0], GROUND - 4, 70, 4.6, dir=-math.pi / 2, spread=1.5))
            # ==== ⑩ 雷神ノ裁：下半身を雷に変えて空へ → 大槍を形にして落とす → 雷になって地上へ
            if legs_y is not None and not hidden(t):                       # 腰から下の雷の尾
                if RISE[0] <= t < RISE[1] + 0.05:
                    ends = [(CX - 4 + rng.uniform(-3, 3), GROUND), (hip[0] - sgn * 8, legs_y + 40)]
                elif DESC[0] <= t < DESC[1]:
                    ends = [(CX + 2 + rng.uniform(-3, 3), GROUND), (hip[0] + sgn * 4, legs_y + 30)]
                else:
                    sway = 5 * math.sin(n_out * 0.25)
                    ends = [(hip[0] - sgn * 10 + sway, legs_y + 34), (hip[0] - sgn * 2 - sway, legs_y + 26)]
                for j, e_ in enumerate(ends):
                    fx.add(Bolt((hip[0] + (j - 0.5) * 3, legs_y - 1), e_, life=2, w=2 if j == 0 else 1, seed=f_src * 3 + j,
                                branches=1, jit=3))
                if f_src % 3 == 0:
                    fx.add(fx5.Particles([(hip[0] + rng.uniform(-5, 5), legs_y + rng.uniform(0, 20), rng.uniform(-0.4, 0.4),
                                           rng.uniform(0.2, 0.8), 12, [GOLD[2], CORE][int(rng.integers(2))], 1)], drag=0.96))
            if f_src == fr(RISE[0]):
                fx.add(fx5.Ring(hip[0], GROUND, 44, GOLD[3], 16, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 50, 4.0, dir=-math.pi / 2, spread=1.0))
                fx.add(Bolt((hip[0], GROUND), (hip[0] + 10, -20), life=12, w=3, seed=80, branches=4, jit=5))
                fx.add(vb.GroundCrack(hip[0], rng, grow=10, n=6, reach=40))
                shake_left, shake_amp = 12, 2.0
            if f_src == fr(ULT_FORM):                                      # 手の雷槍が空で巨大な槍へ
                fx.add(sparks(rng, hand[0], hand[1], 30, 3.0))
                fx.add(fx5.Ring(hand[0], hand[1], 20, GOLD[3], 12, sq=1.0))
                n_form = fr(THROW - 0.10) - f_src
                obj["giant"] = fx.add(GiantSpear(hip[0] + 36, hip[1] + 4, bc[0], n_form, fr(THROW) - fr(THROW - 0.10),
                                                 fr(ULT_LAND) - fr(THROW), 40, rng, L=80))
                fx.add(Bolt((hip[0] + 30, -20), (hip[0] + 36, hip[1] + 4), life=16, w=3, seed=81, branches=5))
            if fr(ULT_FORM) <= f_src < fr(THROW) and f_src % 6 == 0:
                fx.add(Crackle(lambda: live["hip"], 6, r=10, n=3, seed=f_src, h=40))
            if f_src == fr(THROW):
                fx.add(Bolt((hand[0], hand[1]), (hand[0] + 22, hand[1] + 8), life=8, w=2, seed=83, branches=2))
                fx.add(sparks(rng, hand[0] + 10, hand[1], 30, 3.4, dir=1.2, spread=0.8))
                shake_left, shake_amp = 8, 1.6
            if f_src == fr(DESC[0]):
                fx.add(Bolt((hip[0], hip[1]), (CX + 2, GROUND), life=12, w=3, seed=85, branches=4, jit=5))
            if f_src == fr(DESC[1]):
                fx.add(Pillar(CX + 2, 4, life=16, seed=86, top=-30))
                fx.add(fx5.Ring(CX + 2, GROUND, 40, GOLD[3], 16, sq=0.25))
                fx.add(sparks(rng, CX + 2, GROUND - 2, 50, 3.8, dir=-math.pi / 2, spread=1.3))
                shake_left, shake_amp = 10, 1.8
            if f_src == fr(SPEAR_BACK):                                    # 手に雷槍が戻る
                fx.add(sparks(rng, hand[0], hand[1], 24, 2.6))
                fx.add(Crackle(lambda: live["hand"], 14, r=8, n=2, seed=87, h=20))
            if fr(ULT_LAND + 0.4) <= f_src < fr(14.4) and f_src % 4 == 0:   # 突き立った跡から上る火の粉と煙
                xx = X_ULT + CX + rng.uniform(-8, 8)
                fx.add(fx5.Particles([(xx, GROUND - 4, rng.uniform(-0.2, 0.2), -rng.uniform(0.4, 0.9), 40,
                                       [GOLD[2], (90, 80, 110)][int(rng.integers(2))], 1.5)], drag=0.99))
            # ==== 決め
            if f_src == fr(V_PLANT):
                fx.add(Rune(hip[0], 30, fr(END - V_PLANT) + 30, seed=9))
                fx.add(fx5.Ring(hip[0], GROUND, 34, GOLD[3], 16, sq=0.25))
                fx.add(sparks(rng, hand[0], GROUND - 2, 30, 2.8, dir=-math.pi / 2, spread=1.2))
                shake_left, shake_amp = 8, 1.4
            if fr(V_PLANT) < f_src < fr(SPEAR_OFF) and f_src % 10 == 0:
                fx.add(Crackle(lambda: live["hand"], 6, r=4, n=1, seed=f_src, h=24))
            if f_src == fr(SPEAR_OFF):                                     # 槍は光の粒に還る
                pts = []
                for k in range(26):
                    yy = hand[1] - 12 + k * 1.3
                    pts.append((hand[0] + rng.uniform(-1, 1), yy, rng.uniform(-0.3, 0.3), -rng.uniform(0.3, 0.9),
                                int(rng.uniform(30, 60)), [GOLD[2], GOLD[3], CORE][k % 3], 1))
                fx.add(fx5.Particles(pts, grav=-0.01, drag=0.97))
                fx.add(Bolt((hand[0], hand[1]), (hand[0] + 2, -10), life=8, w=1, seed=99, branches=1))
            fx.update()
            vb.step_warps()

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip[0], bx, hip[1])
        camx += (tx_ - camx) * (0.25 if t < 0.5 else 0.12)
        camy += (ty_ - camy) * 0.15
        z = max(1.0, zoom.step(tz_ + (0.06 if stopped else 0.0)) + zpunch)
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
            dark = 0.0                                                     # 雷雲：空が暗くなる
            if SKY0 <= t < 14.1:
                dark = min(1.0, (t - SKY0) / 0.3) * (1 - max(0.0, (t - 13.7) / 0.4))
            fl_ = 0.0
            for tb, s_ in [(STRIKE_IN, 0.7), (IMPACT, 0.6), (SKY_BIG, 0.8), (ULT_LAND, 1.0), (RISE[0], 0.5), (DESC[1], 0.5)] + [(x, 0.35) for x in SKYB]:
                if tb <= t < tb + 0.2:
                    fl_ = max(fl_, s_ * (1 - (t - tb) / 0.2))
            bgf = bg
            if dark > 0 or fl_ > 0:
                a = np.asarray(bg).astype(np.float32)
                a[..., :3] *= (1 - 0.55 * dark)
                a[..., :3] += (np.array([255, 226, 150]) - a[..., :3]) * (0.45 * fl_)
                bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            bim, (bax, bay) = bot.sprite(bP)
            if brot:
                bim = bim.rotate(-brot, resample=Image.NEAREST, center=(bax, bay - 12))
            st.alpha_composite(bim, (int(round(bx - bax)), int(round(GROUND + by - bay - 2 + bot.lying_offset(bP)))))
            if not hidden(t):
                if hist and hist[-1][2] > 2.2 and not stopped:                # 金の残像
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist) > j:
                            gim, gxy, _ = hist[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, GOLD[2], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = im
                lit = (STRIKE_IN <= t < STRIKE_IN + 0.3) or (SPEAR_FORM <= t < SPEAR_FORM + 0.08) or \
                      (BLINK1[0] - 0.12 <= t < BLINK1[0] and (n_out // 2) % 2 == 0) or \
                      (RISE[0] <= t < DESC[1] and (n_out // 3) % 4 == 0)
                if lit:
                    body = Image.blend(im, silhouette(im, (255, 240, 190, 255)), 0.6)   # 雷をまとって明滅
                st.alpha_composite(body, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bgf, st)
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
            if new_hit is not None and new_hit[1] >= 2 and not invert:      # 大きな当たり：金に光る 1 コマ
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (255, 240, 200, 255)), 0.5)
            if invert:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            if 0.25 <= t < 2.10:                                           # 名前の板（登場の間・右下）
                u = min(1.0, (t - 0.25) / 0.2)
                ox = int(OUT_W - (plate.width + 50) * (1 - (1 - u) ** 3))
                pl = plate
                if t >= 1.9:
                    pl = plate.copy()
                    pl.putalpha(Image.fromarray((np.asarray(plate.getchannel("A")) * (1 - (t - 1.9) / 0.2)).astype(np.uint8)))
                frame.alpha_composite(pl, (ox, OUT_H - plate.height - 50))
            for t0, tt, hold in titles:
                tt.draw(frame, int(round((t - t0) * FPS)), hold, side=-1, y=150, margin=40)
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
    add(RUNE0, "r.circle.appear", "n", 0.8)
    add(RUNE0 + 0.05, "r.circle.spin", "n", 0.7, STRIKE_IN)
    add(0.1, "r.ult.charge", "n", 0.3, STRIKE_IN)
    add(STRIKE_IN, "r.laser.impact", "n", 1.2)
    add(STRIKE_IN, "k.barrier.break", "n", 0.6)
    add(SPEAR_FORM - 0.12, "r.laser.fire", "n", 0.8)
    add(SPEAR_FORM, "k.barrier.up", "n", 0.8)
    add(SPEAR_FORM + 0.02, "hit.light", "n", 0.8)
    add(1.9, "c.swing", "n", 0.7)
    add(DASH1[0], "r.windstep", "n", 1.2)
    add(DASH1[0], "k.dash", "n", 0.9)
    for t in COMBO:
        add(t - 0.04, "c.swing", "n", 0.7)
    add(COMBO_F - 0.05, "k.slash.swing", "n", 1.0)
    add(SWEEP - 0.06, "k.slash.swing", "n", 1.2)
    add(JUMP, "c.jump", "n", 1.0)
    add(JUMP, "r.windstep", "n", 0.8)
    add(DIVE, "r.laser.fire", "n", 0.9)
    add(DOME[0], "k.barrier.up", "n", 1.1)
    add(DOME[0] + 0.05, "x.clash.loop", "n", 0.4, DOME[1])
    add(DOME[1], "k.barrier.break", "n", 0.4)
    for ts, th in SHOTS:
        add(ts, "r.laser.fire", "b", 0.6)
    add(CHAIN, "r.chain.pass", "n", 1.1)
    add(BLINK1[0], "r.vanish", "n", 1.0)
    add(BLINK1[0], "r.windstep", "n", 1.0)
    add(BLINK1[1], "r.laser.impact", "n", 0.5)
    add(STRIKE7 + 0.01, "r.chain.break", "b", 1.0)
    add(BLINK2[0], "r.vanish", "n", 0.8)
    add(BLINK2[1], "r.laser.impact", "n", 0.4)
    add(WAVE[0] - 0.15, "r.laser.charge", "n", 0.6, WAVE[0])
    add(WAVE[0], "r.ring.open", "n", 1.1)
    add(WAVE[0], "k.beam.fire", "n", 0.6)
    add(SKY0, "r.ult.riser", "n", 0.8)
    add(SKY0, "r.laser.fire", "n", 0.9)
    add(SKY0 + 0.1, "r.rain", "c", 0.5, SKY1)
    for tb in SKYB:
        add(tb, "r.laser.impact", "b", 0.8)
    add(SKY_BIG, "r.laser.impact", "b", 1.3)
    add(RISE[0], "r.laser.fire", "n", 1.1)
    add(RISE[0], "r.windstep", "n", 1.0)
    add(RISE[0] + 0.02, "r.ult.riser", "n", 0.9)
    add(RISE[0] + 0.1, "x.clash.loop", "n", 0.35, DESC[1])
    add(ULT_FORM, "r.ult.charge", "n", 0.9, THROW)
    add(THROW, "r.ult.fire", "n", 1.0)
    add(DESC[0], "r.vanish", "n", 0.8)
    add(DESC[1], "r.laser.impact", "n", 0.8)
    add(SPEAR_BACK, "k.barrier.up", "n", 0.5)
    add(ULT_LAND, "r.final", "b", 1.1)
    add(ULT_LAND, "r.laser.impact", "b", 1.4)
    add(14.9, "hit.light", "b", 0.4)
    add(15.6, "r.laser.fade", "b", 0.6)
    add(V_PLANT, "c.land", "n", 1.0)
    add(V_PLANT, "r.circle.appear", "n", 0.8)
    add(SPEAR_OFF, "r.vanish", "n", 0.8)
    add(SPEAR_OFF, "r.laser.fade", "n", 0.6)
    return C


HIT_SOUNDS = {
    "thrust": [("k.slash.hit", 1.0), ("r.laser.impact", 0.5)], "jab": [("k.slash.hit", 0.7)],
    "thrust2": [("k.slash.heavy", 1.1), ("r.laser.impact", 0.7)], "sweep": [("k.slash.heavy", 1.2), ("k.barrier.break", 0.5)],
    "dive": [("r.laser.impact", 1.3), ("k.palm.hit", 0.8)], "block": [("r.laser.block", 1.0), ("k.guard", 0.6)],
    "chain": [("r.chain.pass", 0.6), ("hit.light", 0.6)], "blink": [("k.slash.heavy", 1.2), ("r.laser.impact", 0.6)],
    "wave": [("k.wave.hit", 1.2), ("r.laser.impact", 0.7)], "sky": [("hit.light", 0.6)], "sky2": [("k.palm.hit", 0.8)],
    "ult": [("k.star.shatter", 0.8), ("k.slash.heavy", 0.9)],
}


def make_audio(track, n, events, wav):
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
        _, xn_, xb_, cam, vw = track[min(i, len(track) - 1)]
        x = {"n": xn_, "b": xb_}.get(who, cam)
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
        elif len(ev) == 2:                                   # カットイン
            ic = ev[1]
            mix.play("ui.seam", ic / FPS, 0.0, 1.0)
            mix.play("ui.whoosh", (ic + 2) / FPS, 0.0, 0.9)
            mix.play("ui.name", (ic + 12) / FPS, 0.0, 1.1)
            mix.play("ui.whoosh", (ic + CUT_N - 8) / FPS, 0.0, 0.7)
    return mix.render(wav, n / FPS)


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
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.5, 0.9, 1.35, 1.5, 1.9, 2.53, 3.31, 3.87, 4.70, 5.0, 5.7, 5.95,
                                                      6.04, 6.5, 7.17, 7.5, 8.15, 8.4, 8.80, 8.96, 9.5, 10.05, 10.21,
                                                      11.06, 11.72, 12.4, 12.8, 13.0, 13.2, 13.5, 13.8, 13.9, 14.7, 15.32, 15.8]
        sheet(ts, os.path.join(out, "noa_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_noa_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "noa_showcase_sfx.wav")
    print("音：", make_audio(track, n, events, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "noa_showcase.mp4")], check=True)
    os.remove(silent)
    if os.path.exists(os.path.join(HERE, "ref", "noa_vs_art.png")):
        subprocess.run([sys.executable, os.path.join(HERE, "vertical.py"), os.path.join(out, "noa_showcase.mp4"),
                        os.path.join(out, "noa_showcase_vertical.mp4"), "--top", "noa", "--bottom", "noa"], check=True)


if __name__ == "__main__":
    main()
