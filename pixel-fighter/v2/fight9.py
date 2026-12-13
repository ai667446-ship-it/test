# -*- coding: utf-8 -*-
"""第9戦：墨崎 結（すみさき ゆい）vs 鳴海 しずく — 約27秒・60fps・横 1920×1080（＋縦長版）・効果音つき。

  python3 fight9.py                 → out/fight9.mp4 と out/fight9_vertical.mp4
  python3 fight9.py --sheet [時刻…] → out/fight9_sheet.png（確認用のコマ一覧）

左：結（刀＋墨。墨化・潜行／墨の分身／墨爆／墨化の高速移動／必殺「墨華繚乱」）。
右：しずく（音・振動。音壁／響刃／音の探知／響刃・三連／無響／共鳴状態／必殺「共鳴崩」）。勝つのは結。
VS 画面と FIGHT の文字はなし（縦長版の上下にキャラ紹介が入るため）。
■ 流れ（動きの時計。動画はヒットストップとカットインのぶん少し長い）
  0.0–2.6    登場：結は床の墨だまりから立ち上がり、刀を振って墨を払う → 構え。
             しずくは「ぽん」と波紋 → 輪が一点に縮み、白い光の中に浮いた姿で現れ、爪先から着地して目を開く
  3.0–3.7    結が踏み込んで斬る → しずくの「音壁」に弾かれる
  3.8–4.6    しずく「響刃」→ 結に当たって押し下がる
  4.6–7.2    結「墨化・潜行」：墨になって床を滑り、しずくの足もとで斬り上げ → 空中の袈裟斬り → しずくは右端へ
  7.4–10.1   結「墨の分身」：分身三体が迫る → しずくの音の探知（波紋）で分身だけが墨に弾ける
             → しずく「響刃・三連」→ 結は左端まで吹き飛ぶ
  10.3–12.3  結「墨爆」：墨の塊をしずくのまわりに貼りつける → しずく「無響」：爆発が音も色もなく消える
             → 墨化した結が懐へ飛び込み、十字の斬撃
  12.6–15.8  しずく「共鳴状態」→ 必殺「共鳴崩」：結は共振に捕まって浮き、砕かれて左端まで吹き飛び、膝をつく
  16.0–19.0  結の必殺「墨華繚乱」：床一面の墨 → 墨の棘で打ち上げ → 墨の筋が三度貫く → 頭上から大袈裟斬り
  19.4–21.2  敗れたしずくは白く透けて、光の塵になって儚く消えていく
  20.2–      結の勝利：血振りで墨を払い → 刀を納め、背後に墨の円相が描かれる → 決着・勝者 結
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import hud
import motion
import shizuku
import speedfx
import stage
import ui_kit
import vibe_fx as vb
import yui
from cutin import CutIn, N as CUT_N
from fxconf import FX
from ink_title import InkTitle
from legs import LegSolver
from motion import Strike
from sound_title import SoundTitle
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, silhouette, SHAKE, OUT_W, OUT_H
from fight3 import STANCE, WINDUP, CHARGE_UP, GUARD, HIT, SLIDE, CROUCH, PALM, PALM2, BLOWN, LIE, DASH, W, LIE_Y
from fight4 import KNEEL
from fight5 import ksample, draw_char, LEGS, CX, fr
from knockfx import KnockFX
from fight6 import Scrape, InkFloor, InkSpikes, melt_body, clone_keys
from fight8 import Collapse, aura                      # しずくの共鳴崩・共鳴状態のオーラ（reso の顔もここで用意される）
from yui_showcase import (Y_KAMAE, Y_PRE, Y_SLASH, Y_UPCH, Y_UP, Y_HIGH, Y_KESA, Y_SPREAD, Y_SPREAD2, Y_LOW,
                          Y_RUN, Y_FIN, Y_FLICK, INK, TEAL, drops, Splat, Flung, Spatter, InkPool, Ribbons, InkBolt,
                          InkSlash, InkBomb, InkBlast, ink_figure, sink_body)

HERE = os.path.dirname(os.path.abspath(__file__))
TEALC = (80, 222, 192)
SKY = (150, 196, 250)
CORAL = (246, 150, 168)
GOLDC = (255, 214, 110)
SOUND = [(70, 96, 170), (150, 196, 250), (214, 232, 255), (255, 255, 255)]
G = 0.0

# ------------------------------------------------------------------ 時刻
# 登場
Y_POOL, Y_RISE, Y_INKOFF, Y_FLICK_T = 0.25, (0.40, 1.05), 1.30, 1.62
S_PING, S_CONV, S_APPEAR, S_LAND, S_OPEN = 0.55, (0.65, 1.05), 1.05, 1.75, 1.92
HUD_T0 = 2.30
# 序盤
WALL1 = (3.05, 3.70)
Y_CUT1 = 3.28                                    # 結の斬撃が音壁に当たる
BLADE1 = (3.95, 4.20)                            # 響刃：放つ → 結に当たる
SINK = (4.70, 5.05, 5.50, 5.75)                  # 墨化・潜行：沈む → 墨だまり → 滑る → 立ち上がる
UPSL, KESA = 5.77, 6.21
# 墨の分身 → 音の探知 → 響刃・三連
SPREAD1 = 7.50
CLONES = [(7.60, 112, 8.14), (7.68, 96, 8.22), (7.76, 80, 8.30)]   # (湧く, x, 波紋で弾ける)
PING = 8.02
BLADES = [(8.45, 8.65, 0.85), (8.61, 8.81, 1.2), (8.77, 8.99, 1.9)]
# 墨爆 → 無響 → 十字
THROW = 10.75
BOMBS = [(80, 0, 11.40), (96, -40, 11.47), (110, 0, 11.54), (70, -22, 11.61), (102, -14, 11.68)]
MUKYO = (11.05, 11.78)
SILENCE = (11.38, 11.74)
MELT1 = (11.80, 11.90, 12.00)
CROSS = 12.08
# 共鳴状態 → 共鳴崩
AWAKE = 12.85
CUT_S = 13.55
COL = dict(start=13.65, crack=14.15, final=14.65)
# 墨華繚乱
YU = dict(spread=16.35, spikes=17.20, bolts=(17.52, 17.72, 17.92), final=18.32)
MELT2 = (16.80, 16.92, 18.15)
# 決着
WHITE0, DUST0, DUST1 = 19.40, 19.80, 21.20
V_PRE, V_FLICK, V_SHEATH = 20.20, 20.40, 20.75
ENSO = (20.55, 21.25)
TKO = 21.90
END_CLOCK = 24.6

# ------------------------------------------------------------------ ポーズ
Y_DASH = W(DASH, f_up=150, f_low=170, sw=185)
Y_GUARD = W(GUARD, f_up=160, f_low=230, sw=275)
Y_HIT = W(HIT, sw=230, skid=True)
Y_BLOWN = W(BLOWN, sw=250)
Y_SLIDE = W(SLIDE, sw=150, skid=True)
Y_SKID = W(CROUCH, lean=22, sw=150, skid=True)
Y_KNEEL = W(KNEEL, sw=120, face="closed")
S_HIT = W(HIT, skid=True)
S_SLIDE = W(SLIDE, skid=True)
S_SKID = W(CROUCH, lean=22, skid=True)
S_WALL = W(PALM, face="normal")
S_RESO = W(STANCE, face="reso")
PY = dict(blown=Y_BLOWN, slide=Y_SLIDE, skid=Y_SKID, stand=Y_KAMAE)
PS = dict(blown=BLOWN, slide=S_SLIDE, skid=S_SKID, stand=STANCE)
# しずくの登場（浮いて現れる → 爪先から着地）
Z_FLOAT = W(STANCE, lean=-4, hip=(0, -27.6), f_foot=(-2, 2.5), b_foot=(3, 1.5), f_up=125, f_low=140, b_up=55, b_low=72,
            face="closed")
Z_LAND = W(CROUCH, lean=8, hip=(0, -24.5), f_foot=(-4, G), b_foot=(4, G), f_up=110, f_low=120, b_up=70, b_low=88,
           face="closed")
# 結の登場（墨から立ち上がる → 血振り）
Y_RISEP = W(Y_FIN, lean=4)


# ------------------------------------------------------------------ キーフレーム
def knock(add, t0, x0, d, P, h=22, spin=False, end=None):
    """大技で舞台の端まで吹き飛ぶ（アニメ風）：一直線に弾丸のように飛ぶ（体は進む向きに伸びる）→ 床に叩きつけられて
    土煙 → 回りながら大きく跳ねる → もう一度叩きつけられ → 床を削って滑り止まる"""
    s = 1 if d > 0 else -1
    r = (lambda a: -s * a) if spin else (lambda a: 0)
    add(t0 + 0.09, P["blown"], (x0 + 0.42 * d, -h * 0.55), squash=-0.18, ease="out2")
    add(t0 + 0.20, W(P["blown"], lean=-10), (x0 + 0.60 * d, -h * 0.8), rot=r(40), squash=-0.08, ease="out")
    add(t0 + 0.29, P["slide"], (x0 + 0.70 * d, 0), rot=r(90), squash=0.22, ease="in2")
    add(t0 + 0.2901, P["slide"], (x0 + 0.70 * d, 0), rot=0, squash=0.22)
    add(t0 + 0.42, P["blown"], (x0 + 0.82 * d, -h * 0.45), rot=r(250), ease="out2")
    add(t0 + 0.52, P["slide"], (x0 + 0.90 * d, 0), rot=r(360), squash=0.15, ease="in2")
    add(t0 + 0.5201, P["slide"], (x0 + 0.90 * d, 0), rot=0, squash=0.15)
    add(t0 + 0.96, P["skid"], (x0 + d, 0), ease="out")
    if end is not None:
        add(t0 + 1.14, end, (x0 + d, 0), ease="out")
    else:
        add(t0 + 1.24, P["stand"], (x0 + d, 0), ease="out")


def yui_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_RISEP, (-56, 0))                                  # 登場：墨から立ち上がる
    add(Y_INKOFF, Y_RISEP, (-56, 0))
    add(Y_FLICK_T - 0.14, Y_PRE, (-56, 0), ease="out")           # 刀を振りかぶり
    add(Y_FLICK_T, W(Y_FLICK, face="normal"), (-55, 0), ease="in")   # 振って墨を払う
    add(Y_FLICK_T + 0.18, W(Y_FLICK, face="normal", lean=6), (-55, 0), ease="out")
    add(2.20, Y_KAMAE, (-56, 0), ease="io")
    add(2.80, Y_KAMAE, (-56, 0))
    add(2.96, Y_LOW, (-58, 0), ease="out")                        # 踏み込んで斬る → 音壁に弾かれる
    add(Y_CUT1 - 0.08, Y_DASH, (8, 0), ease="in2")
    add(Y_CUT1, Y_SLASH, (12, 0), ease="out")
    add(Y_CUT1 + 0.04, Y_SLASH, (12, 0))
    add(Y_CUT1 + 0.24, Y_SLIDE, (-8, 0), ease="out2")
    add(3.70, Y_KAMAE, (-12, 0), ease="out")
    add(BLADE1[1] - 0.06, Y_GUARD, (-12, 0), ease="out")          # 響刃を受ける
    add(BLADE1[1], W(Y_HIT, face="shout"), (-14, 0), ease="in")
    add(BLADE1[1] + 0.30, Y_SKID, (-44, 0), ease="out2")
    add(4.62, Y_KAMAE, (-48, 0), ease="out")
    add(SINK[0], Y_FIN, (-48, 0), ease="out")                    # 墨化・潜行
    add(SINK[1], Y_FIN, (-48, 0))
    add(SINK[2], Y_UPCH, (26, 0), ease="io")                     # 墨だまりのまま、しずくの足もとへ
    add(UPSL - 0.08, Y_UPCH, (26, 0))
    add(UPSL, Y_UP, (28, 0), ease="in")                          # 立ち上がりざまに斬り上げ
    add(UPSL + 0.10, Y_LOW, (30, 0), ease="out")
    add(UPSL + 0.26, Y_HIGH, (42, -40), ease="out2")             # 跳ぶ
    add(UPSL + 0.38, Y_HIGH, (46, -46))
    add(KESA, Y_KESA, (52, -44), ease="in")                      # 空中の袈裟斬り
    add(KESA + 0.14, W(Y_KESA, lean=22), (62, -26))
    add(KESA + 0.29, Y_LOW, (70, 0), ease="in2")                 # 着地
    add(6.80, Y_KAMAE, (72, 0), ease="out")
    add(7.20, Y_KAMAE, (72, 0))
    add(7.45, Y_KAMAE, (60, 0), ease="io")                       # 下がって
    add(SPREAD1, W(Y_SPREAD, face="normal"), (60, 0), ease="out")  # 墨の分身
    add(8.20, W(Y_SPREAD, face="normal", lean=-6), (60, 0))
    add(8.38, Y_KAMAE, (58, 0), ease="out")
    for j, (_, th, _) in enumerate(BLADES):                      # 響刃・三連
        if j < 2:
            add(th, W(Y_HIT, face="shout"), (58 - 3 * j, 0), ease="in")
            add(th + 0.10, W(Y_GUARD, lean=-12), (57 - 3 * j, 0), ease="out")
    add(BLADES[2][1], W(Y_HIT, face="shout"), (52, 0), ease="in")
    knock(add, BLADES[2][1], 52, -148, PY, h=26, spin=True)
    add(10.40, Y_KAMAE, (-96, 0))
    add(10.60, Y_KAMAE, (-70, 0), ease="io")                     # 墨爆
    add(THROW - 0.10, Y_PRE, (-72, 0), ease="out")
    add(THROW + 0.02, Y_SLASH, (-68, 0), ease="in")
    add(THROW + 0.25, Y_KAMAE, (-70, 0), ease="out")
    add(11.10, Y_FIN, (-70, 0), ease="out")                      # 目を閉じて待つ
    add(MELT1[0], Y_FIN, (-70, 0))
    add(MELT1[1], Y_RUN, (-60, 0), ease="in")                    # 墨化して懐へ
    add(MELT1[2], Y_RUN, (64, 0), ease="lin")
    add(CROSS, W(Y_SLASH, lean=14), (70, 0), ease="out2")        # 十字の斬撃
    add(CROSS + 0.22, W(Y_SLASH, lean=14), (70, 0))
    add(12.50, Y_KAMAE, (68, 0), ease="out")
    add(AWAKE + 0.05, W(Y_GUARD, face="shout"), (66, 0), ease="out")   # 共鳴の衝撃に押される
    add(AWAKE + 0.30, Y_LOW, (40, 0), ease="out2")
    add(13.30, Y_KAMAE, (34, 0), ease="out")
    add(COL["start"], W(Y_HIT, face="shout"), (32, -4), ease="out")    # 共鳴崩：共振に捕まって浮く
    add(COL["final"] - 0.02, W(Y_HIT, face="closed", lean=-22), (34, -10))
    add(COL["final"], W(Y_HIT, face="shout"), (34, -10), ease="in")
    knock(add, COL["final"], 34, -146, PY, h=34, spin=True, end=Y_KNEEL)   # 左端まで → 膝をつく
    add(15.80, Y_KNEEL, (-112, 0))
    add(16.15, Y_FIN, (-112, 0), ease="out")                     # 立ち上がる
    add(YU["spread"], Y_SPREAD, (-112, 0), ease="out")           # 墨華繚乱
    add(16.72, W(Y_SPREAD2, face="shout"), (-112, 0), ease="in")
    add(MELT2[0], W(Y_SPREAD2, face="shout"), (-112, 0))
    add(MELT2[1], Y_RUN, (-96, 0), ease="in")
    add(18.10, Y_HIGH, (70, -72), ease="io")                     # 消えている間に しずくの頭上へ
    add(MELT2[2], Y_HIGH, (70, -72))
    add(YU["final"], Y_KESA, (78, -62), ease="in")               # 大袈裟斬り
    add(YU["final"] + 0.14, W(Y_KESA, lean=22), (84, -38))
    add(YU["final"] + 0.32, Y_LOW, (88, 0), ease="in2")
    add(18.95, Y_KAMAE, (88, 0), ease="out")
    add(V_PRE - 0.20, Y_KAMAE, (88, 0))                          # 勝利：血振り → 納刀
    add(V_PRE, Y_PRE, (88, 0), ease="out")
    add(V_FLICK, W(Y_FLICK, face="normal"), (89, 0), ease="in")
    add(V_FLICK + 0.16, W(Y_FLICK, face="normal", lean=6), (89, 0), ease="out")
    add(V_SHEATH, Y_FIN, (88, 0), ease="io")
    add(END_CLOCK + 1, Y_FIN, (88, 0))
    return k


def s_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Z_FLOAT, (52, -12))                                # 登場：浮いて現れる → 爪先から着地
    add(S_APPEAR, Z_FLOAT, (52, -12))
    add(S_LAND - 0.06, Z_FLOAT, (52, -0.5), ease="out")
    add(S_LAND, Z_LAND, (52, 0), ease="in")
    add(S_OPEN, W(Z_LAND, face="normal", lean=4, hip=(0, -26.0)), (52, 0), ease="out")
    add(2.35, STANCE, (52, 0), ease="io")
    add(2.95, STANCE, (52, 0))
    add(WALL1[0], S_WALL, (52, 0), ease="out")                   # 音壁
    add(Y_CUT1, W(S_WALL, lean=4), (55, 0), ease="out")
    add(3.62, STANCE, (54, 0), ease="out")
    add(BLADE1[0] - 0.12, WINDUP, (54, 0), ease="out")           # 響刃
    add(BLADE1[0], PALM, (52, 0), ease="in")
    add(4.45, STANCE, (52, 0), ease="out")
    add(5.20, STANCE, (54, 0))
    add(5.45, W(STANCE, face="shout"), (56, 0), ease="out")       # 足もとの墨だまりに気づく
    add(5.65, W(GUARD, face="shout"), (56, 0), ease="out")
    add(UPSL, W(S_HIT, face="shout"), (58, 0), ease="in")        # 斬り上げで浮く
    add(UPSL + 0.20, BLOWN, (66, -38), ease="out2")
    add(UPSL + 0.36, W(BLOWN, lean=-14), (74, -46))
    add(KESA, W(HIT, face="shout"), (76, -44), ease="in")        # 空中の袈裟斬り → 斜め下へ叩き落とされ右端へ
    add(KESA + 0.10, BLOWN, (96, -14), squash=-0.18, ease="in2")
    add(KESA + 0.15, S_SLIDE, (102, 0), squash=0.24, ease="in2")
    add(KESA + 0.28, BLOWN, (116, -16), rot=-200, ease="out2")
    add(KESA + 0.38, S_SLIDE, (124, 0), rot=-360, squash=0.15, ease="in2")
    add(KESA + 0.3801, S_SLIDE, (124, 0), rot=0, squash=0.15)
    add(KESA + 0.80, S_SKID, (134, 0), ease="out")
    add(7.25, STANCE, (134, 0), ease="out")
    add(7.85, STANCE, (134, 0))
    add(PING - 0.12, W(CHARGE_UP, face="closed"), (134, 0), ease="out")   # 目を閉じて音を聴く（探知）
    add(PING + 0.10, W(CHARGE_UP, face="closed"), (134, 0))
    add(8.34, STANCE, (132, 0), ease="out")
    for j, (tb, _, _) in enumerate(BLADES):                      # 響刃・三連
        add(tb - 0.10, WINDUP, (132 - j, 0), ease="out")
        add(tb, PALM if j != 1 else PALM2, (130 - 2 * j, 0), ease="in")
    add(9.30, STANCE, (126, 0), ease="out")
    add(10.30, STANCE, (92, 0), ease="io")                       # 歩いて詰める
    add(10.80, STANCE, (92, 0))
    add(10.95, W(GUARD, face="shout"), (92, 0), ease="out")       # 墨の塊に囲まれる
    add(MUKYO[0], W(PALM, face="normal"), (92, 0), ease="out")   # 無響
    add(MELT1[2], W(PALM, face="normal"), (92, 0))
    add(CROSS, W(S_HIT, face="shout"), (94, 0), ease="in")       # 十字の斬撃
    add(CROSS + 0.20, W(S_HIT, lean=-12), (104, 0), ease="out")
    add(12.45, W(CROUCH, face="closed"), (106, 0), ease="out")
    add(AWAKE - 0.20, W(CROUCH, face="reso"), (106, 0), ease="io")   # 共鳴状態
    add(AWAKE, W(CHARGE_UP, face="reso"), (104, 0), ease="out")
    add(13.25, W(CHARGE_UP, face="reso"), (104, 0))
    add(13.45, S_RESO, (102, 0), ease="out")
    add(COL["start"] - 0.06, W(PALM, face="reso"), (100, 0), ease="out")   # 共鳴崩
    add(COL["final"] - 0.10, W(PALM2, face="reso"), (98, 0), ease="out")
    add(COL["final"], W(PALM, face="reso", lean=18), (96, 0), ease="in")
    add(15.30, S_RESO, (96, 0), ease="out")
    add(16.40, S_RESO, (94, 0))
    add(16.90, W(GUARD, face="reso"), (94, 0), ease="out")        # 床の墨に気づく
    add(YU["spikes"], W(S_HIT, face="shout"), (94, 0), ease="in")   # 墨の棘で打ち上げ
    add(YU["spikes"] + 0.18, BLOWN, (96, -52), ease="out2")
    add(YU["spikes"] + 0.40, W(BLOWN, lean=-14), (98, -58))
    add(YU["spikes"] + 0.70, BLOWN, (100, -60))
    add(YU["spikes"] + 1.00, W(BLOWN, lean=-14), (100, -58))
    add(YU["final"], W(HIT, face="shout"), (100, -56), ease="in")   # 大袈裟斬り → 右端へ叩き落とす
    add(YU["final"] + 0.13, BLOWN, (114, -36), rot=-120, ease="out2")
    add(YU["final"] + 0.26, BLOWN, (128, -14), rot=-260)
    add(YU["final"] + 0.36, W(LIE, face="closed"), (134, LIE_Y), rot=-450, squash=0.25, ease="in2")
    add(YU["final"] + 0.48, W(LIE, f_up=220, f_low=240, face="closed"), (136, LIE_Y - 6), rot=-456, squash=-0.08, ease="out2")
    add(YU["final"] + 0.60, W(LIE, face="closed"), (138, LIE_Y), rot=-450, squash=0.1, ease="in2")
    add(YU["final"] + 0.78, W(LIE, face="closed"), (138, LIE_Y), rot=-450, ease="out")
    add(END_CLOCK + 1, W(LIE, face="closed"), (138, LIE_Y), rot=-450)
    return k


# ------------------------------------------------------------------ 当たり（時刻, 受けた側 y/s, 種類, 光, ヒットストップ, 揺れ）
HITS = [(Y_CUT1, "s", "block", 0, 3, 1),
        (BLADE1[1], "y", "blade", 1, 3, 1),
        (UPSL, "s", "uslash", 1, 3, 1), (KESA, "s", "dslash", 2, 6, 2)] + \
    [(th, "y", "gblade", 0, 2, 1) for _, th, _ in BLADES[:2]] + [(BLADES[2][1], "y", "blade3", 2, 6, 2)] + \
    [(CROSS, "s", "cross", 2, 5, 2),
     (COL["crack"], "y", "crack", 1, 3, 1), (COL["final"], "y", "col", 3, 8, 3),
     (YU["spikes"], "s", "ispike", 2, 4, 2)] + [(tb, "s", "bolt", 1, 2, 1) for tb in YU["bolts"]] + \
    [(YU["final"], "s", "final", 3, 10, 3)]
HP_DMG = {"block": 0.0, "blade": 0.08, "uslash": 0.08, "dslash": 0.13, "gblade": 0.03, "blade3": 0.15, "cross": 0.14,
          "crack": 0.05, "col": 0.40, "ispike": 0.10, "bolt": 0.06, "final": 1.0}
BIG = ("dslash", "blade3", "cross", "col", "final")
STRIKES = {
    "y": [Strike(Y_CUT1 - 0.08, "dash", 0.8, 0.10), Strike(Y_CUT1, "punch", 1.0, 0.05), Strike(UPSL, "upslash", 1.1, 0.07),
          Strike(KESA, "punch", 1.1, 0.06), Strike(THROW, "throw", 1.0, 0.10), Strike(CROSS, "punch", 1.1, 0.05),
          Strike(YU["final"], "punch", 1.2, 0.08)],
    "s": [Strike(BLADE1[0], "punch", 1.0, 0.06)] + [Strike(tb, "punch", 1.0, 0.06) for tb, _, _ in BLADES] +
         [Strike(COL["final"], "punch", 1.2, 0.08)],
}
REACTS = {"y": [], "s": []}
for _t, _w, _k, _fl, _st, _amp in HITS:
    REACTS[_w].append((_t, {"block": 0.3, "gblade": 0.3, "bolt": 0.3, "crack": 0.3}.get(_k, 0.55 * _amp)))
SLASHES = [(Y_CUT1, "flat"), (UPSL, "up"), (KESA, "kesa"), (YU["final"], "giant")]
# 技名：(時刻, 属性, 技名, 側, 誰)
CALLOUTS = [(2.98, "音術", "音壁", 1, "s"), (3.85, "音術", "響刃", 1, "s"), (4.63, "墨の操作", "墨化・潜行", -1, "y"),
            (7.45, "幻術", "墨の分身", -1, "y"), (8.38, "音術", "響刃・三連", 1, "s"), (10.62, "墨の操作", "墨爆", -1, "y"),
            (10.98, "音術", "無響", 1, "s"), (AWAKE + 0.05, "覚醒", "共鳴状態", 1, "s")]
HOLD = {"響刃・三連": 44, "共鳴状態": 60, "墨爆": 40, "無響": 44}
# 必殺の直前で時間を止めてカットイン：(時刻, 素材名, 技名, 色, 側, 墨の地)
CUTS = [(CUT_S, "shizuku", "共鳴崩", SKY, 1, False), (YU["spread"] - 1 / FPS, "yui", "墨華繚乱", TEALC, -1, True)]
HUD_ = hud.HUD(dict(name="墨崎 結", mod=yui, color=TEALC, flip=True,
                    art=Image.open(os.path.join(HERE, "ref", "yui_vs_art.png")), face=(830, 330, 320)),
               dict(name="鳴海 しずく", mod=shizuku, color=SKY,
                    art=Image.open(os.path.join(HERE, "ref", "shizuku_vs_art.png")), face=(535, 320, 300)))


# ------------------------------------------------------------------ 結の墨の状態（登場・沈む・溶ける）
def yui_state(t):
    """(沈み 0–1, 墨の濃さ, 溶け 0–1, 隠す)"""
    if t < Y_RISE[0]:
        return 1.0, 1.0, 0.0, True
    if t < Y_RISE[1]:
        return 1 - ease("out", (t - Y_RISE[0]) / (Y_RISE[1] - Y_RISE[0])), 1.0, 0.0, False
    if t < Y_INKOFF:
        return 0.0, 1 - (t - Y_RISE[1]) / (Y_INKOFF - Y_RISE[1]), 0.0, False
    a, b, c, d = SINK
    if a <= t < b:
        return ease("in2", (t - a) / (b - a)), min(1.0, (t - a) / 0.18), 0.0, False
    if b <= t < c:
        return 1.0, 1.0, 0.0, True
    if c <= t < d:
        u = (t - c) / (d - c)
        return 1 - ease("out", u), max(0.0, 1 - max(0.0, u - 0.6) / 0.4), 0.0, False
    for m0, m1, m2 in (MELT1, MELT2):
        if m0 <= t < m1:
            return 0.0, 0.0, (t - m0) / (m1 - m0), False
        if m1 <= t < m2:
            return 0.0, 0.0, 1.0, True
        if m2 <= t < m2 + 0.12:
            return 0.0, 0.0, 1 - (t - m2) / 0.12, False
    return 0.0, 0.0, 0.0, False


def s_reso(t):
    return AWAKE - 0.05 <= t < YU["final"] + 0.4


# ------------------------------------------------------------------ 追加のエフェクト
class Sphere(fx5.Effect):
    """無響：振動を打ち消す球。点線の輪がゆっくり回り、中は静か"""

    def __init__(self, x, y, r, life):
        self.x, self.y, self.r, self.life = x, y, r, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / 8)) ** 3
        fade = min(1.0, (self.life - self.t) / 10)
        r = self.r * g
        L.back.ellipse([self.x - r, self.y - r, self.x + r, self.y + r], fill=fx5.rgba((230, 236, 246), 40 * fade))
        n = 64
        for k in range(n):
            if k % 3 == 2:
                continue
            an = k / n * math.tau + self.t * 0.03
            L.front.point((self.x + math.cos(an) * r, self.y + math.sin(an) * r), fill=fx5.rgba((240, 244, 255), 230 * fade))
        for k in range(32):
            an = k / 32 * math.tau - self.t * 0.05
            L.front.point((self.x + math.cos(an) * r * 0.8, self.y + math.sin(an) * r * 0.8),
                          fill=fx5.rgba(SOUND[1], 160 * fade))


class Ping(fx5.Effect):
    """音の探知：しずくから画面いっぱいに広がる点線の波紋（横に長い楕円）"""

    def __init__(self, x, y, v, life=44):
        self.x, self.y, self.v, self.life = x, y, v, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        for k, lag in enumerate((0, 4, 8)):
            r = (self.t - lag) * self.v
            if r <= 0:
                continue
            a = 220 * (1 - self.t / self.life) * (1 - 0.3 * k)
            n = int(r * 1.5) + 12
            for j in range(n):
                if j % 2:
                    continue
                an = j / n * math.tau
                L.front.point((self.x + math.cos(an) * r, self.y + math.sin(an) * r * 0.45),
                              fill=fx5.rgba([SOUND[3], SOUND[2], CORAL][k], a))


class MuteBomb(InkBomb):
    """無響の球の中の墨の塊：爆発の瞬間、音も色もなく灰になって崩れ落ちる"""

    def update(self):
        if self.t + 1 >= self.boom:
            self.t += 1
            x, y = self.pos()
            self.spawn.append(fx5.Particles(fx5.burst(self.rng, x, y, 14, 0.8, [(120, 120, 126), (150, 150, 156)],
                                                      (20, 40), size=(1, 2)), grav=0.05, drag=0.95))
            self.dead = True
            return
        super().update()


class Enso(fx5.Effect):
    """勝利の円相：結の背後に、筆の入りから抜きまで一筆で墨の円が描かれる（かすれ・垂れつき）"""

    def __init__(self, x, y, r, frames, rng):
        self.x, self.y, self.r, self.n, self.rng = x, y, r, frames, rng
        self.life = 10 ** 6
        self.spawn = []
        self.dry = rng.random(400)

    def update(self):
        self.t += 1
        if self.t <= self.n and self.t % 3 == 0:
            an = self.angle(min(1.0, self.t / self.n))
            px, py = self.x + math.cos(an) * self.r, self.y + math.sin(an) * self.r * 0.96
            self.spawn.append(drops(self.rng, px, py, 2, 0.8, life=(10, 20)))

    def angle(self, u):
        return math.radians(-100 + 330 * u)

    def draw(self, L):
        g = ease("out", min(1.0, self.t / self.n))
        steps = int(330 * g)
        for i in range(steps):
            u = i / 330
            an = self.angle(u)
            w = 5.5 * (1 - 0.75 * u) + 1.2 * math.sin(u * 9)          # 入りは太く、抜きは細く
            for j in range(int(w * 2) + 1):
                rr = self.r - w + j * 0.5
                if u > 0.55 and self.dry[(i * 7 + j * 13) % 400] < (u - 0.55) * 1.4:   # 抜きのかすれ
                    continue
                px, py = self.x + math.cos(an) * rr, self.y + math.sin(an) * rr * 0.96
                col = INK[0] if j > 1 else INK[1]
                L.back.point((px, py), fill=fx5.rgba(col, 235))
        if self.t > self.n:                                              # 円の下から細く垂れる
            k = min(14, (self.t - self.n) * 0.25)
            for ox in (-6, 9):
                L.back.line([(self.x + ox, self.y + self.r - 2), (self.x + ox, self.y + self.r + k)],
                            fill=fx5.rgba(INK[0], 200), width=1)
        a0 = self.angle(0)
        L.back.point((self.x + math.cos(a0) * self.r, self.y + math.sin(a0) * self.r), fill=fx5.rgba(TEAL, 255))


def dust_order(im, seed):
    """消える順（0→1）：足先から頭へ流れるように＋まだら"""
    a = np.asarray(im)
    h, w = a.shape[:2]
    xs = np.arange(w)[None, :] / max(1, w - 1)
    noise = np.random.default_rng(seed).random((h, w))
    from scipy import ndimage
    noise = ndimage.uniform_filter(noise, 2)
    return 0.55 * (1 - xs) + 0.45 * noise


def mirror_arc(cx, cy, r, a0, sweep, th, cols, **kw):
    return fx5.Arc(cx, cy, r, 180 - a0, -sweep, th, cols, **kw)


# ------------------------------------------------------------------ 組み立て
FINISH = None


def build(write, only=None):
    global FINISH
    yk, sk = yui_keys(), s_keys()
    cks = {(t0, x): clone_keys(t0, x, ts) for t0, x, ts in CLONES}
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    bg = stage.background_ruins(TOP).convert("RGBA")
    SW, SH = bg.size
    rng = np.random.default_rng(99)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    solvers = {"y": LegSolver(LEGS, True), "s": LegSolver(LEGS, False)}
    springs = {c: (Spring(0.12, 0.10), Spring(0.09, 0.09)) for c in "ys"}
    prev_lean = {"y": None, "s": None}
    prev = {"y": None, "s": None}
    hist = {"y": [], "s": []}
    zoom = Spring(0.10, 0.30, 1.3)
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
    camx, camy = float(CX), float(GROUND - 50)
    live, obj = {}, {}
    t_ko_out = None
    mute_n0 = None
    track, events = [], []
    f_src, stop_left, n_out = 0, 0, 0
    cut_ims = {fr(tc): CutIn(nm, "必殺", ti, col, side=sd, ink=ink) for tc, nm, ti, col, sd, ink in CUTS}
    cut, cut_left = None, 0
    plates_ = {}
    total_src = fr(END_CLOCK)
    dust = None                                        # しずくが塵になる：(元の画像, 位置, 消える順, 消えた印)

    def slash_fx(kind):
        ch = live["ychest"]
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
        if f_src in cut_ims and cut_left == 0 and stop_left == 0:
            cut, cut_left = cut_ims.pop(f_src), CUT_N
            events.append(("cut", n_out))
        stopped = stop_left > 0 or cut_left > 0
        ys_ = yui_state(t)
        reso = s_reso(t)

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("y", yk, yui, True), ("s", sk, shizuku, False)):
            p, pos, rot, sq = ksample(ks, t)
            rot = (rot + 180) % 360 - 180
            p = dict(p)
            sw_ = p.get("sw")
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, []), LEGS)
            if sw_ is not None:
                p["sw"] = sw_
            p = solvers[c].step(p, pos, rot, stopped)
            for ev in solvers[c].events:
                if c == "s" and t < S_APPEAR:
                    continue
                events.append((n_out, c, ev, 0))
                if ev == "land":
                    fx.add(fx5.Particles(fx5.burst(rng, CX + pos[0], GROUND - 1, 12, 1.5, [(160, 150, 170), (128, 120, 140)],
                                                   (14, 26), dir=-math.pi / 2, spread=1.4, up=0.2), grav=0.02, front=False))
            solvers[c].events.clear()
            dl = p["lean"] - prev_lean[c] if prev_lean[c] is not None and not stopped else 0.0
            prev_lean[c] = p["lean"]
            if stop_left > 0 and c == kb_w:
                pos = (pos[0] + (1 if n_out % 2 else -1) * min(2, kb_amp), pos[1])
            if c == "y" and COL["start"] <= t < COL["final"]:            # 共振で震える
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
            p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + (0 if c == "y" else 2))
            if c == "y" and YU["spread"] < t < MELT2[0]:
                p["hair"] += 2.5 + math.sin(n_out * 0.35)
            if c == "s" and reso:
                p["hair"] += 3.5 + 1.2 * math.sin(n_out * 0.22)
            if c == "s" and S_APPEAR <= t < S_LAND:                      # 浮いている間：髪がふわりと持ち上がる
                p["hair"] += -2.0 + 0.8 * math.sin(t * 7)
            p["cape"] = csp.x
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, 1 + sq * 0.6, 1 - sq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-6:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, rot=rot, spd=spd, pos=pos, p=p, vx=vx, vy=vy)
            live[c + "hand"], live[c + "chest"], live[c + "hip"] = hand, chest, hip
            live[c + "v"] = (vx, vy)
        yh_, sh_ = S["y"]["hip"], S["s"]["hip"]
        yc, sc = S["y"]["chest"], S["s"]["chest"]

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.03, hp[who] - HP_DMG.get(kind, 0.05))
            lag_wait[who] = 24
            ag = "s" if who == "y" else "y"
            at = S[who]["chest"]
            front = 1 if who == "y" else -1
            hit_pt = (at[0] + front * 5, at[1] - 1)
            hdir = math.pi if who == "y" else 0.0
            if kind == "block":                                      # 結の刃が音壁に弾かれる
                w_ = obj.get("wall")
                bx = w_.x - w_.rx if w_ is not None else sc[0] - 14
                if w_ is not None:
                    w_.block(bx, S["y"]["hand"][1])
                fx.add(drops(rng, bx, S["y"]["hand"][1], 18, 3.2, dir=math.pi, spread=1.0))
                fx.add(fx5.Particles(fx5.burst(rng, bx, S["y"]["hand"][1], 14, 2.8, [vb.WHITE, vb.PALE], (8, 16),
                                               dir=math.pi, spread=1.0)))
            elif ag == "s":                                          # しずくの音が当たった
                big = fl >= 2
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 30 if big else 14, 3.8 if big else 2.6,
                                               [vb.WHITE, vb.PALE, vb.SKYB], (10, 24), dir=hdir, spread=1.1), grav=0.03))
                if kind not in ("blade", "gblade", "blade3"):
                    fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 30 if big else 20, life=16, sq=1.1, rings=2 + big, warp=1.0 + big))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.7, SKY])
                if kind == "col":
                    for j in range(3):
                        fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 70 + 50 * j, life=20 + 6 * j, sq=0.85, rings=3, lag=3,
                                         warp=1.4 - 0.5 * j, delay=4 * j, bold=True))
                    if "lev" in obj:
                        obj.pop("lev").release()
                    fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 80, 5.5, [vb.WHITE, vb.PALE, vb.SKYB, CORAL, INK[1]],
                                                   (18, 40)), grav=0.05))
                    shake_left, shake_amp = 30, 3.5
            else:                                                    # 結の攻撃が当たった：墨が飛び散る
                big = fl >= 2
                fx.add(Flung(rng, hit_pt[0], hit_pt[1], 90 if big else 45, 6.5 if big else 4.5, dir=hdir, spread=1.0,
                             wmax=3 if big else 2))
                fx.add(drops(rng, hit_pt[0], hit_pt[1], 30 if big else 14, 4.0, dir=hdir, spread=1.2, size=(1, 3)))
                fx.add(fx5.Ring(hit_pt[0], hit_pt[1], 26 if big else 16, INK[1], 12, sq=0.9))
                if big:
                    fx.add(Spatter(rng, hit_pt[0] + 30, hit_pt[1] + rng.uniform(-10, 10), rng.uniform(-20, 20), 1.3, life=120))
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.7, INK[1]])
                if kind == "final":
                    fx.add(InkBlast(hit_pt[0], hit_pt[1] + 4, rng, big=True))
                    for j in range(5):
                        fx.add(Spatter(rng, hit_pt[0] + rng.uniform(-60, 60), hit_pt[1] + rng.uniform(-30, 30),
                                       rng.uniform(0, 360), 1.6, life=150))
            if kind in BIG:
                kfx.launch(who, lambda w=who: (live[w + "hip"][0], live[w + "hip"][1] - 6, *live[w + "v"]))
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if kind not in ("block",):
                flash[who] = 2 if fl > 1 else 1

        if not stopped:
            for th, kind in SLASHES:
                if f_src == fr(th) - 3:
                    slash_fx(kind)
            for c in "ys":                                           # 吹き飛び・叩きつけ・床を削る・土煙
                pc = S[c]
                if c == "s" and t < S_APPEAR:
                    continue
                for kind, k in kfx.step(c, pc["hip"], pc["pos"], pc["vx"], pc["vy"],
                                         bool(pc["p"].get("skid")) or pc["rot"] != 0, False):
                    events.append(("kfx", n_out, c, kind, k))
                    if kind == "crash":
                        shake_left, shake_amp = max(shake_left, int(10 + 6 * k)), max(shake_amp, 1.2 + 1.0 * k)
                        zpunch = max(zpunch, 0.04 * k)
                    elif kind == "settle":
                        shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1.0 * k)
            # ==== 登場
            if f_src == fr(Y_POOL):                                   # 結：床に墨が湧く → 墨から立ち上がる
                fx.add(InkPool(lambda: CX - 56, GROUND + 1, 18, fr(Y_INKOFF - Y_POOL) + 10))
                fx.add(drops(rng, CX - 56, GROUND - 2, 14, 2.0, dir=-math.pi / 2, spread=0.7))
            if fr(Y_RISE[0]) <= f_src < fr(Y_INKOFF) and f_src % 2 == 0:
                fx.add(drops(rng, yh_[0] + rng.uniform(-7, 7), yh_[1] - rng.uniform(0, 26), 2, 0.7, life=(12, 22)))
            if f_src == fr(Y_RISE[1]):
                fx.add(fx5.Ring(yh_[0], GROUND, 22, INK[1], 12, sq=0.25))
            if f_src == fr(Y_FLICK_T):                                # 血振り：刀の墨が飛ぶ
                fx.add(fx5.Arc(yc[0] + 4, yc[1] + 2, 22, -40, 120, 5, INK[:3], life=16, grow=4))
                fx.add(Flung(rng, yc[0] + 16, yc[1] + 8, 40, 4.5, dir=0.6, spread=0.6, wmax=2))
                fx.add(Spatter(rng, yc[0] + 40, GROUND - 4, 20, 1.0, life=200))
            x_s = CX + 52                                             # しずく：音が一点に集まって現れる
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
            # ==== しずく：音壁・響刃
            if f_src == fr(WALL1[0]):
                obj["wall"] = fx.add(vb.VibeWall(sc[0] - 13, sc[1] + 1, 10, 25, life=fr(WALL1[1] - WALL1[0]) + 10, rng=rng))
            if f_src == fr(WALL1[1]):
                obj.pop("wall", None)
            if f_src == fr(BLADE1[0]):
                fx.add(vb.SonicWave(S["s"]["hand"][0] - 4, yc[0] + 6, S["s"]["hand"][1] - 2,
                                    fr(BLADE1[1]) - fr(BLADE1[0]), 1.0, rng))
            # ==== 結：墨化・潜行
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
            # ==== 結：溶ける → 墨の筋
            for m0, m1, m2 in (MELT1, MELT2):
                if fr(m0) <= f_src < fr(m1) and f_src % 2 == 0:
                    fx.add(drops(rng, yh_[0] + rng.uniform(-6, 6), yh_[1] - rng.uniform(0, 26), 4, 1.0, life=(14, 24)))
                if f_src == fr(m1):
                    fx.add(Splat(yh_[0], GROUND + 2, 12))
                if f_src == fr(m2):
                    fx.add(Flung(rng, yh_[0], yh_[1] - 10, 40, 3.6, wmax=2))
            if f_src == fr(MELT1[1]):
                fx.add(InkBolt(yh_[0], CX + 66, yh_[1] - 6, fr(MELT1[2]) - fr(MELT1[1]), rng))
            if f_src == fr(CROSS) - 5:
                fx.add(InkSlash(sc[0], sc[1] + 2, -28, 110, delay=0, life=50, w=6))
                fx.add(InkSlash(sc[0], sc[1] + 2, 30, 100, delay=4, life=46, w=5))
            # ==== 結：墨の分身 → しずく：音の探知で分身が弾ける
            for t0, cx0, ts in CLONES:
                if f_src == fr(t0):
                    fx.add(InkPool(lambda x_=CX + cx0: x_, GROUND + 1, 12, fr(ts - t0) + 16))
                    fx.add(drops(rng, CX + cx0, GROUND - 4, 16, 2.4, dir=-math.pi / 2, spread=0.6))
                if f_src == fr(ts):
                    c0 = (CX + cx0 + 2, GROUND - 26)
                    fx.add(Flung(rng, c0[0], c0[1], 60, 4.5, wmax=2))
                    fx.add(fx5.Ring(c0[0], c0[1], 30, INK[1], 12, sq=0.8))
                    fx.add(vb.Ripple(c0[0], c0[1], 14, life=14, rings=1, warp=0.6))
                    fx.add(Splat(c0[0], GROUND + 3, 12))
            if f_src == fr(PING):
                fx.add(Ping(sc[0], sc[1], 3.0, life=46))
                fx.add(vb.Ripple(sc[0], sc[1], 18, life=18, rings=2, warp=0.6))
            for tb, th, s in BLADES:
                if f_src == fr(tb):
                    fx.add(vb.SonicWave(S["s"]["hand"][0] - 4, yc[0] + 6, S["s"]["hand"][1] - 2, fr(th) - fr(tb), s, rng))
            # ==== 結：墨爆 → しずく：無響
            if f_src == fr(THROW):
                h = live["yhand"]
                for j, (bx, by, tb) in enumerate(BOMBS):
                    fx.add(MuteBomb((h[0] + 6, h[1] - 4), (CX + bx, GROUND + by), 18 + 3 * j, fr(tb) - f_src, rng))
            if f_src == fr(MUKYO[0]):
                fx.add(Sphere(sc[0] - 2, sc[1] - 4, 36, fr(MUKYO[1] - MUKYO[0])))
                fx.add(vb.Hush(sc[0] - 2, sc[1] - 4, 90, 16))
            # ==== しずく：共鳴状態 → 共鳴崩
            if f_src == fr(AWAKE):
                for j in range(3):
                    fx.add(vb.Ripple(sc[0], sc[1], 50 + 30 * j, life=18 + 4 * j, sq=0.85, rings=2, warp=1.2, delay=3 * j))
                fx.add(fx5.Particles(fx5.burst(rng, *sc, 70, 4.5, [vb.PALE, vb.WHITE, SKY, CORAL, GOLDC],
                                               (20, 44), up=0.5), grav=-0.02))
                shocks.append([sc[0], sc[1], 0, 0.9, SKY])
                shake_left, shake_amp = 22, 2.4
                zpunch = max(zpunch, 0.16)
            if reso and not (MELT2[0] < t):
                if f_src % 2 == 0:
                    x_ = sh_[0] + rng.uniform(-10, 10)
                    fx.add(fx5.Particles([(x_, GROUND - rng.uniform(0, 40), rng.uniform(-0.2, 0.2), -rng.uniform(0.6, 1.4),
                                           int(rng.uniform(18, 34)), [SKY, vb.PALE, CORAL, GOLDC][int(rng.integers(4))],
                                           rng.uniform(1, 1.8))], drag=0.99))
                if (f_src - fr(AWAKE)) % 36 == 0:
                    fx.add(vb.Ripple(sh_[0], GROUND - 1, 26, life=20, sq=0.25, rings=1, warp=0.0))
            if f_src == fr(COL["start"]):
                fx.add(Collapse(lambda: live["ychest"], fr(COL["final"] - COL["start"]) + 6,
                                fr(COL["crack"] - COL["start"]), rng))
                fx.add(vb.SonicWave(S["s"]["hand"][0] - 4, yc[0] + 10, S["s"]["hand"][1] - 2, 14, 2.0, rng))
            if fr(COL["start"]) <= f_src < fr(COL["final"]) and (f_src - fr(COL["start"])) % 10 == 0:
                vb.add_warp(yc[0], yc[1], -1.6, 1.3, 40, sq=0.8, r0=84, width=5)
            if f_src == fr(COL["crack"]):
                fx.add(vb.GroundCrack(yc[0], rng, grow=20, n=9, reach=110))
                obj["lev"] = fx.add(vb.Levitate(yc[0], rng, n=18, spread=42))
                fx.add(vb.Ripple(yc[0], GROUND - 1, 60, life=18, sq=0.25, rings=2, warp=1.0))
            # ==== 結の必殺「墨華繚乱」
            if f_src == fr(YU["spread"]):
                fx.add(InkPool(lambda: live["yhip"][0], GROUND + 1, 26, fr(MELT2[1] - YU["spread"]) + 20))
                fx.add(Ribbons(lambda: live["yhip"][0], GROUND, fr(MELT2[0]) - fr(YU["spread"]), rng))
                fx.add(InkFloor(yh_[0], CX + 152, 50, fr(END_CLOCK) - f_src))
            if fr(YU["spread"]) < f_src < fr(MELT2[0]):
                if f_src % 3 == 0:
                    fx.add(drops(rng, yh_[0] + rng.uniform(-24, 24), GROUND, 2, 1.8, dir=-math.pi / 2, spread=0.4))
                shake_left, shake_amp = max(shake_left, 1), max(shake_amp, 0.6)
            if fr(MELT2[1]) < f_src < fr(YU["spikes"]) and f_src % 2 == 0:
                x_ = sh_[0] + rng.uniform(-30, 10)
                fx.add(drops(rng, x_, GROUND - 1, 2, 1.6, dir=-math.pi / 2, spread=0.5, life=(10, 18)))
            if f_src == fr(YU["spikes"]):
                fx.add(InkSpikes(sh_[0], GROUND, 20, rng, n=13, h=58))
                fx.add(Flung(rng, sh_[0], GROUND - 10, 60, 5.0, dir=-math.pi / 2, spread=0.9))
            for j, tb in enumerate(YU["bolts"]):
                if f_src == fr(tb) - 4:
                    y_ = sc[1] + (-6, 4, -2)[j]
                    xa, xb = (sh_[0] - 90, sh_[0] + 70) if j % 2 == 0 else (sh_[0] + 60, sh_[0] - 80)
                    fx.add(InkBolt(xa, xb, y_, 8, rng))
                if f_src == fr(tb):
                    fx.add(InkSlash(sc[0], sc[1], (-20, 24, -4)[j], 90, life=40, w=5))
            if f_src == fr(MELT2[2]):
                fx.add(Flung(rng, yh_[0], yh_[1] - 14, 50, 3.0, wmax=2))
            if f_src == fr(YU["final"]) + 4:
                fx.add(InkSlash(sc[0] - 6, sc[1] + 4, 56, 220, life=70, w=9))
            if fr(YU["final"] + 0.3) < f_src < fr(DUST0) and f_src % 3 == 0:   # 墨の雨
                fx.add(fx5.Particles([(camx + rng.uniform(-150, 150), TOP + rng.uniform(0, 20), rng.uniform(-0.2, 0.2),
                                       rng.uniform(1.4, 2.2), 120, INK[int(rng.integers(3))], rng.uniform(1, 1.8))],
                                     drag=1.0))
            # ==== 決着：しずくが塵になる・結の勝利
            if f_src == fr(DUST0):
                im0, xy0 = S["s"]["im"], S["s"]["xy"]
                dust = [im0, xy0, dust_order(im0, 7), np.zeros(np.asarray(im0).shape[:2], bool)]
            if dust is not None and fr(DUST0) <= f_src:
                u = min(1.0, (t - DUST0) / (DUST1 - DUST0))
                im0, xy0, order, gone = dust
                a0 = np.asarray(im0)
                new = (order < u * 1.08) & ~gone & (a0[..., 3] > 0)
                ys_n, xs_n = np.nonzero(new)
                pts = []
                for yy, xx in zip(ys_n, xs_n):
                    if rng.random() > 0.38:
                        continue
                    col = a0[yy, xx, :3].astype(float)
                    col = tuple(int(v) for v in col + (np.array([236, 244, 255]) - col) * 0.55)
                    pts.append((xy0[0] + xx, xy0[1] + yy, rng.uniform(-0.15, 0.35), -rng.uniform(0.25, 0.75),
                                int(rng.uniform(40, 90)), col if rng.random() < 0.6 else [vb.WHITE, SKY, CORAL, GOLDC][int(rng.integers(4))],
                                rng.choice([0.6, 1.0, 1.0])))
                if pts:
                    fx.add(fx5.Particles(pts, grav=-0.004, drag=0.985))
                gone |= new
            if f_src == fr(DUST1):                                 # 最後に小さな音の波紋がひとつ
                fx.add(vb.Ripple(CX + 138, GROUND - 6, 24, life=30, sq=0.5, rings=2, warp=0.0))
                fx.add(fx5.Particles(fx5.burst(rng, CX + 138, GROUND - 8, 10, 0.6, [vb.WHITE, GOLDC], (30, 50),
                                               size=(1, 1)), grav=-0.01, drag=0.96))
            if f_src == fr(V_FLICK):                               # 勝利の血振り
                fx.add(fx5.Arc(yc[0] + 4, yc[1] + 2, 22, -40, 120, 5, INK[:3], life=16, grow=4))
                fx.add(Flung(rng, yc[0] + 16, yc[1] + 8, 40, 4.5, dir=0.6, spread=0.6, wmax=2))
            if f_src == fr(ENSO[0]):                               # 背後に墨の円相
                fx.add(Enso(yh_[0] - 2, GROUND - 40, 36, fr(ENSO[1] - ENSO[0]), rng))
            if f_src == fr(V_SHEATH) + 8:
                fx.add(fx5.Ring(yh_[0] - 6, yc[1] + 4, 6, TEAL, 8, sq=1.0))
            fx.update()
            vb.step_warps()
        live["t"] = t

        # ---- カメラ
        yv = yh_ if not ys_[3] or not (MELT2[1] <= t < MELT2[2]) else sh_
        top_y = min(yv[1], sh_[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (yv[0] + sh_[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        dd = abs(sh_[0] - yv[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        if t < 2.6:                                              # 登場：二人を収める
            tx_, zt = CX, 1.15
        if t >= DUST0:                                           # 決着後：消えていくしずく → 勝った結へ
            k_ = min(1.0, (t - DUST0) / 1.6)
            tx_ = (yh_[0] + sh_[0]) / 2 + (yh_[0] - (yh_[0] + sh_[0]) / 2) * ease("io", max(0.0, (t - DUST1 + 0.6) / 1.2))
            zt = 1.35 + 0.25 * k_
        camx += (tx_ - camx) * 0.12
        camy += (ty_ - camy) * 0.15
        ult = 1.0 if (CUT_S < t < COL["final"] + 0.4) or (YU["spread"] < t < YU["final"] + 0.4) else 0.0
        z = zoom.step(zt - lift * 0.006 + (0.07 if stopped else 0.0) + 0.1 * ult)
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
        if f_src == fr(TKO) and t_ko_out is None:
            t_ko_out = n_out / FPS
        if f_src == fr(SILENCE[0]) and mute_n0 is None:
            mute_n0 = n_out

        if only is None or f_src in only:
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            for t0, cx0, ts in CLONES:                              # 結の分身
                if t0 <= t < ts + 1 / FPS:
                    cp, cpos, crot, _ = ksample(cks[(t0, cx0)], t)
                    cpos = (cpos[0] + 0.0, cpos[1])
                    cim, cxy, _, _, _ = draw_char(yui, dict(cp, hair=springs["y"][0].x, cape=springs["y"][1].x), cpos,
                                                  crot, 1, 1, True)
                    cim = ink_figure(cim)
                    cm = 1 - ease("out", min(1.0, (t - t0) / 0.24))
                    cim, cxy = sink_body(cim, cxy, cm, 0)
                    st.alpha_composite(cim, (int(round(cxy[0])), int(round(cxy[1]))))
            for c in ("y", "s"):
                if c == "y" and ys_[3]:
                    continue
                if c == "s" and t < S_APPEAR:
                    continue
                H_ = hist[c]
                if H_ and H_[-1][2] > 2.2 and not stopped and not (c == "y" and ys_[2] > 0):
                    col = INK[1] if c == "y" else SKY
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
                else:
                    if reso:
                        pw = 1.0 + 0.5 * max(0.0, 1 - (t - AWAKE) / 0.4) if t >= AWAKE else 0.6
                        if t > YU["final"]:
                            pw *= max(0.0, 1 - (t - YU["final"]) / 0.4)
                        a_im, pad = aura(im, n_out, min(1.4, pw))
                        st.alpha_composite(a_im, (int(round(xy[0])) - pad, int(round(xy[1])) - pad))
                    if S_APPEAR <= t < S_APPEAR + 0.4:                 # 白い光から色が戻る
                        im = Image.blend(im, silhouette(im, (255, 255, 255, 255)), 1 - (t - S_APPEAR) / 0.4)
                    if t >= WHITE0:                                    # 白く透けて → 塵になって消える
                        if dust is not None:
                            im, xy = dust[0], dust[1]
                            a = np.array(im)
                            a[dust[3], 3] = 0
                            u = min(1.0, (t - DUST0) / (DUST1 - DUST0))
                            edge = (dust[2] < u * 1.08 + 0.08) & ~dust[3] & (a[..., 3] > 0)
                            a[edge, :3] = (a[edge, :3] * 0.3 + np.array([255, 255, 255]) * 0.7).astype(np.uint8)
                            im = Image.fromarray(a, "RGBA")
                        k_ = min(1.0, (t - WHITE0) / (DUST0 - WHITE0))
                        pale = Image.blend(im, silhouette(im, (230, 240, 255, 255)), 0.55 * k_)
                        a = np.array(pale)
                        a[..., 3] = (a[..., 3] * (1 - 0.25 * k_)).astype(np.uint8)
                        im = Image.fromarray(a, "RGBA")
                st.alpha_composite(im, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bg, st)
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
            if invert and impact_now is None:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            for t0, attr, name, side, who in CALLOUTS:
                key = (t0, name)
                if key not in plates_:
                    plates_[key] = InkTitle(name, attr, q=4) if who == "y" else SoundTitle(name, attr, q=4)
                plates_[key].draw(frame, int(round((t - t0) * FPS)), HOLD.get(name, 48), side=side, y=178, margin=40)
            t_out = n_out / FPS
            HUD_.draw(frame, hp["y"], hp["s"], lag["y"], lag["s"], 99 - max(0.0, t - HUD_T0),
                      alpha=max(0.0, min(1.0, (t - HUD_T0) / 0.2)))
            if cut_left > 0:
                frame.alpha_composite(cut.frame(CUT_N - cut_left))
            if t_ko_out is not None and t_out >= t_ko_out:
                if FINISH is None:
                    FINISH = ui_kit.Finish("yui", "墨崎 結")
                FINISH.draw(frame, t_out - t_ko_out)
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
        track.append((f_src, yh_[0], sh_[0], cx_, vw))
        for c in "ys":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track, t_ko_out, events, mute_n0


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    # 登場
    add(Y_POOL, "r.vanish", "y", 0.7)
    add(Y_RISE[0], "r.appear", "y", 0.9)
    add(Y_FLICK_T - 0.05, "k.slash.swing", "y", 0.8)
    add(S_PING, "s.ping", "s", 0.9)
    add(S_APPEAR, "s.mukyo.in", "s", 0.8)
    add(S_APPEAR, "s.wall.up", "s", 0.9)
    add(S_APPEAR + 0.02, "s.tail", "s", 0.9)
    add(S_LAND, "s.ping", "s", 0.6)
    # 序盤
    add(2.98, "k.dash", "y", 1.0)
    add(WALL1[0], "s.wall.up", "s", 1.0)
    add(WALL1[0] + 0.08, "s.wall.hum", "s", 1.0, WALL1[1])
    add(Y_CUT1 - 0.04, "k.slash.swing", "y", 1.0)
    add(BLADE1[0] - 0.06, "c.swing", "s", 0.8)
    add(BLADE1[0], "s.cast", "s", 1.0)
    add(BLADE1[1], "s.tail", "y", 0.7)
    add(SINK[0], "r.vanish", "y", 1.0)
    add(SINK[0] + 0.3, "c.bodyfall", "y", 0.4)
    add(SINK[1], "c.dash", "y", 0.7)
    add(SINK[2], "r.vanish", "y", 0.9)
    add(UPSL - 0.04, "k.slash.swing", "y", 1.1)
    add(UPSL + 0.18, "c.jump", "y", 0.8)
    add(KESA - 0.04, "k.slash.heavy", "y", 1.0)
    add(KESA + 0.42, "c.bodyfall", "s", 1.0)
    # 分身 → 探知 → 響刃・三連
    for t0, _, ts in CLONES:
        add(t0, "r.clone", "y", 0.9)
        add(ts, "r.vanish", "s", 0.8)
    add(PING, "s.ping", "s", 1.2)
    add(PING + 0.03, "s.tail", "s", 0.8)
    for j, (tb, th, s) in enumerate(BLADES):
        add(tb - 0.06, "c.swing", "s", 0.9)
        add(tb, ("s.cast", "s.cast2", "s.cast3")[j], "s", (0.9, 1.0, 1.2)[j])
        add(th + 0.12, "s.tail", "y", (0.6, 0.75, 1.1)[j])
    add(BLADES[2][1] + 0.40, "c.bodyfall", "y", 1.0)
    add(BLADES[2][1] + 0.56, "c.bounce", "y", 0.7)
    # 墨爆 → 無響 → 十字
    add(THROW - 0.04, "c.swing", "y", 1.0)
    add(THROW, "r.clone", "y", 0.8)
    for j in range(len(BOMBS)):
        add(THROW + (18 + 3 * j) / FPS, "k.arrow.land", "s", 0.5)
    add(MUKYO[0], "s.wall.up", "s", 0.8)
    add(SILENCE[0], "s.mukyo.in", "s", 1.0)
    add(SILENCE[1], "s.mukyo.out", "s", 1.0)
    add(MELT1[0], "r.vanish", "y", 0.9)
    add(MELT1[1], "r.windstep", "y", 1.3)
    add(CROSS - 0.06, "k.slash.heavy", "y", 1.2)
    # 共鳴状態 → 共鳴崩
    add(AWAKE - 0.5, "r.ult.riser", "s", 0.8)
    add(AWAKE, "s.wall.up", "s", 1.2)
    add(AWAKE, "s.hit3", "s", 0.8)
    add(AWAKE + 0.05, "s.tail", "s", 1.2)
    add(COL["start"], "s.cast3", "s", 1.2)
    add(COL["start"] + 0.05, "s.col.rumble", "y", 1.0, COL["final"])
    add(COL["start"] + 0.05, "s.col.rise", "y", 1.0, COL["final"])
    add(COL["start"] + 0.1, "r.ult.riser", "y", 0.7)
    add(COL["crack"] + 0.12, "s.col.float", "y", 1.0)
    add(COL["final"] + 0.15, "s.col.tail", "y", 1.0)
    add(COL["final"] + 0.40, "c.bodyfall", "y", 1.2)
    add(COL["final"] + 0.56, "c.bounce", "y", 0.8)
    # 墨華繚乱
    add(YU["spread"], "r.vanish", "y", 1.0)
    add(YU["spread"] + 0.05, "r.circle.spin", "y", 1.1, MELT2[0])
    add(YU["spread"] + 0.1, "r.ult.riser", "y", 0.9)
    add(MELT2[0], "r.vanish", "y", 1.2)
    add(MELT2[1], "r.ult.fire", "y", 0.8)
    for tb in YU["bolts"]:
        add(tb - 0.07, "r.windstep", "s", 1.2)
    add(MELT2[2], "r.appear", "y", 1.0)
    add(YU["final"] - 0.06, "k.slash.heavy", "y", 1.3)
    add(YU["final"] + 0.36, "c.bodyfall", "s", 1.2)
    add(YU["final"] + 0.48, "c.bounce", "s", 0.8)
    # 塵になって消える → 勝利
    add(WHITE0, "s.mukyo.in", "s", 0.5)
    add(DUST0, "s.tail", "s", 0.7)
    add(DUST0 + 0.5, "s.tail", "s", 0.5)
    add(DUST1, "s.ping", "s", 0.6)
    add(V_FLICK - 0.05, "k.slash.swing", "y", 0.8)
    add(ENSO[0], "r.clone", "y", 0.7)
    add(ENSO[0] + 0.05, "r.circle.spin", "y", 0.6, ENSO[1])
    add(V_SHEATH + 0.13, "hit.light", "y", 0.8)
    return C


HIT_SOUNDS = {
    "block": [("s.wall.block", 1.1), ("k.slash.hit", 0.6)],
    "blade": [("s.hit", 1.0)], "gblade": [("s.hit", 0.8), ("k.guard", 0.6)], "blade3": [("s.hit3", 1.2), ("k.palm.hit", 0.6)],
    "uslash": [("k.slash.hit", 1.0)], "dslash": [("k.slash.hit", 1.2), ("k.palm.hit", 0.6)],
    "cross": [("k.slash.hit", 1.3), ("k.wave.hit", 0.7)],
    "crack": [("s.col.crack", 1.1)], "col": [("s.col.final", 1.2), ("r.final", 0.8)],
    "ispike": [("k.spikes", 1.2), ("k.palm.hit", 0.7)], "bolt": [("k.slash.hit", 1.0)],
    "final": [("r.final", 1.2), ("k.star.shatter", 0.8), ("k.slash.heavy", 0.8)],
}


def make_audio(track, t_ko, n, events, mute_n0, wav):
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
    for ev in events:                                          # 叩きつけ・滑り・土煙
        if len(ev) == 5 and ev[0] == "kfx":
            _, i, who, kind, k = ev
            if kind == "crash":
                mix.play("c.crash", i / FPS, pan_at(i, who), min(1.3, 0.6 + 0.35 * k))
            elif kind == "skid":
                mix.play("c.skid", i / FPS, pan_at(i, who), min(1.2, 0.5 + 0.2 * k))
            elif kind == "settle":
                mix.play("c.rubble", i / FPS, pan_at(i, who), 0.6 * k)
    vf = lambda k: k / FPS
    for ev in events:
        if len(ev) == 2:
            ic = ev[1]
            mix.play("ui.seam", vf(ic), 0.0, 1.0)
            mix.play("ui.whoosh", vf(ic + 2), 0.0, 0.9)
            mix.play("ui.name", vf(ic + 12), 0.0, 1.1)
            mix.play("ui.whoosh", vf(ic + CUT_N - 8), 0.0, 0.7)
    if t_ko is not None:
        mix.play("ko", t_ko, 0.0, 1.0)
    res = mix.render(wav, n / FPS)
    # 無響：その間は全体の音をほぼ無音に落とす
    with _w.open(wav) as w_:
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
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.3, 0.8, 1.2, 1.65, 2.2, 3.1, 3.29, 4.0, 4.21, 4.9, 5.3, 5.78,
                                                      6.22, 6.6, 7.7, 8.05, 8.25, 8.8, 9.0, 9.6, 10.8, 11.3, 11.5,
                                                      11.95, 12.09, 12.9, 13.9, 14.3, 14.66, 15.2, 16.5, 17.0, 17.21,
                                                      17.72, 18.33, 18.8, 19.6, 20.1, 20.42, 20.9, 21.4, 22.5]
        sheet(ts, os.path.join(out, "fight9_sheet.png"))
        return
    silent = os.path.join(out, "_fight9_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, t_ko, events, mute_n0 = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, "fight9_sfx.wav")
    print("音：", make_audio(track, t_ko, n, events, mute_n0, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "fight9.mp4")], check=True)
    os.remove(silent)
    subprocess.run([sys.executable, os.path.join(HERE, "vertical.py"), os.path.join(out, "fight9.mp4"),
                    os.path.join(out, "fight9_vertical.mp4"), "--top", "yui", "--bottom", "shizuku"], check=True)


if __name__ == "__main__":
    main()
