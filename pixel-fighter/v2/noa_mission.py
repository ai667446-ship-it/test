# -*- coding: utf-8 -*-
"""雷神 ノア 任務 — 武装集団の兵士 4 人に囲まれ、まとめて襲いかかられるのを雷で片づける。60fps・1920×1080・効果音つき。

  python3 noa_mission.py           → out/noa_mission.mp4 と縦長版 out/noa_mission_vertical.mp4
  python3 noa_mission.py --sheet   → out/noa_mission_sheet.png（確認用のコマ一覧）

  0.0–1.5    夜の街。ノアが素手のまま歩いてくる（任務の表示）
  1.4–2.0    兵士 4 人が上から降り、左右から走り込んで囲む
  2.2        手に雷が落ちて雷槍が形を成す
  2.8–3.05   4 人が同時に襲いかかる → 雷鳴波：槍を床に突き立て、全周に雷を放って 4 人まとめて弾き飛ばす
  4.4        右の 2 人が同時に来る → 迅雷斬：横一閃で 2 人まとめて舞台の端へ（ダウン）
  5.0        左の 2 人が背後から（1 人は跳んで振り下ろし）→ 雷化・瞬雷：雷になって消え、2 人の攻撃は空を切る
  5.6        背後に回ったノアの雷迅突 → 1 人を貫いて吹き飛ばす（ダウン）
  6.3        最後の 1 人が跳びかかる → 天雷召：空からの落雷が宙で撃ち落とす（ダウン）
  ── 第二波：増援 6 人（上から 4 人・右から 2 人）
  8.5        2 人が正面から → 雷槍連撃：4 連の突きで 1 人を押し込み、締めの突きで後ろの 1 人ごと吹き飛ばす
  9.5        背後の 2 人 → 雷閃跳：跳んでかわし、急降下の突きで床ごと 2 人を撃ち抜く
  10.8       最後の 2 人 → 必殺 雷神ノ裁：カットイン → 下半身を雷に変えて空へ → 大槍を落として 2 人を舞台の端へ
  ── 第三波：アビスコード幹部 レヴァナ（焔蝶の魔女）。大技の直後で息の上がったノアは押されるが、引き分けに持ち込む
  12.9       炎の蝶が舞い始め、蝶の群れが集まってレヴァナが現れる（くわえ煙草）
  14.1       ノアの雷迅突 → 貫いたのは幻（幻夢ノ檻）：幻は蝶に散り、ノアは紫の檻に囚われる
  14.8       焔蝶乱舞：蝶の群れが次々とノアに当たって爆ぜ、吹き飛ばされて膝をつく
  16.7       蝕の花園：足もとに花が咲き、雷幕を張って耐えるが、蝕まれて砕ける（槍の光が揺らぐ）
  18.0       終焔の蝶：背後に巨大な炎の蝶 → ノアは立ち上がり残る雷をすべて込めた雷迅突でぶつかる
  18.8–19.4  ぶつかり合い → 大爆発で 2 人とも弾き飛ばされる（ノアは槍を突き立てて膝をつき、レヴァナは煙草を失う）
  20.3–      レヴァナは笑って蝶になって消え、ノアの槍も光の粒に還る（引き分け）
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import grunt
import motion
import noa
import revana
import speedfx
import stage
import ui_kit
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, Spring, bloom, compose_stage, silhouette, SHAKE, OUT_W, OUT_H
from fight4 import KNEEL
from fight3 import G as GY, GUARD, CHARGE_UP, STANCE, WINDUP, CROUCH, PALM, DASH, HIT, SLIDE, BLOWN, LIE, JUMP, AIR_CALL, W
from fight5 import ksample, draw_char, LEGS, CX, fr
from fxconf import FX
from knockfx import KnockFX
from legs import LegSolver
from motion import Strike
from noa_fx import city_stage, Bolt, Crackle, Rune, Pillar, Thrust, Sweep, GiantSpear, Dome, sparks, GOLD, CORE
from cutin import CutIn, N as CUT_N
from noa_showcase import thunder_legs
from noa_showcase import (N_DIVE, N_LAND, N_IDLE, N_OPEN, N_KAMAE, N_PRE, N_THRUST, N_THRUST2, N_DASH, N_LOW, N_HIGH, N_BACK,
                          N_SWEEP, N_PLANT, N_PLANT2)
from raijin_title import RaijinTitle
from revana_title import RevanaTitle
from revana_fx import Butterfly, Garden, Cage, GiantButterfly, arc_path, RED, VIO, EMBER

HERE = os.path.dirname(os.path.abspath(__file__))
END = 23.1
LIE_Y = 25

# ---- 時刻
SPEAR_FORM, SPEAR_OFF = 2.30, 21.70
WAVE = 3.05                                   # 雷鳴波（4 人まとめて）
SWEEP = 4.64                                  # 迅雷斬（右の 2 人）
BLINK = (5.20, 5.32)                          # 雷化・瞬雷（消える → 背後へ）
WHIFF = 5.28                                  # 2 人の攻撃が空を切る
DASH1 = (5.64, 5.72)                          # 雷迅突
SKY_CALL, SKY_HIT = 6.40, 6.80                # 天雷召
G1_DOWN = 7.12
# 第二波
W2 = 7.55                                     # 増援の表示
C2 = [8.72, 8.84, 8.96, 9.08]                 # 雷槍連撃
C2F = 9.28
JUMP2, WHIFF2, DIVE2, IMPACT2 = 9.56, 9.74, 9.92, 10.06   # 雷閃跳
CUT_S = 10.80                                 # 必殺のカットイン（この間は時間が止まる）
RISE = (10.92, 11.20)                         # 下半身を雷に変えて空へ
ULT_FORM, THROW, ULT_LAND = 11.22, 11.72, 11.90
DESC = (12.32, 12.46)                         # 雷になって地上へ
THUNDER_BODY = (10.88, 12.54)
SPEAR_BACK = 12.56
SKY_POS = (-36, -86)
ULT_X = 28                                    # 大槍の落ちる位置（中央から）
V_PLANT = 99.0                                # （決めの突き立ては使わない）
# 第三波：レヴァナ
W3 = 12.90                                    # 炎の蝶が舞い始める
R_APPEAR = (13.35, 13.85)                     # 蝶が集まって現れる（幻）
DASH3 = (14.12, 14.20)
ILLU_HIT = 14.20                              # 貫いたのは幻
R_REAL = 14.50                                # 本物が離れた所に現れる
CAGE = (14.38, 15.45)                         # 幻夢ノ檻
R_CAST1 = 14.88                               # 焔蝶乱舞
BF_HITS = [15.12, 15.22, 15.32]
BF_FIN = 15.45
GARDEN = 16.75                                # 蝕の花園
DOME3 = (16.85, 17.50)                        # 雷幕で耐える
CORRODE = 17.50                               # 蝕まれて砕ける
FLICK = (17.50, 18.05)                        # 槍の光が揺らぐ
R_FINAL = 18.05                               # 終焔の蝶
GB_GO = 18.65
CLASH = (18.80, 19.40)
BOOM = 19.40
R_VANISH = 21.25
VCOL = [VIO[3], VIO[2], VIO[1], VIO[0]]       # 紫の稲妻（Bolt の色）
RCOL = [RED[3], RED[2], RED[1], RED[0]]

# ---- 兵士のポーズ
G_ST = W(STANCE, sw=205)
G_WIND = W(WINDUP, sw=255, face="shout")
G_DASH = W(DASH, sw=200, face="shout")
G_SWING = W(PALM, sw=150, face="shout")
G_STAB = W(PALM, sw=182, face="shout")
G_CROUCH = W(CROUCH, sw=160)
G_JUMP = W(JUMP, sw=230)
G_AIR = W(AIR_CALL, sw=265, face="shout")
G_HIT = W(HIT, sw=230)
G_LIE = W(LIE, face="closed")
N_TIRED = W(CROUCH, lean=10, hip=(0, -22.0), sw=100, face="normal")
N_TIRED2 = W(N_TIRED, lean=7, hip=(0, -23.0))
N_GUARD3 = W(GUARD, sw=275, face="normal")
N_HIT3 = W(HIT, sw=230)
N_KPLANT = W(KNEEL, sw=95, f_up=110, f_low=130, face="shout")
N_KPLANT2 = W(KNEEL, sw=95, f_up=110, f_low=130, face="closed")
N_KNEEL2 = W(KNEEL, sw=120, lean=26, face="closed")
N_KAMAE_G = W(N_KAMAE, face="glow")
PN = dict(blown=W(BLOWN, sw=250), slide=W(SLIDE, sw=150, skid=True), skid=W(CROUCH, lean=22, sw=150, skid=True))
# レヴァナ
R_REST = W(STANCE, lean=-4, hip=(0, -28.0), f_foot=(-3, GY), b_foot=(4, GY), f_up=96, f_low=104, b_up=86, b_low=96)
R_SMOKE = W(R_REST, f_up=160, f_low=262)
R_SMILE = W(R_SMOKE, face="smile")
R_RAISE = W(CHARGE_UP, face="glow")
R_PALM = W(PALM, face="glow")
R_POINT = W(R_REST, f_up=150, f_low=160, face="glow")
R_LAUGH = W(R_REST, lean=-12, face="laugh", f_up=110, f_low=150)
R_HIT = W(HIT, face="closed")
R_HURT = W(CROUCH, lean=16, face="nocig")
R_STAND = W(R_REST, face="nocig")
PG = dict(blown=W(BLOWN, sw=240), slide=W(SLIDE, sw=160, skid=True), skid=W(CROUCH, lean=22, sw=160, skid=True),
          stand=G_ST)


def knock_n(add, t0, x0, d, end, h=20):
    """ノアが吹き飛ばされる（倒れずに end の姿勢で止まる）"""
    s = 1 if d > 0 else -1
    r = lambda a: -s * a
    add(t0 + 0.09, PN["blown"], (x0 + 0.42 * d, -h * 0.55), squash=-0.18, ease="out2")
    add(t0 + 0.20, W(PN["blown"], lean=-10), (x0 + 0.60 * d, -h * 0.8), rot=r(40), squash=-0.08, ease="out")
    add(t0 + 0.29, PN["slide"], (x0 + 0.70 * d, 0), rot=r(90), squash=0.22, ease="in2")
    add(t0 + 0.2901, PN["slide"], (x0 + 0.70 * d, 0), rot=0, squash=0.22)
    add(t0 + 0.42, PN["blown"], (x0 + 0.82 * d, -h * 0.45), rot=r(250), ease="out2")
    add(t0 + 0.52, PN["slide"], (x0 + 0.90 * d, 0), rot=r(360), squash=0.15, ease="in2")
    add(t0 + 0.5201, PN["slide"], (x0 + 0.90 * d, 0), rot=0, squash=0.15)
    add(t0 + 0.96, PN["skid"], (x0 + d, 0), ease="out")
    add(t0 + 1.14, end, (x0 + d, 0), ease="out")


def knock(add, t0, x0, d, h=22, ko=False):
    """大技で吹き飛ぶ（アニメ風）：弾丸のように飛ぶ → 叩きつけられ → 回って跳ね → 滑り止まる。ko なら倒れたまま"""
    s = 1 if d > 0 else -1
    r = lambda a: -s * a
    add(t0 + 0.09, PG["blown"], (x0 + 0.42 * d, -h * 0.55), squash=-0.18, ease="out2")
    add(t0 + 0.20, W(PG["blown"], lean=-10), (x0 + 0.60 * d, -h * 0.8), rot=r(40), squash=-0.08, ease="out")
    add(t0 + 0.29, PG["slide"], (x0 + 0.70 * d, 0), rot=r(90), squash=0.22, ease="in2")
    add(t0 + 0.2901, PG["slide"], (x0 + 0.70 * d, 0), rot=0, squash=0.22)
    add(t0 + 0.42, PG["blown"], (x0 + 0.82 * d, -h * 0.45), rot=r(250), ease="out2")
    if ko:                                    # 背中から落ちて床を滑り、そのまま動かない
        add(t0 + 0.54, G_LIE, (x0 + 0.92 * d, LIE_Y), rot=r(450), squash=0.2, ease="in2")
        add(t0 + 0.5401, G_LIE, (x0 + 0.92 * d, LIE_Y), rot=r(90), squash=0.2)
        add(t0 + 0.66, W(G_LIE, f_up=220, f_low=240), (x0 + 0.96 * d, LIE_Y - 5), rot=r(96), squash=-0.06, ease="out2")
        add(t0 + 0.78, G_LIE, (x0 + d, LIE_Y), rot=r(90), squash=0.1, ease="in2")
        add(t0 + 0.95, G_LIE, (x0 + d, LIE_Y), rot=r(90), ease="out")
        add(99, G_LIE, (x0 + d, LIE_Y), rot=r(90))
        return
    add(t0 + 0.52, PG["slide"], (x0 + 0.90 * d, 0), rot=r(360), squash=0.15, ease="in2")
    add(t0 + 0.5201, PG["slide"], (x0 + 0.90 * d, 0), rot=0, squash=0.15)
    add(t0 + 0.96, PG["skid"], (x0 + d, 0), ease="out")
    add(t0 + 1.24, PG["stand"], (x0 + d, 0), ease="out")


# ------------------------------------------------------------------ キーフレーム
def n_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, N_IDLE, (-150, 0))                                   # 歩いてくる（素手・目を閉じたまま）
    add(1.50, N_IDLE, (-20, 0), ease="out")
    add(2.05, N_IDLE, (-20, 0))
    add(SPEAR_FORM - 0.1, N_OPEN, (-20, 0), ease="out")           # 手を前へ（雷を受ける）
    add(SPEAR_FORM + 0.1, N_OPEN, (-20, 0))
    add(2.55, N_KAMAE, (-20, 0), ease="out")
    add(2.86, N_KAMAE, (-20, 0))
    add(WAVE - 0.11, N_HIGH, (-20, 0), ease="out")                 # 雷鳴波：掲げて
    add(WAVE - 0.02, N_PLANT, (-20, 0), ease="in")                 # 床へ突き立てる
    add(3.45, N_PLANT, (-20, 0))
    add(3.70, N_KAMAE, (-20, 0), ease="out")
    add(4.30, N_KAMAE, (-20, 0))
    add(SWEEP - 0.22, N_BACK, (-24, 0), ease="out")               # 迅雷斬
    add(SWEEP, N_SWEEP, (-2, 0), ease="in")
    add(4.92, N_SWEEP, (-2, 0))
    add(5.05, N_KAMAE, (-2, 0), ease="out")
    add(BLINK[0] - 0.06, N_HIGH, (-2, 0), ease="out")              # 雷化・瞬雷
    add(BLINK[1] - 0.001, N_HIGH, (-2, 0))
    add(BLINK[1], N_PRE, (-150, 0), ease="lin")
    add(5.56, N_LOW, (-150, 0), ease="out")                        # 雷迅突
    add(DASH1[0], N_DASH, (-146, 0), ease="in")
    add(DASH1[1] - 0.001, N_DASH, (-46, 0), ease="lin")
    add(DASH1[1], N_THRUST, (-42, 0), ease="out2")
    add(6.00, N_THRUST2, (-42, 0))
    add(6.20, N_KAMAE, (-42, 0), ease="out")
    add(SKY_CALL, N_HIGH, (-42, 0), ease="out")                    # 天雷召
    add(7.15, N_HIGH, (-42, 0))
    add(7.40, N_KAMAE, (-42, 0), ease="out")
    add(8.55, N_KAMAE, (-42, 0))
    x = -42                                                        # ── 第二波：雷槍連撃
    for t_ in C2:
        add(t_ - 0.07, N_PRE, (x, 0), ease="out")
        x += 2
        add(t_, N_THRUST, (x, 0), ease="in")
    add(C2F - 0.10, N_PRE, (x, 0), ease="out")
    add(C2F, N_THRUST2, (x + 4, 0), ease="in")
    add(9.45, N_THRUST2, (x + 4, 0))
    add(JUMP2 - 0.06, N_LOW, (x + 2, 0), ease="out")              # 雷閃跳：後ろ上へ跳んでかわす
    add(JUMP2 + 0.14, N_HIGH, (-62, -70), ease="out")
    add(DIVE2 - 0.05, N_HIGH, (-80, -86), ease="out")
    add(DIVE2, N_DIVE, (-78, -82), ease="io")
    add(IMPACT2, N_LAND, (-62, 0), ease="in2")
    add(10.40, N_LAND, (-62, 0))
    add(10.60, N_KAMAE, (-62, 0), ease="out")
    add(CUT_S, N_KAMAE, (-62, 0))                                  # 必殺 雷神ノ裁
    add(RISE[0], N_LOW, (-62, 0), ease="out")
    add(RISE[1], N_HIGH, SKY_POS, ease="out2")
    add(THROW - 0.10, N_HIGH, SKY_POS)
    add(THROW, N_DIVE, (SKY_POS[0] + 4, SKY_POS[1]), ease="in")
    add(DESC[0], N_DIVE, (SKY_POS[0] + 4, SKY_POS[1]))
    add(DESC[1], N_LAND, (-40, 0), ease="in2")
    add(DESC[1] + 0.30, N_LAND, (-40, 0))
    add(12.95, N_TIRED, (-40, 0), ease="out")                      # ── 第三波：大技の直後で息が上がる
    add(13.30, N_TIRED2, (-40, 0), ease="io")
    add(13.60, N_TIRED, (-40, 0), ease="io")
    add(13.90, N_KAMAE, (-40, 0), ease="out")
    add(14.04, N_LOW, (-40, 0), ease="out")                        # 雷迅突 → 幻を貫く
    add(DASH3[0], N_DASH, (-36, 0), ease="in")
    add(DASH3[1] - 0.001, N_DASH, (30, 0), ease="lin")
    add(DASH3[1], N_THRUST, (34, 0), ease="out2")
    add(14.40, N_THRUST2, (34, 0))
    add(14.55, N_GUARD3, (34, 0), ease="out")                      # 幻夢ノ檻
    add(BF_FIN - 0.01, N_GUARD3, (34, 0))
    add(BF_FIN, N_HIT3, (34, 0))                                   # 焔蝶乱舞で吹き飛ぶ → 膝をつく
    knock_n(add, BF_FIN, 34, -66, W(KNEEL, sw=120, face="normal"))
    add(16.80, N_KPLANT, (-32, 0), ease="out")                     # 雷幕で耐える
    add(CORRODE - 0.01, N_KPLANT, (-32, 0))
    add(CORRODE, N_HIT3, (-34, 0))
    add(17.72, N_KNEEL2, (-36, 0), ease="out")
    add(18.20, N_KNEEL2, (-36, 0))
    add(18.48, N_KAMAE_G, (-36, 0), ease="out")                    # 立ち上がり、残る雷をすべて込める
    add(18.66, N_LOW, (-36, 0), ease="out")
    add(18.74, N_DASH, (-30, 0), ease="in")
    add(CLASH[0], N_THRUST2, (-8, 0), ease="in")
    add(BOOM - 0.01, N_THRUST2, (-4, 0))
    add(BOOM, N_HIT3, (-4, 0))
    knock_n(add, BOOM, -4, -82, N_KPLANT2)                         # 膝をつき、槍を突き立てて耐える
    add(END + 1, N_KPLANT2, (-86, 0))
    return k


def g1_keys():
    """兵士 1（警棒）：左上から降りる → 襲う → 弾かれる → 跳んで振り下ろすが空振り → 後ろへ跳ぶ → 跳びかかって落雷で落ちる"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, G_JUMP, (-65, -220))
    add(1.40, G_JUMP, (-65, -220))
    add(1.62, G_CROUCH, (-65, 0), squash=0.18, ease="in2")
    add(1.90, G_ST, (-65, 0), ease="out")
    add(2.82, G_ST, (-65, 0))
    add(2.90, G_DASH, (-58, 0), ease="out")
    add(2.98, G_WIND, (-46, 0), ease="lin")
    add(WAVE - 0.01, G_SWING, (-42, 0), ease="in")
    add(WAVE, G_HIT, (-42, 0))
    knock(add, WAVE, -42, -60)
    add(4.86, G_ST, (-102, 0))
    add(4.96, G_DASH, (-96, 0), ease="out")
    add(5.06, G_JUMP, (-66, -28), ease="out")                      # 跳んで
    add(5.18, G_AIR, (-36, -44), ease="out")
    add(WHIFF, G_SWING, (-14, 0), squash=0.15, ease="in2")         # 振り下ろす（空振り）
    add(5.42, G_CROUCH, (-14, 0), ease="out")
    add(5.56, G_CROUCH, (-14, 0))
    add(5.70, G_JUMP, (16, -32), ease="out")                       # 後ろへ跳び退く
    add(5.86, G_CROUCH, (50, 0), squash=0.15, ease="in2")
    add(6.05, G_ST, (50, 0), ease="out")
    add(6.30, G_ST, (50, 0))
    add(6.36, G_DASH, (44, 0), ease="out")
    add(6.52, G_DASH, (20, 0), ease="lin")
    add(6.64, G_AIR, (6, -40), ease="out")                         # 跳びかかる
    add(SKY_HIT, G_AIR, (0, -54), ease="out")
    add(SKY_HIT + 0.01, W(PG["blown"], face="closed"), (0, -54))   # 落雷 → 落ちる
    add(6.98, W(PG["blown"], face="closed"), (-2, -30), rot=-60, ease="in")
    add(G1_DOWN, G_LIE, (-6, LIE_Y), rot=-90, squash=0.22, ease="in2")
    add(7.24, W(G_LIE, f_up=220, f_low=240), (-7, LIE_Y - 5), rot=-94, squash=-0.06, ease="out2")
    add(7.36, G_LIE, (-8, LIE_Y), rot=-90, squash=0.1, ease="in2")
    add(99, G_LIE, (-8, LIE_Y), rot=-90)
    return k


