# -*- coding: utf-8 -*-
"""第6戦：墨崎 結（すみさき ゆい）vs 紫苑（しおん）— 約26秒・60fps・横 1920×1080・効果音つき。

  python3 fight6.py                 → out/fight6.mp4
  python3 fight6.py --sheet [時刻…] → out/fight6_sheet.png（確認用のコマ一覧）

左：結（刀＋墨の操作。墨になって床に潜る・墨の分身・時間差で爆ぜる墨）。右：紫苑（刀＋毒術）。勝つのは結。
■ 下半身は legs.LegSolver が毎フレーム作り直す（足は床に着いたまま・片足ずつ踏み出す・空中で脚を畳む・着地で沈む）
■ 大技をくらったら舞台の端まで吹き飛ぶ（低い放物線 → 床で跳ねる → 床を削って滑り止まる。大技は宙返り）
■ 流れ（動きの時計。動画はヒットストップのぶん少し長い）
  0.0–2.6    「結 VS 紫苑」→ FIGHT!
  3.3–4.0    同時に踏み込み、刀と刀がぶつかって弾き合う
  4.1–6.0    紫苑の連撃（突き・斬り上げは受ける → 回転斬り → 蹴り）で結は左端まで吹き飛ぶ
  6.1–8.6    墨化・潜行：結が墨になって床に沈み、墨だまりで紫苑の足もとへ → 立ち上がりざまに斬り上げ →
             跳んで空中の袈裟斬り。紫苑は右端まで叩き飛ばされる
  8.8–10.1   毒蝕の印：結の足もとに陣 → 棘。結は後ろへ跳んでかわす
  10.1–11.1  墨の分身：三体の分身が湧き、突っ込んできた紫苑が次々に斬る → 墨化した結が懐へ飛び込み十字の斬撃
  11.3–13.9  墨爆：墨の塊を紫苑のまわりに貼りつけ、目を閉じて待つ → 連鎖して爆ぜ、紫苑は右端まで吹き飛ぶ
  14.0–17.7  紫苑の必殺「百花毒ノ舞」：5 連の斬撃 → 結のまわりに毒の蓮が咲いて爆ぜ、結は左端まで吹き飛んで膝をつく
  17.9–20.7  結の必殺「墨華繚乱」：床一面に墨が広がり、結は墨に溶ける → 墨の棘で紫苑を打ち上げ →
             墨の筋が三度貫き → 頭上に現れて大袈裟斬り。紫苑は右端まで叩き飛ばされて倒れる
  21.2–      決着・勝者 結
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
import rig7
import shion
import speedfx
import stage
import vfx_layer
import vs_intro
import yui
from legs import LegSolver
from cutin import CutIn, N as CUT_N
import ui_kit
from poison_title import PoisonTitle
from motion import Strike
from fxconf import FX
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, GUARD, HIT, SLIDE, CROUCH, BACKSTEP, DASH, BLOWN, LIE, W, LIE_Y, text_c
from fight4 import KNEEL
from fight5 import (S_ST, S_READY, S_DASH, S_THRUST, S_UPCH, S_UPSL, S_SPINPRE, S_SPIN, S_CHAMB, S_KICK, S_PARRY,
                    S_STAB, S_HIGH, S_FIN, SW_HIT, SW_BLOWN, SW_SLIDE, SW_CROUCH, SW_BACK, SW_LIE, ksample, draw_char,
                    LEGS, CX, fr)
from yui_showcase import (Y_CALM, Y_KAMAE, Y_PRE, Y_SLASH, Y_UPCH, Y_UP, Y_HIGH, Y_KESA, Y_SPREAD, Y_SPREAD2, Y_LOW,
                          Y_RUN, Y_FIN, INK, TEAL, drops, Splat, Flung, Spatter, InkPool, Ribbons, InkBolt, InkSlash,
                          InkBomb, InkBlast, washi_stage, ink_figure, sink_body)

HERE = os.path.dirname(os.path.abspath(__file__))
NAME_L, NAME_R = "結", "紫苑"
WINNER = NAME_L
TEALC = (80, 222, 192)
PURPLE = (176, 96, 250)
INTRO_END = vs_intro.N / FPS

# ------------------------------------------------------------------ ポーズ
Y_DASH = W(DASH, f_up=150, f_low=170, sw=185)
Y_GUARD = W(GUARD, f_up=160, f_low=230, sw=275)
Y_HIT = W(HIT, sw=230, skid=True)
Y_BLOWN = W(BLOWN, sw=250)
Y_SLIDE = W(SLIDE, sw=150, skid=True)
Y_SKID = W(CROUCH, lean=22, sw=150, skid=True)
Y_KNEEL = W(KNEEL, sw=120, face="closed")
S_HIT = W(SW_HIT, skid=True)
S_SLIDE = W(SW_SLIDE, skid=True)
S_SKID = W(SW_CROUCH, lean=22, skid=True)
PY = dict(blown=Y_BLOWN, slide=Y_SLIDE, skid=Y_SKID, stand=Y_KAMAE)
PS = dict(blown=SW_BLOWN, slide=S_SLIDE, skid=S_SKID, stand=S_ST)

SINK = (6.15, 6.50, 6.95, 7.20)                   # 墨化・潜行：沈む → 墨だまり → 滑る → 立ち上がる
MELTS = [(10.80, 10.90, 11.00), (18.50, 18.62, 19.85)]   # 溶ける → 消える → 現れる
SEAL = (8.85, 9.58)                               # 毒蝕の印：陣 → 棘
CLONES = [(10.16, 30, 10.42), (10.24, 12, 10.56), (10.32, -6, 10.70)]   # (湧く, x, 紫苑に斬られる)
CROSS = 11.05
THROW = 11.40
BOMBS = [(14, 0, 12.50), (30, -42, 12.60), (50, 0, 12.69), (60, -24, 12.77), (38, -14, 12.86)]
ULT_S = [(14.85, S_THRUST, 34, S_READY, "thrust"), (15.03, S_UPSL, 32, S_UPCH, "up"),
         (15.21, S_SPIN, 36, S_SPINPRE, "spin"), (15.39, W(S_UPSL, sw=270), 33, S_UPCH, "up"),
         (15.57, S_SPIN, 38, S_SPINPRE, "big")]
LOTUS = (15.78, 16.35)
YU = dict(spread=18.05, spikes=18.90, bolts=(19.22, 19.42, 19.62), final=20.02)
END_CLOCK = 24.6


def knock(add, t0, x0, d, P, h=22, spin=False, end=None):
    """大技で舞台の端まで吹き飛ぶ：低い放物線 → 床で跳ねる → もう一度跳ねる → 床を削って滑り止まる"""
    s = 1 if d > 0 else -1
    r = (lambda a: -s * a) if spin else (lambda a: 0)
    add(t0 + 0.16, P["blown"], (x0 + 0.40 * d, -h), rot=r(150), ease="out2")
    add(t0 + 0.30, W(P["blown"], lean=-14), (x0 + 0.66 * d, -h * 0.5), rot=r(300))
    add(t0 + 0.38, P["slide"], (x0 + 0.76 * d, 0), rot=r(360), ease="in2")
    if spin:
        add(t0 + 0.3801, P["slide"], (x0 + 0.76 * d, 0), rot=0)
    add(t0 + 0.48, P["blown"], (x0 + 0.86 * d, -h * 0.3), ease="out2")
    add(t0 + 0.56, P["slide"], (x0 + 0.93 * d, 0), ease="in2")
    add(t0 + 0.86, P["skid"], (x0 + d, 0), ease="out")
    if end is not None:
        add(t0 + 1.02, end, (x0 + d, 0), ease="out")
    else:
        add(t0 + 1.12, P["stand"], (x0 + d, 0), ease="out")


def yui_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_KAMAE, (-46, 0))
    add(1.20, W(Y_KAMAE, hip=(0, -25.0)), (-46, 0))
    add(2.40, Y_KAMAE, (-46, 0))
    add(3.20, Y_KAMAE, (-46, 0))
    add(3.34, Y_LOW, (-48, 0), ease="out")
    add(3.55, Y_DASH, (-16, 0), ease="in2")                      # 同時に踏み込む
    add(3.62, Y_SLASH, (-12, 0), ease="out")                     # 刀と刀がぶつかる
    add(3.66, Y_SLASH, (-12, 0))
    add(3.86, Y_SLIDE, (-36, 0), ease="out2")
    add(4.02, Y_KAMAE, (-38, 0), ease="out")
    add(4.18, Y_GUARD, (-36, 0), ease="out")                     # 紫苑の連撃を受ける
    add(4.28, W(Y_GUARD, lean=-10, skid=True), (-38, 0), ease="out")
    add(4.40, Y_GUARD, (-38, 0))
    add(4.46, W(Y_GUARD, lean=-12, skid=True), (-40, 0), ease="out")
    add(4.58, Y_GUARD, (-40, 0))
    add(4.68, Y_HIT, (-42, 0), ease="in")                        # 回転斬り
    add(4.80, W(Y_HIT, lean=-10), (-38, 0), ease="out")
    add(4.90, W(Y_HIT, face="shout"), (-36, 0), ease="in")       # 蹴り → 左端まで
    knock(add, 4.90, -36, -98, PY, h=24)
    add(6.05, Y_KAMAE, (-134, 0))
    add(SINK[0], Y_FIN, (-134, 0), ease="out")                   # 墨化・潜行
    add(SINK[1], Y_FIN, (-134, 0))
    add(SINK[2], Y_UPCH, (-24, 0), ease="io")                    # 墨だまりのまま紫苑の足もとへ
    add(7.14, Y_UPCH, (-24, 0))
    add(7.22, Y_UP, (-20, 0), ease="in")                         # 立ち上がりざまに斬り上げ
    add(7.32, Y_LOW, (-18, 0), ease="out")
    add(7.48, Y_HIGH, (-6, -40), ease="out2")                    # 跳ぶ
    add(7.60, Y_HIGH, (-2, -46))
    add(7.66, Y_KESA, (4, -44), ease="in")                       # 空中の袈裟斬り
    add(7.80, W(Y_KESA, lean=22), (14, -26))
    add(7.95, Y_LOW, (22, 0), ease="in2")                        # 着地
    add(8.25, Y_KAMAE, (24, 0), ease="out")
    add(8.60, Y_KAMAE, (24, 0))
    add(9.20, Y_KAMAE, (-18, 0), ease="io")                      # 歩いて間合いを取る
    add(9.42, Y_LOW, (-22, 0), ease="out")                       # 陣に気づいて沈む
    add(9.62, Y_KAMAE, (-52, -46), ease="out2")                  # 後ろへ跳んで棘をかわす
    add(9.86, W(Y_KAMAE, lean=0), (-72, -24))
    add(10.02, Y_LOW, (-80, 0), ease="in2")
    add(10.14, W(Y_SPREAD, face="normal"), (-80, 0), ease="out")  # 墨の分身
    add(10.62, W(Y_SPREAD, face="normal", lean=-6), (-80, 0))
    add(10.75, Y_LOW, (-82, 0), ease="out")
    add(MELTS[0][1], Y_RUN, (-70, 0), ease="in")                 # 墨化して懐へ
    add(MELTS[0][2], Y_RUN, (-20, 0), ease="lin")
    add(CROSS, W(Y_SLASH, lean=14), (-14, 0), ease="out2")       # 十字の斬撃
    add(11.25, W(Y_SLASH, lean=14), (-14, 0))
    add(11.32, Y_PRE, (-16, 0), ease="out")
    add(THROW + 0.02, Y_SLASH, (-12, 0), ease="in")              # 墨の塊を投げつける
    add(11.62, Y_KAMAE, (-14, 0), ease="out")
    add(12.25, Y_KAMAE, (-14, 0))
    add(12.40, Y_FIN, (-14, 0), ease="out")                      # 目を閉じて待つ → 連鎖して爆ぜる
    add(13.40, Y_FIN, (-14, 0))
    add(13.60, Y_KAMAE, (-12, 0), ease="out")
    add(14.50, Y_KAMAE, (-10, 0), ease="io")
    add(14.70, Y_GUARD, (-8, 0), ease="out")                     # 百花毒ノ舞を受ける
    for j, (th, _, _, _, _) in enumerate(ULT_S):
        x = -8 - 2 * j
        add(th, W(Y_HIT, face="shout"), (x, 0), ease="in")
        add(th + 0.09, W(Y_GUARD, lean=-10), (x - 1, 0), ease="out")
    add(15.70, W(Y_HIT, lean=-12, face="closed"), (-18, 0))
    add(16.28, W(Y_HIT, lean=-10, face="closed"), (-18, 0))
    add(LOTUS[1], W(Y_HIT, face="shout"), (-18, 0), ease="in")   # 蓮が爆ぜる → 左端まで
    knock(add, LOTUS[1], -18, -118, PY, h=30, spin=True, end=Y_KNEEL)
    add(17.75, Y_KNEEL, (-136, 0))
    add(17.95, Y_FIN, (-136, 0), ease="out")                     # 立ち上がる
    add(YU["spread"], Y_SPREAD, (-136, 0), ease="out")           # 墨華繚乱
    add(18.42, W(Y_SPREAD2, face="shout"), (-136, 0), ease="in")
    add(MELTS[1][0], W(Y_SPREAD2, face="shout"), (-136, 0))
    add(MELTS[1][1], Y_RUN, (-120, 0), ease="in")
    add(19.80, Y_HIGH, (66, -72), ease="io")                     # 消えている間に紫苑の頭上へ
    add(MELTS[1][2], Y_HIGH, (66, -72))
    add(YU["final"], Y_KESA, (74, -62), ease="in")               # 大袈裟斬り
    add(20.16, W(Y_KESA, lean=22), (80, -38))
    add(20.34, Y_LOW, (84, 0), ease="in2")
    add(20.72, Y_KAMAE, (84, 0), ease="out")
    add(21.10, Y_FIN, (84, 0), ease="out")
    add(END_CLOCK + 1, Y_FIN, (84, 0))
    return k


def shion_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, S_ST, (46, 0))
    add(1.20, W(S_ST, hip=(0, -26.2)), (46, 0))
    add(2.40, S_ST, (46, 0))
    add(3.20, S_ST, (46, 0))
    add(3.34, S_READY, (48, 0), ease="out")
    add(3.55, S_DASH, (16, 0), ease="in2")
    add(3.62, S_THRUST, (12, 0), ease="out")                     # ぶつかる
    add(3.66, S_THRUST, (12, 0))
    add(3.86, S_SLIDE, (36, 0), ease="out2")
    add(4.02, S_ST, (38, 0), ease="out")
    add(4.10, S_READY, (40, 0))
    add(4.22, S_DASH, (10, 0), ease="in2")                       # 連撃
    add(4.28, S_THRUST, (6, 0), ease="out")
    add(4.38, S_UPCH, (6, 0))
    add(4.46, S_UPSL, (4, 0), ease="in")
    add(4.56, S_SPINPRE, (4, 0), ease="out")
    add(4.68, S_SPIN, (2, 0), ease="in")
    add(4.78, S_CHAMB, (2, 0), ease="out")
    add(4.90, S_KICK, (0, 0), ease="in")
    add(5.08, S_ST, (2, 0), ease="out")
    add(6.40, W(S_ST, face="normal"), (2, 0))
    add(6.90, S_READY, (4, 0), ease="out")                       # 足もとの墨だまりに気づく
    add(7.10, S_PARRY, (4, 0), ease="out")
    add(7.22, W(S_HIT, face="shout"), (6, 0), ease="in")         # 斬り上げで浮く
    add(7.42, SW_BLOWN, (14, -38), ease="out2")
    add(7.58, W(SW_BLOWN, lean=-14), (22, -46))
    add(7.66, W(SW_HIT, face="shout"), (24, -44), ease="in")     # 空中の袈裟斬り → 右端まで
    add(7.80, SW_BLOWN, (46, -16), ease="in2")
    add(7.86, S_SLIDE, (54, 0), ease="in")
    add(7.98, SW_BLOWN, (74, -12), ease="out2")
    add(8.08, S_SLIDE, (88, 0), ease="in2")
    add(8.42, S_SKID, (128, 0), ease="out")
    add(8.66, S_ST, (128, 0), ease="out")
    add(SEAL[0], S_STAB, (126, 0), ease="in")                    # 毒蝕の印
    add(SEAL[1], S_STAB, (126, 0))
    add(9.78, S_ST, (126, 0), ease="out")
    add(9.95, S_READY, (128, 0))
    add(10.22, S_DASH, (64, 0), ease="in2")                      # 突っ込んで分身を斬る
    add(10.32, S_SPINPRE, (58, 0), ease="out")
    add(10.42, S_SPIN, (52, 0), ease="in")
    add(10.50, S_UPCH, (46, 0), ease="out")
    add(10.56, S_UPSL, (34, 0), ease="in")
    add(10.63, S_READY, (30, 0), ease="out")
    add(10.70, S_THRUST, (16, 0), ease="in")
    add(10.88, S_ST, (18, 0), ease="out")
    add(CROSS, W(S_HIT, face="shout"), (20, 0), ease="in")       # 十字の斬撃
    add(11.25, W(S_HIT, lean=-12), (32, 0), ease="out")
    add(11.45, W(SW_CROUCH, face="closed"), (34, 0), ease="out")
    add(12.10, W(SW_CROUCH, face="shout"), (34, 0))
    add(12.30, S_ST, (34, 0), ease="out")
    add(12.46, S_READY, (36, 0))
    add(12.50, W(S_HIT, face="shout"), (36, 0), ease="in")       # 墨が爆ぜる
    add(12.86, W(S_HIT, face="shout"), (38, 0))                  # 最後の一発 → 右端まで
    knock(add, 12.86, 38, 96, PS, h=26, spin=True)
    add(14.00, S_HIGH, (134, 0), ease="out")                     # 百花毒ノ舞：毒を集める
    add(14.55, W(S_HIGH, lean=-12), (134, 0))
    add(14.75, S_DASH, (40, 0), ease="in2")
    for th, pose, x, pre, _ in ULT_S:
        add(th - 0.08, pre, (x + 3, 0), ease="out")
        add(th, pose, (x, 0), ease="in")
    add(15.70, SW_BACK, (52, -16), ease="out")                   # 跳び退く
    add(15.86, S_ST, (72, -30), ease="out2")
    add(16.02, SW_CROUCH, (92, 0), ease="in2")
    add(16.15, S_FIN, (94, 0), ease="out")                       # 背後で蓮が咲く
    add(17.00, S_FIN, (94, 0))
    add(17.30, S_ST, (94, 0), ease="out")
    add(18.55, S_ST, (94, 0))
    add(18.72, S_PARRY, (94, 0), ease="out")                     # 床の墨に気づく
    add(YU["spikes"], W(S_HIT, face="shout"), (94, 0), ease="in")   # 墨の棘で打ち上げ
    add(19.08, SW_BLOWN, (96, -52), ease="out2")
    add(19.30, W(SW_BLOWN, lean=-14), (98, -58))
    add(19.60, SW_BLOWN, (100, -60))
    add(19.90, W(SW_BLOWN, lean=-14), (100, -58))
    add(YU["final"], W(SW_HIT, face="shout"), (100, -56), ease="in")   # 大袈裟斬り → 右端へ叩き落とす
    add(20.15, SW_BLOWN, (114, -36), rot=-120, ease="out2")
    add(20.28, SW_BLOWN, (128, -14), rot=-260)
    add(20.38, SW_LIE, (134, LIE_Y), rot=-450, squash=0.25, ease="in2")
    add(20.50, W(SW_LIE, f_up=220, f_low=240), (136, LIE_Y - 6), rot=-456, squash=-0.08, ease="out2")
    add(20.62, SW_LIE, (138, LIE_Y), rot=-450, squash=0.1, ease="in2")
    add(20.80, SW_LIE, (138, LIE_Y), rot=-450, ease="out")
    add(END_CLOCK + 1, SW_LIE, (138, LIE_Y), rot=-450)
    return k


# ------------------------------------------------------------------ 当たり（時刻, 受けた側 y/s, 種類, 光, ヒットストップ, 揺れ）
HITS = [(3.62, "s", "clash", 2, 5, 2),
        (4.28, "y", "block", 0, 2, 1), (4.46, "y", "block", 0, 2, 1), (4.68, "y", "slash", 1, 3, 1),
        (4.90, "y", "kick", 2, 6, 2),
        (7.22, "s", "uslash", 1, 3, 1), (7.66, "s", "dslash", 2, 6, 2),
        (CROSS, "s", "cross", 2, 5, 2),
        (BOMBS[-1][2], "s", "bomb", 3, 7, 2)] + \
    [(th, "y", "pslash", 1, 2, 1) for th, *_ in ULT_S[:-1]] + [(ULT_S[-1][0], "y", "pslash", 2, 3, 2)] + \
    [(LOTUS[1], "y", "lotus", 3, 7, 2),
     (YU["spikes"], "s", "ispike", 2, 4, 2)] + [(tb, "s", "bolt", 1, 2, 1) for tb in YU["bolts"]] + \
    [(YU["final"], "s", "final", 3, 10, 3)]
HP_DMG = {"clash": 0.0, "block": 0.02, "slash": 0.07, "kick": 0.12, "uslash": 0.08, "dslash": 0.13, "cross": 0.12,
          "bomb": 0.18, "pslash": 0.05, "lotus": 0.22, "ispike": 0.1, "bolt": 0.06, "final": 1.0}
BIG = ("kick", "dslash", "cross", "bomb", "lotus", "final")
STRIKES = {
    "y": [Strike(3.55, "dash", 0.8, 0.10), Strike(3.62, "punch", 1.0, 0.05), Strike(7.22, "upslash", 1.1, 0.07),
          Strike(7.66, "punch", 1.1, 0.06), Strike(CROSS, "punch", 1.1, 0.05), Strike(THROW, "throw", 1.0, 0.10),
          Strike(YU["final"], "punch", 1.2, 0.08)],
    "s": [Strike(3.55, "dash", 0.8, 0.10), Strike(4.28, "punch", 1.0, 0.05), Strike(4.46, "upslash", 1.0, 0.06),
          Strike(4.68, "punch", 1.0, 0.07), Strike(4.90, "kick", 1.0, 0.07), Strike(10.42, "punch", 0.9, 0.05),
          Strike(10.56, "upslash", 0.9, 0.05), Strike(10.70, "punch", 0.9, 0.05)] +
         [Strike(th, "punch", 0.8, 0.05) for th, *_ in ULT_S],
}
REACTS = {"y": [], "s": []}
for _t, _w, _k, _fl, _st, _amp in HITS:
    REACTS[_w].append((_t, {"block": 0.3, "clash": 0.4, "bolt": 0.3}.get(_k, 0.55 * _amp)))
SLASHES = [(3.62, "y", "flat"), (3.62, "s", "thrust"), (4.28, "s", "thrust"), (4.46, "s", "up"), (4.68, "s", "spin"),
           (7.22, "y", "up"), (7.66, "y", "kesa"), (10.42, "s", "spin"), (10.56, "s", "up"), (10.70, "s", "thrust")] + \
    [(th, "s", kind) for th, _, _, _, kind in ULT_S] + [(YU["final"], "y", "giant")]
CALLOUTS = [(6.08, "墨の操作", "墨化・潜行", -1, TEALC, False), (8.80, "毒術", "毒蝕の印", 1, PURPLE, False),
            (10.10, "幻術", "墨の分身", -1, TEALC, False), (11.30, "墨の操作", "墨爆", -1, TEALC, False)]
# 必殺の直前で時間を止めて高解像度のカットイン（技名もここで出す）：(時刻, 素材名, 技名, 色, 側, 墨の地)
CUTS = [(13.98, "shion", "百花毒ノ舞", PURPLE, 1, False), (YU["spread"] - 1 / FPS, "yui", "墨華繚乱", TEALC, -1, True)]
HUD_ = hud.HUD(dict(name=NAME_L, mod=yui, color=TEALC, flip=True), dict(name=NAME_R, mod=shion, color=PURPLE))


# ------------------------------------------------------------------ 結の墨の状態（沈む・溶ける）
def yui_state(t):
    """(沈み 0–1, 墨の濃さ, 溶け 0–1, 隠す)"""
    a, b, c, d = SINK
    if a <= t < b:
        return ease("in2", (t - a) / (b - a)), min(1.0, (t - a) / 0.18), 0.0, False
    if b <= t < c:
        return 1.0, 1.0, 0.0, True
    if c <= t < d:
        u = (t - c) / (d - c)
        return 1 - ease("out", u), max(0.0, 1 - max(0.0, u - 0.6) / 0.4), 0.0, False
    for m0, m1, m2 in MELTS:
        if m0 <= t < m1:
            return 0.0, 0.0, (t - m0) / (m1 - m0), False
        if m1 <= t < m2:
            return 0.0, 0.0, 1.0, True
        if m2 <= t < m2 + 0.12:
            return 0.0, 0.0, 1 - (t - m2) / 0.12, False
    return 0.0, 0.0, 0.0, False


def melt_body(im, melt, seed):
    a = np.array(im)
    sil = a.copy()
    sil[..., :3] = INK[0]
    body = Image.blend(im, Image.fromarray(sil, "RGBA"), min(1.0, melt))
    a = np.array(body)
    ys = np.arange(a.shape[0])[:, None]
    noise = np.random.default_rng(seed).random(a.shape[:2])
    a[(noise < melt * 0.55) & (ys > a.shape[0] * (1 - melt * 0.6)), 3] = 0
    return Image.fromarray(a, "RGBA")


def clone_keys(t0, x, ts):
    return [MKey(t0, Y_KAMAE, (x, 0)), MKey(ts - 0.12, Y_KAMAE, (x, 0)), MKey(ts - 0.04, Y_PRE, (x - 2, 0), ease="out"),
            MKey(ts + 1, Y_PRE, (x - 2, 0))]


# ------------------------------------------------------------------ 追加のエフェクト
class Scrape(fx5.Effect):
    """床を削った跡（滑り止まるときに残る灰色の筋）"""

    def __init__(self, x0, x1, y, life=150):
        self.x0, self.x1, self.y, self.life = x0, x1, y, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 50)
        L.back.line([(self.x0, self.y), (self.x1, self.y)], fill=fx5.rgba((120, 116, 110), 200 * f), width=1)


class InkFloor(fx5.Effect):
    """墨華繚乱：結の足もとから床一面に墨が広がる（波打つ縁）"""

    def __init__(self, x0, x1, frames, life):
        self.x0, self.x1, self.n, self.life = x0, x1, frames, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / self.n)) ** 3
        f = min(1.0, (self.life - self.t) / 30)
        xe = self.x0 + (self.x1 - self.x0) * g
        top = []
        for i in range(61):
            x = self.x0 + (xe - self.x0) * i / 60
            hh = 2.5 + 1.5 * math.sin(x * 0.21 + self.t * 0.18) + (3 if i > 54 else 0)
            top.append((x, GROUND + 1 - hh))
        pts = top + [(xe, GROUND + 6), (self.x0, GROUND + 6)]
        L.back.polygon(pts, fill=fx5.rgba(INK[0], 235 * f))
        L.back.line(top[::3], fill=fx5.rgba(TEAL, 120 * f), width=1)


class InkSpikes(fx5.Spikes):
    """墨の棘：床の墨から黒い棘が突き出す"""

    def update(self):
        self.t += 1
        if self.t == 3:
            for x, h, lean, w, _ in self.sp:
                self.spawn.append(drops(self.rng, x, self.g - h * 0.6, 5, 2.4, dir=-math.pi / 2, spread=0.9))
        if self.t == self.life - 8:
            for x, h, lean, w, _ in self.sp:
                self.spawn.append(drops(self.rng, x, self.g - h * 0.4, 5, 1.6))
        self.dead = self.t >= self.life

    def draw(self, L):
        for x, h, lean, w, delay in self.sp:
            k = self.t - delay
            if k <= 0:
                continue
            g = min(1, k / 3)
            hh = h * (1 - (1 - g) ** 3) * (1 if self.t < self.life - 8 else 0.35)
            tip = (x + math.sin(lean) * hh, self.g - hh)
            L.front.polygon([(x - w, self.g), tip, (x + w, self.g)], fill=fx5.rgba(INK[0], 255))
            L.front.line([(x + w * 0.2, self.g - 2), tip], fill=fx5.rgba(INK[2], 255))
            L.front.point(tip, fill=fx5.rgba(TEAL, 255))


def make_intro():
    ref = os.path.join(HERE, "ref")
    yu = Image.open(os.path.join(ref, "yui_vs_art.png")).convert("RGB")       # VS 用の立ち絵（正方形）
    sh = Image.open(os.path.join(ref, "shion_vs_art.png")).convert("RGB")
    return vs_intro.VSIntro(yu, NAME_L, TEALC, sh, NAME_R, PURPLE, left_focus=(0.55, 0.42), right_focus=(0.42, 0.42),
                            plates=(ui_kit.name_plate("yui", "墨崎 結", -1), ui_kit.name_plate("shion", "紫苑", 1)),
                            vs_img=ui_kit.vs_text())


FINISH = None


def overlay(frame, t, t_ko):
    """FIGHT と決着（ui_kit で統一した見た目）"""
    global FINISH
    if INTRO_END - 0.05 <= t < INTRO_END + 0.55:
        ui_kit.fight_card(frame, t - (INTRO_END - 0.05))
    if t >= t_ko:
        if FINISH is None:
            FINISH = ui_kit.Finish("yui", "墨崎 結")
        FINISH.draw(frame, t - t_ko)


def mirror_arc(cx, cy, r, a0, sweep, th, cols, **kw):
    """右向きで決めた三日月を、左向き（紫苑）に裏返す"""
    return fx5.Arc(cx, cy, r, 180 - a0, -sweep, th, cols, **kw)


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    yk, sk = yui_keys(), shion_keys()
    cks = {(t0, x): clone_keys(t0, x, ts) for t0, x, ts in CLONES}
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    intro = make_intro()
    bg = washi_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(66)
    fx = fx5.FXSet()
    bfx = vfx_layer.BattleFX()
    orbs = fx5.Orbs()
    solvers = {"y": LegSolver(LEGS, True), "s": LegSolver(LEGS, False)}
    springs = {c: (Spring(0.12, 0.10), Spring(0.09, 0.09)) for c in "ys"}
    prev_lean = {"y": None, "s": None}
    prev = {"y": None, "s": None}
    hist = {"y": [], "s": []}
    zoom = Spring(0.10, 0.30, 1.2)
    hp = {"y": 1.0, "s": 1.0}
    lag = {"y": 1.0, "s": 1.0}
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
    live = {}
    runes = {}
    t_final_out = None
    track = []
    events = []
    f_src, stop_left, n_out = 0, 0, 0
    cut_ims = {fr(tc): CutIn(nm, "必殺", ti, col, side=sd, ink=ink) for tc, nm, ti, col, sd, ink in CUTS}
    cut, cut_left = None, 0
    plates_ = {}
    total_src = fr(END_CLOCK)

    def slash_fx(who, kind, f):
        ch = live[who + "chest"]
        if who == "y":                                         # 結：墨の筆の弧（右向き）
            if kind == "flat":
                fx.add(fx5.Arc(ch[0] + 4, ch[1] + 2, 30, -150, 250, 8, INK[:3], life=22, grow=5, squash=0.42))
                fx.add(Flung(rng, ch[0] + 24, ch[1], 40, 5.0, dir=0.05, spread=0.8, wmax=2))
            elif kind == "up":
                fx.add(fx5.Arc(ch[0] + 6, ch[1] - 2, 28, 70, -170, 9, INK[:3], life=24, grow=5))
                fx.add(Flung(rng, ch[0] + 18, ch[1] - 20, 50, 5.5, dir=-1.15, spread=0.8))
                fx.add(Spatter(rng, ch[0] + 40, ch[1] - 30, -60, 1.0, life=120))
            elif kind == "kesa":
                fx.add(fx5.Arc(ch[0] + 2, ch[1] - 6, 38, -100, 150, 12, INK[:3], life=28, grow=5, squash=0.9))
                fx.add(fx5.Arc(ch[0] + 8, ch[1] - 2, 28, -90, 140, 5, INK[1:3], life=24, grow=5, squash=0.9))
                fx.add(Flung(rng, ch[0] + 26, ch[1] + 10, 100, 7.0, dir=0.75, spread=0.75, wmax=3))
                fx.add(Spatter(rng, ch[0] + 50, ch[1] + 20, 38, 1.3, life=120))
            else:                                              # 大袈裟斬り（必殺の締め）
                fx.add(fx5.Arc(ch[0] + 4, ch[1] - 6, 60, -110, 170, 18, INK[:3], life=40, grow=6, squash=0.9))
                fx.add(fx5.Arc(ch[0] + 10, ch[1] - 2, 46, -100, 160, 8, INK[1:3], life=34, grow=6, squash=0.9))
                fx.add(Flung(rng, ch[0] + 30, ch[1] + 16, 160, 8.0, dir=0.8, spread=0.9, wmax=3))
                for j in range(4):
                    fx.add(Spatter(rng, ch[0] + 40 + 30 * j, ch[1] + 10 + 12 * j, 40, 1.5, life=120))
            return
        cols = [fx5.POISON[1], fx5.POISON[2], fx5.POISON[3], fx5.POISON[4]]
        if kind == "thrust":
            h = live["shand"]
            fx.add(mirror_arc(h[0] + 8, h[1] + 30, 30, -80, 28, 3, cols[1:], life=9, grow=2))
            bfx.add("strike", "poison", f, (h[0] - 2, h[1]), 0.9, flip=True)
        elif kind == "up":
            fx.add(mirror_arc(ch[0] - 4, ch[1] - 2, 20, 70, -160, 6, cols, life=13, grow=4))
            bfx.add("k_upslash", "poison", f, (ch[0] - 12, ch[1] - 8), 0.7, flip=True)
        elif kind == "spin":
            fx.add(mirror_arc(ch[0] - 2, ch[1] + 2, 24, -150, 250, 6, cols, life=14, grow=5, squash=0.45))
            bfx.add("k_slash", "poison", f, (ch[0] - 14, ch[1]), 0.75, flip=True)
        else:
            fx.add(mirror_arc(ch[0] - 4, ch[1] - 2, 30, -110, 230, 9, cols, life=18, grow=5, squash=0.7))
            bfx.add("k_mslash", "poison", f, (ch[0] - 16, ch[1] - 4), 0.85, flip=True)

    while f_src <= total_src:
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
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
        if f_src in cut_ims and cut_left == 0 and stop_left == 0:
            cut, cut_left = cut_ims.pop(f_src), CUT_N
        stopped = stop_left > 0 or cut_left > 0
        ys_ = yui_state(t)

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("y", yk, yui, True), ("s", sk, shion, False)):
            p, pos, rot, sq = ksample(ks, t)
            rot = (rot + 180) % 360 - 180
            p = dict(p)
            sw_ = p.get("sw")
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, []), LEGS)
            if sw_ is not None:
                p["sw"] = sw_
            p = solvers[c].step(p, pos, rot, stopped)
            for ev in solvers[c].events:
                events.append((n_out, c, ev, abs(pos[0] - (prev[c][0] if prev[c] else pos[0]))))
                if ev == "land":
                    fx.add(fx5.Particles(fx5.burst(rng, CX + pos[0], GROUND - 1, 12, 1.5, [(160, 154, 146), (128, 124, 120)],
                                                   (14, 26), dir=-math.pi / 2, spread=1.4, up=0.2), grav=0.02, front=False))
            solvers[c].events.clear()
            dl = p["lean"] - prev_lean[c] if prev_lean[c] is not None and not stopped else 0.0
            prev_lean[c] = p["lean"]
            if stop_left > 0 and c == kb_w:
                pos = (pos[0] + (1 if n_out % 2 else -1) * min(2, kb_amp), pos[1])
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
            p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + (0 if c == "y" else 2))
            if c == "y" and YU["spread"] < t < MELTS[1][0]:
                p["hair"] += 2.5 + math.sin(n_out * 0.35)
            p["cape"] = csp.x
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, 1 + sq * 0.6, 1 - sq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-6:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, rot=rot, spd=spd, pos=pos, p=p, vx=vx)
            live[c + "hand"], live[c + "chest"], live[c + "hip"] = hand, chest, hip
        yh_, sh_ = S["y"]["hip"], S["s"]["hip"]

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.03, hp[who] - HP_DMG.get(kind, 0.05))
            lag_wait[who] = 24
            ag = "s" if who == "y" else "y"
            at = S[who]["chest"]
            front = 1 if who == "y" else -1                      # 受けた側の前
            hit_pt = (at[0] + front * 5, at[1] - 1)
            hdir = math.pi if who == "y" else 0.0
            if kind == "clash":
                cp = ((S["y"]["hand"][0] + S["s"]["hand"][0]) / 2, (S["y"]["hand"][1] + S["s"]["hand"][1]) / 2)
                bfx.add("clash", "orig", f_src, cp, 1.1)
                fx.add(fx5.Particles(fx5.burst(rng, *cp, 24, 3.5, fx5.POISON[2:], (10, 24)), grav=0.05))
                fx.add(Flung(rng, cp[0], cp[1], 30, 4.0, wmax=2))
                fx.add(fx5.Ring(cp[0], cp[1], 40, INK[1], 12, sq=0.9))
                shocks.append([cp[0], cp[1], 0, 0.6, (60, 60, 70)])
            elif kind == "block":
                bfx.add("impact_light", "poison", f_src, hit_pt, 0.6, flip=True)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 10, 2.8, [(255, 250, 230), fx5.POISON[3]], (6, 14),
                                               dir=hdir, spread=1.0)))
            elif ag == "s":                                      # 紫苑の攻撃が当たった
                big = fl >= 2
                bfx.add("impact_heavy" if big else "impact_light", "poison", f_src, hit_pt, 1.0 if big else 0.8, flip=True)
                bfx.add("toxic_heavy" if kind == "lotus" else "toxic_small", "poison", f_src, hit_pt,
                        0.7 if kind == "lotus" else 0.5)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 26 if big else 14, 3.8 if big else 2.8,
                                               [(255, 255, 240)] + fx5.POISON[2:], (10, 24), dir=hdir, spread=1.0), grav=0.06))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.6, PURPLE])
            else:                                                # 結の攻撃が当たった：墨が飛び散る
                big = fl >= 2
                fx.add(Flung(rng, hit_pt[0], hit_pt[1], 90 if big else 45, 6.5 if big else 4.5, dir=hdir, spread=1.0,
                             wmax=3 if big else 2))
                fx.add(drops(rng, hit_pt[0], hit_pt[1], 30 if big else 14, 4.0, dir=hdir, spread=1.2, size=(1, 3)))
                fx.add(fx5.Ring(hit_pt[0], hit_pt[1], 26 if big else 16, INK[1], 12, sq=0.9))
                bfx.add("impact_heavy" if big else "impact_light", "white", f_src, hit_pt, 0.9 if big else 0.7)
                if big:
                    fx.add(Spatter(rng, hit_pt[0] + 30, hit_pt[1] + rng.uniform(-10, 10), rng.uniform(-20, 20), 1.3, life=120))
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.7, INK[1]])
                if kind == "final":
                    fx.add(InkBlast(hit_pt[0], hit_pt[1] + 4, rng, big=True))
                    for j in range(5):
                        fx.add(Spatter(rng, hit_pt[0] + rng.uniform(-60, 60), hit_pt[1] + rng.uniform(-30, 30),
                                       rng.uniform(0, 360), 1.6, life=150))
                    t_final_out = n_out / FPS
            if kind in BIG and kind != "bomb":
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if kind not in ("block", "clash"):
                flash[who] = 2 if fl > 1 else 1

        if not stopped:
            # ---- 斬撃の軌跡
            for th, who, kind in SLASHES:
                if f_src == fr(th) - 3:
                    slash_fx(who, kind, f_src)
            for th, who, kind in SLASHES:
                if f_src == fr(th) - 9 and who == "s" and kind != "big":
                    bfx.add("anticip", "poison", f_src, (lambda fs: live["shand"]), 1.0)
            # ---- 床を削る・砂ぼこり
            for c in "ys":
                pc = S[c]
                if pc["p"].get("skid") and pc["pos"][1] > -0.5 and abs(pc["vx"]) > 0.5:
                    x = pc["hip"][0]
                    fx.add(Scrape(x - pc["vx"], x, GROUND + 1 + (f_src % 3)))
                    if f_src % 2 == 0:
                        fx.add(fx5.Particles(fx5.burst(rng, x, GROUND - 1, 3, 1.0 + abs(pc["vx"]) * 0.3,
                                                       [(160, 154, 146), (128, 124, 120)], (12, 22), dir=-math.pi / 2,
                                                       spread=1.2, up=0.2), grav=0.02, front=False))
            # ---- 結：墨化・潜行
            a, b, c_, d = SINK
            if f_src == fr(a):
                fx.add(InkPool(lambda: live["yhip"][0], GROUND + 1, 20, fr(d - a) + 10))
            if fr(a) <= f_src < fr(b) and f_src % 2 == 0:
                fx.add(drops(rng, yh_[0] + rng.uniform(-8, 8), GROUND - rng.uniform(0, 30), 3, 0.8, life=(12, 22)))
            if fr(b) <= f_src < fr(c_):
                if f_src % 2 == 0:
                    fx.add(drops(rng, yh_[0] - 12, GROUND - 1, 3, 1.4, dir=-math.pi / 2 - 0.6, spread=0.5, life=(10, 20)))
                if f_src % 5 == 0:
                    fx.add(Splat(yh_[0] - rng.uniform(4, 12), GROUND + rng.uniform(1, 4), rng.uniform(3, 6), life=90))
            if f_src == fr(c_):
                fx.add(Flung(rng, yh_[0], GROUND - 4, 40, 4.0, dir=-math.pi / 2, spread=0.7, wmax=2))
                fx.add(fx5.Ring(yh_[0], GROUND, 26, INK[1], 14, sq=0.25))
            # ---- 結：溶ける → 墨の筋
            for m0, m1, m2 in MELTS:
                if fr(m0) <= f_src < fr(m1) and f_src % 2 == 0:
                    fx.add(drops(rng, yh_[0] + rng.uniform(-6, 6), yh_[1] - rng.uniform(0, 26), 4, 1.0, life=(14, 24)))
                if f_src == fr(m1):
                    fx.add(Splat(yh_[0], GROUND + 2, 12))
                if f_src == fr(m2):
                    fx.add(Flung(rng, yh_[0], yh_[1] - 10, 40, 3.6, wmax=2))
            if f_src == fr(MELTS[0][1]):
                fx.add(InkBolt(yh_[0], CX - 14, yh_[1] - 6, fr(MELTS[0][2]) - fr(MELTS[0][1]), rng))
            if f_src == fr(CROSS) - 5:
                c0 = live["schest"]
                fx.add(InkSlash(c0[0], c0[1] + 2, -28, 110, delay=0, life=50, w=6))
                fx.add(InkSlash(c0[0], c0[1] + 2, 30, 100, delay=4, life=46, w=5))
            # ---- 紫苑：毒蝕の印（結の足もと）
            if f_src == fr(SEAL[0]):
                runes["seal"] = fx.add(fx5.Rune(yh_[0] - 6, GROUND, 24, fx5.POISON, grow=12))
                live["seal_x"] = yh_[0] - 6
                bfx.add("circle_floor", "poison", f_src, (yh_[0] - 6, GROUND), 0.9, time=(SEAL[1] - SEAL[0]))
                bfx.add("toxic_small", "poison", f_src, (live["shand"][0], GROUND - 2), 0.7)
            if fr(SEAL[0]) < f_src < fr(SEAL[1]) and "seal" in runes:
                runes["seal"].boost = (f_src - fr(SEAL[0])) / (fr(SEAL[1]) - fr(SEAL[0]))
            if f_src == fr(SEAL[1]):
                runes.pop("seal").end()
                fx.add(fx5.Spikes(live["seal_x"], GROUND, 16, rng, n=11, h=40))
                bfx.add("ground", "poison", f_src, (live["seal_x"], GROUND), 1.1)
                shake_left, shake_amp = 10, 1.5
            # ---- 結：墨の分身
            for t0, cx0, ts in CLONES:
                if f_src == fr(t0):
                    fx.add(InkPool(lambda x_=CX + cx0: x_, GROUND + 1, 12, fr(ts - t0) + 16))
                    fx.add(drops(rng, CX + cx0, GROUND - 4, 16, 2.4, dir=-math.pi / 2, spread=0.6))
                if f_src == fr(ts):                              # 紫苑に斬られて墨に弾ける
                    c0 = (CX + cx0 + 2, GROUND - 26)
                    fx.add(Flung(rng, c0[0], c0[1], 60, 4.5, wmax=2))
                    fx.add(fx5.Ring(c0[0], c0[1], 30, INK[1], 12, sq=0.8))
                    fx.add(Splat(c0[0], GROUND + 3, 12))
            # ---- 結：墨爆
            if f_src == fr(THROW):
                h = live["yhand"]
                for j, (bx, by, tb) in enumerate(BOMBS):
                    fx.add(InkBomb((h[0] + 6, h[1] - 4), (CX + bx, GROUND + by), 14 + 3 * j, fr(tb) - f_src, rng))
            for bx, by, tb in BOMBS:
                if f_src == fr(tb):
                    shake_left, shake_amp = 14, 2.0
            # ---- 紫苑の必殺「百花毒ノ舞」
            if f_src == fr(14.00):
                bfx.add("ult_converge", "poison", f_src, lambda fs: live["shand"], 1.0, time=0.55)
                runes["s_ult"] = fx.add(fx5.Rune(sh_[0], GROUND, 22, fx5.POISON, grow=10))
            if f_src == fr(14.55):
                bfx.add("ult_ignite", "poison", f_src, lambda fs: live["shand"], 0.6)
                zpunch = max(zpunch, 0.14)
                shocks.append([live["shand"][0], live["shand"][1], 0, 0.5, PURPLE])
            if f_src == fr(14.70) and "s_ult" in runes:
                runes.pop("s_ult").end()
            if f_src == fr(LOTUS[0]):
                ch = live["ychest"]
                for ox, oy, dl_ in [(-10, -16, 0), (9, -26, 2), (-2, -2, 4), (13, -8, 6), (-15, -30, 8), (2, -38, 10)]:
                    fx.add(fx5.Lotus(ch[0] + ox, ch[1] + oy + 8, rng.uniform(0.9, 1.25), rng,
                                     bloom=fr(LOTUS[1]) - fr(LOTUS[0]) - dl_ - 3, delay=dl_))
                bfx.add("toxic_heavy", "poison", f_src, ch, 0.8)
            # ---- 結の必殺「墨華繚乱」
            if f_src == fr(YU["spread"]):
                fx.add(InkPool(lambda: live["yhip"][0], GROUND + 1, 26, fr(MELTS[1][1] - YU["spread"]) + 20))
                fx.add(Ribbons(lambda: live["yhip"][0], GROUND, fr(MELTS[1][0]) - fr(YU["spread"]), rng))
                fx.add(InkFloor(yh_[0], CX + 152, 50, fr(END_CLOCK) - f_src))
            if fr(YU["spread"]) < f_src < fr(MELTS[1][0]):
                if f_src % 3 == 0:
                    fx.add(drops(rng, yh_[0] + rng.uniform(-24, 24), GROUND, 2, 1.8, dir=-math.pi / 2, spread=0.4))
                shake_left, shake_amp = max(shake_left, 1), max(shake_amp, 0.6)
            if fr(MELTS[1][1]) < f_src < fr(YU["spikes"]) and f_src % 2 == 0:     # 床の墨が紫苑へ寄っていく
                x_ = sh_[0] + rng.uniform(-30, 10)
                fx.add(drops(rng, x_, GROUND - 1, 2, 1.6, dir=-math.pi / 2, spread=0.5, life=(10, 18)))
            if f_src == fr(YU["spikes"]):
                fx.add(InkSpikes(sh_[0], GROUND, 20, rng, n=13, h=58))
                fx.add(Flung(rng, sh_[0], GROUND - 10, 60, 5.0, dir=-math.pi / 2, spread=0.9))
            for j, tb in enumerate(YU["bolts"]):                 # 墨の筋が三度貫く
                if f_src == fr(tb) - 4:
                    y_ = live["schest"][1] + (-6, 4, -2)[j]
                    xa, xb = (sh_[0] - 90, sh_[0] + 70) if j % 2 == 0 else (sh_[0] + 80, sh_[0] - 80)
                    fx.add(InkBolt(xa, xb, y_, 8, rng))
                if f_src == fr(tb):
                    c0 = live["schest"]
                    fx.add(InkSlash(c0[0], c0[1], (-20, 24, -4)[j], 90, life=40, w=5))
            if f_src == fr(MELTS[1][2]):
                fx.add(Flung(rng, yh_[0], yh_[1] - 14, 50, 3.0, wmax=2))
            if f_src == fr(YU["final"]) + 4:
                c0 = live["schest"]
                fx.add(InkSlash(c0[0] - 6, c0[1] + 4, 56, 220, life=70, w=9))
            if f_src > fr(YU["final"] + 0.3) and f_src % 3 == 0:  # 墨の雨
                fx.add(fx5.Particles([(camx + rng.uniform(-150, 150), TOP + rng.uniform(0, 20), rng.uniform(-0.2, 0.2),
                                       rng.uniform(1.4, 2.2), 120, INK[int(rng.integers(3))], rng.uniform(1, 1.8))],
                                     drag=1.0))
            fx.update()
        live["t"] = t

        # ---- カメラ
        yv = S["y"]["hip"] if not ys_[3] or not (MELTS[1][1] <= t < MELTS[1][2]) else S["s"]["hip"]
        top_y = min(yv[1], sh_[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (yv[0] + sh_[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        camx += (tx_ - camx) * 0.12
        camy += (ty_ - camy) * 0.15
        dd = abs(sh_[0] - yv[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        intro_z = max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0
        ult = 1.0 if (14.0 < t < 16.4) or (18.0 < t < 20.4) else 0.0
        z = zoom.step(zt - 0.1 * intro_z - lift * 0.006 + (0.07 if stopped else 0.0) + 0.1 * ult)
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
            k = shake_left / 10
            cx_ += dx * shake_amp * min(1, k)
            cy_ += dy * shake_amp * min(1, k)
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
            L = fx5.Layer(bg.size)
            orbs.draw(L, (sh_[0], sh_[1] + 4), -1, n_out, show=S["s"]["rot"] == 0)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            # 結の分身
            for t0, cx0, ts in CLONES:
                if t0 <= t < ts + 1 / FPS:
                    cp, cpos, crot, _ = ksample(cks[(t0, cx0)], t)
                    cim, cxy, _, _, _ = draw_char(yui, dict(cp, hair=springs["y"][0].x, cape=springs["y"][1].x), cpos,
                                                  crot, 1, 1, True)
                    cim = ink_figure(cim)
                    cm = 1 - ease("out", min(1.0, (t - t0) / 0.24))
                    cim, cxy = sink_body(cim, cxy, cm, 0)
                    st.alpha_composite(cim, (int(round(cxy[0])), int(round(cxy[1]))))
            for c in ("y", "s"):
                if c == "y" and ys_[3]:
                    continue
                H_ = hist[c]
                if H_ and H_[-1][2] > 2.2 and not stopped and not (c == "y" and ys_[2] > 0):
                    col = INK[1] if c == "y" else PURPLE
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(H_) > j:
                            gim, gxy, _ = H_[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, col, 0.6, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                im, xy = S[c]["im"], S[c]["xy"]
                if c == "y":
                    sm, sink_ink, melt, _ = ys_
                    if melt > 0:
                        im = melt_body(im, melt, n_out)
                    if sm > 0 or sink_ink > 0:
                        im, xy = sink_body(im, xy, sm, sink_ink)
                st.alpha_composite(im, (int(round(xy[0])), int(round(xy[1]))))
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
                    if strength > 0.04 and rad > 0:
                        frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc,
                                                    min(0.5, strength * 0.5)))
            for sk_ in shocks:
                ux = sk_[2] / 14
                sx_, sy_ = to_scr((sk_[0], sk_[1]))
                rad = 60 + OUT_W * 1.1 * (1 - (1 - ux) ** 2.2)
                a_ = int(255 * sk_[3] * (1 - ux) ** 1.4)
                lay = Image.new("RGBA", frame.size)
                dr = ImageDraw.Draw(lay)
                w_ = int(8 + 30 * sk_[3] * (1 - ux))
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=tuple(sk_[4]) + (a_ // 2,),
                           width=max(2, w_ // 2))
                frame.alpha_composite(lay)
            if invert and impact_now is None:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            for t0, attr, name, side, col, big in CALLOUTS:       # 技名プレート
                key = (t0, name)
                if key not in plates_:
                    plates_[key] = (ui_kit.SkillCallout("yui", name, attr, side) if side < 0 else
                                    PoisonTitle(name, attr, q=4))     # 紫苑：毒の滴る技名
                pl_ = plates_[key]
                if side < 0:
                    pl_.draw(frame, int(round((t - t0) * FPS)), 48)
                else:
                    pl_.draw(frame, int(round((t - t0) * FPS)), 48, side=1, y=150)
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
            write(frame.convert("RGB").tobytes() if only is None else
                  (f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src, frame))
        elif new_hit is not None or not stopped:
            bfx.items = [it for it in bfx.items if f_src - it["start"] < 200]
        impact_now = None
        invert = False
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, S["y"]["hip"][0], sh_[0], cx_, vw))
        for c in "ys":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stopped:
            stop_left -= 1
        else:
            f_src += 1
    t_ko = (t_final_out + 1.2) if t_final_out is not None else None
    return n_out, track, t_ko, events


# ------------------------------------------------------------------ 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(3.40, "k.dash", "y", 1.0)
    add(3.40, "k.dash", "s", 1.0)
    for t_, w_ in ((4.24, "s"), (4.42, "s"), (4.64, "s")):
        add(t_, "k.slash.swing", w_, 1.0)
    add(4.84, "c.swing_heavy", "s", 0.9)
    add(SINK[0], "r.vanish", "y", 1.0)
    add(SINK[0] + 0.3, "c.bodyfall", "y", 0.4)
    add(SINK[1], "c.dash", "y", 0.7)
    add(SINK[2], "r.vanish", "y", 0.9)
    add(7.18, "k.slash.swing", "y", 1.1)
    add(7.40, "c.jump", "y", 0.8)
    add(7.62, "k.slash.heavy", "y", 1.0)
    add(SEAL[0], "k.slash.hit", "s", 0.6)
    add(SEAL[0], "k.circle.appear", "y", 1.2)
    add(SEAL[0] + 0.03, "k.circle.spin", "y", 1.2, SEAL[1])
    add(SEAL[1] - 0.15, "k.circle.complete", "y", 1.1)
    add(SEAL[1], "k.spikes", "y", 1.2)
    add(9.48, "c.jump", "y", 0.8)
    for t0, _, ts in CLONES:
        add(t0, "r.clone", "y", 0.9)
        add(ts, "k.slash.hit", "s", 0.8)
        add(ts + 0.02, "r.vanish", "s", 0.7)
    add(10.22, "k.dash", "s", 1.0)
    for th in (10.38, 10.52, 10.66):
        add(th, "k.slash.swing", "s", 1.0)
    add(MELTS[0][0], "r.vanish", "y", 0.9)
    add(MELTS[0][1], "r.windstep", "y", 1.3)
    add(CROSS - 0.06, "k.slash.heavy", "y", 1.2)
    add(THROW - 0.04, "c.swing", "y", 1.0)
    add(THROW, "r.clone", "y", 0.8)
    for j, (bx, by, tb) in enumerate(BOMBS):
        add(THROW + (14 + 3 * j) / FPS, "k.arrow.land", "s", 0.5)
        add(tb, "r.laser.impact", "s", 1.0)
        add(tb, "k.barrier.break", "s", 0.6)
    add(BOMBS[0][2] - 0.9, "r.laser.charge", "s", 0.5, BOMBS[0][2])
    add(14.00, "r.ult.charge", "s", 1.0, 14.55)
    add(14.15, "r.ult.riser", "s", 0.8)
    add(14.55, "r.ult.fire", "s", 0.9)
    add(14.62, "k.dash", "s", 1.2)
    for th, *_ in ULT_S:
        add(th - 0.04, "k.slash.swing", "s", 1.1)
    add(15.70, "c.jump", "s", 0.8)
    add(LOTUS[0], "r.circle.appear", "y", 1.3)
    add(LOTUS[0] + 0.05, "r.circle.spin", "y", 1.2, LOTUS[1])
    add(LOTUS[1] - 0.2, "r.circle.complete", "y", 1.3)
    add(YU["spread"], "r.vanish", "y", 1.0)
    add(YU["spread"] + 0.05, "r.circle.spin", "y", 1.1, MELTS[1][0])
    add(YU["spread"] + 0.1, "r.ult.riser", "y", 0.9)
    add(MELTS[1][0], "r.vanish", "y", 1.2)
    add(MELTS[1][1], "r.ult.fire", "y", 0.8)
    for tb in YU["bolts"]:
        add(tb - 0.07, "r.windstep", "s", 1.2)
    add(MELTS[1][2], "r.appear", "y", 1.0)
    add(YU["final"] - 0.06, "k.slash.heavy", "y", 1.3)
    add(20.38, "c.bodyfall", "s", 1.2)
    add(20.50, "c.bounce", "s", 0.8)
    return C


HIT_SOUNDS = {
    "clash": [("x.clash.beat", 1.2), ("k.slash.hit", 0.8)], "block": [("k.guard", 1.0), ("k.slash.hit", 0.5)],
    "slash": [("k.slash.hit", 1.0)], "kick": [("k.kick.hit", 1.3)], "uslash": [("k.slash.hit", 1.0)],
    "dslash": [("k.slash.hit", 1.2), ("k.palm.hit", 0.6)], "cross": [("k.slash.hit", 1.3), ("k.wave.hit", 0.7)],
    "bomb": [("r.final", 0.8), ("k.palm.hit", 0.8)], "pslash": [("k.slash.hit", 1.0)],
    "lotus": [("r.ring.hit", 1.3), ("r.final", 0.7)], "ispike": [("k.spikes", 1.2), ("k.palm.hit", 0.7)],
    "bolt": [("k.slash.hit", 1.0)], "final": [("r.final", 1.2), ("k.star.shatter", 0.8), ("k.slash.heavy", 0.8)],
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
        _, xy_, xs_, cam, vw = track[min(i, len(track) - 1)]
        x = {"y": xy_, "s": xs_}.get(who, cam)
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
    last = {}
    for i, who, ev, _ in events:                              # 足音・着地（下半身の動きから自動で）
        if ev == "step":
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
    for tc, _, _, _, sd, _ in CUTS:                          # 必殺カットイン
        ic = out_frame(tc)
        mix.play("ui.seam", vf(ic), 0.3 * sd, 1.0)
        mix.play("ui.whoosh", vf(ic + 2), 0.3 * sd, 0.9)
        mix.play("ui.name", vf(ic + 12), -0.3 * sd, 1.1)
        mix.play("ui.whoosh", vf(ic + CUT_N - 8), 0.0, 0.7)
    if t_ko is not None:
        mix.play("ko", t_ko, 0.0, 1.0)
    return mix.render(wav, n / FPS)


def sheet(times, path):
    want = {fr(t): t for t in times}
    got = {}
    build(lambda x: got.__setitem__(x[0], x[1]), only=set(want))
    cols = 5
    rows = (len(got) + cols - 1) // cols
    out = Image.new("RGB", (480 * cols, 290 * rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, k in enumerate(sorted(got)):
        out.paste(got[k].resize((480, 270)).convert("RGB"), ((i % cols) * 480, (i // cols) * 290 + 20))
        d.text(((i % cols) * 480 + 4, (i // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [3.0, 3.5, 3.63, 3.9, 4.47, 4.91, 5.1, 5.3, 5.5, 5.9, 6.3, 6.7,
                                                       7.1, 7.23, 7.5, 7.67, 7.9, 8.2, 9.0, 9.6, 9.75, 10.3, 10.56, 10.95,
                                                       11.06, 11.5, 12.6, 12.87, 13.3, 14.3, 14.9, 15.4, 16.0, 16.36,
                                                       16.6, 17.2, 18.3, 18.91, 19.42, 19.9, 20.03, 20.5, 21.5, 23.0]
        sheet(ts, os.path.join(out, "fight6_sheet.png"))
        return
    silent = os.path.join(out, "_fight6_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, t_ko, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, "fight6_sfx.wav")
    print("音：", make_audio(track, t_ko, n, events, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "fight6.mp4")], check=True)


if __name__ == "__main__":
    main()
