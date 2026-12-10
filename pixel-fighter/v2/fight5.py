# -*- coding: utf-8 -*-
"""第5戦：紫苑（しおん）vs 凪（なぎ）— 約30秒・60fps・横 1920×1080・効果音つき。

  python3 fight5.py            → out/fight5.mp4
  python3 fight5.py --sheet    → out/fight5_sheet.png（確認用のコマ一覧。音・動画なし）

左：紫苑（刀＋体術＋毒術。黒いチャイナドレス・お団子・赤い瞳。黒い霊の玉を連れている）
右：凪（体術＋風と水の魔法。白銀の髪と狐耳・琥珀の瞳・白シャツに黒いベスト）。勝つのは凪。お互いに見せ場を作る。
■ 流れ（動きの時計。実際の動画はヒットストップ込みでちょうど30秒）
  0.0–2.6    「紫苑 VS 凪」：2人の1枚絵 → FIGHT!
  3.3–4.5    紫苑の連撃：始動 → 踏み込み突き → 斬り上げ → 回転斬り → 蹴り（凪は受けきれず吹き飛ぶ）
  4.8–5.9    凪の反撃：踏み込み打撃 → 蹴り上げ → 風斬り（三日月の風の刃）
  6.3–7.1    風の刃 2 発：1 発目を紫苑が刀で弾き、2 発目が当たる
  7.5–9.2    毒霧散布：紫の霧が凪を包み、霧の中を紫苑が駆け抜けて斬る
  9.4–11.0   毒蝕の印：刀を床に突き立て、凪の足もとの陣から毒の棘
  11.1–13.2  流水の拘束：紫苑の足もとに水の輪 → 渦に巻かれ → 水柱で打ち上げる
  13.3–15.0  刀と蹴りがぶつかり合い、紫苑の追撃を凪が見切って風の刃で返す
  15.1–18.2  紫苑の必殺「百花毒ノ舞」：5 連の斬撃 → 凪のまわりに毒の蓮が咲いて一斉に爆ぜる。凪は膝をつく
  18.6–23.6  凪の必殺「蒼渦の奔流」：立ち上がり、水を集めて放つ巨大な渦の奔流。紫苑は刀で受け止めるが押し切られる
  23.6–      決着・勝者 凪
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import hud
import motion
import nagi
import rig7
import shion
import speedfx
import stage
import vfx_layer
import vs_intro
from motion import Strike
from fxconf import FX
from anim import (FPS, GROUND, TOP, MKey, Spring, ease, lerp, silhouette, bloom, compose_stage, shift, SHAKE,
                  OUT_W, OUT_H)
from fight3 import (STANCE, WINDUP, CAST, CAST2, CHARGE, CHARGE_UP, GUARD, HIT, SLIDE, CROUCH, BACKSTEP, DASH, PALM,
                    PALM2, CHAMBER, KICK, JUMP, BLOWN, LIE, W, LIE_Y, text_c)
from fight4 import UPCH, UPSLASH, KNEEL
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
CX = stage.SW // 2
LEGS = (rig7.THIGH, rig7.SHIN)
NAME_L, NAME_R = "紫苑", "凪"
WINNER = NAME_R
PURPLE = (176, 96, 250)
CYAN = (90, 220, 250)
INTRO_END = vs_intro.N / FPS
END = 40.0

# ------------------------------------------------------------------ 紫苑の刀の構え（sw：刃の向き。0＝後ろ 90＝下 180＝前 270＝上）
S_ST = W(STANCE, sw=205)
S_READY = W(CROUCH, lean=16, f_up=60, f_low=100, sw=165)
S_DASH = W(DASH, f_up=150, f_low=170, sw=185)
S_THRUST = W(PALM, f_up=180, f_low=184, sw=182)
S_UPCH = W(CROUCH, lean=20, hip=(0, -21), f_up=75, f_low=95, sw=120)
S_UPSL = W(UPSLASH, sw=262)
S_SPINPRE = W(WINDUP, f_up=60, f_low=160, sw=20)
S_SPIN = W(PALM, lean=10, f_up=178, f_low=182, b_up=40, b_low=60, sw=178)
S_CHAMB = W(CHAMBER, sw=250)
S_KICK = W(KICK, sw=230)
S_PARRY = W(GUARD, f_up=160, f_low=230, sw=275)
S_MISTPRE = W(WINDUP, b_up=50, b_low=60, sw=200)
S_MIST = W(PALM2, sw=250, face="normal")
S_STAB = W(CROUCH, lean=26, hip=(-1, -18), f_up=95, f_low=100, sw=92)
S_GUARDK = W(GUARD, lean=6, hip=(1, -24), f_up=170, f_low=250, sw=272, face="shout")
S_HIGH = W(CHARGE_UP, sw=285, face="closed")
S_FIN = W(STANCE, lean=2, f_up=110, f_low=170, sw=100, face="closed")
SW_HIT = W(HIT, sw=230)
SW_BLOWN = W(BLOWN, sw=250)
SW_SLIDE = W(SLIDE, sw=150)
SW_CROUCH = W(CROUCH, sw=150)
SW_BACK = W(BACKSTEP, sw=200)
SW_LIE = W(LIE, sw=230)

# 必殺「百花毒ノ舞」の 5 連の斬撃（当たる時刻, 構え, 紫苑の x, 溜めの構え）
ULT_S = [(15.92, S_THRUST, 30, S_READY), (16.10, S_UPSL, 28, S_UPCH), (16.28, S_SPIN, 32, S_SPINPRE),
         (16.46, W(S_UPSL, sw=270), 30, S_UPCH), (16.64, S_SPIN, 34, S_SPINPRE)]
TOR = (19.70, 19.90, 21.60, 22.60)          # 蒼渦の奔流：放つ → 刀で受ける → 押し切る → 消える
LOTUS = (16.95, 17.55)                      # 毒の蓮：咲き始め → 一斉に爆ぜる


def shion_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, S_ST, (-46, 0))
    add(1.20, W(S_ST, hip=(0, -26.2)), (-46, 0))
    add(2.40, S_ST, (-46, 0))
    add(3.22, S_ST, (-46, 0))
    add(3.36, S_READY, (-50, 0), ease="out")                 # 始動
    add(3.50, S_DASH, (-6, 0), ease="in2")                   # 踏み込み
    add(3.58, S_THRUST, (10, 0), ease="out")                 # 突き（凪は受ける）
    add(3.70, S_UPCH, (10, 0))
    add(3.80, S_UPSL, (14, 0), ease="in")                    # 斬り上げ（受ける）
    add(3.92, S_SPINPRE, (14, 0), ease="out")
    add(4.05, S_SPIN, (18, 0), ease="in")                    # 回転斬り
    add(4.17, S_CHAMB, (18, 0), ease="out")
    add(4.30, S_KICK, (20, 0), ease="in")                    # 蹴り
    add(4.48, S_ST, (16, 0), ease="out")
    add(4.92, S_ST, (16, 0))
    add(5.02, SW_HIT, (12, 0), ease="in")                    # 凪の打撃
    add(5.12, S_PARRY, (10, 0), ease="out")
    add(5.25, W(SW_HIT, face="shout"), (6, -4), ease="in")    # 蹴り上げ
    add(5.40, W(GUARD, sw=260), (4, 0), ease="out")
    add(5.55, W(SW_HIT, face="shout"), (0, 0), ease="in")     # 風斬り：大きく吹き飛ぶ
    add(5.75, SW_BLOWN, (-36, -22), ease="out2")
    add(5.92, W(SW_BLOWN, lean=-14), (-52, -10))
    add(6.05, SW_SLIDE, (-62, 0), ease="in2")
    add(6.25, SW_CROUCH, (-64, 0), ease="out")
    add(6.45, S_ST, (-64, 0), ease="out")
    add(6.58, S_PARRY, (-64, 0), ease="in")                  # 風の刃 1 を弾く
    add(6.67, W(S_PARRY, sw=300, lean=-8), (-66, 0), ease="out")
    add(6.84, S_ST, (-66, 0))
    add(6.97, SW_HIT, (-70, 0), ease="in")                   # 風の刃 2
    add(7.12, W(SW_HIT, lean=-10), (-74, 0), ease="out")
    add(7.35, S_ST, (-74, 0), ease="out")
    add(7.50, S_MISTPRE, (-74, 0))
    add(7.62, S_MIST, (-72, 0), ease="in")                   # 毒霧散布（袖を振り払う）
    add(8.10, W(S_MIST, lean=10), (-72, 0))
    add(8.40, S_ST, (-72, 0), ease="out")
    add(8.58, S_READY, (-74, 0))
    add(8.75, S_DASH, (20, 0), ease="in2")                   # 霧の中を駆け抜ける
    add(8.85, S_SPIN, (34, 0), ease="out")
    add(9.05, S_ST, (32, 0), ease="out")
    add(9.15, SW_BACK, (20, -6), ease="in2")
    add(9.32, S_ST, (-36, 0), ease="out2")
    add(9.45, S_STAB, (-38, 0), ease="in")                   # 毒蝕の印：刀を床に突き立てる
    add(10.30, S_STAB, (-38, 0))
    add(10.50, S_ST, (-38, 0), ease="out")
    add(11.10, S_ST, (-38, 0))
    add(11.30, W(SW_HIT, lean=-8), (-38, 0), ease="in")      # 流水の拘束：渦に巻かれる
    add(11.60, W(SW_HIT, lean=-12, face="closed"), (-38, -3))
    add(11.86, W(SW_HIT, lean=-14), (-38, -4))
    add(11.90, SW_BLOWN, (-38, -6), ease="in")               # 水柱
    add(12.15, SW_BLOWN, (-42, -44), ease="out2")
    add(12.40, W(SW_BLOWN, lean=-14), (-48, -30))
    add(12.60, SW_SLIDE, (-54, 0), ease="in2")
    add(12.85, SW_CROUCH, (-56, 0), ease="out")
    add(13.15, S_ST, (-56, 0), ease="out")
    add(13.30, S_READY, (-58, 0))
    add(13.46, S_DASH, (-14, 0), ease="in2")
    add(13.50, S_THRUST, (-10, 0), ease="out")               # 刀と蹴りがぶつかる
    add(13.72, W(SW_SLIDE, sw=180), (-38, 0), ease="out2")
    add(13.90, S_ST, (-40, 0), ease="out")
    add(14.00, S_READY, (-42, 0))
    add(14.12, S_DASH, (6, 0), ease="in2")
    add(14.20, S_SPIN, (14, 0), ease="out")                  # 見切られて空を斬る
    add(14.38, S_ST, (10, 0), ease="out")
    add(14.50, SW_HIT, (4, 0), ease="in")                    # 風の刃の返し
    add(14.68, W(SW_HIT, lean=-10), (-8, 0), ease="out")
    add(14.85, SW_BACK, (-30, -8), ease="in2")
    add(15.00, S_ST, (-50, 0), ease="out2")
    add(15.12, S_HIGH, (-50, 0), ease="out")                 # 必殺：刀を掲げて毒を集める
    add(15.70, W(S_HIGH, lean=-12), (-50, 0))
    add(15.80, S_DASH, (18, 0), ease="in2")
    for th, pose, x, pre in ULT_S:
        add(th - 0.08, pre, (x - 3, 0), ease="out")
        add(th, pose, (x, 0), ease="in")
    add(16.78, SW_BACK, (20, -14), ease="out")
    add(16.95, W(JUMP, sw=230), (-10, -30), ease="out2")
    add(17.12, SW_CROUCH, (-40, 0), ease="in2")
    add(17.25, S_FIN, (-42, 0), ease="out")                  # 振り払う：背後で毒の蓮が咲く
    add(18.00, S_FIN, (-42, 0))
    add(18.30, S_ST, (-42, 0), ease="out")
    add(19.45, S_ST, (-42, 0))
    add(19.78, S_GUARDK, (-42, 0), ease="out")               # 奔流を刀で受け止める
    for tg, x in ((20.10, -45), (20.50, -49), (20.90, -53), (21.30, -57)):
        add(tg, W(S_GUARDK, lean=0), (x, 0), ease="in")
        add(tg + 0.15, W(S_GUARDK, lean=10), (x - 1, 0), ease="out")
    add(21.60, W(SW_HIT, face="shout", sw=250), (-62, 0), ease="in")       # 押し切られる
    add(21.80, SW_BLOWN, (-70, -10), ease="out")
    add(22.20, W(SW_BLOWN, lean=-20), (-80, -16))
    add(22.50, SW_BLOWN, (-86, -18), ease="in")              # 決め
    add(22.76, SW_BLOWN, (-102, -26), rot=30, ease="out2")
    add(23.04, W(SW_BLOWN, lean=-20), (-114, -8), rot=70)
    add(23.22, SW_LIE, (-120, LIE_Y), rot=90, squash=0.25, ease="in2")
    add(23.32, W(SW_LIE, f_up=220, f_low=240), (-121, LIE_Y - 5), rot=96, squash=-0.08, ease="out2")
    add(23.44, SW_LIE, (-122, LIE_Y), rot=90, squash=0.1, ease="in2")
    add(23.60, SW_LIE, (-122, LIE_Y), rot=90, ease="out")
    add(END, SW_LIE, (-122, LIE_Y), rot=90)
    return k


def nagi_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (46, 0))
    add(1.20, W(STANCE, hip=(0, -26.2)), (46, 0))
    add(2.40, STANCE, (46, 0))
    add(3.40, STANCE, (46, 0))
    add(3.52, GUARD, (46, 0), ease="out")
    add(3.58, W(GUARD, lean=-10), (48, 0), ease="out")
    add(3.70, GUARD, (48, 0))
    add(3.80, W(GUARD, lean=-12), (51, 0), ease="out")
    add(3.92, GUARD, (51, 0))
    add(4.05, HIT, (55, 0), ease="in")
    add(4.18, W(HIT, lean=-10), (58, 0), ease="out")
    add(4.30, W(HIT, face="shout"), (60, 0), ease="in")
    add(4.48, BLOWN, (78, -14), ease="out2")
    add(4.62, W(BLOWN, lean=-14), (86, -6))
    add(4.72, SLIDE, (88, 0), ease="in2")
    add(4.80, CROUCH, (88, 0), ease="out")
    add(4.86, W(CROUCH, lean=16, hip=(0, -21)), (88, 0))
    add(4.94, DASH, (56, 0), ease="in2")                     # 反撃：踏み込み
    add(5.00, W(DASH, lean=30), (42, 0), ease="lin")
    add(5.02, PALM, (38, 0), ease="out")                     # 打撃
    add(5.14, CHAMBER, (36, 0), ease="out")
    add(5.25, KICK, (34, 0), ease="in")                      # 蹴り上げ
    add(5.40, UPCH, (34, 0), ease="out")
    add(5.55, UPSLASH, (30, 0), ease="in")                   # 風斬り
    add(5.75, W(UPSLASH, lean=-4), (30, 0), ease="out")
    add(5.95, STANCE, (32, 0), ease="out")
    add(6.10, BACKSTEP, (48, 0), ease="in2")
    add(6.25, STANCE, (56, 0), ease="out")
    for t0 in (6.45, 6.75):                                  # 風の刃 2 発
        add(t0 - 0.09, W(CAST, f_up=60, f_low=150, lean=0), (56, 0))
        add(t0, CAST, (56, 0), ease="in")
    add(7.00, STANCE, (56, 0), ease="out")
    add(8.05, STANCE, (56, 0))
    add(8.18, GUARD, (56, 0), ease="out")                    # 毒霧に包まれる
    add(8.30, W(HIT, face="closed"), (57, 0), ease="in")
    add(8.42, W(GUARD, face="closed"), (57, 0), ease="out")
    add(8.55, W(HIT, face="closed"), (58, 0), ease="in")
    add(8.68, W(GUARD, face="closed"), (58, 0), ease="out")
    add(8.85, W(HIT, face="shout"), (60, 0), ease="in")
    add(9.02, BLOWN, (74, -10), ease="out2")
    add(9.18, SLIDE, (80, 0), ease="in2")
    add(9.40, CROUCH, (80, 0), ease="out")
    add(9.70, STANCE, (78, 0), ease="out")
    add(10.05, W(STANCE, face="shout"), (78, 0))
    add(10.10, W(HIT, face="shout"), (78, -2), ease="in")    # 毒の棘
    add(10.28, BLOWN, (84, -34), ease="out2")
    add(10.48, W(BLOWN, lean=-14), (88, -22))
    add(10.66, CROUCH, (90, 0), ease="in2")
    add(10.95, STANCE, (88, 0), ease="out")
    add(11.05, W(WINDUP, b_up=60, b_low=150), (88, 0))
    add(11.18, CAST2, (86, 0), ease="in")                    # 流水の拘束
    add(11.82, W(CAST2, lean=10), (86, 0))
    add(11.92, W(CHARGE_UP, face="shout"), (86, 0), ease="in")   # 両手を振り上げて水柱
    add(12.30, STANCE, (86, 0), ease="out")
    add(13.30, W(CROUCH, lean=16, hip=(0, -21)), (88, 0))
    add(13.42, DASH, (40, 0), ease="in2")
    add(13.50, KICK, (14, 0), ease="out")                    # 蹴りと刀がぶつかる
    add(13.72, SLIDE, (40, 0), ease="out2")
    add(13.90, STANCE, (42, 0), ease="out")
    add(14.10, BACKSTEP, (52, -10), ease="in2")              # 見切って跳び退く
    add(14.22, STANCE, (62, 0), ease="out2")
    add(14.28, UPCH, (62, 0))
    add(14.36, UPSLASH, (60, 0), ease="in")                  # 風の刃
    add(14.60, STANCE, (60, 0), ease="out")
    add(15.80, GUARD, (58, 0), ease="out")
    for j, (th, _, _, _) in enumerate(ULT_S):
        x = 58 + 2 * j
        add(th, W(HIT, face="shout"), (x, 0), ease="in")
        add(th + 0.09, W(GUARD, lean=-10), (x + 1, 0), ease="out")
    add(16.90, W(HIT, lean=-12, face="closed"), (68, 0))
    add(17.45, W(HIT, lean=-10, face="closed"), (68, 0))
    add(17.55, BLOWN, (70, -4), ease="in")                   # 蓮が爆ぜる
    add(17.80, BLOWN, (84, -20), ease="out2")
    add(17.98, SLIDE, (90, 0), ease="in2")
    add(18.15, KNEEL, (90, 0), ease="out")
    add(18.60, KNEEL, (90, 0))
    add(18.85, W(STANCE, face="closed"), (88, 0), ease="out")   # 立ち上がる
    add(18.95, CHARGE, (88, 0), ease="out")                  # 水を集める
    add(19.55, W(CHARGE, lean=-8), (88, 0))
    add(19.70, CAST2, (86, 0), ease="in")                    # 蒼渦の奔流
    add(21.50, W(CAST2, lean=18), (84, 0))
    add(21.62, W(CAST2, lean=20, hip=(-4, -24)), (80, 0), ease="in")
    add(22.55, W(CAST2, lean=20, hip=(-4, -24)), (80, 0))
    add(22.85, W(STANCE, face="closed"), (80, 0), ease="out")
    add(END, W(STANCE, face="closed"), (80, 0))
    return k


def norm(a):
    return (a + 180) % 360 - 180


def ksample(ks, t):
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    if i + 1 >= len(ks):
        return a.pose, a.pos, a.rot, a.squash
    b = ks[i + 1]
    u = ease(b.ease, (t - a.t) / (b.t - a.t))
    mix = lambda x, y: x + (y - x) * u
    p = lerp(a.pose, b.pose, u, LEGS)
    if "sw" in a.pose or "sw" in b.pose:
        sa = a.pose.get("sw", a.pose["f_low"] + 80)
        sb = b.pose.get("sw", b.pose["f_low"] + 80)
        p["sw"] = sa + norm(sb - sa) * u
    return (p, (mix(a.pos[0], b.pos[0]), mix(a.pos[1], b.pos[1])), mix(a.rot, b.rot), mix(a.squash, b.squash))


def draw_char(mod, pose, pos, rot, sq_x, sq_y, flipped, flash=False):
    """(画像, 左上の舞台座標, 腰, 前の手, 胸) — fight4 と同じ。刀の向き sw は左右反転しても絵の中で反転する"""
    r = resolve(pose, *LEGS)
    bad = check(r, lean_max=40, lean_min=-35)
    if bad:
        raise ValueError(f"{mod.__name__} の関節の可動域外 {bad}")
    dx = round(r["hip"][0])
    im = mod.draw(shift(r, -dx))
    hx, hy = r["hip"][0] - dx, r["hip"][1]
    sgn = -1 if flipped else 1
    if flipped:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        piv = (rig7.W - 1 - (rig7.OX + hx), rig7.OY + hy)
    else:
        piv = (rig7.OX + hx, rig7.OY + hy)
    if rot:
        im = im.rotate(rot, resample=Image.NEAREST, center=piv)
    if sq_x != 1 or sq_y != 1:
        im = im.resize((max(1, round(im.width * sq_x)), max(1, round(im.height * sq_y))), Image.NEAREST)
        piv = (piv[0] * sq_x, piv[1] * sq_y)
    if flash:
        im = silhouette(im, (255, 252, 244, 255))
    wx, wy = pos[0] + sgn * r["hip"][0], pos[1] + hy
    sx, sy = CX + wx, GROUND + wy
    up = math.radians(-90 - r["lean"])
    shx = r["hip"][0] + math.cos(up) * 13.2 + math.cos(up + math.pi / 2) * -0.6
    shy = r["hip"][1] + math.sin(up) * 13.2 + math.sin(up + math.pi / 2) * -0.6
    ex, ey = shx + math.cos(math.radians(r["f_up"])) * 7.2, shy + math.sin(math.radians(r["f_up"])) * 7.2
    hx2, hy2 = ex + math.cos(math.radians(r["f_low"])) * 8.5, ey + math.sin(math.radians(r["f_low"])) * 8.5
    hand = (CX + pos[0] + sgn * hx2, GROUND + pos[1] + hy2)
    chest = (CX + pos[0] + sgn * (r["hip"][0] + math.cos(up) * 8), GROUND + pos[1] + r["hip"][1] + math.sin(up) * 8)
    return im, (sx - piv[0], sy - piv[1]), (sx, sy), hand, chest


# ------------------------------------------------------------------ 当たり（時刻, 受けた側 s/n, 種類, 光の強さ, ヒットストップ, 揺れ）
HITS = [(3.58, "n", "block", 0, 2, 1), (3.80, "n", "block", 0, 2, 1), (4.05, "n", "slash", 1, 3, 1), (4.30, "n", "kick", 2, 4, 2),
        (5.02, "s", "palm", 1, 3, 1), (5.25, "s", "nkick", 1, 3, 1), (5.55, "s", "wind", 2, 4, 2),
        (6.67, "s", "parry", 0, 2, 1), (6.97, "s", "blade", 1, 3, 1),
        (8.30, "n", "mist", 0, 1, 1), (8.55, "n", "mist", 0, 1, 1), (8.85, "n", "dslash", 2, 4, 2),
        (10.10, "n", "spike", 2, 4, 2), (11.90, "s", "geyser", 2, 4, 2),
        (13.50, "n", "clash", 2, 5, 2), (14.50, "s", "blade", 1, 3, 1)] + \
    [(th, "n", "uslash", 1, 2, 1) for th, _, _, _ in ULT_S[:-1]] + [(ULT_S[-1][0], "n", "uslash", 2, 3, 2)] + \
    [(LOTUS[1], "n", "lotus", 3, 6, 2)] + \
    [(tg, "s", "tguard", 0, 1, 1) for tg in (20.10, 20.50, 20.90, 21.30)] + \
    [(TOR[2], "s", "break", 2, 4, 2), (21.80, "s", "tor", 1, 2, 1), (22.00, "s", "tor", 1, 2, 1), (22.20, "s", "tor", 1, 2, 1),
     (22.50, "s", "final", 3, 8, 3)]
DURATION = (30 * FPS - 1 - sum(h[4] for h in HITS)) / FPS
HP_DMG = {"block": 0.02, "slash": 0.06, "kick": 0.10, "palm": 0.06, "nkick": 0.08, "wind": 0.12, "parry": 0.01,
          "blade": 0.07, "mist": 0.03, "dslash": 0.10, "spike": 0.12, "geyser": 0.14, "clash": 0.0, "uslash": 0.04,
          "lotus": 0.12, "tguard": 0.01, "break": 0.10, "tor": 0.05, "final": 1.0}
POISON_K = ("block", "slash", "kick", "mist", "dslash", "spike", "clash", "uslash", "lotus")   # 紫苑の攻撃
STRIKES = {
    "s": [Strike(3.50, "dash", 0.8, 0.10), Strike(3.58, "punch", 1.0, 0.05), Strike(3.80, "upslash", 1.0, 0.06),
          Strike(4.05, "punch", 1.0, 0.07), Strike(4.30, "kick", 1.0, 0.07), Strike(7.62, "throw", 0.9, 0.10),
          Strike(8.85, "punch", 1.1, 0.05), Strike(9.45, "cast", 0.8, 0.08), Strike(13.50, "punch", 1.0, 0.05),
          Strike(14.20, "punch", 0.9, 0.05)] + [Strike(th, "punch", 0.8, 0.05) for th, _, _, _ in ULT_S],
    "n": [Strike(4.94, "dash", 1.0, 0.08), Strike(5.02, "punch", 1.2, 0.04), Strike(5.25, "kick", 1.0, 0.06),
          Strike(5.55, "upslash", 1.2, 0.08), Strike(6.45, "throw", 0.7, 0.07), Strike(6.75, "throw", 0.7, 0.07),
          Strike(11.18, "cast2", 1.0, 0.12), Strike(13.50, "kick", 1.0, 0.06), Strike(14.36, "upslash", 1.0, 0.06),
          Strike(19.70, "cast2", 1.3, 0.15)],
}
REACTS = {"s": [], "n": []}
RECOILS = {"s": [], "n": []}
for _t, _w, _k, _fl, _st, _amp in HITS:
    REACTS[_w].append((_t, {"block": 0.3, "parry": 0.3, "tguard": 0.25, "mist": 0.3, "clash": 0.4}.get(_k, 0.55 * _amp)))
# 斬撃・風斬りの軌跡（当たる時刻, 誰, 種類, 大きさ）。軌跡は当たりの 3 フレーム前から
SLASHES = [(3.58, "s", "thrust", 0.8), (3.80, "s", "up", 0.8), (4.05, "s", "spin", 0.9), (8.85, "s", "spin", 1.1),
           (13.50, "s", "thrust", 0.9), (14.20, "s", "spin", 0.9),
           (5.55, "n", "wind", 1.2), (14.36, "n", "wind", 0.9)] + \
    [(th, "s", k_, 1.0) for (th, _, _, _), k_ in zip(ULT_S, ("thrust", "up", "spin", "up", "big"))]
BLADES = [(6.45, 6.67), (6.75, 6.97), (14.36, 14.50)]     # 風の刃（放つ, 着く）
MIST = (7.62, 8.22)
SEAL = (9.45, 10.10)                                      # 毒蝕の印：陣が出る → 棘
BIND = (11.20, 11.90)                                     # 流水の拘束：水の輪 → 水柱
CALLOUTS = [(5.42, "風の体術", "風斬り", 1, CYAN, False), (6.33, "風の魔法", "風の刃", 1, CYAN, False),
            (7.48, "毒術", "毒霧散布", -1, PURPLE, False), (9.38, "毒術", "毒蝕の印", -1, PURPLE, False),
            (11.06, "水の魔法", "流水の拘束", 1, CYAN, False), (15.14, "必殺", "百花毒ノ舞", -1, PURPLE, True),
            (18.98, "必殺", "蒼渦の奔流", 1, CYAN, True)]
DUSTS = [(3.50, "s", 0.9), (4.72, "n", 1.0), (4.94, "n", 0.9), (6.05, "s", 1.0), (8.75, "s", 0.9), (9.18, "n", 1.0),
         (10.66, "n", 1.0), (12.60, "s", 1.1), (13.46, "s", 0.9), (13.42, "n", 0.9), (13.72, "s", 1.0), (13.72, "n", 1.0),
         (14.22, "n", 0.8), (15.80, "s", 1.0), (17.12, "s", 1.0), (17.98, "n", 1.1), (21.30, "s", 0.8)]
SLAMS = [(23.22, 1.2), (23.44, 0.6)]

HUD_ = hud.HUD(dict(name=NAME_L, mod=shion, color=PURPLE, flip=True), dict(name=NAME_R, mod=nagi, color=CYAN))


def fr(t):
    return round(t * FPS)


def make_intro():
    ref = os.path.join(HERE, "ref")
    sh = Image.open(os.path.join(ref, "shion_vs.png")).convert("RGB")
    na = Image.open(os.path.join(ref, "nagi_vs.png")).convert("RGB")
    return vs_intro.VSIntro(sh, NAME_L, PURPLE, na, NAME_R, CYAN, left_focus=(0.45, 0.22), right_focus=(0.5, 0.22))


def overlay(frame, t, t_ko):
    if INTRO_END - 0.05 <= t < INTRO_END + 0.55:
        hud.fight_card(frame, t - (INTRO_END - 0.05))
    if t >= t_ko:
        u = min(1, (t - t_ko) / 0.12)
        s = 1 + (1 - u) * 1.2
        text_c(frame, "決着", OUT_W / 2, 230, int(190 * s), (255, 236, 160), int(255 * u), 10)
        if t >= t_ko + 0.6:
            v = min(1, (t - t_ko - 0.6) / 0.25)
            text_c(frame, f"勝者　{WINNER}", OUT_W / 2, 400, 96, (170, 240, 255), int(255 * v), 7)


# ------------------------------------------------------------------ 組み立て
def build(write, window=None, only=None):
    """only：書き出す動きの時計のフレームの集合（確認用）"""
    sk, nk = shion_keys(), nagi_keys()
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    dust_at = {}
    for t, who, size in DUSTS:
        dust_at.setdefault(fr(t), []).append((who, size))
    slam_at = {fr(t): a for t, a in SLAMS}
    intro = make_intro()
    bg = stage.background_ruins(TOP)
    SW, SH = bg.size
    rng = np.random.default_rng(55)
    fx = fx5.FXSet()
    bfx = vfx_layer.BattleFX()
    orbs = fx5.Orbs()
    springs = {c: (Spring(0.12, 0.10), Spring(0.09, 0.09)) for c in "sn"}
    prev_lean = {"s": None, "n": None}
    prev = {"s": None, "n": None}
    hist = {"s": [], "n": []}
    zoom = Spring(0.10, 0.30, 1.2)
    hp = {"s": 1.0, "n": 1.0}
    lag = {"s": 1.0, "n": 1.0}
    lag_wait = {"s": 0, "n": 0}
    flash = {"s": 0, "n": 0}
    recoil = {"s": [0.0, 0.0], "n": [0.0, 0.0]}
    kb_w, kb_amp = None, 0
    hshake = None
    shake_left = shake_amp = sh_i = 0
    scr_flash = 0.0
    zpunch = 0.0
    shocks = []
    impact_now = None
    camx, camy = float(CX), float(GROUND - 52)
    live = {}
    runes = {}
    torrent = None
    t_final_out = None
    track = []
    f_src, stop_left, n_out = 0, 0, 0
    total_src = int(DURATION * FPS)
    PALS = {"s": "poison", "n": "aqua"}
    COLS = {"s": fx5.POISON, "n": fx5.WATER}

    def slash_fx(who, kind, s, f):
        """斬撃（紫苑・紫）／風斬り（凪・水色）の三日月の軌跡"""
        ch = live[who + "chest"]
        face = 1 if who == "s" else -1
        if kind == "wind":
            c_ = (ch[0] - 6, ch[1] - 2)
            fx.add(fx5.Arc(c_[0], c_[1], 22 * s, 120 if face < 0 else 60, 150 * -face, 8 * s, fx5.WIND, life=16, grow=4))
            fx.add(fx5.Arc(c_[0] - 4, c_[1], 16 * s, 130 if face < 0 else 50, 140 * -face, 4 * s, fx5.WIND[1:], life=13, grow=4))
            bfx.add("k_upslash", "aqua", f, (c_[0] - 6, c_[1] - 6), 0.8 * s, flip=True)
            return
        cols = [fx5.POISON[1], fx5.POISON[2], fx5.POISON[3], fx5.POISON[4]]
        if kind == "thrust":
            h = live["shand"]
            fx.add(fx5.Arc(h[0] - 8, h[1] + 30, 30, -80, 28, 3 * s, cols[1:], life=9, grow=2))
            bfx.add("strike", "poison", f, (h[0] + 2, h[1]), 0.9 * s)
        elif kind == "up":
            fx.add(fx5.Arc(ch[0] + 4, ch[1] - 2, 20 * s, 70, -160, 6 * s, cols, life=13, grow=4))
            bfx.add("k_upslash", "poison", f, (ch[0] + 12, ch[1] - 8), 0.7 * s)
        elif kind == "spin":
            fx.add(fx5.Arc(ch[0] + 2, ch[1] + 2, 24 * s, -150, 250, 6 * s, cols, life=14, grow=5, squash=0.45))
            bfx.add("k_slash", "poison", f, (ch[0] + 14, ch[1]), 0.75 * s)
        else:                                                   # 大斬撃（必殺の締め）
            fx.add(fx5.Arc(ch[0] + 4, ch[1] - 2, 30, -110, 230, 9, cols, life=18, grow=5, squash=0.7))
            bfx.add("k_mslash", "poison", f, (ch[0] + 16, ch[1] - 4), 0.85)

    while f_src <= total_src:
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if FX["hitstop"] else 0
            kb_w, kb_amp = new_hit[0], new_hit[4]
            sg_ = 1 if kb_w == "n" else -1
            if new_hit[1] not in ("clash",):
                recoil[kb_w] = [recoil[kb_w][0], sg_ * (1.6 + 2.2 * kb_amp)]
            zoom.v += 0.010 * kb_amp
            if new_hit[2] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[2])
            hd_ = 0.0 if kb_w == "n" else math.pi
            A_ = 1.0 + 1.2 * kb_amp
            hshake = [math.cos(hd_) * A_, 0.4 * A_, 0, int(6 + 4 * kb_amp)]
            scr_flash = 0.10 + 0.10 * new_hit[2] + (0.15 if new_hit[1] == "final" else 0.0)
        stopped = stop_left > 0

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("s", sk, shion, True), ("n", nk, nagi, False)):
            p, pos, rot, sq = ksample(ks, t)
            p = dict(p)
            sw_ = p.get("sw")
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, RECOILS[c]), LEGS)
            if sw_ is not None:
                p["sw"] = sw_
            dl = p["lean"] - prev_lean[c] if prev_lean[c] is not None and not stopped else 0.0
            prev_lean[c] = p["lean"]
            rc = recoil[c]
            if stopped and c == kb_w:
                pos = (pos[0] + (1 if n_out % 2 else -1) * min(2, kb_amp), pos[1])
            if c == "s" and BIND[0] + 0.1 < t < BIND[1]:          # 渦に巻かれて震える
                pos = (pos[0] + (1 if f_src % 4 < 2 else -1) * 0.6, pos[1])
            pos = (pos[0] + rc[0], pos[1])
            if not stopped:
                rc[0] += rc[1]
                rc[1] *= 0.62
                rc[0] = max(-18.0, min(18.0, rc[0] * 0.965))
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
            p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + (0 if c == "s" else 2))
            if c == "n" and TOR[0] - 0.8 < t < TOR[3]:            # 必殺の溜め・放出：髪が風で大きくなびく
                p["hair"] += 3.0 + math.sin(n_out * 0.4)
            p["cape"] = csp.x
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, 1 + sq * 0.6, 1 - sq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-6:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, rot=rot, spd=spd)
            live[c + "hand"], live[c + "chest"], live[c + "hip"] = hand, chest, hip
        sh_, nh_ = S["s"]["hip"], S["n"]["hip"]

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.02, hp[who] - HP_DMG.get(kind, 0.05))
            lag_wait[who] = 24
            ag = "n" if who == "s" else "s"
            at = S[who]["chest"]
            front = 1 if who == "s" else -1                     # 受けた側の前（攻撃してきた向き）
            hit_pt = (at[0] + front * 5, at[1] - 1)
            hdir = math.pi if who == "s" else 0.0               # 吹き飛ぶ向き
            pal = PALS[ag]
            cols = COLS[ag]
            flip_ = ag == "n"                                   # 凪の攻撃は左向き
            if kind == "clash":
                cp = ((S["s"]["hand"][0] + S["n"]["chest"][0]) / 2, (S["s"]["hand"][1] + S["n"]["chest"][1]) / 2 + 4)
                bfx.add("clash", "orig", f_src, cp, 1.1)
                bfx.add("impact_heavy", "poison", f_src, cp, 0.7)
                bfx.add("ice_small", "aqua", f_src, cp, 0.8, flip=True)
                fx.add(fx5.Particles(fx5.burst(rng, *cp, 24, 3.5, fx5.POISON[2:], (10, 24)) +
                                     fx5.burst(rng, *cp, 24, 3.5, fx5.WATER[2:], (10, 24)), grav=0.05))
                fx.add(fx5.Ring(cp[0], cp[1], 40, (255, 255, 255), 12, sq=0.9))
                shocks.append([cp[0], cp[1], 0, 0.6])
                hshake = [0, 1.5, 0, 10]
            elif kind in ("block", "parry", "tguard"):
                bfx.add("impact_light", pal, f_src, hit_pt, 0.6, flip=flip_)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 10, 2.8, [(255, 250, 230)] + cols[3:], (6, 14),
                                               dir=hdir, spread=1.0)))
                if kind == "tguard":
                    bfx.add("clash", "orig", f_src, hit_pt, 0.7)
            elif kind == "mist":
                bfx.add("toxic_small", "poison", f_src, (at[0], at[1] - 2), 0.8)
                fx.add(fx5.Particles(fx5.burst(rng, *at, 10, 1.2, [fx5.POISON[3], fx5.TOXGREEN[2]], (14, 28), up=0.4)))
            else:
                big = fl >= 2
                bfx.add("impact_heavy" if big else "impact_light", pal, f_src, hit_pt, 1.0 if big else 0.8, flip=flip_)
                if ag == "s":
                    bfx.add("toxic_heavy" if kind == "lotus" else "toxic_small", "poison", f_src, hit_pt,
                            1.0 if kind == "lotus" else 0.6)
                else:
                    bfx.add("ice_heavy" if big else "ice_small", "aqua", f_src, hit_pt, 0.9 if big else 0.8, flip=flip_)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 26 if big else 14, 3.8 if big else 2.8,
                                               [(255, 255, 240)] + cols[2:], (10, 24), dir=hdir, spread=1.0), grav=0.06))
                if big:
                    fx.add(fx5.Ring(hit_pt[0], hit_pt[1], 26, cols[3], 12))
                    impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
                if kind == "spike":
                    bfx.add("ground", "poison", f_src, (nh_[0], GROUND), 1.2)
                if kind == "geyser":
                    bfx.add("ground", "aqua", f_src, (sh_[0], GROUND), 1.3)
                if kind == "final":
                    bfx.add("final", "aqua", f_src, hit_pt, 1.0)
                    bfx.add("ult_afterglow", "aqua", f_src + 14, (at[0] - 10, GROUND), 1.0)
                    fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 80, 5.0, fx5.WATER[1:], (20, 44), size=(1, 3)), grav=0.08))
                    shocks.append([hit_pt[0], hit_pt[1], 0, 1.0])
                    t_final_out = n_out / FPS
                if kind in ("lotus", "break", "wind", "geyser", "dslash"):
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.5])
            if kind not in ("block", "parry", "tguard", "mist", "clash"):
                flash[who] = 2 if fl > 1 else 1

        if not stopped:
            # ---- 斬撃の軌跡
            for th, who, kind, s in SLASHES:
                if f_src == fr(th) - 3:
                    slash_fx(who, kind, s, f_src)
            for th, who, kind, s in SLASHES:                       # 予備動作の光
                if f_src == fr(th) - 9 and kind != "big":
                    bfx.add("anticip", PALS[who], f_src, (lambda fs, w=who: live[w + "hand"]), 1.0)
            # ---- 凪の打撃・蹴り上げ（水色の軌跡）
            if f_src == fr(5.02) - 2:
                bfx.add("strike", "aqua", f_src, (live["nhand"][0] - 4, live["nhand"][1]), 0.9, flip=True)
            if f_src == fr(5.25) - 3:
                fx.add(fx5.Arc(nh_[0] - 2, nh_[1] - 4, 16, 100, 120, 5, fx5.WIND, life=12, grow=4))
            # ---- 風の刃
            for t0, t1 in BLADES:
                if f_src == fr(t0):
                    h = live["nhand"]
                    tgt = live["schest"][0] + 4
                    fx.add(fx5.WindBlade(h[0] - 4, h[1] - 2, tgt, fr(t1) - fr(t0), rng))
                    bfx.add("muzzle", "aqua", f_src, h, 0.5)
            # ---- 毒霧散布
            if f_src == fr(MIST[0]):
                fx.add(fx5.Mist(sh_[0] + 10, nh_[0] + 10, GROUND, rng, frames=fr(MIST[1]) - fr(MIST[0]), life=120))
                bfx.add("toxic_small", "poison", f_src, (live["shand"][0] + 6, live["shand"][1]), 0.9)
                for o in (0, 14):
                    pass
            if f_src == fr(MIST[1]):
                bfx.add("toxic_heavy", "poison", f_src, (nh_[0], nh_[1] - 8), 0.9)
            # ---- 毒蝕の印
            if f_src == fr(SEAL[0]):
                runes["seal"] = fx.add(fx5.Rune(nh_[0], GROUND, 24, fx5.POISON, grow=12))
                bfx.add("circle_floor", "poison", f_src, (nh_[0], GROUND), 0.9, time=(SEAL[1] - SEAL[0]))
                bfx.add("toxic_small", "poison", f_src, (live["shand"][0], GROUND - 2), 0.7)
                fx.add(fx5.Particles(fx5.burst(rng, live["shand"][0] + 3, GROUND - 1, 12, 2.0, fx5.POISON[2:], (10, 20),
                                               dir=-math.pi / 2, spread=1.2), grav=0.08))
            if fr(SEAL[0]) < f_src < fr(SEAL[1]) and "seal" in runes:
                runes["seal"].boost = (f_src - fr(SEAL[0])) / (fr(SEAL[1]) - fr(SEAL[0]))
                if f_src % 5 == 0:
                    x_ = live["shand"][0] + (nh_[0] - live["shand"][0]) * rng.uniform(0.1, 0.9)
                    fx.add(fx5.Particles([(x_, GROUND - 1, 0, -0.4, 18, fx5.POISON[3], 1)]))
            if f_src == fr(SEAL[1]):
                runes.pop("seal").end()
                fx.add(fx5.Spikes(nh_[0], GROUND, 14, rng, n=10, h=34))
            # ---- 流水の拘束
            if f_src == fr(BIND[0]):
                fx.add(fx5.WaterBind(sh_[0], GROUND, rng, fr(BIND[1]) - fr(BIND[0])))
                bfx.add("circle_floor", "aqua", f_src, (sh_[0], GROUND), 0.9, time=(BIND[1] - BIND[0]))
            # ---- 刀と蹴り：ぶつかる前のため
            if f_src == fr(13.30):
                bfx.add("anticip", "poison", f_src, lambda fs: live["shand"], 1.3)
                bfx.add("anticip", "aqua", f_src, lambda fs: live["nchest"], 1.3)
            # ---- 紫苑の必殺「百花毒ノ舞」
            if f_src == fr(15.12):
                bfx.add("ult_converge", "poison", f_src, lambda fs: live["shand"], 1.0, time=0.65)
                runes["s_ult"] = fx.add(fx5.Rune(sh_[0], GROUND, 22, fx5.POISON, grow=10))
            if fr(15.12) < f_src < fr(15.70) and f_src % 3 == 0:
                h = live["shand"]
                a_ = rng.uniform(0, math.tau)
                d_ = rng.uniform(14, 26)
                fx.add(fx5.Particles([(h[0] + math.cos(a_) * d_, h[1] + math.sin(a_) * d_, -math.cos(a_) * d_ / 12,
                                       -math.sin(a_) * d_ / 12, 12, fx5.POISON[3], 1.5)], drag=1.0))
            if f_src == fr(15.70):
                bfx.add("ult_ignite", "poison", f_src, lambda fs: live["shand"], 0.6)
                scr_flash = max(scr_flash, 0.3)
                zpunch = max(zpunch, 0.14)
                shocks.append([live["shand"][0], live["shand"][1], 0, 0.5])
            if f_src == fr(15.85) and "s_ult" in runes:
                runes.pop("s_ult").end()
            if f_src == fr(LOTUS[0]):
                ch = live["nchest"]
                offs = [(-10, -16, 0), (9, -26, 2), (-2, -2, 4), (13, -8, 6), (-15, -30, 8), (2, -38, 10)]
                for ox, oy, dl_ in offs:
                    bloom_ = fr(LOTUS[1]) - fr(LOTUS[0]) - dl_ - 3
                    fx.add(fx5.Lotus(ch[0] + ox, ch[1] + oy + 8, rng.uniform(0.9, 1.25), rng, bloom=bloom_, delay=dl_))
                bfx.add("toxic_heavy", "poison", f_src, (ch[0], ch[1]), 0.8)
            # ---- 凪の必殺「蒼渦の奔流」
            if f_src == fr(18.95):
                runes["n_ult"] = fx.add(fx5.Rune(nh_[0], GROUND, 26, fx5.WATER, grow=12))
                bfx.add("ult_converge", "aqua", f_src, lambda fs: (live["nchest"][0] - 2, live["nchest"][1] - 2), 1.1,
                        time=0.7)
                bfx.add("circle_charge", "aqua", f_src + 10, lambda fs: (live["nhand"][0] - 6, live["nhand"][1]), 1.2,
                        time=0.75)
            if fr(18.95) < f_src < fr(TOR[0]) and f_src % 2 == 0:
                c_ = live["nchest"]
                a_ = rng.uniform(0, math.tau)
                d_ = rng.uniform(22, 40)
                fx.add(fx5.Particles([(c_[0] + math.cos(a_) * d_, c_[1] + math.sin(a_) * d_ * 0.8,
                                       -math.cos(a_) * d_ / 14, -math.sin(a_) * d_ * 0.8 / 14, 14,
                                       fx5.WATER[int(rng.integers(2, 5))], 1.5)], drag=1.0))
            if f_src == fr(TOR[0] - 0.12):
                bfx.add("ult_ignite", "aqua", f_src, lambda fs: live["nhand"], 0.8)
                scr_flash = max(scr_flash, 0.35)
                zpunch = max(zpunch, 0.16)
                shocks.append([live["nhand"][0], live["nhand"][1], 0, 0.7])
            if f_src == fr(TOR[0]):
                if "n_ult" in runes:
                    runes.pop("n_ult").end()

                def head(t0=TOR[0]):
                    tt = live["t"]
                    h0 = live["nhand"][0] - 4
                    blk = live["shand"][0] + 5
                    if tt < TOR[1]:
                        return h0 + (blk - h0) * ease("out", (tt - t0) / (TOR[1] - t0))
                    if tt < TOR[2]:
                        return blk + math.sin(tt * 40) * 0.8
                    return blk + (4 - blk) * ease("in", min(1.0, (tt - TOR[2]) / 0.3))
                torrent = fx.add(fx5.Torrent(lambda: live["nhand"][0] - 3, lambda: live["nhand"][1] + 1, head, rng, half=15))
            if torrent is not None and fr(TOR[1]) <= f_src < fr(TOR[2]):
                shake_left, shake_amp = max(shake_left, 2), max(shake_amp, 1)
                zoom.v += 0.0015
                if f_src % 4 == 0:                                  # 刀で受け止める火花
                    p_ = (live["shand"][0] + 4, live["nhand"][1] + rng.uniform(-8, 8))
                    fx.add(fx5.Particles(fx5.burst(rng, *p_, 4, 3.0, [(255, 250, 230), fx5.WATER[3], fx5.POISON[3]],
                                                   (6, 14), dir=math.pi, spread=1.2), grav=0.05))
            if torrent is not None and f_src == fr(TOR[3]):
                torrent.stop()
            # ---- 土煙
            if f_src in dust_at:
                for who, size in dust_at.pop(f_src):
                    x = S[who]["hip"][0]
                    fx.add(fx5.Particles(fx5.burst(rng, x, GROUND - 1, int(10 * size), 1.4 * size,
                                                   [(150, 140, 130), (110, 104, 100)], (14, 26), dir=-math.pi / 2,
                                                   spread=1.4, up=0.2), grav=0.02, front=False))
                    if size >= 0.95:
                        bfx.add("land", "white", f_src, (x, GROUND), min(1.3, size))
            if f_src in slam_at:
                amp = slam_at.pop(f_src)
                bfx.add("land", "white", f_src, (sh_[0], GROUND), min(1.6, amp * 1.2))
                shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
            fx.update()
        live["t"] = t

        comp = (window is None or window[0] - 20 <= f_src <= window[1]) and (only is None or f_src in only)
        # ---- カメラ
        top_y = min(sh_[1], nh_[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (sh_[0] + nh_[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        camx += (tx_ - camx) * 0.12
        camy += (ty_ - camy) * 0.15
        dd = abs(nh_[0] - sh_[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        intro_z = max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0
        ult = 1.0 if (15.1 < t < 17.7) or (18.9 < t < 22.8) else 0.0
        z = zoom.step(zt - 0.1 * intro_z - lift * 0.006 + (0.07 if stopped else 0.0) - 0.08 * ult)
        if TOR[0] < t < TOR[0] + 0.8:                                # 奔流を放った直後：引いて全体を見せる
            z -= 0.18 * math.sin(math.pi * (t - TOR[0]) / 0.8)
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
            cy_ += hy_ * dec * ph * 0.6 + abs(hx_) * 0.25 * dec * math.sin(age_ * 2.2)
            hshake[2] += 1
            if hshake[2] >= len_:
                hshake = None
        if shake_left > 0:
            dx, dy = SHAKE[sh_i % len(SHAKE)]
            sh_i += 1
            k = shake_left / 10
            cx_ += dx * shake_amp * min(1, k)
            cy_ += dy * shake_amp * min(1, k)
            shake_left -= 1
        cx_ = min(max(cx_, vw / 2), SW - vw / 2)
        cy_ = min(max(cy_, vh / 2), SH - vh / 2)
        x0, y0 = max(0.0, cx_ - vw / 2), max(0.0, cy_ - vh / 2)
        box = (x0, y0, min(SW, x0 + vw), min(SH, y0 + vh))
        for c in "sn":
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12

        if comp:
            L = fx5.Layer(bg.size)
            orbs.draw(L, (sh_[0], sh_[1] + 4), 1, n_out, show=True)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            for c in ("s", "n"):
                H_ = hist[c]
                if H_ and H_[-1][2] > 2.2 and not stopped:          # 速い動き：残像
                    col = PURPLE if c == "s" else CYAN
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(H_) > j:
                            gim, gxy, _ = H_[-1 - j]
                            g = speedfx.tint(gim, col, 0.6, a_)
                            st.alpha_composite(g, (int(round(gxy[0])), int(round(gxy[1]))))
                st.alpha_composite(S[c]["im"], (int(round(S[c]["xy"][0])), int(round(S[c]["xy"][1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bg, st)
            if impact_now is not None:
                st = speedfx.impact_frame(st.size, impact_now[0], impact_now[1], impact_now[2], impact_now[3])
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            sc = OUT_W / vw
            to_scr = lambda q: ((q[0] - box[0]) * sc, (q[1] - box[1]) * sc)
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
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(200, 230, 255, a_ // 3), width=w_ * 2)
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(255, 255, 245, a_), width=max(2, w_ // 3))
                frame.alpha_composite(lay)
            if scr_flash > 0 and impact_now is None:
                frame.alpha_composite(Image.new("RGBA", frame.size, (255, 252, 240, int(255 * min(0.6, scr_flash)))))
            for t0, attr, name, side, col, big in CALLOUTS:
                hud.callout(frame, t, t0, attr, name, side, col, big)
            t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
            t_out = n_out / FPS
            hud_t0 = INTRO_END + 0.4
            HUD_.draw(frame, hp["s"], hp["n"], lag["s"], lag["n"], 99 - max(0.0, t_out - hud_t0),
                      alpha=max(0.0, min(1.0, (t_out - hud_t0) / 0.2)))
            if n_out < vs_intro.N:
                frame.alpha_composite(intro.frame(n_out))
            overlay(frame, t_out, t_ko)
            if window is None or window[0] <= f_src <= window[1]:
                write(frame.convert("RGB").tobytes() if only is None else (f_src, frame))
        elif new_hit is not None or not stopped:
            bfx.items = [it for it in bfx.items if f_src - it["start"] < 200]
        impact_now = None
        scr_flash = 0.0
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, sh_[0], nh_[0], cx_, vw))
        for c in "sn":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    t_ko = (t_final_out + 1.2) if t_final_out is not None else None
    return n_out, track, t_ko


# ------------------------------------------------------------------ 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    # 紫苑の連撃
    add(3.36, "c.swing", "s", 0.6)
    add(3.50, "k.dash", "s", 1.0)
    for t_ in (3.55, 3.77, 4.01):
        add(t_, "k.slash.swing", "s", 1.0)
    add(4.24, "c.swing_heavy", "s", 0.9)
    add(4.48, "c.jump", "n", 0.6)
    add(4.72, "c.land", "n", 1.0)
    # 凪の反撃
    add(4.94, "r.windstep", "n", 1.0)
    add(4.98, "c.swing", "n", 0.8)
    add(5.20, "c.swing_heavy", "n", 0.8)
    add(5.50, "r.windstep", "n", 1.2)
    add(5.51, "k.slash.heavy", "n", 0.9)
    add(5.75, "c.jump", "s", 0.6)
    add(6.05, "c.land", "s", 1.0)
    add(6.10, "c.backstep", "n", 0.8)
    for t0, t1 in BLADES:
        add(t0, "r.windstep", "n", 1.0)
        add(t0, "r.laser.travel", "n", 0.5, t1)
    # 毒霧散布
    add(MIST[0] - 0.08, "c.swing_heavy", "s", 0.8)
    add(MIST[0], "r.vanish", "s", 1.1)
    add(MIST[0] + 0.1, "r.clone", "c", 0.9)
    add(8.75, "k.dash", "s", 1.1)
    add(8.81, "k.slash.swing", "s", 1.1)
    add(9.18, "c.land", "n", 1.0)
    add(9.15, "c.backstep", "s", 0.8)
    # 毒蝕の印
    add(SEAL[0], "k.slash.hit", "s", 0.6)
    add(SEAL[0], "k.circle.appear", "n", 1.2)
    add(SEAL[0] + 0.03, "k.circle.spin", "n", 1.2, SEAL[1])
    add(SEAL[1] - 0.15, "k.circle.complete", "n", 1.2)
    add(SEAL[1], "k.circle.fire", "n", 1.2)
    add(10.66, "c.land", "n", 1.0)
    # 流水の拘束
    add(BIND[0], "r.circle.appear", "s", 1.2)
    add(BIND[0] + 0.03, "r.circle.spin", "s", 1.3, BIND[1])
    add(BIND[0] + 0.1, "k.beam.charge", "s", 0.7, BIND[1])
    add(BIND[1], "k.beam.fire", "s", 0.9)
    add(BIND[1] + 0.02, "r.ring.open", "s", 1.0)
    add(12.60, "c.land", "s", 1.1)
    # ぶつかり合い
    add(13.40, "k.dash", "s", 1.0)
    add(13.40, "r.windstep", "n", 1.0)
    add(13.46, "k.slash.swing", "s", 1.0)
    add(13.72, "c.land", "c", 0.9)
    add(14.10, "k.slash.swing", "s", 1.0)
    add(14.10, "r.windstep", "n", 1.0)
    add(14.32, "k.slash.heavy", "n", 0.7)
    add(14.85, "c.backstep", "s", 0.8)
    # 百花毒ノ舞
    add(15.12, "r.ult.charge", "s", 1.0, 15.70)
    add(15.30, "r.ult.riser", "s", 0.8)
    add(15.70, "r.ult.fire", "s", 0.9)
    add(15.80, "k.dash", "s", 1.2)
    for th, _, _, _ in ULT_S:
        add(th - 0.04, "k.slash.swing", "s", 1.1)
    add(16.95, "c.jump", "s", 0.8)
    add(LOTUS[0], "r.circle.appear", "n", 1.3)
    add(LOTUS[0] + 0.05, "r.circle.spin", "n", 1.2, LOTUS[1])
    add(LOTUS[1] - 0.2, "r.circle.complete", "n", 1.3)
    add(17.12, "c.land", "s", 0.8)
    add(17.98, "c.land", "n", 1.0)
    # 蒼渦の奔流
    add(18.95, "k.circle.appear", "n", 1.3)
    add(18.98, "k.circle.spin", "n", 1.3, TOR[0])
    add(18.95, "k.beam.charge", "n", 1.2, TOR[0])
    add(19.30, "r.ult.riser", "n", 1.0)
    add(TOR[0], "k.ult.fire", "n", 1.2)
    add(TOR[0], "k.beam.fire", "n", 1.0)
    add(TOR[0], "k.ult.loop", "n", 1.0, TOR[3])
    add(TOR[1], "x.clash.loop", "s", 0.9, TOR[2])
    for tg in (20.10, 20.50, 20.90, 21.30):
        add(tg, "x.clash.beat", "s", 0.8)
    add(TOR[3], "k.beam.fade", "s", 1.2)
    add(23.22, "c.bodyfall", "s", 1.2)
    add(23.44, "c.bounce", "s", 0.8)
    return C


HIT_SOUNDS = {
    "block": [("k.guard", 1.0), ("k.slash.hit", 0.5)], "parry": [("k.guard", 1.0), ("hit.light", 0.6)],
    "tguard": [("k.guard", 0.8)], "slash": [("k.slash.hit", 1.0)], "kick": [("k.kick.hit", 1.2)],
    "palm": [("k.palm.hit", 1.0)], "nkick": [("k.kick.hit", 1.0)], "wind": [("k.wave.hit", 1.1), ("k.slash.hit", 0.7)],
    "blade": [("k.wave.hit", 0.9)], "mist": [("r.guard", 0.6)], "dslash": [("k.slash.hit", 1.2), ("k.palm.hit", 0.5)],
    "spike": [("k.spikes", 1.2), ("hit.crystal", 0.8)], "geyser": [("k.beam.fade", 0.9), ("k.palm.hit", 0.9)],
    "clash": [("x.clash.beat", 1.2), ("k.slash.hit", 0.8)], "uslash": [("k.slash.hit", 1.0)],
    "lotus": [("r.ring.hit", 1.3), ("r.final", 0.7)], "break": [("k.barrier.break", 1.1), ("hit.light", 0.9)],
    "tor": [("k.palm.hit", 0.8)], "final": [("r.final", 1.2), ("k.star.shatter", 0.8)],
}


def make_audio(track, t_ko, n, wav):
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

    def where(who, t):
        i = out_frame(t)
        _, xs, xn, cam, vw = track[i]
        x = {"s": xs, "n": xn}.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, where(who, t), s, dur)
    for t, who, kind, fl, stop, amp in HITS:
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, out_frame(t) / FPS, where(who, t), s)
    vf = lambda k: k / FPS
    mix.play("ui.whoosh", 0.0, 0.0, 1.0)
    mix.play("ui.seam", vf(vs_intro.F_SEAM), 0.1, 1.0)
    mix.play("ui.name", vf(vs_intro.F_NAME), -0.6, 1.0)
    mix.play("ui.name", vf(vs_intro.F_NAME + 5), 0.6, 1.0)
    mix.play("ui.vs", vf(vs_intro.F_VS), 0.0, 1.2)
    mix.play("ui.whoosh", vf(vs_intro.F_OUT), 0.0, 1.0)
    mix.play("ui.fight", INTRO_END - 0.05, 0.0, 1.0)
    if t_ko is not None:
        mix.play("ko", t_ko, 0.0, 1.0)
    return mix.render(wav, n / FPS)


def sheet(times, path):
    want = {fr(t): t for t in times}
    got = {}
    build(lambda x: got.__setitem__(x[0], x[1]), only=set(want))
    ims = [got[k].resize((480, 270)) for k in sorted(got)]
    cols = 5
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (480 * cols, 290 * rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, (k, im) in enumerate(zip(sorted(got), ims)):
        out.paste(im.convert("RGB"), ((i % cols) * 480, (i // cols) * 290 + 20))
        d.text(((i % cols) * 480 + 4, (i // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [2.8, 3.58, 4.05, 4.32, 5.02, 5.56, 6.6, 6.9, 7.9, 8.4, 8.86, 9.8,
                                                       10.12, 11.5, 11.95, 12.2, 13.5, 14.45, 15.5, 15.95, 16.3, 16.64,
                                                       17.3, 17.56, 18.5, 19.3, 19.8, 20.6, 21.7, 22.52, 23.0, 24.5]
        sheet(ts, os.path.join(out, "fight5_sheet.png"))
        return
    silent = os.path.join(out, "_fight5_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, t_ko = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, "fight5_sfx.wav")
    print("音：", make_audio(track, t_ko, n, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "fight5.mp4")], check=True)


if __name__ == "__main__":
    main()