def g2_keys():
    """兵士 2（ナイフ）：右上から降りる → 襲う → 弾かれる → 迅雷斬でダウン"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, G_JUMP, (25, -220))
    add(1.50, G_JUMP, (25, -220))
    add(1.72, G_CROUCH, (25, 0), squash=0.18, ease="in2")
    add(2.00, G_ST, (25, 0), ease="out")
    add(2.84, G_ST, (25, 0))
    add(2.90, G_DASH, (20, 0), ease="out")
    add(WAVE - 0.01, G_STAB, (4, 0), ease="in")
    add(WAVE, G_HIT, (4, 0))
    knock(add, WAVE, 4, 60)
    add(4.34, G_ST, (64, 0))
    add(4.42, G_DASH, (58, 0), ease="out")
    add(SWEEP - 0.01, G_STAB, (20, 0), ease="in")
    add(SWEEP, G_HIT, (20, 0))
    knock(add, SWEEP, 20, 112, ko=True)
    return k


def g3_keys():
    """兵士 3（警棒）：右から走り込む → 襲う → 弾かれる → 迅雷斬でダウン"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, G_DASH, (215, 0))
    add(1.36, G_DASH, (215, 0))
    add(1.96, G_DASH, (70, 0), ease="out")
    add(2.15, G_ST, (65, 0), ease="out")
    add(2.82, G_ST, (65, 0))
    add(2.90, G_DASH, (58, 0), ease="out")
    add(2.98, G_WIND, (24, 0), ease="lin")
    add(WAVE - 0.01, G_SWING, (14, 0), ease="in")
    add(WAVE, G_HIT, (14, 0))
    knock(add, WAVE, 14, 80)
    add(4.34, G_ST, (94, 0))
    add(4.40, G_DASH, (88, 0), ease="out")
    add(4.54, G_WIND, (44, 0), ease="lin")
    add(SWEEP - 0.01, G_SWING, (36, 0), ease="in")
    add(SWEEP, G_HIT, (36, 0))
    knock(add, SWEEP, 36, 72, ko=True)
    return k


