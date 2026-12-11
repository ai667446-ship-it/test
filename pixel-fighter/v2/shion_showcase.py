# -*- coding: utf-8 -*-
"""紫苑（しおん）の技紹介 — 文字なし・約15秒・60fps・1920×1080・効果音つき。

  python3 shion_showcase.py           → out/shion_showcase.mp4
  python3 shion_showcase.py --sheet   → out/shion_showcase_sheet.png（確認用のコマ一覧）

相手は影の練習台（凪の体を黒い影にしたもの）。HUD・技名・対戦表示は出さない。
■ 流れ（動きの時計）
  0.0–1.0    寄りの紫苑。霊の玉が漂い、毒の粒が立ちのぼる → 刃がきらめく
  1.0–2.9    通常連撃：始動 → 踏み込み突き → 斬り上げ → 回転斬り → 蹴り → 刀を振り払って終了
  3.3–5.4    毒霧散布：画面を覆う紫の霧。霊の玉が相手の上で霧を吐き、霧の中を駆け抜けて斬る → 霧が爆ぜる
  5.6–7.2    毒蝕の印：刀を床に突き立てると、陣が床を走って 3 つ開き、棘の波が奥へ連なって最後に巨大な棘
  7.4–11.4   必殺 百花毒ノ舞：画面が暗くなり毒を集める → 解放 → 地上と宙を行き来する 7 連斬 → 背を向けて刀を払うと
             斬線が走り、蓮の輪と中央の巨大な蓮が咲いて連鎖爆発 → 花びらが降る
  11.4–      決めの立ち姿 → 暗転
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import motion
import nagi
import shion
import speedfx
import stage
import vfx_layer
from motion import Strike
from fxconf import FX
from anim import FPS, GROUND, TOP, MKey, Spring, ease, silhouette, bloom, compose_stage, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, GUARD, HIT, BLOWN, LIE, CROUCH, JUMP, W, LIE_Y
from fight5 import (S_ST, S_READY, S_DASH, S_THRUST, S_UPCH, S_UPSL, S_SPINPRE, S_SPIN, S_CHAMB, S_KICK, S_MISTPRE,
                    S_MIST, S_STAB, S_HIGH, S_FIN, SW_BACK, SW_CROUCH, LEGS, CX, ksample, draw_char, fr)

HERE = os.path.dirname(os.path.abspath(__file__))
PURPLE = (176, 96, 250)
PINK = [(236, 150, 220), (250, 196, 240), (200, 110, 230)]
END = 14.6


def air(p, **over):
    """宙の構え：足の位置の指定を外し、膝をたたむ"""
    d = dict(p)
    d.pop("f_foot", None)
    d.pop("b_foot", None)
    d.update(f_thigh=150, f_shin=118, b_thigh=132, b_shin=104, hip=(0, -28.5))
    d.update(over)
    return d


S_END = W(S_ST, f_up=120, f_low=200, sw=140, face="closed")          # 刀を振り払って止める（連撃の終わり）
S_FLICK = W(S_ST, lean=0, f_up=100, f_low=150, sw=60, face="closed")  # 背を向けて刀を払う（必殺の締め）
S_CALM = W(S_ST, face="closed")
# 必殺の 7 連斬（当たる時刻, 構え, 位置）。宙の斬撃は膝をたたむ
ULT = [(8.55, S_THRUST, (66, 0)), (8.70, air(S_UPSL), (70, -22)), (8.85, air(S_SPIN), (64, -36)),
       (9.00, S_SPIN, (68, 0)), (9.15, W(S_UPSL, sw=270), (70, 0)), (9.30, air(S_THRUST), (64, -26)),
       (9.48, S_SPIN, (70, 0))]
ULT_KIND = ["thrust", "up", "spin", "spin", "up", "thrust", "big"]
CUTS = 9.80                       # 斬線が走る
BLOOM = (9.86, 10.70)             # 蓮が咲く → 連鎖爆発が始まる
FINAL = 10.95
DIM = [(0.0, 0.0), (7.35, 0.0), (7.9, 0.62), (11.3, 0.62), (12.2, 0.0), (99, 0.0)]


def shion_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, S_CALM, (-40, 0))
    add(0.70, S_CALM, (-40, 0))
    add(0.82, S_ST, (-40, 0), ease="out")                    # 目を開く
    add(1.00, S_READY, (-44, 0), ease="out")                 # 始動
    add(1.18, S_DASH, (-4, 0), ease="in2")                   # 踏み込み
    add(1.26, S_THRUST, (12, 0), ease="out")
    add(1.38, S_UPCH, (12, 0))
    add(1.48, S_UPSL, (16, 0), ease="in")                    # 斬り上げ
    add(1.60, S_SPINPRE, (16, 0), ease="out")
    add(1.74, S_SPIN, (20, 0), ease="in")                    # 回転斬り
    add(1.86, S_CHAMB, (20, 0), ease="out")
    add(2.00, S_KICK, (22, 0), ease="in")                    # 蹴り
    add(2.20, S_ST, (18, 0), ease="out")
    add(2.38, S_END, (16, 0), ease="in")                     # 終了：刀を振り払う
    add(2.90, S_END, (16, 0))
    add(3.00, SW_BACK, (6, -8), ease="in2")
    add(3.18, S_ST, (-20, 0), ease="out2")
    add(3.35, S_MISTPRE, (-20, 0))
    add(3.50, S_MIST, (-18, 0), ease="in")                   # 毒霧散布
    add(4.30, W(S_MIST, lean=10), (-18, 0))
    add(4.50, S_READY, (-22, 0), ease="out")
    add(4.66, S_DASH, (38, 0), ease="in2")                   # 霧の中を駆け抜ける
    add(4.78, S_SPIN, (48, 0), ease="out")
    add(5.00, S_ST, (46, 0), ease="out")
    add(5.18, SW_BACK, (24, -8), ease="in2")
    add(5.38, S_ST, (-10, 0), ease="out2")
    add(5.62, S_STAB, (-10, 0), ease="in")                   # 毒蝕の印
    add(6.80, S_STAB, (-10, 0))
    add(7.05, S_ST, (-12, 0), ease="out")
    add(7.40, S_HIGH, (-14, 0), ease="out")                  # 必殺：毒を集める
    add(8.25, W(S_HIGH, lean=-12), (-14, 0))
    add(8.42, S_DASH, (52, 0), ease="in2")
    prev = (52, 0)
    for j, (th, pose, pos) in enumerate(ULT):
        if j:                                                 # 次の位置へ一瞬で跳ぶ（紫の筋と残像）
            add(th - 0.085, k[-1].pose, prev)
            pre = air(S_SPINPRE) if pos[1] < 0 else S_UPCH if "up" in ULT_KIND[j] else S_SPINPRE
            add(th - 0.07, pre, (pos[0] - 4, pos[1]), ease="out2")
        add(th, pose, pos, ease="in")
        prev = pos
    add(9.56, S_SPIN, (70, 0))
    add(9.62, SW_BACK, (40, -10), ease="in2")
    add(9.70, S_FLICK, (-6, 0), ease="out2")                 # 背を向けて刀を払う
    add(11.40, S_FLICK, (-6, 0))
    add(11.80, S_ST, (-6, 0), ease="out")
    add(12.30, W(S_ST, sw=215), (-6, 0))
    add(12.60, S_CALM, (-6, 0), ease="out")
    add(END + 1, S_CALM, (-6, 0))
    return k


def dummy_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (40, 0))
    add(1.20, GUARD, (40, 0), ease="out")
    add(1.26, W(GUARD, lean=-12), (43, 0), ease="out")
    add(1.40, GUARD, (43, 0))
    add(1.48, HIT, (46, -4), ease="in")
    add(1.60, W(HIT, lean=-10), (48, -2), ease="out")
    add(1.74, HIT, (51, 0), ease="in")
    add(1.86, W(HIT, lean=-10), (53, 0), ease="out")
    add(2.00, HIT, (55, 0), ease="in")
    add(2.18, BLOWN, (70, -16), ease="out2")
    add(2.34, W(BLOWN, lean=-14), (78, -6))
    add(2.46, CROUCH, (80, 0), ease="in2")
    add(2.90, STANCE, (78, 0), ease="out")
    add(3.95, GUARD, (78, 0), ease="out")                    # 霧に包まれる
    for tg in (4.12, 4.32, 4.52):
        add(tg, HIT, (78, 0), ease="in")
        add(tg + 0.1, GUARD, (78, 0), ease="out")
    add(4.78, HIT, (80, 0), ease="in")
    add(5.00, BLOWN, (90, -12), ease="out2")
    add(5.18, CROUCH, (92, 0), ease="in2")
    add(5.60, STANCE, (92, 0), ease="out")
    add(6.42, STANCE, (92, 0))
    add(6.50, HIT, (92, -4), ease="in")                      # 巨大な棘
    add(6.75, BLOWN, (92, -46), ease="out2")
    add(6.95, W(BLOWN, lean=-14), (92, -30))
    add(7.15, CROUCH, (92, 0), ease="in2")
    add(7.60, STANCE, (92, 0), ease="out")
    add(8.40, GUARD, (92, 0), ease="out")
    for (th, _, (x, y)), dy in zip(ULT, (0, -10, -18, -14, -20, -24, -20)):
        add(th, HIT if dy == 0 else BLOWN, (92, dy), ease="in")
        add(th + 0.06, W(BLOWN, lean=-14), (93, dy - 2), ease="out")
    add(9.80, W(BLOWN, lean=-20), (93, -24))                 # 毒で宙に縫い止められる
    add(FINAL, W(BLOWN, lean=-22), (93, -26))
    add(11.20, BLOWN, (98, -18), rot=-40, ease="out2")
    add(11.42, LIE, (100, LIE_Y), rot=-90, squash=0.25, ease="in2")
    add(11.52, W(LIE, f_up=220, f_low=240), (101, LIE_Y - 4), rot=-96, ease="out2")
    add(11.64, LIE, (101, LIE_Y), rot=-90, ease="in2")
    add(END + 1, LIE, (101, LIE_Y), rot=-90)
    return k


HITS = [(1.26, "block", 0, 2, 1), (1.48, "slash", 1, 3, 1), (1.74, "slash", 1, 3, 1), (2.00, "kick", 2, 6, 2),
        (4.12, "mist", 0, 1, 1), (4.32, "mist", 0, 1, 1), (4.52, "mist", 0, 1, 1), (4.78, "dslash", 2, 6, 2),
        (6.50, "spike", 2, 6, 2)] + \
    [(th, "uslash", 1, 2, 1) for th, _, _ in ULT[:-1]] + [(ULT[-1][0], "uslash", 2, 5, 2)] + \
    [(CUTS, "cuts", 2, 8, 2), (FINAL, "final", 3, 14, 3)]
STRIKES = [Strike(1.18, "dash", 0.8, 0.10), Strike(1.26, "punch", 1.0, 0.05), Strike(1.48, "upslash", 1.0, 0.06),
           Strike(1.74, "punch", 1.0, 0.07), Strike(2.00, "kick", 1.0, 0.07), Strike(3.50, "throw", 1.0, 0.10),
           Strike(4.78, "punch", 1.1, 0.05), Strike(5.62, "cast", 0.9, 0.08)] + \
    [Strike(th, "punch", 0.8, 0.04) for th, _, _ in ULT]
REACTS = [(t, {"block": 0.3, "mist": 0.3}.get(k, 0.55 * a)) for t, k, _, _, a in HITS]
SLASHES = [(1.26, "thrust", 0.9), (1.48, "up", 1.0), (1.74, "spin", 1.1), (4.78, "spin", 1.3)] + \
    [(th, kd, 1.15) for (th, _, _), kd in zip(ULT, ULT_KIND)]


class ScreenSlash(fx5.Effect):
    """画面を横切る斬線：細い光の筋が一瞬で走り、紫の縁を残して消える"""

    def __init__(self, cx, cy, ang, length, delay=0, life=16):
        self.c, self.a, self.L, self.delay, self.life = (cx, cy), math.radians(ang), length, delay, life + delay

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        k = self.t - self.delay
        if k < 0:
            return
        g = min(1.0, (k + 1) / 2)
        f = max(0.0, 1 - k / (self.life - self.delay))
        ux, uy = math.cos(self.a), math.sin(self.a)
        nx, ny = -uy, ux
        h = self.L / 2 * g
        p0 = (self.c[0] - ux * h, self.c[1] - uy * h)
        p1 = (self.c[0] + ux * h, self.c[1] + uy * h)
        for w, col, a in ((3.2, fx5.POISON[1], 200), (1.8, fx5.POISON[3], 235), (0.7, (255, 255, 255), 255)):
            w_ = w * (0.4 + 0.6 * f)
            L.front.polygon([p0, (self.c[0] + nx * w_, self.c[1] + ny * w_), p1,
                             (self.c[0] - nx * w_, self.c[1] - ny * w_)], fill=fx5.rgba(col, a * f))
        L.glows.append((self.c[0], self.c[1], self.L * 0.35, 0.35 * f))


class Streak(fx5.Effect):
    """一瞬で跳ぶときの紫の筋"""

    def __init__(self, p0, p1, life=8):
        self.p0, self.p1, self.life = p0, p1, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = 1 - self.t / self.life
        for w, col in ((3, fx5.POISON[1]), (1, fx5.POISON[3])):
            L.front.line([self.p0, self.p1], fill=fx5.rgba(col, 220 * f), width=w)


def dim_at(t):
    for (a, va), (b, vb) in zip(DIM, DIM[1:]):
        if a <= t < b:
            return va + (vb - va) * ease("io", (t - a) / (b - a))
    return 0.0


def cam_target(t, sh, dm):
    """(中心 x, 中心 y, ズーム)。寄り・引きは時刻で決め、あとでばねでなめらかにする"""
    mid = ((sh[0] + dm[0]) / 2, GROUND - 50)
    zd = max(1.0, min(1.5, 300 / (abs(dm[0] - sh[0]) + 130)))
    if t < 0.95:
        return sh[0] + 6, GROUND - 40, 2.1                        # 寄りの紫苑
    if 3.3 < t < 3.55:
        return sh[0] + 30, GROUND - 46, 1.55
    if 5.55 < t < 6.35:
        return (sh[0] + dm[0]) / 2, GROUND - 40, 1.25            # 床を走る陣
    if 7.35 < t < 8.35:
        return sh[0] + 4, GROUND - 42, 1.9                        # 必殺の溜め：寄る
    if 8.4 < t < 9.6:
        return dm[0] - 16, GROUND - 52, 1.45                      # 連斬：相手のまわりを追う
    if 9.6 < t < 10.6:
        return mid[0] + 8, GROUND - 52, 1.15                      # 蓮が咲く：引く
    if 10.6 < t < 11.4:
        return dm[0] - 20, GROUND - 56, 1.35
    if t > 11.8:
        return sh[0] + 14, GROUND - 42, 1.9                       # 決めの寄り
    return mid[0], mid[1], zd


def build(write, only=None):
    sk, dk = shion_keys(), dummy_keys()
    hits = {fr(t): (kind, fl, stop, amp) for t, kind, fl, stop, amp in HITS}
    bg = stage.background_ruins(TOP)
    a = np.array(bg).astype(np.float32)
    a[..., :3] *= np.array([0.22, 0.14, 0.32])
    bg_dark = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    SW, SH = bg.size
    rng = np.random.default_rng(77)
    fx = fx5.FXSet()
    bfx = vfx_layer.BattleFX()
    orbs = fx5.Orbs()
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    prev_lean = prev_hip = None
    hist = []
    zoom = Spring(0.12, 0.35, 2.1)
    camx, camy = float(CX - 34), float(GROUND - 40)
    flash = {"s": 0, "d": 0}
    hshake = None
    shake_left = shake_amp = sh_i = 0
    scr_flash = zpunch = 0.0
    shocks = []
    impact_now = None
    live = {}
    runes = {}
    track = []
    f_src, stop_left, n_out = 0, 0, 0
    total = fr(END)
    orb_target = None

    def slash_fx(kind, s, f):
        ch, h = live["schest"], live["shand"]
        cols = [fx5.POISON[1], fx5.POISON[2], fx5.POISON[3], fx5.POISON[4]]
        if kind == "thrust":
            fx.add(fx5.Arc(h[0] - 10, h[1] + 34, 34 * s, -80, 30, 4 * s, cols[1:], life=10, grow=2))
            bfx.add("strike", "poison", f, (h[0] + 2, h[1]), 1.0 * s)
        elif kind == "up":
            fx.add(fx5.Arc(ch[0] + 4, ch[1] - 2, 22 * s, 70, -165, 7 * s, cols, life=14, grow=4))
            bfx.add("k_upslash", "poison", f, (ch[0] + 12, ch[1] - 8), 0.8 * s)
        elif kind == "spin":
            fx.add(fx5.Arc(ch[0] + 2, ch[1] + 2, 26 * s, -150, 250, 7 * s, cols, life=15, grow=5, squash=0.45))
            bfx.add("k_slash", "poison", f, (ch[0] + 14, ch[1]), 0.85 * s)
        else:
            fx.add(fx5.Arc(ch[0] + 4, ch[1] - 2, 34, -120, 250, 10, cols, life=20, grow=5, squash=0.7))
            fx.add(fx5.Arc(ch[0] + 6, ch[1], 26, 120, -250, 6, cols[1:], life=18, grow=5, squash=0.5))
            bfx.add("k_mslash", "poison", f, (ch[0] + 16, ch[1] - 4), 1.0)

    def rise(x0, x1, n, cols=(fx5.POISON[2], fx5.POISON[3], fx5.TOXGREEN[2])):
        fx.add(fx5.Particles([(rng.uniform(x0, x1), GROUND - rng.uniform(0, 4), rng.uniform(-0.1, 0.1),
                               -rng.uniform(0.3, 0.8), int(rng.uniform(30, 60)), cols[int(rng.integers(len(cols)))],
                               rng.uniform(1, 1.8)) for _ in range(n)], drag=0.99))

    while f_src <= total:
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[2]
            amp = new_hit[3]
            zoom.v += 0.012 * amp
            if new_hit[1] >= 2:
                zpunch = max(zpunch, 0.06 * new_hit[1])
            A_ = 1.0 + 1.3 * amp
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * amp)]
            scr_flash = 0.12 + 0.10 * new_hit[1] + (0.2 if new_hit[0] == "final" else 0.0)
        stopped = stop_left > 0

        # ---- 紫苑と練習台
        p, pos, rot, sq = ksample(sk, t)
        p = dict(p)
        sw_ = p.get("sw")
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        if sw_ is not None:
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
        p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05) + (2.5 + math.sin(n_out * 0.3) if 7.4 < t < 8.4 else 0.0)
        p["cape"] = csp.x
        im, xy, hip, hand, chest = draw_char(shion, p, pos, rot, 1 + sq * 0.6, 1 - sq, True, flash["s"] > 0)
        spd = math.hypot(vx, vy)
        if spd > 30:                                             # 一瞬で跳んだ：筋を残す
            fx.add(Streak((live["schest"][0], live["schest"][1]), chest))
        hist.append((im, xy, min(spd, 6.0)))
        hist = hist[-6:]
        live["shand"], live["schest"], live["ship"] = hand, chest, hip
        q, qpos, qrot, qsq = ksample(dk, t)
        q = dict(q)
        q = motion.apply(q, motion.offsets(t, [], REACTS, FX, []), LEGS)
        if stopped and new_hit is None:
            qpos = (qpos[0] + (1 if n_out % 2 else -1) * 1.5, qpos[1])
        q["hair"], q["cape"] = 1.0, 0.0
        dim_, dxy, dhip, _, dchest = draw_char(nagi, q, qpos, qrot, 1 + qsq * 0.6, 1 - qsq, False)
        if flash["d"] > 0:
            dim_ = silhouette(dim_, (255, 252, 244, 255))
        else:                                                    # 影の練習台：黒い体に紫の縁
            rim = silhouette(dim_, (150, 100, 220, 255)).filter(ImageFilter.MaxFilter(3))
            rim.alpha_composite(silhouette(dim_, (30, 22, 48, 255)))
            dim_ = rim
        live["dchest"], live["dhip"] = dchest, dhip

        # ---- 当たり
        if new_hit:
            kind, fl, stop, amp = new_hit
            hp_ = (dchest[0] - 5, dchest[1] - 1)
            big = fl >= 2
            if kind == "block":
                bfx.add("impact_light", "poison", f_src, hp_, 0.7)
            elif kind == "mist":
                bfx.add("toxic_small", "poison", f_src, (dchest[0], dchest[1] - 2), 0.9)
                fx.add(fx5.Particles(fx5.burst(rng, *dchest, 12, 1.2, [fx5.POISON[3], fx5.TOXGREEN[2]], (14, 28), up=0.4)))
            else:
                bfx.add("impact_heavy" if big else "impact_light", "poison", f_src, hp_, 1.1 if big else 0.85)
                bfx.add("toxic_heavy" if kind in ("cuts", "final") else "toxic_small", "poison", f_src, hp_,
                        1.1 if kind in ("cuts", "final") else 0.65)
                fx.add(fx5.Particles(fx5.burst(rng, *hp_, 30 if big else 16, 4.0 if big else 3.0,
                                               [(255, 255, 240)] + fx5.POISON[2:] + [fx5.TOXGREEN[2]], (10, 26),
                                               dir=0.0, spread=1.1), grav=0.06))
                if big:
                    fx.add(fx5.Ring(hp_[0], hp_[1], 30, fx5.POISON[3], 12))
                    impact_now = ((im, xy), (dim_, dxy), hp_, 0.0)
                    shocks.append([hp_[0], hp_[1], 0, 0.6])
                if kind == "spike":
                    bfx.add("ground", "poison", f_src, (dhip[0], GROUND), 1.6)
                if kind == "final":
                    c_ = (dchest[0], dchest[1] - 2)
                    bfx.add("final", "poison", f_src, c_, 1.2)
                    bfx.add("ult_afterglow", "poison", f_src + 10, (c_[0], GROUND), 1.3)
                    fx.add(fx5.Particles(fx5.burst(rng, *c_, 120, 5.5, fx5.POISON[1:] + PINK, (24, 50), size=(1, 3)),
                                         grav=0.05))
                    fx.add(fx5.Ring(c_[0], c_[1], 70, (255, 255, 255), 16, sq=0.8))
                    fx.add(fx5.Ring(c_[0], c_[1], 50, fx5.POISON[3], 20, sq=0.8))
                    shocks.append([c_[0], c_[1], 0, 1.0])
                    shake_left, shake_amp = 24, 3
                flash["d"] = 2 if big else 1

        if not stopped:
            # ---- 0–1 秒：寄り。毒の粒が立ちのぼり、刃がきらめく
            if f_src < fr(1.0) and f_src % 3 == 0:
                rise(live["ship"][0] - 18, live["ship"][0] + 18, 2)
            if f_src == fr(0.78):
                bfx.add("anticip", "poison", f_src, lambda fs: live["shand"], 1.6)
                bfx.add("muzzle", "poison", f_src, lambda fs: live["shand"], 0.45)
            # ---- 斬撃
            for th, kind, s in SLASHES:
                if f_src == fr(th) - 3:
                    slash_fx(kind, s, f_src)
            if f_src == fr(2.00) - 3:
                fx.add(fx5.Arc(hip[0] + 6, hip[1] - 6, 18, 80, -130, 6, fx5.POISON[1:], life=13, grow=4))
                bfx.add("kick", "poison", f_src, (dchest[0] - 6, dchest[1]), 0.8)
            if f_src == fr(2.38) - 3:                             # 終了：振り払いの小さな弧と散る毒
                fx.add(fx5.Arc(chest[0] + 4, chest[1] + 4, 16, -40, 120, 4, fx5.POISON[2:], life=14, grow=4))
                fx.add(fx5.Particles(fx5.burst(rng, hand[0] + 8, hand[1] + 6, 16, 2.4, fx5.POISON[2:] + [fx5.TOXGREEN[2]],
                                               (14, 28), dir=0.6, spread=0.6), grav=0.1))
            # ---- 毒霧散布：画面を覆う霧、霊の玉が相手の上で霧を吐く
            if f_src == fr(3.50):
                for j, (yo, lf) in enumerate(((0, 150), (-14, 140), (-30, 130))):
                    m_ = fx5.Mist(hip[0] + 6, dhip[0] + 40, GROUND + yo, rng, frames=30 + 6 * j, life=lf)
                    fx.add(m_)
                bfx.add("toxic_heavy", "poison", f_src, (hand[0] + 10, hand[1]), 1.0)
                bfx.add("muzzle", "poison", f_src, lambda fs: live["shand"], 0.6)
                orb_target = 3.50
            if f_src == fr(3.95):
                bfx.add("toxic_heavy", "poison", f_src, (dchest[0], dchest[1] - 6), 1.2)
            if fr(3.6) < f_src < fr(4.6) and f_src % 4 == 0:
                rise(dhip[0] - 30, dhip[0] + 30, 3)
            if f_src == fr(4.78) + 1:                             # 霧が爆ぜる
                fx.add(fx5.Mist(dhip[0] - 30, dhip[0] + 30, GROUND, rng, frames=6, life=40))
                bfx.add("toxic_heavy", "poison", f_src, (dchest[0], GROUND - 18), 1.3)
            # ---- 毒蝕の印：陣が床を走って 3 つ開き、棘の波
            if f_src == fr(5.62):
                bfx.add("toxic_small", "poison", f_src, (hand[0] + 2, GROUND - 2), 1.0)
                fx.add(fx5.Ring(hand[0] + 2, GROUND, 18, fx5.POISON[3], 14, sq=0.28))
            for j, (xo, r, t_open) in enumerate(((22, 14, 5.70), (52, 18, 5.80), (None, 34, 5.92))):
                if f_src == fr(t_open):
                    x_ = dhip[0] if xo is None else CX + xo
                    runes[j] = fx.add(fx5.Rune(x_, GROUND, r, fx5.POISON, grow=10, spokes=10 if xo is None else 6))
                    if xo is None:
                        bfx.add("circle_floor", "poison", f_src, (x_, GROUND), 1.4, time=0.6)
                        runes[3] = fx.add(fx5.Rune(x_, GROUND, r * 0.6, fx5.POISON, grow=14, spokes=12))
            if fr(5.62) < f_src < fr(6.5):
                for r_ in runes.values():
                    r_.boost = (f_src - fr(5.62)) / (fr(6.5) - fr(5.62))
                if f_src % 2 == 0:                                # 床を走る毒の筋
                    x_ = live["shand"][0] + (dhip[0] - live["shand"][0]) * ((f_src - fr(5.62)) / (fr(6.5) - fr(5.62)))
                    fx.add(fx5.Particles([(x_ + rng.uniform(-3, 3), GROUND - 1, 0, -rng.uniform(0.2, 0.6), 22,
                                           fx5.POISON[3], 1.5)]))
            for j, (t_sp, x_, sp_, n_, h_) in enumerate(((6.30, CX + 22, 8, 6, 20), (6.40, CX + 52, 10, 8, 28))):
                if f_src == fr(t_sp):
                    fx.add(fx5.Spikes(x_, GROUND, sp_, rng, n=n_, h=h_))
                    runes.pop(j).end()
                    bfx.add("ground_small", "poison", f_src, (x_, GROUND), 1.2)
                    shake_left, shake_amp = max(shake_left, 6), max(shake_amp, 1)
            if f_src == fr(6.50):
                for k_ in (2, 3):
                    if k_ in runes:
                        runes.pop(k_).end()
                fx.add(fx5.Spikes(dhip[0], GROUND, 18, rng, n=16, h=54))
                fx.add(fx5.Spikes(dhip[0], GROUND, 30, rng, n=10, h=24))
            # ---- 必殺 百花毒ノ舞
            if f_src == fr(7.40):
                runes["u"] = fx.add(fx5.Rune(hip[0], GROUND, 30, fx5.POISON, grow=14, spokes=12))
                bfx.add("ult_converge", "poison", f_src, lambda fs: live["shand"], 1.3, time=0.95)
                bfx.add("circle_floor", "poison", f_src, (hip[0], GROUND), 1.3, time=0.9)
            if fr(7.40) < f_src < fr(8.30):
                runes["u"].boost = (f_src - fr(7.4)) / (fr(8.3) - fr(7.4))
                if f_src % 2 == 0:                                # 毒を刃へ集める
                    h = live["shand"]
                    an = rng.uniform(0, math.tau)
                    d_ = rng.uniform(22, 44)
                    fx.add(fx5.Particles([(h[0] + math.cos(an) * d_, h[1] + math.sin(an) * d_, -math.cos(an) * d_ / 14,
                                           -math.sin(an) * d_ / 14, 14, [fx5.POISON[3], PINK[0], fx5.TOXGREEN[2]][f_src % 3],
                                           1.6)], drag=1.0))
                if f_src % 5 == 0:
                    rise(hip[0] - 30, hip[0] + 30, 3)
            if f_src == fr(8.30):
                bfx.add("ult_ignite", "poison", f_src, lambda fs: live["shand"], 0.9)
                runes.pop("u").end()
                scr_flash = max(scr_flash, 0.45)
                zpunch = max(zpunch, 0.2)
                shocks.append([hand[0], hand[1], 0, 0.8])
                fx.add(fx5.Ring(hand[0], hand[1], 60, fx5.POISON[3], 16, sq=0.9))
            if f_src == fr(CUTS) - 4:                             # 斬線
                c_ = live["dchest"]
                for j, (an, ln) in enumerate(((-18, 150), (24, 140), (-62, 110), (80, 90), (-5, 180))):
                    fx.add(ScreenSlash(c_[0] + rng.uniform(-4, 4), c_[1] + rng.uniform(-4, 4), an, ln, delay=j))
            if f_src == fr(BLOOM[0]):
                c_ = live["dchest"]
                orb_target = BLOOM[0]
                for j in range(8):                                # 蓮の輪：連鎖して爆ぜる
                    an = j * math.tau / 8
                    x_, y_ = c_[0] + math.cos(an) * 30, c_[1] + math.sin(an) * 20
                    dly = j * 2
                    life_ = fr(BLOOM[1]) - fr(BLOOM[0]) + j * 3
                    fx.add(fx5.Lotus(x_, y_, rng.uniform(1.1, 1.5), rng, bloom=life_ - dly - 3, delay=dly))
                fx.add(fx5.Lotus(c_[0], c_[1], 3.0, rng, bloom=fr(FINAL) - fr(BLOOM[0]) - 3))   # 中央の巨大な蓮
                runes["b"] = fx.add(fx5.Rune(c_[0], GROUND, 44, fx5.POISON, grow=16, spokes=16))
            if fr(BLOOM[0]) < f_src < fr(FINAL) and "b" in runes:
                runes["b"].boost = (f_src - fr(BLOOM[0])) / (fr(FINAL) - fr(BLOOM[0]))
            if fr(BLOOM[1]) <= f_src <= fr(BLOOM[1]) + 24 and (f_src - fr(BLOOM[1])) % 3 == 0:
                j = (f_src - fr(BLOOM[1])) // 3
                c_ = live["dchest"]
                an = j * math.tau / 8
                p_ = (c_[0] + math.cos(an) * 30, c_[1] + math.sin(an) * 20)
                bfx.add("impact_light", "poison", f_src, p_, 0.8)
                shake_left, shake_amp = max(shake_left, 4), max(shake_amp, 1)
            if f_src == fr(FINAL) and "b" in runes:
                runes.pop("b").end()
            if fr(FINAL) < f_src < fr(13.6) and f_src % 2 == 0:  # 花びらが降る
                x_ = camx + rng.uniform(-110, 110)
                fx.add(fx5.Particles([(x_, GROUND - 140, rng.uniform(-0.3, 0.3), rng.uniform(0.35, 0.7), 200,
                                       PINK[int(rng.integers(3))], rng.uniform(1.2, 2.2))], drag=1.0))
            fx.update()
        live["t"] = t

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip, dhip)
        k_ = 0.25 if t < 1.2 else 0.12
        camx += (tx_ - camx) * k_
        camy += (ty_ - camy) * k_
        z = zoom.step(tz_ + (0.06 if stopped else 0.0))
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

        if only is None or f_src in only:
            L = fx5.Layer(bg.size)
            if orb_target is not None and (3.5 <= t < 4.7 or BLOOM[0] <= t < FINAL + 0.2):
                orbs.draw(L, (dhip[0] + 18, dhip[1] - 2), 1, n_out)          # 霊の玉が相手の上へ
            else:
                orbs.draw(L, (hip[0], hip[1] + 4), 1, n_out)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            st.alpha_composite(dim_, (int(round(dxy[0])), int(round(dxy[1]))))
            if hist and hist[-1][2] > 2.2 and not stopped:
                for j, a_ in ((3, 0.2), (2, 0.3), (1, 0.42)):
                    if len(hist) > j:
                        gim, gxy, _ = hist[-1 - j]
                        st.alpha_composite(speedfx.tint(gim, PURPLE, 0.6, a_), (int(round(gxy[0])), int(round(gxy[1]))))
            st.alpha_composite(im, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            d_ = dim_at(t)
            bg_ = Image.blend(bg, bg_dark, d_) if d_ > 0.01 else bg
            st = compose_stage(bg_, st)
            if impact_now is not None:
                st = speedfx.impact_frame(st.size, impact_now[0], impact_now[1], impact_now[2], impact_now[3])
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            sc = OUT_W / vw
            to_scr = lambda q_: ((q_[0] - box[0]) * sc, (q_[1] - box[1]) * sc)
            if impact_now is None:
                bfx.draw(frame, f_src, to_scr, sc)
                for gx, gy, rad, strength in L.glows:
                    if strength > 0.02:
                        frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc,
                                                    min(0.9, strength)))
            for sk_ in shocks:
                ux = sk_[2] / 14
                sx_, sy_ = to_scr((sk_[0], sk_[1]))
                rad = 60 + OUT_W * 1.1 * (1 - (1 - ux) ** 2.2)
                a_ = int(255 * sk_[3] * (1 - ux) ** 1.4)
                lay = Image.new("RGBA", frame.size)
                dr = ImageDraw.Draw(lay)
                w_ = int(10 + 40 * sk_[3] * (1 - ux))
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(220, 190, 255, a_ // 3), width=w_ * 2)
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(255, 250, 255, a_), width=max(2, w_ // 3))
                frame.alpha_composite(lay)
            if scr_flash > 0 and impact_now is None:
                frame.alpha_composite(Image.new("RGBA", frame.size, (255, 246, 255, int(255 * min(0.65, scr_flash)))))
            fade = max(0.0, min(1.0, (t - (END - 0.6)) / 0.6)) + max(0.0, 1 - t / 0.25)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            write(frame if only is not None else frame.convert("RGB").tobytes(), f_src)
        impact_now = None
        scr_flash = 0.0
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, hip[0], dhip[0], cx_, vw))
        for c in flash:
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track


def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(0.05, "r.ult.charge", "s", 0.35, 0.9)
    add(0.78, "hit.light", "s", 0.5)
    add(1.00, "c.swing", "s", 0.7)
    add(1.18, "k.dash", "s", 1.0)
    for t_ in (1.23, 1.45, 1.71):
        add(t_, "k.slash.swing", "s", 1.0)
    add(1.95, "c.swing_heavy", "s", 1.0)
    add(2.18, "c.jump", "d", 0.6)
    add(2.46, "c.land", "d", 1.0)
    add(2.36, "k.slash.swing", "s", 0.7)
    add(3.00, "c.backstep", "s", 0.8)
    add(3.42, "c.swing_heavy", "s", 0.9)
    add(3.50, "r.vanish", "s", 1.3)
    add(3.55, "r.clone", "c", 1.1)
    add(3.95, "r.vanish", "d", 1.0)
    add(4.66, "k.dash", "s", 1.2)
    add(4.74, "k.slash.swing", "s", 1.1)
    add(4.80, "r.vanish", "d", 1.2)
    add(5.18, "c.land", "d", 1.0)
    add(5.18, "c.backstep", "s", 0.8)
    add(5.62, "k.slash.hit", "s", 0.7)
    for t_ in (5.70, 5.80, 5.92):
        add(t_, "k.circle.appear", "d", 1.0 + 0.2 * (t_ > 5.9))
    add(5.75, "k.circle.spin", "d", 1.3, 6.50)
    add(6.38, "k.circle.complete", "d", 1.3)
    add(6.30, "k.spikes", "d", 0.8)
    add(6.40, "k.spikes", "d", 0.9)
    add(6.50, "k.circle.fire", "d", 1.4)
    add(7.15, "c.land", "d", 1.0)
    add(7.40, "r.ult.charge", "s", 1.2, 8.30)
    add(7.40, "r.circle.appear", "s", 1.4)
    add(7.45, "r.circle.spin", "s", 1.4, 8.30)
    add(7.80, "r.ult.riser", "s", 1.1)
    add(8.30, "r.ult.fire", "s", 1.2)
    add(8.42, "k.dash", "s", 1.3)
    for th, _, _ in ULT:
        add(th - 0.04, "k.slash.swing", "s", 1.15)
        if th > 8.6:
            add(th - 0.085, "r.windstep", "s", 0.8)
    add(9.62, "r.windstep", "s", 1.0)
    add(9.72, "k.slash.heavy", "s", 1.0)
    add(BLOOM[0], "r.circle.appear", "d", 1.6)
    add(BLOOM[0] + 0.05, "r.circle.spin", "d", 1.5, FINAL)
    add(BLOOM[0] + 0.2, "r.ult.riser", "d", 1.0)
    add(FINAL - 0.25, "r.circle.complete", "d", 1.5)
    for j in range(9):
        add(BLOOM[1] + 0.05 * j, "r.ring.hit", "d", 0.55)
    add(11.42, "c.bodyfall", "d", 1.1)
    add(11.52, "c.bounce", "d", 0.7)
    add(11.80, "k.slash.swing", "s", 0.5)
    add(12.40, "hit.light", "s", 0.4)
    return C


HIT_SOUNDS = {"block": [("k.guard", 1.0), ("k.slash.hit", 0.5)], "slash": [("k.slash.hit", 1.0)],
              "kick": [("k.kick.hit", 1.3), ("hit.light", 0.6)], "mist": [("r.guard", 0.6)],
              "dslash": [("k.slash.hit", 1.3), ("k.palm.hit", 0.6)], "spike": [("k.spikes", 1.4), ("hit.crystal", 1.0)],
              "uslash": [("k.slash.hit", 1.0)], "cuts": [("k.slash.heavy", 1.2), ("k.slash.hit", 1.2), ("hit.light", 1.0)],
              "final": [("r.final", 1.4), ("r.ring.hit", 1.2), ("k.star.shatter", 0.8)]}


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

    def where(who, t):
        _, xs, xd, cam, vw = track[of(t)]
        x = {"s": xs, "d": xd}.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = of(t)
        mix.play(name, i / FPS, where(who, t), s, (of(end) - i) / FPS if end else None)
    for t, kind, fl, stop, amp in HITS:
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, of(t) / FPS, where("d", t), s)
    return mix.render(wav, n / FPS)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.5, 1.27, 1.75, 2.02, 2.45, 3.6, 4.2, 4.8, 5.95, 6.42, 6.55, 7.0,
                                                       7.9, 8.32, 8.56, 8.86, 9.16, 9.49, 9.82, 10.2, 10.6, 10.8, 10.97,
                                                       11.3, 12.0, 13.0]
        want = {fr(t) for t in ts}
        got = {}
        build(lambda fr_, f: got.setdefault(f, fr_), only=want)
        keys = sorted(got)
        cols = 5
        sheet = Image.new("RGB", (480 * cols, 290 * ((len(keys) + cols - 1) // cols)))
        d = ImageDraw.Draw(sheet)
        for j, k in enumerate(keys):
            sheet.paste(got[k].resize((480, 270)).convert("RGB"), ((j % cols) * 480, (j // cols) * 290 + 20))
            d.text(((j % cols) * 480 + 4, (j // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        sheet.save(os.path.join(out, "shion_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_shion_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track = build(lambda b, f: ff.stdin.write(b))
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "shion_showcase_sfx.wav")
    print("音：", make_audio(track, n, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "shion_showcase.mp4")], check=True)


if __name__ == "__main__":
    main()