def g4_keys():
    """兵士 4（ナイフ）：左から走り込む → 襲う → 弾かれる → 背後から刺すが空振り → 雷迅突でダウン"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, G_DASH, (-215, 0))
    add(1.26, G_DASH, (-215, 0))
    add(1.86, G_DASH, (-110, 0), ease="out")
    add(2.05, G_ST, (-105, 0), ease="out")
    add(2.84, G_ST, (-105, 0))
    add(2.90, G_DASH, (-98, 0), ease="out")
    add(WAVE - 0.01, G_STAB, (-50, 0), ease="in")
    add(WAVE, G_HIT, (-50, 0))
    knock(add, WAVE, -50, -75)
    add(4.90, G_ST, (-125, 0))
    add(4.98, G_DASH, (-118, 0), ease="out")
    add(WHIFF, G_STAB, (-28, 0), ease="in")                        # 背中を刺す（空振り）
    add(5.42, G_CROUCH, (-24, 0), ease="out")
    add(5.52, G_HIT, (-26, 0), ease="out")                         # 振り向いて
    add(DASH1[1] - 0.01, G_ST, (-26, 0))
    add(DASH1[1], G_HIT, (-26, 0))
    knock(add, DASH1[1], -26, 90, ko=True)
    return k


def _drop(add, x, land, right_st=G_ST):
    """上から降りてくる"""
    add(0.00, G_JUMP, (x, -220))
    add(land - 0.22, G_JUMP, (x, -220))
    add(land, G_CROUCH, (x, 0), squash=0.18, ease="in2")
    add(land + 0.26, right_st, (x, 0), ease="out")


def _run(add, x0, x1, t0, t1):
    """舞台の外から走り込む"""
    add(0.00, G_DASH, (x0, 0))
    add(t0, G_DASH, (x0, 0))
    add(t1, G_DASH, (x1 + (4 if x1 > x0 else -4), 0), ease="out")
    add(t1 + 0.18, G_ST, (x1, 0), ease="out")


def h1_keys():
    """第二波 1（警棒・左）：降りる → 背後から跳んで振り下ろす（空振り）→ 雷閃跳でダウン"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _drop(add, -120, 7.95)
    add(9.40, G_ST, (-120, 0))
    add(9.48, G_DASH, (-112, 0), ease="out")
    add(9.58, G_JUMP, (-84, -28), ease="out")
    add(9.66, G_AIR, (-54, -40), ease="out")
    add(WHIFF2, G_SWING, (-30, 0), squash=0.15, ease="in2")
    add(9.90, G_CROUCH, (-30, 0), ease="out")
    add(IMPACT2 - 0.01, G_CROUCH, (-30, 0))
    add(IMPACT2, G_HIT, (-30, 0))
    knock(add, IMPACT2, -30, 86, ko=True)
    return k


def h2_keys():
    """第二波 2（ナイフ・左）：降りる → 背後から刺す（空振り）→ 雷閃跳でダウン"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _drop(add, -88, 8.05)
    add(9.44, G_ST, (-88, 0))
    add(9.52, G_DASH, (-82, 0), ease="out")
    add(WHIFF2, G_STAB, (-46, 0), ease="in")
    add(9.90, G_CROUCH, (-44, 0), ease="out")
    add(IMPACT2 - 0.01, G_CROUCH, (-44, 0))
    add(IMPACT2, G_HIT, (-44, 0))
    knock(add, IMPACT2, -44, 70, ko=True)
    return k


def h3_keys():
    """第二波 3（警棒・右から走り込む）：雷槍連撃で飛んできた仲間ごと吹き飛ぶ"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _run(add, 215, 48, 7.66, 8.22)
    add(8.58, G_ST, (48, 0))
    add(8.64, G_DASH, (44, 0), ease="out")
    add(8.82, G_WIND, (8, 0), ease="out")
    add(C2F + 0.02, G_WIND, (6, 0))
    add(C2F + 0.03, G_HIT, (6, 0))
    knock(add, C2F + 0.03, 6, 84, ko=True)
    return k


def h4_keys():
    """第二波 4（ナイフ・右から走り込む）：最後に突っ込み、雷神ノ裁で吹き飛ぶ"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _run(add, 215, 80, 7.76, 8.34)
    add(10.50, G_ST, (80, 0))
    add(10.66, G_DASH, (74, 0), ease="out")
    add(CUT_S, G_DASH, (60, 0), ease="lin")
    add(11.00, G_DASH, (34, 0), ease="out")
    add(11.10, G_HIT, (30, 0), ease="out")                         # 空を見上げて立ちすくむ
    add(ULT_LAND - 0.01, G_HIT, (30, 0))
    knock(add, ULT_LAND, 30, 96, ko=True)
    return k


def h5_keys():
    """第二波 5（ナイフ・右に降りる）：正面から刺しにきて雷槍連撃を受け、後ろの仲間ごと吹き飛ぶ"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _drop(add, 12, 8.00)
    add(8.56, G_ST, (12, 0))
    add(8.60, G_DASH, (8, 0), ease="out")
    add(C2[0] - 0.02, G_STAB, (-12, 0), ease="in")
    for j, t_ in enumerate(C2):                                    # 突かれるたびにのけぞって下がる
        add(t_, G_HIT, (-12 + 2 * j, 0))
        add(t_ + 0.08, W(G_HIT, lean=-12), (-11 + 2 * j, 0), ease="out")
    add(C2F - 0.01, G_HIT, (-4, 0))
    knock(add, C2F, -4, 100, ko=True)
    return k


def h6_keys():
    """第二波 6（警棒・右奥に降りる）：最後に突っ込み、雷神ノ裁で吹き飛ぶ"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    _drop(add, 112, 8.10)
    add(10.56, G_ST, (112, 0))
    add(10.70, G_DASH, (106, 0), ease="out")
    add(11.02, G_DASH, (62, 0), ease="out")
    add(11.12, G_HIT, (58, 0), ease="out")
    add(ULT_LAND - 0.01, G_HIT, (58, 0))
    knock(add, ULT_LAND, 58, 92, ko=True)
    return k


def r_keys():
    """レヴァナ（左向き）"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, R_SMOKE, (60, 0))
    add(13.95, R_SMOKE, (60, 0))
    add(14.10, R_SMILE, (60, 0), ease="out")
    add(ILLU_HIT, R_SMILE, (60, 0))
    add(ILLU_HIT + 0.001, R_LAUGH, (112, 0))                       # 本物は離れた所にいた
    add(R_REAL + 0.12, R_LAUGH, (112, 0))
    add(14.72, R_SMILE, (112, 0), ease="out")
    add(14.80, R_RAISE, (110, 0), ease="out")
    add(R_CAST1, R_PALM, (106, 0), ease="in")                      # 焔蝶乱舞
    add(15.60, R_PALM, (106, 0))
    add(15.85, R_SMOKE, (106, 0), ease="out")
    add(16.55, R_SMOKE, (90, 0), ease="io")                        # ゆっくり歩み寄る
    add(16.70, R_POINT, (90, 0), ease="out")                       # 蝕の花園
    add(17.30, R_POINT, (90, 0))
    add(17.55, R_LAUGH, (90, 0), ease="out")
    add(18.00, R_LAUGH, (90, 0))
    add(18.15, R_RAISE, (94, 0), ease="out")                       # 終焔の蝶
    add(GB_GO - 0.02, R_RAISE, (94, 0))
    add(GB_GO + 0.08, R_PALM, (90, 0), ease="in")
    add(BOOM - 0.01, R_PALM, (88, 0))
    add(BOOM, R_HIT, (88, 0))                                      # 爆発で弾き飛ばされる
    add(BOOM + 0.10, W(BLOWN, face="closed"), (108, -12), ease="out2")
    add(BOOM + 0.24, W(SLIDE, skid=True, face="closed"), (126, 0), ease="in2")
    add(BOOM + 0.60, W(CROUCH, lean=22, skid=True, face="nocig"), (136, 0), ease="out")
    add(20.40, R_HURT, (136, 0))
    add(20.75, R_STAND, (136, 0), ease="out")
    add(20.95, R_LAUGH, (136, 0), ease="out")                      # 笑って
    add(END + 1, R_LAUGH, (136, 0))
    return k


def rv_visible(t):
    return R_APPEAR[1] <= t < ILLU_HIT or R_REAL <= t < R_VANISH


def rv_cig(t, face):
    return face in ("normal", "smile", "glow") and t < BOOM


GRUNTS = [  # (名前, 見た目, キーフレーム, 右を向く間)
    ("g1", grunt.BATON, g1_keys, lambda t: t < 5.52),
    ("g2", grunt.KNIFE, g2_keys, lambda t: False),
    ("g3", grunt.BATON, g3_keys, lambda t: False),
    ("g4", grunt.KNIFE, g4_keys, lambda t: t < 5.48),
    ("h1", grunt.BATON, h1_keys, lambda t: True),
    ("h2", grunt.KNIFE, h2_keys, lambda t: True),
    ("h3", grunt.BATON, h3_keys, lambda t: False),
    ("h4", grunt.KNIFE, h4_keys, lambda t: False),
    ("h5", grunt.KNIFE, h5_keys, lambda t: False),
    ("h6", grunt.BATON, h6_keys, lambda t: False),
]
WAVE2 = ("h1", "h2", "h3", "h4", "h5", "h6")
KO_T = {"g2": SWEEP, "g3": SWEEP, "g4": DASH1[1], "g1": SKY_HIT, "h5": C2F, "h3": C2F + 0.03, "h1": IMPACT2,
        "h2": IMPACT2, "h4": ULT_LAND, "h6": ULT_LAND}
SKID = {"g1": [(WAVE + 0.52, WAVE + 1.0)], "g2": [(WAVE + 0.52, WAVE + 1.0), (SWEEP + 0.54, SWEEP + 0.95)],
        "g3": [(WAVE + 0.52, WAVE + 1.0), (SWEEP + 0.54, SWEEP + 0.95)],
        "g4": [(WAVE + 0.52, WAVE + 1.0), (DASH1[1] + 0.54, DASH1[1] + 0.95)]}
for _c in WAVE2:
    SKID[_c] = [(KO_T[_c] + 0.54, KO_T[_c] + 0.95)]

# 当たり：(時刻, 種類, 相手, 強さ, 止め)
HITS = [(WAVE, "wave", ["g1", "g2", "g3", "g4"], 3, 9), (SWEEP, "sweep", ["g2", "g3"], 2, 7),
        (DASH1[1], "thrust", ["g4"], 2, 6), (SKY_HIT, "sky", ["g1"], 3, 9)] + \
       [(t_, "jab", ["h5"], 1, 2) for t_ in C2] + [(C2F, "thrust2", ["h5"], 2, 6), (C2F + 0.03, "bump", ["h3"], 2, 4),
        (IMPACT2, "dive", ["h1", "h2"], 2, 7), (ULT_LAND, "ult", ["h4", "h6"], 3, 10)] + \
       [(ILLU_HIT, "illusion", ["r"], 2, 6)] + [(t_, "bfly", ["n"], 1, 2) for t_ in BF_HITS] + \
       [(BF_FIN, "bfly2", ["n"], 2, 7), (CORRODE, "corrode", ["n"], 2, 6), (BOOM, "boom", ["n", "r"], 3, 12)]
KNOCKS = {(WAVE, "g1"), (WAVE, "g2"), (WAVE, "g3"), (WAVE, "g4"), (SWEEP, "g2"), (SWEEP, "g3"), (DASH1[1], "g4"),
          (C2F, "h5"), (C2F + 0.03, "h3"), (IMPACT2, "h1"), (IMPACT2, "h2"), (ULT_LAND, "h4"), (ULT_LAND, "h6"),
          (BF_FIN, "n"), (BOOM, "n"), (BOOM, "r")}
SKID_N = [(BF_FIN + 0.52, BF_FIN + 1.0), (BOOM + 0.52, BOOM + 1.0)]
SKID_R = [(BOOM + 0.24, BOOM + 0.6)]
STRIKES = [Strike(WAVE - 0.02, "punch", 1.2, 0.08), Strike(SWEEP, "punch", 1.1, 0.08),
           Strike(DASH1[1], "punch", 1.1, 0.07)] + [Strike(t_, "punch", 0.9, 0.05) for t_ in C2] + \
          [Strike(C2F, "punch", 1.2, 0.08), Strike(THROW, "throw", 1.2, 0.10)]
TITLES = [(2.80, "雷鳴波", 48), (4.36, "迅雷斬", 26), (5.06, "雷化・瞬雷", 16), (5.52, "雷迅突", 30), (6.32, "天雷召", 60),
          (8.48, "雷槍連撃", 44), (9.48, "雷閃跳", 34), (16.80, "雷幕", 30), (18.52, "雷迅突", 58)]
R_TITLES = [(14.24, "幻夢ノ檻", 30), (14.78, "焔蝶乱舞", 48), (16.70, "蝕の花園", 44), (18.05, "終焔の蝶", 76)]


def hidden(t):
    return BLINK[0] <= t < BLINK[1] or DASH1[0] <= t < DASH1[1] or DASH3[0] <= t < DASH3[1]


def spear_on(t):
    if FLICK[0] <= t < FLICK[1] and int(t * 30) % 3 == 0:          # 蝕まれて槍の光が揺らぐ
        return False
    return SPEAR_FORM + 0.04 <= t < SPEAR_OFF and not (ULT_FORM <= t < SPEAR_BACK)


def thunder_cut(t):
    a, b = THUNDER_BODY
    if not a <= t < b:
        return 0.0
    return min(1.0, (t - a) / 0.08, (b - t) / 0.08)


def cam_target(t, nx, gx):
    if t < 1.25:
        return nx + 10, GROUND - 40, 1.8
    if t < 4.30:
        return CX - 14, GROUND - 52, 1.12
    if t < 5.10:
        return CX + 20, GROUND - 50, 1.2
    if t < 6.25:
        return CX - 60, GROUND - 50, 1.3
    if t < 7.50:
        return CX - 20, GROUND - 56, 1.35
    if t < 8.50:
        return CX - 4, GROUND - 60, 1.05
    if t < 9.45:
        return CX + 4, GROUND - 50, 1.3
    if t < 10.40:
        return CX - 50, GROUND - 78, 1.12
    if t < RISE[0]:
        return CX + 10, GROUND - 50, 1.18
    if t < DESC[1] + 0.1:
        return CX + 10, 124, 1.0
    if t < 13.30:
        return CX - 10, GROUND - 50, 1.3
    if t < 14.10:
        return CX + 12, GROUND - 50, 1.18
    if t < 15.50:
        return CX + 50, GROUND - 52, 1.28
    if t < 16.60:
        return CX + 20, GROUND - 50, 1.2
    if t < 18.10:
        return CX + 22, GROUND - 52, 1.18
    if t < CLASH[0]:
        return CX + 30, GROUND - 58, 1.1
    if t < BOOM:
        return CX + 30, GROUND - 50, 1.38
    if t < BOOM + 1.2:
        return CX + 25, GROUND - 50, 1.05
    return CX + 25, GROUND - 46, 1.1


def mission_card():
    a = ui_kit.dot_label("特務戦闘部隊「雷鳴」", 40, (255, 222, 120), bg=(26, 22, 40))
    b = ui_kit.text("任務：武装集団の制圧", ui_kit.MINCHO, 72, bands=ui_kit.GOLD_SOFT, rim=(150, 100, 30))
    im = Image.new("RGBA", (max(a.width, b.width) + 10, a.height + b.height + 8))
    im.alpha_composite(a, (0, 0))
    im.alpha_composite(b, (0, a.height + 8))
    return im


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    keys = {"n": n_keys(), "r": r_keys()}
    for name, mod, kf, _ in GRUNTS:
        keys[name] = kf()
    hits = {fr(t): (kind, tg, fl, stop, t) for t, kind, tg, fl, stop in HITS}
    bg = city_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(41)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    solvers = {c: LegSolver(LEGS, True) for c in keys}
    hsp, csp = Spring(0.12, 0.10), Spring(0.09, 0.09)
    zoom = Spring(0.12, 0.35, 1.8)
    camx, camy = float(CX - 140), float(GROUND - 40)
    prev = {c: None for c in keys}
    prev_lean = None
    hist = []
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    shocks = []
    live, flash = {}, {c: 0 for c in keys}
    track, events = [], []
    titles = [(t0, RaijinTitle(nm, "雷術", q=4), hold) for t0, nm, hold in TITLES]
    card = mission_card()
    rtitles = [(t0, RevanaTitle(nm), hold) for t0, nm, hold in R_TITLES]
    plate = ui_kit.name_plate("revana", "レヴァナ", 1, size=110)
    gb = None
    cut = CutIn("noa", "必殺", "雷神ノ裁", (240, 190, 60), side=-1)
    cut_left, cut_done = 0, False
    f_src, stop_left, n_out = 0, 0, 0
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        invert = False
        if not cut_done and f_src == fr(CUT_S) and stop_left == 0:
            cut_left, cut_done = CUT_N, True
            events.append(("cut", n_out))
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if FX["hitstop"] else 0
            if new_hit[2] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[2])
            A_ = 1.0 + 1.0 * new_hit[2]
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[2])]
            invert = new_hit[2] >= 3
            for c in new_hit[1]:
                flash[c] = 3
        stopped = stop_left > 0 or cut_left > 0

        # ---- ノア
        p, pos, rot, sq = ksample(keys["n"], t)
        p = dict(p)
        sw_ = p.get("sw")
        p = motion.apply(p, motion.offsets(t, STRIKES, [], FX, []), LEGS)
        p["sw"] = sw_
        p = solvers["n"].step(p, pos, rot, stopped)
        for ev in solvers["n"].events:
            if not hidden(t):
                events.append((n_out, "n", ev, 0))
        solvers["n"].events.clear()
        p["no_spear"] = not spear_on(t)
        dl = p["lean"] - prev_lean if prev_lean is not None and not stopped else 0.0
        prev_lean = p["lean"]
        hip_w = (pos[0] + p["hip"][0], pos[1] + p["hip"][1])
        vx = vy = 0.0
        if prev["n"] is not None and not stopped:
            vx, vy = hip_w[0] - prev["n"][0], hip_w[1] - prev["n"][1]
        prev["n"] = hip_w
        if not stopped:
            hsp.step(max(-4, min(9, vx * 2.6 + abs(vy) * 1.4 + dl * 1.3 - vy * 0.8)))
            csp.step(max(-3, min(9, vx * 3.0 + abs(vy) * 1.6 + dl * 1.0 - vy * 0.6)))
        power = 2.5 + math.sin(n_out * 0.3) if (WAVE - 0.2 <= t < WAVE + 0.5 or SKY_CALL <= t < 7.2 or CUT_S <= t < DESC[1]) else 0.0
        p["hair"] = hsp.x + 0.8 * math.sin(n_out * 0.05) + power + (1.5 if t >= V_PLANT else 0)
        p["cape"] = csp.x + power * 0.7
        im, xy, hip, hand, chest = draw_char(noa, p, pos, rot, 1 + sq * 0.6, 1 - sq, True, flash["n"] > 0)
        tk = thunder_cut(t)
        legs_y = None
        if tk > 0:                                                    # 下半身が雷になる
            im, cut_y = thunder_legs(im, int(round(hip[1] - xy[1])) + 1, tk)
            legs_y = xy[1] + cut_y
        if not stopped:
            hist.append((im, xy, math.hypot(vx, vy)))
            hist = hist[-6:]
        live["hand"], live["chest"], live["hip"] = hand, chest, hip
        tip = (hand[0] + 20, hand[1])

        # ---- 兵士 4 人
        G = {}
        for name, mod, _, right_f in GRUNTS:
            gp, gpos, grot, gsq = ksample(keys[name], t)
            grot = (grot + 180) % 360 - 180
            gp = dict(gp)
            gsw = gp.get("sw")
            gp = solvers[name].step(gp, gpos, grot, stopped)
            if gsw is not None:
                gp["sw"] = gsw
            for ev in solvers[name].events:
                if gpos[1] > -150:
                    events.append((n_out, name, ev, 0))
            solvers[name].events.clear()
            right = right_f(t)
            gim, gxy, ghip, ghand, gchest = draw_char(mod, gp, gpos, grot, 1 + gsq * 0.6, 1 - gsq, right, flash[name] > 0)
            gvx = gvy = 0.0
            if prev[name] is not None and not stopped:
                gvx, gvy = ghip[0] - prev[name][0], ghip[1] - prev[name][1]
            prev[name] = ghip
            G[name] = dict(im=gim, xy=gxy, hip=ghip, hand=ghand, chest=gchest, pos=gpos, vx=gvx, vy=gvy, right=right)
            live[name] = (gchest[0], gchest[1] + 4)
            live[name + "v"] = (gvx, gvy)

        live["n"] = (chest[0], chest[1] + 4)
        live["nv"] = (vx, vy)
        nhip = hip

        # ---- レヴァナ
        rp, rpos, rrot, rsq = ksample(keys["r"], t)
        rp = dict(rp)
        rsw = rp.get("sw")
        rp = solvers["r"].step(rp, rpos, rrot, stopped)
        if rsw is not None:
            rp["sw"] = rsw
        for ev in solvers["r"].events:
            if rv_visible(t):
                events.append((n_out, "r", ev, 0))
        solvers["r"].events.clear()
        rp["hair"] = 1.0 + 0.8 * math.sin(n_out * 0.06)
        rim, rxy, rhip, rhand, rchest = draw_char(revana, rp, rpos, rrot, 1 + rsq * 0.6, 1 - rsq, False, flash["r"] > 0)
        rvx = rvy = 0.0
        if prev["r"] is not None and not stopped:
            rvx, rvy = rhip[0] - prev["r"][0], rhip[1] - prev["r"][1]
        prev["r"] = rhip
        live["r"] = (rchest[0], rchest[1] + 4)
        live["rv"] = (rvx, rvy)
        live["rhand"] = rhand
        mouth = (rchest[0] - 5, rchest[1] - 11)
        hitpos = {"n": (chest[0], chest[1] + 4), "r": (rchest[0], rchest[1] + 4)}
        hitpos.update({c: G[c]["chest"] for c in G})

        # ---- 当たり
        if new_hit:
            kind, tg, fl, stop, t_hit = new_hit
            for c in tg:
                hp_ = hitpos[c]
                if c == "n":                                              # ノアが受ける（炎・蝕）
                    fx.add(fx5.Particles(fx5.burst(rng, hp_[0], hp_[1], 30, 3.6, EMBER, (10, 24), spread=math.pi),
                                         grav=0.08, drag=0.95))
                    fx.add(fx5.Ring(hp_[0], hp_[1], 14 + 6 * fl, RED[1], 10, sq=1.0))
                    shocks.append([hp_[0], hp_[1], 0, 0.4 + 0.15 * fl, RED[2]])
                elif c == "r":
                    fx.add(fx5.Particles(fx5.burst(rng, hp_[0], hp_[1], 30, 3.6, EMBER, (10, 24), spread=math.pi),
                                         grav=0.08, drag=0.95))
                else:
                    side = 1 if hp_[0] > hip[0] else -1
                    fx.add(sparks(rng, hp_[0], hp_[1], 30, 4.0, dir=0.0 if side > 0 else math.pi, spread=1.2))
                    fx.add(Crackle(lambda c=c: live[c], 22, r=10, n=2, seed=f_src + len(c), h=12))
                    shocks.append([hp_[0], hp_[1], 0, 0.5, GOLD[2]])
                if (t_hit, c) in KNOCKS and c != "r":
                    kfx.launch(c, lambda c=c: (live[c][0], live[c][1], *live[c + "v"]))
            shake_left, shake_amp = (24, 3.2) if fl >= 3 else (12, 2.0)

        if not stopped:
            for name in G:
                g = G[name]
                sk = any(a <= t < b for a, b in SKID[name])
                for kind, k_ in kfx.step(name, g["hip"], g["pos"], g["vx"], g["vy"], sk, False):
                    events.append(("kfx", n_out, name, kind, k_))
                    if kind == "crash":
                        shake_left, shake_amp = max(shake_left, int(8 + 5 * k_)), max(shake_amp, 1.0 + 0.8 * k_)
                        zpunch = max(zpunch, 0.03 * k_)
            sk = any(a <= t < b for a, b in SKID_N)
            for kind, k_ in kfx.step("n", nhip, pos, vx, vy, sk, False):
                events.append(("kfx", n_out, "n", kind, k_))
                if kind == "crash":
                    shake_left, shake_amp = max(shake_left, int(8 + 5 * k_)), max(shake_amp, 1.0 + 0.8 * k_)
            if t >= BOOM and f_src % 3 == 0 and BOOM + 0.24 <= t < BOOM + 0.6:      # レヴァナの足もとの土埃
                fx.add(fx5.Particles(fx5.burst(rng, rhip[0] - 4, GROUND - 1, 4, 1.2, [(150, 140, 160), (110, 104, 120)],
                                               (14, 24), dir=-math.pi / 2 - 0.4, spread=0.6), grav=0.02, front=False))
            # ==== 兵士の登場
            for name, tl in (("g1", 1.62), ("g2", 1.72), ("h1", 7.95), ("h5", 8.00), ("h2", 8.05), ("h6", 8.10)):
                if f_src == fr(tl):
                    gx_ = G[name]["hip"][0]
                    fx.add(fx5.Particles(fx5.burst(rng, gx_, GROUND - 1, 16, 1.8, [(150, 140, 160), (110, 104, 120)],
                                                   (14, 26), dir=-math.pi / 2, spread=1.4, up=0.2), grav=0.02, front=False))
                    fx.add(fx5.Ring(gx_, GROUND, 18, (180, 170, 190), 10, sq=0.25))
                    shake_left, shake_amp = 6, 1.0
            # ==== 雷槍が形を成す
            if f_src == fr(SPEAR_FORM - 0.12):
                fx.add(Bolt((hand[0] + 14, -20), (hand[0], hand[1]), life=10, w=2, seed=7, branches=3, jit=4))
            if f_src == fr(SPEAR_FORM):
                fx.add(sparks(rng, hand[0], hand[1], 40, 3.0))
                fx.add(fx5.Ring(hand[0], hand[1], 18, GOLD[3], 12, sq=1.0))
                fx.add(Crackle(lambda: live["hand"], 30, r=10, n=2, seed=8, h=20))
                shake_left, shake_amp = 8, 1.4
            # ==== 雷鳴波（全周）
            if f_src == fr(WAVE - 0.11):
                fx.add(Crackle(lambda: live["hip"], 8, r=12, n=3, seed=10, h=40))
            if f_src == fr(WAVE):
                x_ = hand[0]
                fx.add(Pillar(x_, 6, life=22, seed=11, top=-40))
                for r_, l_ in ((70, 18), (110, 24), (150, 30)):
                    fx.add(fx5.Ring(x_, GROUND, r_, CORE if r_ == 70 else GOLD[3], l_, sq=0.25))
                fx.add(sparks(rng, x_, GROUND - 4, 90, 5.0, dir=-math.pi / 2, spread=2.6, life=(14, 36)))
                for j, c in enumerate(("g1", "g2", "g3", "g4")):
                    fx.add(Bolt((x_, GROUND - 10 - j * 3), live[c], life=10, w=2, seed=12 + j, branches=2, jit=4))
                fx.add(vb.GroundCrack(x_, rng, grow=14, n=8, reach=80))
                shocks.append([x_, GROUND - 8, 0, 1.0, GOLD[2]])
            # ==== 迅雷斬
            if f_src == fr(SWEEP) - 3:
                fx.add(Sweep(chest[0] + 2, chest[1] + 4, 46, -150, 60, life=20, sq=0.45))
                fx.add(Bolt((chest[0] + 10, chest[1] + 14), (chest[0] + 80, chest[1] + 4), life=10, w=2, seed=31, branches=3))
            # ==== 雷化・瞬雷 → 2 人の空振り
            if BLINK[0] - 0.1 <= t < BLINK[0] and f_src % 2 == 0:
                fx.add(Crackle(lambda: live["hip"], 4, r=8, n=3, seed=f_src, h=30))
            if f_src == fr(BLINK[0]):
                fx.add(Bolt((hip[0], hip[1] - 30), (hip[0] + 2, -10), life=10, w=3, seed=51, branches=3))
                fx.add(Bolt((hip[0], hip[1] - 10), (CX - 150, hip[1] - 12), life=12, w=2, seed=52, branches=3, jit=5))
                fx.add(sparks(rng, hip[0], hip[1] - 12, 30, 3.0))
            if f_src == fr(BLINK[1]):
                fx.add(fx5.Ring(hip[0], GROUND, 26, GOLD[3], 12, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 16, 2.4, dir=-math.pi / 2, spread=0.9))
            if f_src == fr(WHIFF):
                gx_ = G["g1"]["hand"][0] + 10
                fx.add(fx5.Particles(fx5.burst(rng, gx_, GROUND - 2, 24, 2.6, [(255, 120, 110), (255, 220, 200)], (8, 16),
                                               dir=-math.pi / 2, spread=1.6), grav=0.1))
                fx.add(vb.GroundCrack(gx_, rng, grow=8, n=5, reach=26))
                fx.add(sparks(rng, G["g4"]["hand"][0] + 8, G["g4"]["hand"][1], 10, 2.0))
                shake_left, shake_amp = 8, 1.4
            # ==== 雷迅突
            if f_src == fr(DASH1[0]):
                fx.add(Bolt((hip[0], hip[1] - 10), (CX - 30, hip[1] - 10), life=14, w=3, seed=61, branches=3, jit=4))
                fx.add(sparks(rng, hip[0], GROUND - 2, 16, 2.2, dir=-math.pi / 2 - 0.5, spread=0.6))
            if f_src == fr(DASH1[1]) - 1:
                fx.add(Thrust(hand[0], hand[1], 1, length=56, life=10, w=5))
            # ==== 天雷召
            if fr(SKY_CALL) <= f_src < fr(SKY_HIT) and f_src % 7 == 0:
                xx = rng.uniform(CX - 150, CX + 150)
                fx.add(Bolt((xx, -10), (xx + rng.uniform(-20, 20), 30 + rng.uniform(0, 30)), life=8, w=1, seed=f_src,
                            front=False, branches=1))
            if f_src == fr(SKY_CALL):
                fx.add(Bolt((tip[0], tip[1] - 10), (tip[0] + 6, -20), life=14, w=3, seed=71, branches=4))
                fx.add(Crackle(lambda: (live["hip"][0], live["hip"][1] + 4), fr(SKY_HIT - SKY_CALL), r=12, n=3, seed=72, h=40))
            if f_src == fr(SKY_HIT):
                gx_, gy_ = live["g1"]
                fx.add(Bolt((gx_ + 6, -30), (gx_, gy_), life=14, w=4, seed=73, branches=5, jit=5))
                fx.add(fx5.Ring(gx_, gy_, 30, CORE, 14, sq=1.0))
                fx.add(sparks(rng, gx_, gy_, 60, 4.6, spread=math.pi, life=(14, 34)))
            if f_src == fr(G1_DOWN):
                gx_ = G["g1"]["hip"][0]
                fx.add(fx5.Particles(fx5.burst(rng, gx_, GROUND - 1, 30, 2.4, [(150, 140, 160), (110, 104, 120)],
                                               (18, 34), dir=-math.pi / 2, spread=1.8, up=0.3), grav=0.02, front=False))
                fx.add(vb.GroundCrack(gx_, rng, grow=10, n=6, reach=40))
                shake_left, shake_amp = 14, 2.2
            # ==== 倒れた兵士：しびれの電気と煙
            for name, tk in KO_T.items():
                if t >= tk + 1.0 and (f_src + len(name) * 7) % 26 == 0:
                    fx.add(Crackle(lambda n_=name: live[n_], 6, r=6, n=1, seed=f_src, h=8))
                if t >= tk + 0.8 and (f_src + len(name) * 5) % 9 == 0:
                    gx_, gy_ = live[name]
                    fx.add(fx5.Particles([(gx_ + rng.uniform(-6, 6), gy_ + 2, rng.uniform(-0.1, 0.1), -rng.uniform(0.2, 0.5),
                                           40, (96, 90, 112), 1.5)], drag=0.99))
            # ==== 第二波：雷槍連撃
            for j, tc in enumerate(C2 + [C2F]):
                if f_src == fr(tc) - 1:
                    big = tc == C2F
                    fx.add(Thrust(hand[0] + 4, hand[1] + (j % 2) * 3 - 1, 1, length=60 if big else 36, life=10 if big else 7,
                                  w=5 if big else 3))
                    if big:
                        fx.add(Bolt((hand[0], hand[1]), (hand[0] + 80, hand[1] + 2), life=10, w=2, seed=121, branches=4))
            # ==== 雷閃跳
            if f_src == fr(JUMP2):
                fx.add(fx5.Ring(hip[0], GROUND, 30, GOLD[3], 14, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 30, 3.0, dir=-math.pi / 2, spread=1.0))
                fx.add(Bolt((hip[0], GROUND), (hip[0] - 8, hip[1] - 40), life=10, w=2, seed=141))
            if fr(JUMP2) < f_src < fr(IMPACT2) and f_src % 2 == 0:
                fx.add(fx5.Particles([(hip[0] + rng.uniform(-3, 3), hip[1] + rng.uniform(-6, 6), 0, 0, 12,
                                       [GOLD[2], CORE][int(rng.integers(2))], 1)], drag=1.0))
            if f_src == fr(WHIFF2):
                gx_ = G["h1"]["hand"][0] + 10
                fx.add(fx5.Particles(fx5.burst(rng, gx_, GROUND - 2, 20, 2.4, [(255, 120, 110), (255, 220, 200)], (8, 16),
                                               dir=-math.pi / 2, spread=1.6), grav=0.1))
                fx.add(sparks(rng, G["h2"]["hand"][0] + 8, G["h2"]["hand"][1], 10, 2.0))
                shake_left, shake_amp = 6, 1.2
            if f_src == fr(DIVE2):
                fx.add(Bolt((tip[0], tip[1]), (CX - 38, GROUND), life=8, w=2, seed=142, branches=2))
            if f_src == fr(IMPACT2):
                x_ = hand[0] + 10
                fx.add(Pillar(x_, 5, life=22, seed=143, top=-40))
                fx.add(fx5.Ring(x_, GROUND, 60, CORE, 20, sq=0.25))
                fx.add(sparks(rng, x_, GROUND - 4, 70, 4.6, dir=-math.pi / 2, spread=1.5))
                fx.add(vb.GroundCrack(x_, rng, grow=14, n=7, reach=70))
                fx.add(vb.Levitate(x_, rng, n=10, spread=30, life=60))
            # ==== 必殺 雷神ノ裁：下半身を雷に変えて空へ → 大槍を形にして落とす → 雷になって地上へ
            if legs_y is not None:
                if RISE[0] <= t < RISE[1] + 0.05:
                    ends = [(CX - 62 + rng.uniform(-3, 3), GROUND), (hip[0] - 8, legs_y + 40)]
                elif DESC[0] <= t < DESC[1]:
                    ends = [(CX - 40 + rng.uniform(-3, 3), GROUND), (hip[0] + 4, legs_y + 30)]
                else:
                    sway = 5 * math.sin(n_out * 0.25)
                    ends = [(hip[0] - 10 + sway, legs_y + 34), (hip[0] - 2 - sway, legs_y + 26)]
                for j, e_ in enumerate(ends):
                    fx.add(Bolt((hip[0] + (j - 0.5) * 3, legs_y - 1), e_, life=2, w=2 if j == 0 else 1, seed=f_src * 3 + j,
                                branches=1, jit=3))
                if f_src % 3 == 0:
                    fx.add(fx5.Particles([(hip[0] + rng.uniform(-5, 5), legs_y + rng.uniform(0, 20), rng.uniform(-0.4, 0.4),
                                           rng.uniform(0.2, 0.8), 12, [GOLD[2], CORE][int(rng.integers(2))], 1)], drag=0.96))
            if f_src == fr(RISE[0]):
                fx.add(fx5.Ring(hip[0], GROUND, 44, GOLD[3], 16, sq=0.25))
                fx.add(sparks(rng, hip[0], GROUND - 2, 50, 4.0, dir=-math.pi / 2, spread=1.0))
                fx.add(Bolt((hip[0], GROUND), (hip[0] + 10, -20), life=12, w=3, seed=180, branches=4, jit=5))
                fx.add(vb.GroundCrack(hip[0], rng, grow=10, n=6, reach=40))
                shake_left, shake_amp = 12, 2.0
            if fr(RISE[0]) <= f_src < fr(THROW) and f_src % 7 == 0:          # 雷雲の中で光る稲妻
                xx = rng.uniform(CX - 150, CX + 150)
                fx.add(Bolt((xx, -10), (xx + rng.uniform(-20, 20), 30 + rng.uniform(0, 30)), life=8, w=1, seed=f_src,
                            front=False, branches=1))
            if f_src == fr(ULT_FORM):
                fx.add(sparks(rng, hand[0], hand[1], 30, 3.0))
                fx.add(fx5.Ring(hand[0], hand[1], 20, GOLD[3], 12, sq=1.0))
                fx.add(GiantSpear(hip[0] + 36, hip[1] + 4, CX + ULT_X, fr(THROW - 0.10) - f_src,
                                  fr(THROW) - fr(THROW - 0.10), fr(ULT_LAND) - fr(THROW), 40, rng, L=80))
                fx.add(Bolt((hip[0] + 30, -20), (hip[0] + 36, hip[1] + 4), life=16, w=3, seed=181, branches=5))
            if fr(ULT_FORM) <= f_src < fr(THROW) and f_src % 6 == 0:
                fx.add(Crackle(lambda: live["hip"], 6, r=10, n=3, seed=f_src, h=40))
            if f_src == fr(THROW):
                fx.add(Bolt((hand[0], hand[1]), (hand[0] + 22, hand[1] + 8), life=8, w=2, seed=183, branches=2))
                fx.add(sparks(rng, hand[0] + 10, hand[1], 30, 3.4, dir=1.2, spread=0.8))
                shake_left, shake_amp = 8, 1.6
            if f_src == fr(ULT_LAND):
                x_ = CX + ULT_X
                fx.add(Pillar(x_, 8, life=30, seed=190, top=-40))
                fx.add(fx5.Ring(x_, GROUND, 80, CORE, 24, sq=0.25))
                fx.add(sparks(rng, x_, GROUND - 6, 120, 5.5, dir=-math.pi / 2, spread=1.6, life=(18, 44)))
                fx.add(vb.GroundCrack(x_, rng, grow=18, n=10, reach=130))
            if fr(ULT_LAND + 0.4) <= f_src < fr(12.9) and f_src % 4 == 0:     # 突き立った跡から上る火の粉と煙
                xx = CX + ULT_X + rng.uniform(-8, 8)
                fx.add(fx5.Particles([(xx, GROUND - 4, rng.uniform(-0.2, 0.2), -rng.uniform(0.4, 0.9), 40,
                                       [GOLD[2], (90, 80, 110)][int(rng.integers(2))], 1.5)], drag=0.99))
            if f_src == fr(DESC[0]):
                fx.add(Bolt((hip[0], hip[1]), (CX - 40, GROUND), life=12, w=3, seed=185, branches=4, jit=5))
            if f_src == fr(DESC[1]):
                fx.add(Pillar(CX - 40, 4, life=16, seed=186, top=-30))
                fx.add(fx5.Ring(CX - 40, GROUND, 40, GOLD[3], 16, sq=0.25))
                fx.add(sparks(rng, CX - 40, GROUND - 2, 50, 3.8, dir=-math.pi / 2, spread=1.3))
                shake_left, shake_amp = 10, 1.8
            if f_src == fr(SPEAR_BACK):
                fx.add(sparks(rng, hand[0], hand[1], 24, 2.6))
                fx.add(Crackle(lambda: live["hand"], 14, r=8, n=2, seed=187, h=20))
            # ==== 第三波：レヴァナ
            if W3 <= t < BOOM and f_src % 9 == 0:                         # 漂う炎の蝶
                y0_ = rng.uniform(40, GROUND - 40)
                x0_ = CX + 190 if rng.random() < 0.6 else CX - 190
                p0_, p1_ = (x0_, y0_), (CX + rng.uniform(-120, 160), y0_ + rng.uniform(-50, 30))
                fx.add(Butterfly(arc_path(p0_, p1_, rng.uniform(-30, 30), rng, wob=2.0), int(rng.uniform(70, 110)), rng,
                                 glow=0.12))
            if f_src == fr(R_APPEAR[0]):                                   # 蝶が集まって姿をなす
                for j in range(18):
                    a_ = rng.uniform(0, math.tau)
                    p0_ = (CX + 60 + math.cos(a_) * 120, GROUND - 30 + math.sin(a_) * 70)
                    dl_ = j
                    fx.add(Butterfly(arc_path(p0_, (CX + 60 + rng.uniform(-6, 6), GROUND - 34 + rng.uniform(-14, 14)),
                                              rng.uniform(-40, 40), rng), fr(R_APPEAR[1] - R_APPEAR[0]) - dl_, rng, delay=dl_))
            if f_src == fr(R_APPEAR[1]):
                fx.add(fx5.Ring(rhip[0], GROUND, 30, RED[1], 16, sq=0.25))
                fx.add(fx5.Particles(fx5.burst(rng, rhip[0], rhip[1] - 10, 40, 2.6, EMBER, (12, 26), spread=math.pi),
                                     grav=-0.02, drag=0.95))
            if rv_visible(t) and rv_cig(t, rp.get("face", "normal")) and f_src % 7 == 0:       # 煙草の煙
                fx.add(fx5.Particles([(mouth[0] + rng.uniform(-1, 1), mouth[1], rng.uniform(-0.25, 0.05),
                                       -rng.uniform(0.25, 0.5), 46, (150, 140, 150), 1.5)], drag=0.99, front=False))
            if f_src == fr(DASH3[0]):
                fx.add(Bolt((hip[0], hip[1] - 10), (CX + 40, hip[1] - 10), life=14, w=3, seed=301, branches=3, jit=4))
            if f_src == fr(DASH3[1]) - 1:
                fx.add(Thrust(hand[0], hand[1], 1, length=56, life=10, w=5))
            if f_src == fr(ILLU_HIT):                                      # 幻は蝶に散る
                for j in range(20):
                    a_ = rng.uniform(-1.4, 1.4) - math.pi / 2 * rng.uniform(0, 1)
                    p0_ = (CX + 60 + rng.uniform(-6, 6), GROUND - 30 + rng.uniform(-20, 16))
                    p1_ = (CX + 112 + rng.uniform(-10, 10), GROUND - 30 + rng.uniform(-20, 16)) if j < 12 else \
                          (p0_[0] + math.cos(a_) * 80, p0_[1] + math.sin(a_) * 60)
                    fx.add(Butterfly(arc_path(p0_, p1_, rng.uniform(-30, 30), rng), fr(R_REAL - ILLU_HIT) + (0 if j < 12 else 20),
                                     rng, pal=VIO if j % 2 else RED))
            if f_src == fr(R_REAL):
                fx.add(fx5.Ring(rhip[0], GROUND, 26, VIO[1], 14, sq=0.25))
                fx.add(fx5.Particles(fx5.burst(rng, rhip[0], rhip[1] - 10, 30, 2.2, EMBER, (10, 22), spread=math.pi),
                                     drag=0.95))
            if f_src == fr(CAGE[0]):                                       # 幻夢ノ檻
                fx.add(Cage(lambda: (live["n"][0] - 2, 0), 16, fr(CAGE[1] - CAGE[0])))
            if f_src == fr(R_CAST1 - 0.1):
                fx.add(fx5.Ring(rhand[0], rhand[1], 16, RED[1], 10, sq=1.0))
            if f_src == fr(R_CAST1):                                       # 焔蝶乱舞
                tgt = live["n"]
                for gi, th in enumerate(BF_HITS + [BF_FIN]):
                    nb = 6 if th == BF_FIN else 4
                    for j in range(nb):
                        dl_ = j
                        life_ = fr(th) - fr(R_CAST1) - dl_
                        fx.add(Butterfly(arc_path((rhand[0], rhand[1]), (tgt[0] + rng.uniform(-4, 4), tgt[1] + rng.uniform(-10, 8)),
                                                  rng.uniform(-36, 36), rng, wob=1.5), life_, rng, delay=dl_,
                                         scale=2 if th == BF_FIN and j < 2 else 1, glow=0.3))
            if f_src == fr(GARDEN):                                         # 蝕の花園
                fx.add(Garden(live["n"][0], 54, fr(0.45), fr(CORRODE + 0.9 - GARDEN), rng))
                fx.add(fx5.Ring(live["n"][0], GROUND, 50, VIO[1], 16, sq=0.25))
            if GARDEN <= t < CORRODE and f_src % 5 == 0:
                xx = live["n"][0] + rng.uniform(-40, 40)
                fx.add(fx5.Particles([(xx, GROUND - 2, rng.uniform(-0.2, 0.2), -rng.uniform(0.3, 0.8), 26,
                                       [VIO[1], VIO[2], RED[2]][int(rng.integers(3))], 1)], drag=0.98))
            if f_src == fr(DOME3[0]):
                fx.add(Dome(live["n"][0], 26, fr(DOME3[1] - DOME3[0]), rng))
            if DOME3[0] + 0.1 <= t < DOME3[1] and f_src % 4 == 0:              # 紫の稲妻が雷幕を蝕む
                a_ = rng.uniform(0.3, 2.8)
                xn = live["n"][0]
                fx.add(Bolt((xn + rng.uniform(-40, 40), GROUND), (xn + math.cos(a_) * 26, GROUND - math.sin(a_) * 26),
                            life=5, w=1, seed=f_src, branches=1, jit=3, col=VCOL))
            if f_src == fr(CORRODE):
                xn = live["n"][0]
                fx.add(fx5.Particles(fx5.burst(rng, xn, GROUND - 14, 60, 3.4, [VIO[0], VIO[1], GOLD[2], VIO[2]], (12, 28),
                                               spread=math.pi), grav=0.1, drag=0.95))
                fx.add(fx5.Ring(xn, GROUND - 12, 30, VIO[1], 14, sq=0.8))
            if FLICK[0] <= t < FLICK[1] and f_src % 6 == 0:
                fx.add(Crackle(lambda: live["hand"], 4, r=6, n=1, seed=f_src, h=10))
            if f_src == fr(R_FINAL + 0.05):                                # 終焔の蝶
                gb = GiantButterfly(rhip[0] + 10, GROUND - 96, 34, fr(0.5), fr(BOOM - R_FINAL) + 2, rng)
                fx.add(gb)
                fx.add(fx5.Particles(fx5.burst(rng, rhip[0] + 10, GROUND - 96, 50, 2.4, EMBER, (16, 30), spread=math.pi),
                                     grav=-0.01, drag=0.96))
            if gb is not None and not gb.dead:
                if t < GB_GO:
                    gb.move(rhip[0] + 10, GROUND - 96 + 3 * math.sin(n_out * 0.1))
                elif t < CLASH[0]:
                    u_ = (t - GB_GO) / (CLASH[0] - GB_GO)
                    gb.move(rhip[0] + 10 + (tip[0] + 30 - rhip[0] - 10) * u_, GROUND - 96 + (tip[1] - GROUND + 96) * u_)
                else:
                    gb.move(tip[0] + 30 + rng.uniform(-2, 2), tip[1] + rng.uniform(-2, 2))
            if 18.20 <= t < 18.70 and f_src % 4 == 0:                       # ノアが残る雷を込める
                fx.add(Crackle(lambda: live["hip"], 6, r=10, n=3, seed=f_src, h=30))
            if f_src == fr(18.74):
                fx.add(Bolt((hip[0], hip[1] - 10), (CX + 10, hip[1] - 10), life=14, w=3, seed=311, branches=3, jit=4))
                fx.add(sparks(rng, hip[0], GROUND - 2, 20, 2.4, dir=-math.pi / 2 - 0.5, spread=0.6))
            if CLASH[0] <= t < BOOM:                                         # ぶつかり合い
                cxp = tip[0] + 10
                if f_src % 2 == 0:
                    fx.add(sparks(rng, cxp, tip[1], 8, 3.6, dir=math.pi, spread=1.0))
                    fx.add(fx5.Particles(fx5.burst(rng, cxp, tip[1], 8, 3.4, EMBER, (8, 18), dir=0.0, spread=1.0),
                                         grav=0.08, drag=0.95))
                if f_src % 5 == 0:
                    fx.add(Bolt((cxp, tip[1]), (cxp + rng.uniform(-50, 50), tip[1] + rng.uniform(-40, 30)), life=4, w=1,
                                seed=f_src, branches=1))
                    fx.add(fx5.Ring(cxp, tip[1], 10 + 10 * (t - CLASH[0]) / (BOOM - CLASH[0]), CORE, 6, sq=1.0))
                if f_src % 3 == 0:
                    shake_left, shake_amp = max(shake_left, 3), max(shake_amp, 1.2)
            if f_src == fr(BOOM):                                            # 大爆発
                cxp = tip[0] + 10
                if gb is not None:
                    gb.dead = True
                for r_, l_, c_ in ((60, 20, CORE), (110, 26, RED[1]), (160, 32, GOLD[3])):
                    fx.add(fx5.Ring(cxp, tip[1], r_, c_, l_, sq=0.7))
                fx.add(sparks(rng, cxp, tip[1], 120, 6.0, spread=math.pi, life=(16, 40)))
                fx.add(fx5.Particles(fx5.burst(rng, cxp, tip[1], 120, 5.4, EMBER, (16, 40), spread=math.pi),
                                     grav=0.06, drag=0.96))
                fx.add(Pillar(cxp, 10, life=26, seed=320, top=-40))
                fx.add(vb.GroundCrack(cxp, rng, grow=16, n=10, reach=120))
                fx.add(vb.Levitate(cxp, rng, n=12, spread=50, life=70))
                for j in range(14):
                    a_ = rng.uniform(-math.pi, 0)
                    fx.add(Butterfly(arc_path((cxp, tip[1]), (cxp + math.cos(a_) * 140, tip[1] + math.sin(a_) * 90),
                                              rng.uniform(-30, 30), rng), int(rng.uniform(20, 40)), rng))
                shocks.append([cxp, tip[1], 0, 1.2, (255, 200, 160)])
            if BOOM + 0.5 <= t < END and f_src % 5 == 0:                     # 爆心から上る煙と火の粉
                xx = CX + rng.uniform(-30, 40)
                fx.add(fx5.Particles([(xx, GROUND - 4, rng.uniform(-0.2, 0.2), -rng.uniform(0.3, 0.8), 50,
                                       [RED[2], (90, 80, 110), (90, 80, 110)][int(rng.integers(3))], 1.5)], drag=0.99))
            if f_src == fr(BOOM + 0.10):                                     # 煙草が落ちる
                fx.add(fx5.Particles([(mouth[0], mouth[1], -0.6, -1.8, 50, (240, 240, 240), 1)], grav=0.12, drag=0.99))
            if f_src == fr(R_VANISH):                                        # 笑って蝶になって消える
                for j in range(26):
                    p0_ = (rhip[0] + rng.uniform(-8, 8), rhip[1] + rng.uniform(-40, 20))
                    p1_ = (p0_[0] + rng.uniform(-60, 100), p0_[1] - rng.uniform(40, 140))
                    fx.add(Butterfly(arc_path(p0_, p1_, rng.uniform(-30, 30), rng, wob=2), int(rng.uniform(40, 80)), rng,
                                     delay=int(rng.uniform(0, 6))))
                fx.add(fx5.Ring(rhip[0], GROUND, 28, RED[1], 14, sq=0.25))
            if f_src == fr(SPEAR_OFF):                                     # 槍は光の粒に還る
                pts = []
                for k_ in range(26):
                    yy = hand[1] - 12 + k_ * 1.3
                    pts.append((hand[0] + rng.uniform(-1, 1), yy, rng.uniform(-0.3, 0.3), -rng.uniform(0.3, 0.9),
                                int(rng.uniform(30, 60)), [GOLD[2], GOLD[3], CORE][k_ % 3], 1))
                fx.add(fx5.Particles(pts, grav=-0.01, drag=0.97))
            fx.update()
            vb.step_warps()

        # ---- カメラ
        tx_, ty_, tz_ = cam_target(t, hip[0], 0)
        camx += (tx_ - camx) * (0.25 if t < 0.5 else 0.10)
        camy += (ty_ - camy) * 0.12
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
            dark = 0.0
            if SKY_CALL <= t < 7.6:
                dark = min(1.0, (t - SKY_CALL) / 0.3) * (1 - max(0.0, (t - 7.2) / 0.4))
            if CUT_S <= t < 12.9:
                dark = min(1.0, (t - CUT_S) / 0.3) * (1 - max(0.0, (t - 12.5) / 0.4))
            fl_ = 0.0
            for tb, s_ in [(WAVE, 0.8), (SKY_HIT, 1.0), (SPEAR_FORM, 0.3), (IMPACT2, 0.6), (RISE[0], 0.5), (ULT_LAND, 1.0), (DESC[1], 0.5)]:
                if tb <= t < tb + 0.2:
                    fl_ = max(fl_, s_ * (1 - (t - tb) / 0.2))
            if BOOM <= t < BOOM + 0.25:
                fl_ = max(fl_, 1 - (t - BOOM) / 0.25)
            red_ = 0.0
            if t >= W3:
                red_ = min(1.0, (t - W3) / 0.8) * (1 - 0.5 * max(0.0, min(1.0, (t - R_VANISH) / 0.8)))
            bgf = bg
            if dark > 0 or fl_ > 0 or red_ > 0:
                a = np.asarray(bg).astype(np.float32)
                a[..., :3] *= (1 - 0.55 * dark)
                if red_ > 0:
                    a[..., :3] = a[..., :3] * (1 - 0.35 * red_) + np.array([70, 10, 34]) * (0.35 * red_)
                a[..., :3] += (np.array([255, 226, 150]) - a[..., :3]) * (0.45 * fl_)
                bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            order = sorted(G, key=lambda c: (t < KO_T[c], c))         # 倒れた兵士は奥
            for c in order:
                g = G[c]
                st.alpha_composite(g["im"], (int(round(g["xy"][0])), int(round(g["xy"][1]))))
            if rv_visible(t):
                rb = rim
                if t < ILLU_HIT:                                          # 幻はゆらぐ
                    rb = Image.blend(rim, silhouette(rim, (190, 110, 250, 255)), 0.12 + 0.1 * math.sin(n_out * 0.4))
                if R_VANISH - 0.12 <= t:
                    rb = Image.blend(rim, silhouette(rim, (255, 120, 90, 255)), min(1.0, (t - R_VANISH + 0.12) / 0.12))
                st.alpha_composite(rb, (int(round(rxy[0])), int(round(rxy[1]))))
            if not hidden(t):
                if hist and hist[-1][2] > 2.2 and not stopped:            # 金の残像
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist) > j:
                            gim, gxy, _ = hist[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, GOLD[2], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = im
                lit = (SPEAR_FORM <= t < SPEAR_FORM + 0.08) or (WAVE - 0.11 <= t < WAVE + 0.1) or \
                      (BLINK[0] - 0.12 <= t < BLINK[0] and (n_out // 2) % 2 == 0) or \
                      (SKY_CALL <= t < SKY_HIT + 0.1 and (n_out // 3) % 4 == 0) or \
                      (RISE[0] <= t < DESC[1] and (n_out // 3) % 4 == 0) or \
                      (18.2 <= t < 18.7 and (n_out // 3) % 3 == 0) or (CLASH[0] <= t < BOOM and (n_out // 2) % 3 == 0)
                if lit:
                    body = Image.blend(im, silhouette(im, (255, 240, 190, 255)), 0.6)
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
            if new_hit is not None and new_hit[2] >= 2 and not invert:
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (255, 240, 200, 255)), 0.5)
            if invert:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            if 0.35 <= t < 2.4:                                            # 任務の表示（左上）
                u = min(1.0, (t - 0.35) / 0.25)
                ox = int(-card.width + (card.width + 50) * (1 - (1 - u) ** 3))
                cd = card
                if t >= 2.15:
                    cd = card.copy()
                    cd.putalpha(Image.fromarray((np.asarray(card.getchannel("A")) * (1 - (t - 2.15) / 0.25)).astype(np.uint8)))
                frame.alpha_composite(cd, (ox, 50))
            cur = [x_ for x_ in titles if x_[0] <= t]                     # 技名は最新の 1 つだけ
            if cur:
                t0, tt, hold = cur[-1]
                if t < t0 + (hold + 30) / FPS:
                    tt.draw(frame, int(round((t - t0) * FPS)), hold, side=-1, y=150, margin=40)
            cur = [x_ for x_ in rtitles if x_[0] <= t]
            if cur:
                t0, tt, hold = cur[-1]
                if t < t0 + (hold + 30) / FPS:
                    tt.draw(frame, int(round((t - t0) * FPS)), hold, side=1, y=150, margin=40)
            P0, P1 = 13.80, 15.10                                          # 幹部の名前（右下）
            if P0 <= t < P1:
                u = min(1.0, (t - P0) / 0.22)
                al = 1 - max(0.0, (t - (P1 - 0.2)) / 0.2)
                ox = int(OUT_W - (plate.width + 40) * (1 - (1 - u) ** 3))
                pl = plate
                if al < 1:
                    pl = plate.copy()
                    pl.putalpha(Image.fromarray((np.asarray(plate.getchannel("A")) * al).astype(np.uint8)))
                frame.alpha_composite(pl, (ox, OUT_H - plate.height - 40))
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
        track.append((f_src, {"n": hip[0], "r": rhip[0], **{c: G[c]["hip"][0] for c in G}}, cx_, vw))
        for c in flash:
            flash[c] = max(0, flash[c] - 1)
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
    add(0.3, "r.rain", "c", 0.25, 2.2)
    add(1.40, "c.jump", "g1", 0.6)
    add(1.62, "c.land", "g1", 1.0)
    add(1.72, "c.land", "g2", 1.0)
    add(1.40, "k.dash", "g3", 0.6)
    add(1.30, "k.dash", "g4", 0.6)
    add(SPEAR_FORM - 0.12, "r.laser.fire", "n", 0.8)
    add(SPEAR_FORM, "k.barrier.up", "n", 0.8)
    add(SPEAR_FORM + 0.02, "hit.light", "n", 0.8)
    for g in ("g1", "g2", "g3", "g4"):
        add(2.88, "k.dash", g, 0.5)
    add(2.96, "c.swing", "g1", 0.7)
    add(2.98, "c.swing", "g3", 0.7)
    add(WAVE - 0.11, "r.laser.charge", "n", 0.7, WAVE)
    add(WAVE, "r.ring.open", "n", 1.2)
    add(WAVE, "r.laser.impact", "n", 1.3)
    add(WAVE, "k.beam.fire", "n", 0.6)
    add(4.42, "k.dash", "g2", 0.6)
    add(4.40, "k.dash", "g3", 0.6)
    add(SWEEP - 0.06, "k.slash.swing", "n", 1.2)
    add(4.96, "k.dash", "g1", 0.6)
    add(5.06, "c.jump", "g1", 0.7)
    add(4.98, "k.dash", "g4", 0.6)
    add(BLINK[0], "r.vanish", "n", 1.0)
    add(BLINK[0], "r.windstep", "n", 1.0)
    add(WHIFF, "c.swing", "g1", 0.9)
    add(WHIFF, "k.guard", "g1", 0.7)
    add(WHIFF + 0.01, "c.crash", "g1", 0.6)
    add(BLINK[1], "r.laser.impact", "n", 0.4)
    add(5.70, "c.jump", "g1", 0.6)
    add(5.86, "c.land", "g1", 0.8)
    add(DASH1[0], "r.windstep", "n", 1.2)
    add(DASH1[0], "k.dash", "n", 0.9)
    add(6.36, "k.dash", "g1", 0.6)
    add(6.62, "c.jump", "g1", 0.7)
    add(SKY_CALL, "r.ult.riser", "n", 0.7)
    add(SKY_CALL, "r.laser.fire", "n", 0.8)
    add(SKY_CALL + 0.1, "r.rain", "c", 0.45, SKY_HIT)
    add(G1_DOWN, "c.crash", "g1", 1.1)
    for g, t_ in (("h1", 7.73), ("h5", 7.78), ("h2", 7.83), ("h6", 7.88)):
        add(t_, "c.jump", g, 0.4)
    for g, t_ in (("h1", 7.95), ("h5", 8.00), ("h2", 8.05), ("h6", 8.10)):
        add(t_, "c.land", g, 0.9)
    add(7.70, "k.dash", "h3", 0.5)
    add(7.80, "k.dash", "h4", 0.5)
    add(8.60, "k.dash", "h5", 0.6)
    add(8.64, "k.dash", "h3", 0.5)
    for t_ in C2:
        add(t_ - 0.04, "c.swing", "n", 0.7)
    add(C2F - 0.05, "k.slash.swing", "n", 1.0)
    add(9.48, "k.dash", "h1", 0.6)
    add(9.52, "k.dash", "h2", 0.6)
    add(JUMP2, "c.jump", "n", 1.0)
    add(JUMP2, "r.windstep", "n", 0.8)
    add(WHIFF2, "c.swing", "h1", 0.9)
    add(WHIFF2, "k.guard", "h1", 0.6)
    add(DIVE2, "r.laser.fire", "n", 0.9)
    add(10.66, "k.dash", "h4", 0.6)
    add(10.70, "k.dash", "h6", 0.6)
    add(RISE[0], "r.laser.fire", "n", 1.1)
    add(RISE[0], "r.windstep", "n", 1.0)
    add(RISE[0] + 0.02, "r.ult.riser", "n", 0.9)
    add(RISE[0] + 0.1, "x.clash.loop", "n", 0.35, DESC[1])
    add(ULT_FORM, "r.ult.charge", "n", 0.9, THROW)
    add(THROW, "r.ult.fire", "n", 1.0)
    add(ULT_LAND, "r.final", "c", 1.1)
    add(ULT_LAND, "r.laser.impact", "c", 1.4)
    add(DESC[0], "r.vanish", "n", 0.8)
    add(DESC[1], "r.laser.impact", "n", 0.8)
    add(SPEAR_BACK, "k.barrier.up", "n", 0.5)
    add(SPEAR_OFF, "r.vanish", "n", 0.6)
    add(SPEAR_OFF, "r.laser.fade", "n", 0.5)
    # 第三波
    add(W3, "s.mukyo.in", "c", 0.5)
    add(W3 + 0.1, "r.rain", "c", 0.2, R_APPEAR[0])
    add(R_APPEAR[0], "r.clone", "r", 0.8)
    add(R_APPEAR[1] - 0.05, "r.appear", "r", 1.0)
    add(13.80, "ui.name", "c", 0.8)
    add(DASH3[0], "r.windstep", "n", 1.1)
    add(DASH3[0], "k.dash", "n", 0.8)
    add(ILLU_HIT, "illusion.pierce", "r", 1.2)
    add(R_REAL, "r.appear", "r", 0.8)
    add(CAGE[0], "r.circle.appear", "n", 0.8)
    add(CAGE[0] + 0.05, "s.col.rumble", "n", 0.5, CAGE[1])
    add(R_CAST1 - 0.1, "s.cast", "r", 0.9)
    add(R_CAST1, "r.clone", "r", 0.7)
    add(CAGE[1], "s.mukyo.out", "n", 0.6)
    add(GARDEN, "s.cast", "r", 0.8)
    add(GARDEN + 0.05, "s.col.rise", "n", 0.7)
    add(DOME3[0], "k.barrier.up", "n", 1.0)
    add(DOME3[0] + 0.1, "k.ult.loop", "n", 0.35, DOME3[1])
    add(17.55, "s.mukyo.in", "r", 0.4)
    add(R_FINAL, "r.ult.riser", "r", 0.9)
    add(R_FINAL + 0.05, "r.ult.charge", "r", 0.9, GB_GO)
    add(18.20, "r.laser.charge", "n", 0.8, 18.70)
    add(GB_GO, "r.ult.fire", "r", 1.0)
    add(18.74, "r.windstep", "n", 1.2)
    add(18.74, "k.dash", "n", 0.9)
    add(CLASH[0], "x.clash.beat", "c", 1.2)
    add(CLASH[0], "x.clash.loop", "c", 0.7, BOOM)
    add(CLASH[0], "k.beam.loop", "c", 0.5, BOOM)
    add(BOOM + 0.05, "r.laser.fade", "c", 0.6)
    add(BOOM + 0.3, "r.rain", "c", 0.25, END - 0.5)
    add(R_VANISH, "r.vanish", "r", 1.0)
    add(R_VANISH, "r.clone", "r", 0.6)
    return C


HIT_SOUNDS = {
    "wave": [("k.wave.hit", 1.3), ("r.laser.impact", 0.9), ("k.barrier.break", 0.6)],
    "sweep": [("k.slash.heavy", 1.3), ("k.barrier.break", 0.5)],
    "thrust": [("k.slash.heavy", 1.1), ("r.laser.impact", 0.7)],
    "sky": [("r.laser.impact", 1.4), ("k.star.shatter", 0.6), ("k.palm.hit", 0.8)],
    "jab": [("k.slash.hit", 0.7)], "thrust2": [("k.slash.heavy", 1.1), ("r.laser.impact", 0.7)],
    "bump": [("k.palm.hit", 0.8)], "dive": [("r.laser.impact", 1.3), ("k.palm.hit", 0.8)],
    "ult": [("k.star.shatter", 0.8), ("k.slash.heavy", 0.9)],
    "illusion": [("k.slash.heavy", 0.9)],
    "bfly": [("k.shard.hit", 0.9), ("hit.crystal", 0.5)],
    "bfly2": [("k.shard.hit", 1.1), ("r.laser.impact", 0.9), ("c.crash", 0.5)],
    "corrode": [("k.barrier.break", 1.2), ("s.col.crack", 0.9)],
    "boom": [("r.final", 1.3), ("k.star.shatter", 1.0), ("r.laser.impact", 1.3), ("c.crash", 0.9)],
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
        _, xs, cam, vw = track[min(i, len(track) - 1)]
        x = xs.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, pan_at(i, who), s, dur)
    for t, kind, tg, fl, stop in HITS:
        i = out_frame(t)
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, i / FPS, pan_at(i, tg[0]) if len(tg) == 1 else 0.0, s)
    last = {}
    for ev in events:
        if len(ev) == 4:
            i, who, kind, _ = ev
            if kind == "step":
                if i - last.get(who, -99) >= 6:
                    mix.play("c.step", i / FPS, pan_at(i, who), 0.3 if who != "n" else 0.35)
                    last[who] = i
            else:
                mix.play("c.land", i / FPS, pan_at(i, who), 0.6)
        elif len(ev) == 5:
            _, i, who, kind, k = ev
            if kind == "crash":
                mix.play("c.crash", i / FPS, pan_at(i, who), min(1.2, 0.5 + 0.3 * k))
            elif kind == "skid":
                mix.play("c.skid", i / FPS, pan_at(i, who), min(1.1, 0.4 + 0.2 * k))
            elif kind == "settle":
                mix.play("c.rubble", i / FPS, pan_at(i, who), 0.5 * k)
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
    build(lambda x: got.__setitem__(x[0], x[1]) if x[0] == int(x[0]) else None, only=want)
    cols = 4
    keys = sorted(got)
    rows = (len(keys) + cols - 1) // cols
    out = Image.new("RGB", (640 * cols, 380 * rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, k in enumerate(keys):
        out.paste(got[k].resize((640, 360)).convert("RGB"), ((i % cols) * 640, (i // cols) * 380 + 20))
        d.text(((i % cols) * 640 + 4, (i // cols) * 380 + 4), f"t={int(k) / FPS:.2f}", fill=(255, 255, 255))
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.8, 1.66, 2.2, 2.4, 2.96, 3.06, 3.3, 4.3, 4.6, 4.66, 4.9, 5.15,
                                                      5.29, 5.45, 5.73, 6.6, 6.81, 7.3, 7.7, 8.2, 8.6, 8.85,
                                                      9.29, 9.6, 9.75, 9.95, 10.07, 10.5, 11.0, 11.4, 11.8, 11.92,
                                                      12.4, 12.6, 13.3, 13.9, 14.21, 14.6, 15.2, 15.46,
                                                      16.3, 16.9, 17.3, 17.52, 17.9, 18.4, 18.7, 19.0, 19.41,
                                                      19.8, 20.6, 21.0, 21.3, 22.4]
        sheet(ts, os.path.join(out, "noa_mission_sheet.png"))
        return
    silent = os.path.join(out, "_noa_mission_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒")
    wav = os.path.join(out, "noa_mission_sfx.wav")
    print("音：", make_audio(track, n, events, wav))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, "noa_mission.mp4")], check=True)
    os.remove(silent)
    subprocess.run([sys.executable, os.path.join(HERE, "vertical.py"), os.path.join(out, "noa_mission.mp4"),
                    os.path.join(out, "noa_mission_vertical.mp4"), "--top", "noa", "--bottom", "revana"], check=True)


if __name__ == "__main__":
    main()
