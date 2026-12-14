# -*- coding: utf-8 -*-
"""白夜ミア ＆ ベリアル 技紹介（全 10 技）— TikTok 用の縦専用版（1080×1920・60fps・効果音つき）。相手は練習用の bot君。

ミアは精霊召喚士。上級悪魔ベリアルを召喚して二人で戦う。ミア＝氣（金）、ベリアル＝闇（紫）の打撃。
素早い連打とコンビネーション：一発ずつ当たりの光・ヒットストップ・相手ののけぞりを入れて、連打の数が数えられるように。

TIKTOK_RULES.md に沿う：縦専用カメラ・冒頭 1 秒に最終奥義の着弾・上の帯に一言・黒からのフェードインなし。

  0.0–1.2    召喚：床に紫と金の陣 → 闇の柱からベリアルが現れて吼える
  1.2        ① 雷迅拳（ミア）：踏み込んで左右 5 連の拳 → 氣を込めた正拳
  2.3        ② 瞬華連脚（ミア）：4 連の蹴り → 上段蹴りで打ち上げる
  3.2        ③ 天墜撃（ミア）：跳んで上から拳で床ごと叩き落とす
  4.4        ④ 冥王砕拳（ベリアル）：闇を込めた大振りの拳で吹き飛ばす
  5.8        ⑤ 黒翼突進（ベリアル）：黒い翼を広げて体当たり
  6.8        ⑥ 魔骸投砕（ベリアル）：つかんで持ち上げ、背後の床へ叩きつける
  7.8        ⑦ 双影連破（連携）：左右から交互の連打 → 二人同時の一撃で真上へ
  8.6        ⑧ 轟魔天衝（連携）：ミアの蹴り上げ → ベリアルの闇の昇拳で空の彼方へ
  9.6        ⑨ 魔神共鳴（超必殺）：カットイン → 金と紫の氣が共鳴し、より合わさった光線
  11.05      ⑩ 終焉ノ双王（最終奥義）：カットイン → 背後に巨大な魔神の影 → 二人同時の一撃で大爆発、舞台の端まで
  12.4–      決め：ミアが笑い、ベリアルは闇の煙になって陣へ還る

  python3 mia_showcase.py           → out/mia_showcase.mp4
  python3 mia_showcase.py --sheet   → out/mia_showcase_sheet.png
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import belial
import bot
import fx5
import mia
import speedfx
import stage
import ui_kit
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, bloom, compose_stage, silhouette, SHAKE
from fight3 import G, STANCE, WINDUP, CHARGE_UP, CAST2, PALM, PALM2, CROUCH, DASH, KICK, CHAMBER, JUMP, AIR_THROW, W
from fight4 import UPSLASH
from fight5 import ksample, draw_char, LEGS, CX, fr
from fxconf import FX
from knockfx import KnockFX, Puffs, Rocks, Crater, DUST
from legs import LegSolver
from noa_fx import city_stage, Bolt, Crackle, sparks
from mia_fx import KI, DARK, burst, smoke, Streak, Arc, Circle, Wings, Beam, GiantDemon, BackRing, ImpactSpark
from mia_title import DuoTitle
from shizuku_showcase import knock_path
from cutin import CutIn, N as CUT_N

HERE = os.path.dirname(os.path.abspath(__file__))
END = 14.2
BS = belial.SCALE
KCOL = [KI[0], KI[1], KI[2], KI[3]]
DCOL = [DARK[0], DARK[0], DARK[1], DARK[2]]

OW, OH = 1080, 1920
VW_, VH_ = 1080, 1350
VTOP = 300
HOOK = ("ドット絵オリジナルキャラ", "召喚士と悪魔、二人で全10技")
COLD = (11.58, 12.30)                          # 冒頭に見せる場面（最終奥義の着弾）

# ---- 時刻
BEL_IN = 0.70                                  # ベリアルが闇の柱から現れる
JABS = [1.50, 1.58, 1.66, 1.74, 1.82]
STRAIGHT = 2.00
KICKS = [2.45, 2.55, 2.65, 2.75]
LAUNCH = 2.92
JUMP3, DIVE3, IMPACT3 = 3.22, 3.56, 3.70
DASH4, PUNCH4 = (4.45, 4.70), 4.95
RAM5 = (5.95, 6.15)
GRAB6, SLAM6 = 7.00, 7.42
TURN = (7.28, 9.62)                             # ベリアルが左を向いている間
DUO = [8.02, 8.10, 8.18, 8.26, 8.34, 8.42]      # 偶数番＝ミア、奇数番＝ベリアル
DUO_F = 8.56
KICKUP8, UPPER8 = 8.92, 9.20
CUT1 = 9.62
RESO = (9.90, 10.42)
BOT_FALL = 10.36
BEAM = (10.46, 10.98)
BEAM_HITS = [10.52, 10.64, 10.76]
BEAM_F = 10.88
CUT2 = 11.05
DEMON = (11.12, 12.50)
STRIKE10 = 11.82
GONE = 13.30                                    # ベリアルが還る

# ---- ミアのポーズ
M_REST = W(STANCE, lean=-3, hip=(0, -28.0), f_foot=(-3, G), b_foot=(3, G), f_up=96, f_low=104, b_up=86, b_low=96)
M_SUMMON = W(CAST2, face="glow")
M_KAMAE = W(STANCE, face="normal")
M_LOW = W(CROUCH, f_up=150, f_low=215, face="glow")
M_DASH = W(DASH, f_up=150, f_low=200, face="glow")
M_JAB = W(PALM, face="shout")
M_JAB2 = W(PALM2, face="shout")
M_REC = W(STANCE, lean=10, hip=(-2, -25.0), f_foot=(-12, G), b_foot=(7, G), face="glow")
M_STRAIGHT = W(PALM, lean=24, hip=(-5, -24.0), f_foot=(-14, G), b_foot=(8, G), face="shout")
M_KICK = W(KICK)
M_KICK_HI = W(KICK, f_thigh=238, f_shin=236, lean=-28, hip=(2, -28.5))
M_CHAMBER = W(CHAMBER, face="glow")
M_JUMP = W(JUMP, face="glow")
M_DIVE = W(AIR_THROW, f_up=110, f_low=112, lean=24, face="shout")
M_SMASH = W(CROUCH, lean=26, f_up=100, f_low=100, face="shout")
M_SMILE = W(M_REST, face="smile", f_up=150, f_low=230)

# ---- ベリアルのポーズ
B_REST = W(STANCE, lean=6, hip=(0, -26.0), f_up=120, f_low=150, b_up=100, b_low=130)
B_RISE = W(CROUCH, face="glow")
B_ROAR = W(STANCE, lean=-10, f_up=200, f_low=210, b_up=160, b_low=170, face="shout")
B_DASH = W(DASH, face="glow", f_up=150, f_low=160)
B_WIND = W(WINDUP, face="glow", lean=-8)
B_PUNCH = W(PALM, lean=22, hip=(-5, -24.0), f_foot=(-14, G), b_foot=(8, G), face="shout")
B_PUNCH2 = W(PALM2, face="shout")
B_RAM = W(DASH, lean=34, f_up=160, f_low=165, b_up=150, b_low=160, face="shout")
B_GRAB = W(PALM, f_up=170, f_low=175, b_up=165, b_low=172, face="glow")
B_LIFT = W(CHARGE_UP, lean=-14, face="shout")
B_SLAM = W(CROUCH, lean=30, f_up=115, f_low=118, b_up=110, b_low=114, face="shout")
B_UPPER = W(UPSLASH, face="shout")
B_JUMP = W(JUMP, face="glow")
B_LOW = W(CROUCH, face="glow")

TIER = {"雷迅拳": 3, "瞬華連脚": 3, "黒翼突進": 3}          # 技名の大きさ：通常技は小さく、強攻撃・連携は大きく

HITS = [(t, "jab", 1, 2) for t in JABS] + [(STRAIGHT, "straight", 2, 6)] + \
       [(t, "kick", 1, 2) for t in KICKS] + [(LAUNCH, "kick2", 2, 5), (IMPACT3, "smash", 2, 7),
                                              (PUNCH4, "dpunch", 3, 9), (RAM5[1], "ram", 2, 6), (SLAM6, "slam", 2, 8)] + \
       [(t, "jab" if k % 2 == 0 else "djab", 1, 2) for k, t in enumerate(DUO)] + [(DUO_F, "duo", 2, 6),
                                                                                (KICKUP8, "kick", 1, 3), (UPPER8, "upper", 2, 7)] + \
       [(t, "beam", 1, 2) for t in BEAM_HITS] + [(BEAM_F, "beam2", 2, 5), (STRIKE10, "final", 3, 12)]
TITLES = [(1.20, "雷迅拳", "氣", "mia", -1, 40), (2.28, "瞬華連脚", "氣", "mia", -1, 40), (3.18, "天墜撃", "氣", "mia", -1, 40),
          (4.38, "冥王砕拳", "闇", "belial", -1, 46), (5.78, "黒翼突進", "闇", "belial", -1, 40),
          (6.78, "魔骸投砕", "闇", "belial", -1, 40), (7.78, "双影連破", "連携", "duo", -1, 40), (8.66, "轟魔天衝", "連携", "duo", -1, 40)]


def m_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    X = -56
    add(0.00, M_REST, (X, 0))
    add(0.12, M_SUMMON, (X, 0), ease="out")                     # 召喚
    add(0.95, M_SUMMON, (X, 0))
    add(1.12, M_KAMAE, (X, 0), ease="out")
    add(1.28, M_LOW, (X, 0), ease="out")                        # ① 雷迅拳
    add(1.36, M_DASH, (X + 4, 0), ease="in")
    add(1.46, M_REC, (-12, 0), ease="out2")
    for j, tj in enumerate(JABS):
        add(tj - 0.035, M_REC, (-12 + j * 0.6, 0), ease="out")
        add(tj, M_JAB if j % 2 == 0 else M_JAB2, (-11 + j * 0.6, 0), ease="out2")
    add(STRAIGHT - 0.08, M_LOW, (-10, 0), ease="out")
    add(STRAIGHT, M_STRAIGHT, (-6, 0), ease="out2")
    add(2.18, M_STRAIGHT, (-6, 0))
    add(2.32, M_KAMAE, (2, 0), ease="out")                      # ② 瞬華連脚
    add(KICKS[0] - 0.06, M_CHAMBER, (6, 0), ease="out")
    for j, tk in enumerate(KICKS):
        add(tk, M_KICK if j % 2 == 0 else M_KICK_HI, (6 + j, 0), ease="out2")
        if j < len(KICKS) - 1:
            add(tk + 0.05, M_CHAMBER, (6 + j, 0), ease="out")
    add(LAUNCH - 0.07, M_CHAMBER, (9, 0), ease="out")
    add(LAUNCH, M_KICK_HI, (10, 0), ease="out2")
    add(3.08, M_KICK_HI, (10, 0))
    add(JUMP3 - 0.06, M_LOW, (10, 0), ease="out")               # ③ 天墜撃
    add(JUMP3, M_JUMP, (14, -6), ease="out")
    add(3.48, M_JUMP, (34, -76), rot=-20, ease="out2")
    add(DIVE3, M_DIVE, (38, -72), rot=-10, ease="io")
    add(IMPACT3, M_DIVE, (42, -16), rot=0, ease="in2")
    add(3.82, M_SMASH, (40, 0), ease="out")
    add(4.10, M_SMASH, (40, 0))
    add(4.16, M_JUMP, (36, -8), ease="out")                     # 後ろへ宙返りで戻る
    add(4.32, M_JUMP, (8, -40), rot=180, ease="lin")
    add(4.46, M_LOW, (-20, 0), rot=360, ease="in")
    add(4.4601, M_LOW, (-20, 0), rot=0)
    add(4.70, M_KAMAE, (-22, 0), ease="out")
    add(7.70, M_KAMAE, (-22, 0))
    add(7.78, M_DASH, (-14, 0), ease="in")                      # ⑦ 双影連破
    add(7.96, M_REC, (46, 0), ease="out2")
    for j, tj in enumerate(DUO):
        if j % 2 == 0:
            add(tj - 0.04, M_REC, (46, 0), ease="out")
            add(tj, M_JAB if j % 4 == 0 else M_JAB2, (47, 0), ease="out2")
    add(DUO_F - 0.08, M_LOW, (46, 0), ease="out")
    add(DUO_F, M_STRAIGHT, (50, 0), ease="out2")
    add(8.66, M_LOW, (56, 0), ease="out")                       # ⑧ 轟魔天衝：跳んで蹴り上げる
    add(8.72, M_JUMP, (58, -10), ease="out")
    add(KICKUP8, M_KICK_HI, (62, -50), rot=-30, ease="out2")
    add(9.02, M_KICK_HI, (62, -52), rot=-30)
    add(9.22, M_JUMP, (56, -10), rot=0, ease="in")
    add(9.30, M_LOW, (54, 0), ease="out")
    add(9.55, M_KAMAE, (54, 0), ease="out")
    add(CUT1 + 0.04, M_DASH, (40, 0), ease="in")               # ⑨ 魔神共鳴：二人並ぶ
    add(9.86, M_LOW, (-6, 0), ease="out2")
    add(RESO[0], W(CHARGE_UP, face="glow"), (-6, 0), ease="out")
    add(RESO[1], W(CHARGE_UP, face="glow"), (-6, 0))
    add(BEAM[0] - 0.02, W(PALM, face="shout"), (-4, 0), ease="out2")
    add(BEAM[1], W(PALM, face="shout"), (-4, 0))
    add(CUT2 + 0.06, M_LOW, (-6, 0), ease="out")               # ⑩ 終焉ノ双王
    add(11.55, W(M_LOW, face="glow"), (-6, 0))
    add(11.62, M_DASH, (0, 0), ease="in")
    add(STRIKE10 - 0.06, M_REC, (58, 0), ease="out2")
    add(STRIKE10, M_STRAIGHT, (62, 0), ease="out2")
    add(12.20, M_STRAIGHT, (62, 0))
    add(12.45, M_KAMAE, (60, 0), ease="out")                    # 決め
    add(12.80, M_SMILE, (60, 0), ease="out")
    add(END + 1, M_SMILE, (60, 0))
    return k


def b_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    X = -86
    add(0.00, B_RISE, (X, 0))
    add(BEL_IN + 0.15, B_RISE, (X, 0))
    add(1.00, B_ROAR, (X, 0), ease="out")                       # 吼える
    add(1.30, B_ROAR, (X, 0))
    add(1.50, B_REST, (X, 0), ease="out")
    add(DASH4[0], B_REST, (X + 6, 0), ease="io")
    add(DASH4[0] + 0.05, B_DASH, (X + 10, 0), ease="in")       # ④ 冥王砕拳
    add(DASH4[1], B_WIND, (24, 0), ease="out2")
    add(PUNCH4 - 0.07, B_WIND, (22, 0))
    add(PUNCH4, B_PUNCH, (28, 0), ease="out2")
    add(5.25, B_PUNCH, (28, 0))
    add(5.55, B_REST, (28, 0), ease="out")
    add(5.88, B_LOW, (26, 0), ease="out")                       # ⑤ 黒翼突進
    add(RAM5[0], B_RAM, (30, 0), ease="in")
    add(RAM5[1], B_RAM, (82, 0), ease="out")
    add(6.40, B_RAM, (88, 0), ease="out")
    add(6.60, B_REST, (88, 0), ease="out")
    add(6.90, B_REST, (92, 0), ease="io")
    add(GRAB6, B_GRAB, (96, 0), ease="out")                     # ⑥ 魔骸投砕
    add(7.08, B_GRAB, (96, 0))
    add(7.24, B_LIFT, (96, 0), ease="out")
    add(TURN[0] - 0.001, B_LIFT, (96, 0))
    add(TURN[0], B_LIFT, (96, 0))                               # 向きを変えて背後へ叩きつける
    add(SLAM6, B_SLAM, (94, 0), ease="in2")
    add(7.70, B_SLAM, (94, 0))
    add(7.90, B_REST, (92, 0), ease="out")                      # ⑦ 双影連破（右から・左向き）
    for j, tj in enumerate(DUO):
        if j % 2 == 1:
            add(tj - 0.04, B_WIND, (92, 0), ease="out")
            add(tj, B_PUNCH if j % 4 == 1 else B_PUNCH2, (90, 0), ease="out2")
    add(DUO_F - 0.08, B_WIND, (92, 0), ease="out")
    add(DUO_F, B_PUNCH, (88, 0), ease="out2")
    add(9.00, B_LOW, (90, 0), ease="out")                       # ⑧ 昇拳
    add(9.06, B_JUMP, (86, -12), ease="out")
    add(UPPER8, B_UPPER, (80, -40), ease="out2")
    add(9.36, B_UPPER, (80, -44))
    add(9.56, B_JUMP, (80, 0), ease="in")
    add(TURN[1] - 0.001, B_LOW, (80, 0), ease="out")
    add(TURN[1], B_LOW, (80, 0))
    add(CUT1 + 0.06, B_DASH, (60, 0), ease="in")
    add(9.86, B_LOW, (-36, 0), ease="out2")
    add(RESO[0], B_ROAR, (-36, 0), ease="out")
    add(RESO[1], B_ROAR, (-36, 0))
    add(BEAM[0] - 0.02, B_PUNCH, (-32, 0), ease="out2")
    add(BEAM[1], B_PUNCH, (-32, 0))
    add(CUT2 + 0.06, B_LOW, (-34, 0), ease="out")
    add(11.55, B_LOW, (-34, 0))
    add(11.62, B_DASH, (-28, 0), ease="in")
    add(STRIKE10 - 0.06, B_WIND, (40, 0), ease="out2")
    add(STRIKE10, B_PUNCH, (46, 0), ease="out2")
    add(12.20, B_PUNCH, (46, 0))
    add(12.50, B_REST, (40, 0), ease="out")
    add(12.90, B_ROAR, (40, 0), ease="out")
    add(END + 1, B_ROAR, (40, 0))
    return k


def bel_right(t):
    return not (TURN[0] <= t < TURN[1])


def bel_visible(t):
    return BEL_IN <= t < GONE + 0.25


# ------------------------------------------------------------------ bot君（区間ごと：時刻, x, y, ポーズ, 回転, 動き方）
BK = [(0.00, 20, 0, "idle", 0, "o"), (1.05, 20, 0, "taunt", 0, "o"), (1.40, 20, 0, "idle", 0, "o"),
      (STRAIGHT, 20, 0, "launch", 0, "o"), (STRAIGHT + 0.14, 28, -8, "launch", 0, "o"), (STRAIGHT + 0.28, 32, 0, "hit", 0, "i"),
      (2.40, 32, 0, "idle", 0, "o"),
      (LAUNCH, 32, 0, "launch", 0, "o"), (3.30, 42, -42, "tumble", 220, "o"), (3.55, 44, -46, "tumble", 330, "o"),
      (IMPACT3, 44, 0, "launch", 360, "i2"), (3.86, 48, -10, "tumble", 380, "o"), (4.02, 50, 0, "down", 0, "i"),
      (4.40, 50, 0, "getup", 0, "o"), (4.60, 50, 0, "guard", 0, "o"),
      (PUNCH4, 50, 0, "launch", 0, "o"), (6.00, 50, 0, "launch", 0, "k"),        # ④ は knock_path（下で上書き）
      (RAM5[1], 98, 0, "launch", 0, "o"), (6.48, 110, -44, "tumble", 300, "o"), (6.80, 112, 0, "down", 0, "i"),
      (GRAB6, 112, 0, "down", 0, "o"), (7.08, 110, -18, "hit2", 0, "o"), (7.24, 98, -58, "hit2", 0, "o"),
      (TURN[0], 98, -60, "hit2", 0, "o"), (SLAM6, 72, 0, "launch", -90, "i2"), (7.58, 70, -10, "tumble", -140, "o"),
      (7.72, 70, 0, "down", 0, "i"), (7.92, 70, 0, "getup", 0, "o"), (8.00, 70, 0, "guard", 0, "o"),
      (DUO_F, 70, 0, "launch", 0, "o"), (8.86, 70, -54, "tumble", 260, "o"), (KICKUP8, 70, -56, "launch", 300, "o"),
      (UPPER8, 72, -58, "launch", 330, "o"), (9.60, 72, -260, "tumble", 900, "o"),
      (10.0, 60, -260, "tumble", 0, "o"), (BOT_FALL, 60, 0, "launch", 0, "i2"), (BEAM[0], 60, 0, "guard", 0, "o"),
      (BEAM_F, 64, 0, "hit", 0, "o"), (BEAM[1] + 0.2, 84, 0, "hit", 0, "o"), (11.4, 84, 0, "guard", 0, "o"),
      (STRIKE10, 84, 0, "launch", 0, "o"), (99, 84, 0, "launch", 0, "o")]


def _ease(u, m):
    if m == "i":
        return u * u
    if m == "i2":
        return u ** 3
    if m == "lin":
        return u
    return 1 - (1 - u) ** 2


def bot_state(t):
    for a, b in zip(BK, BK[1:]):
        if a[0] <= t < b[0]:
            u = _ease((t - a[0]) / (b[0] - a[0]), b[5])
            x, y = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
            rot = a[4] + (b[4] - a[4]) * u
            name = a[3]
            break
    else:
        x, y, rot, name = BK[-1][1], 0, 0, "launch"
    if PUNCH4 <= t < 6.0 and t < RAM5[1]:                         # ④ 吹き飛び（土埃まで）
        u = t - PUNCH4
        dx, y, state = knock_path(u, 46)
        x = 50 + dx
        name = {"fly": "launch", "bounce": "tumble"}.get(state, "down")
        rot = int(360 * (u - 0.29) / 0.23) if state == "bounce" else 0
        if t >= 5.55:
            name = "getup" if t < 5.80 else "guard"
    if t >= STRIKE10:                                              # ⑩ 舞台の端まで
        u = t - STRIKE10
        dx, y, state = knock_path(u, 58, h=30)
        x = 84 + dx
        name = {"fly": "launch", "bounce": "tumble"}.get(state, "down")
        rot = int(360 * (u - 0.29) / 0.23) if state == "bounce" else 0
        if t >= 13.0:
            name = "reboot" if t < 13.6 else "off"
    P = bot.pose(name, t)
    if name in ("launch", "hit", "hit2"):
        P["flip"] = True
    if name == "idle" and (STRAIGHT + 0.3 <= t < 2.4 or 7.72 <= t < 8.0):
        P["face"] = "dizzy"
    return P, x, y, int(rot) % 360 if name != "down" else 0


# ------------------------------------------------------------------ カメラ（縦の切り出し：中心 x・幅）
def cam_target(t, mx, bx, ox):
    if t < 1.2:
        return (mx + ox) / 2 + 6, 112
    if t < 2.3:                                   # 通常戦闘：寄って一発ずつを大きく
        return (mx + bx) / 2, 96
    if t < JUMP3:
        return (mx + bx) / 2, 100
    if t < 4.4:
        return (mx + bx) / 2, 150
    if t < 5.75:
        return (ox + bx) / 2, 150
    if t < 7.75:
        return (ox + bx) / 2, 140
    if t < CUT1:
        return (mx + ox) / 2, 150
    if t < CUT2:
        return (mx + bx) / 2, 170
    if t < STRIKE10:
        return (mx + ox) / 2 + 10, 170
    if t < 12.9:
        return (mx + bx) / 2 + 20, 190
    return (mx + ox) / 2, 120


def tiktok_bands():
    im = Image.new("RGBA", (OW, OH), (10, 8, 16, 255))
    a = ui_kit.dot_label(HOOK[0], 36, (255, 240, 200), bg=(70, 50, 10))
    b = ui_kit.text(HOOK[1], ui_kit.MINCHO, 88, bands=ui_kit.GOLD_SOFT, edge=ui_kit.INK, rim=(120, 70, 200))
    if b.width > OW - 40:
        b = b.resize((OW - 40, int(b.height * (OW - 40) / b.width)), Image.LANCZOS)
    y = (VTOP - a.height - b.height - 14) // 2 + 4
    im.alpha_composite(a, ((OW - a.width) // 2, y))
    im.alpha_composite(b, ((OW - b.width) // 2, y + a.height + 14))
    d = ImageDraw.Draw(im)
    d.rectangle([0, VTOP - 6, OW, VTOP - 1], fill=(240, 196, 60, 255))
    d.rectangle([0, VTOP + VH_, OW, VTOP + VH_ + 5], fill=(150, 90, 230, 255))
    return im


def make_cutin_art():
    """カットインの絵：⑨ はデザイン表の左の 2 人、⑩ は技一覧の上（ミア左・ベリアル右）をつなげたもの"""
    d = os.path.join(HERE, "ref", "cutin")
    os.makedirs(d, exist_ok=True)
    p1, p2 = os.path.join(d, "art_mia_reso.png"), os.path.join(d, "art_mia_final.png")
    a = Image.open(os.path.join(HERE, "ref", "mia_design.png")).convert("RGB")
    a.crop((0, 0, 640, 780)).save(p1)
    b = Image.open(os.path.join(HERE, "ref", "mia_belial_skills.png")).convert("RGB")
    l, r = b.crop((0, 0, 560, 290)), b.crop((1110, 0, 1672, 290))
    c = Image.new("RGB", (l.width + r.width, 290))
    c.paste(l, (0, 0))
    c.paste(r, (l.width, 0))
    c.save(p2)
    return "ref/cutin/art_mia_reso.png", "ref/cutin/art_mia_final.png"


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    mk, bk = m_keys(), b_keys()
    hits = {fr(t): (kind, fl, stop, t) for t, kind, fl, stop in HITS}
    bg = city_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(23)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    ms, bs = LegSolver(LEGS, True), LegSolver(LEGS, True)
    camx, camw = float(CX - 60), 128.0
    prev = {"m": None, "o": None, "b": None}
    hist = {"m": [], "o": []}
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    shocks = []
    live = {}
    track, events = [], []
    titles = [(t0, DuoTitle(nm, at, kind, q=TIER.get(nm, 4)), side, hold) for t0, nm, at, kind, side, hold in TITLES]
    cuts = [(CUT1, VCut("reso")), (CUT2, VCut("final"))]
    cut, cut_left, cut_done = None, 0, set()
    plates = [(0.15, 0.95, ui_kit.name_plate("mia", "白夜ミア", 1, size=104)),
              (0.95, 1.45, ui_kit.name_plate("belial", "ベリアル", 1, size=104))]
    plates = [(a, b, p.resize((int(p.width * 0.9), int(p.height * 0.9)), Image.LANCZOS)) for a, b, p in plates]
    bands = tiktok_bands()
    f_src, stop_left, n_out = 0, 0, 0
    flash = {"m": 0, "o": 0}
    demon = None
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        invert = False
        for tc, c_ in cuts:
            if tc not in cut_done and f_src == fr(tc) and stop_left == 0:
                cut, cut_left = c_, CUT_N
                cut_done.add(tc)
                events.append(("cut", n_out))
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[2] if FX["hitstop"] else 0
            if new_hit[1] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[1])
            if new_hit[1] >= 2:                                      # 強打だけ横に短く揺らす（連打は揺らさない）
                A_ = 1.0 + 1.2 * new_hit[1]
                hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[1])]
            invert = new_hit[1] >= 3
        stopped = stop_left > 0 or cut_left > 0

        # ---- ミア
        p, pos, rot, sq = ksample(mk, t)
        rot = (rot + 180) % 360 - 180
        p = ms.step(dict(p), pos, rot, stopped)
        for ev in ms.events:
            events.append((n_out, "m", ev, 0))
        ms.events.clear()
        mvx = 0.0
        if prev["m"] is not None and not stopped:
            mvx = pos[0] - prev["m"]
        prev["m"] = pos[0]
        p["hair"] = 1.0 + min(6.0, abs(mvx) * 1.5) + 0.8 * math.sin(n_out * 0.07)
        im, xy, mhip, mhand, mchest = draw_char(mia, p, pos, rot, 1 + sq * 0.6, 1 - sq, True, flash["m"] > 0)
        live["m"] = mchest
        if not stopped:
            hist["m"] = (hist["m"] + [(im, xy, abs(mvx))])[-5:]

        # ---- ベリアル（SCALE 倍で描く）
        bp, bpos, brot, bsq = ksample(bk, t)
        bp = bs.step(dict(bp), bpos, brot, stopped)
        for ev in bs.events:
            if bel_visible(t):
                events.append((n_out, "o", ev, 0))
        bs.events.clear()
        bvx = 0.0
        if prev["o"] is not None and not stopped:
            bvx = bpos[0] - prev["o"]
        prev["o"] = bpos[0]
        bp["cape"] = min(8.0, abs(bvx) * 2.0) + 0.6 * math.sin(n_out * 0.08)
        bright = bel_right(t)
        oim, oxy, ohip, ohand, ochest = draw_char(belial, bp, bpos, brot, BS * (1 + bsq * 0.6), BS * (1 - bsq), bright,
                                                  flash["o"] > 0)
        sc = lambda q: (ohip[0] + (q[0] - ohip[0]) * BS, ohip[1] + (q[1] - ohip[1]) * BS)
        ohand, ochest = sc(ohand), sc(ochest)
        bd = 1 if bright else -1
        live["o"] = ochest
        if not stopped:
            hist["o"] = (hist["o"] + [(oim, oxy, abs(bvx))])[-5:]

        # ---- bot君
        bP, bxr, by, brr = bot_state(t)
        bx = CX + bxr
        bhip = (bx, GROUND + by - 12)
        bvx_ = bvy_ = 0.0
        if prev["b"] is not None and not stopped:
            bvx_, bvy_ = bhip[0] - prev["b"][0], bhip[1] - prev["b"][1]
        prev["b"] = bhip
        live["bot"] = (bx, GROUND + by - 22)
        live["botv"] = (bvx_, bvy_)
        bc = live["bot"]
        for th, kind, fl, stop in HITS:
            if 0 <= t - th < 3 / FPS:
                bP["flash"] = True

        # ---- 当たり
        if new_hit:
            kind, fl, stop, th = new_hit
            dark = kind in ("djab", "dpunch", "ram", "slam", "upper")
            who = "o" if dark else "m"
            if kind in ("duo", "final", "beam", "beam2"):
                who = "both"
            src = mhand if who == "m" else ohand
            side = 1 if (src[0] < bc[0]) else -1
            hp_ = (bc[0] - side * 5, bc[1] - 2)
            big = fl >= 2
            cols = DARK if dark else KI
            ang = {"kick2": -0.7, "upper": -1.1, "duo": -1.0, "smash": 0.9, "slam": 0.9, "final": -0.25}.get(kind, 0.0)
            fx.add(ImpactSpark(rng, hp_[0], hp_[1], side, min(3, fl + (1 if kind in ("dpunch", "smash", "slam") else 0)),
                               cols, ang))
            if who == "both":
                fx.add(ImpactSpark(rng, hp_[0], hp_[1] - 3, side, fl, DARK, ang + 0.3))
            if big:                                               # 強打：向こう側へ飛ぶ破片（キャラの色）と背面の輪
                fx.add(burst(rng, *hp_, 14 + 10 * fl, 3.8, [cols[1], cols[2], (150, 140, 164), (110, 102, 128)],
                             (12, 26), dir=(0.0 if side > 0 else math.pi) + ang * side, spread=0.7, grav=0.14,
                             size=(1, 3)))
                fx.add(BackRing(hp_[0], hp_[1], 10 + 8 * fl, cols[1], 8 + 2 * fl, sq=1.0))
            if dark:
                fx.add(smoke(rng, hp_[0], hp_[1], 10 if big else 4, r=6, front=True))
                fx.add(Bolt(hp_, (hp_[0] + side * 30, hp_[1] + rng.uniform(-14, 14)), life=6, w=1, seed=f_src, branches=2,
                            jit=3, col=DCOL))
            if fl >= 3:
                shocks.append([hp_[0], hp_[1], 0, 0.6 + 0.2 * fl, cols[1]])
            if big:
                shake_left, shake_amp = 8 + 5 * fl, 1.0 + 0.7 * fl
            else:
                shake_left, shake_amp = max(shake_left, 2), max(shake_amp, 0.5)
            if kind in ("dpunch", "final"):
                kfx.launch("b", lambda: (live["bot"][0], live["bot"][1] + 4, *live["botv"]))
            if kind == "final":
                for r_, l_, c_ in ((60, 20, KI[0]), (110, 26, KI[1]), (160, 32, DARK[1])):
                    fx.add(BackRing(hp_[0], hp_[1], r_, c_, l_, sq=0.7))
                fx.add(burst(rng, *hp_, 160, 6.0, [KI[0], KI[1], DARK[1], DARK[0]], (18, 44), spread=math.pi))
                quake(fx, rng, bc[0], 2.6, d=1)
                kick_dust(fx, rng, mhip[0], 1, 1.4)
                kick_dust(fx, rng, ohip[0], 1, 1.6)
                fx.add(vb.Levitate(bc[0], rng, n=14, spread=60, life=80))
                fx.add(smoke(rng, bc[0] + 20, GROUND - 10, 20, r=18, up=0.9, front=False))
                shake_left, shake_amp = 36, 4.0
                if demon is not None:
                    demon.life = min(demon.life, demon.t + 10)

        if not stopped:
            for kind, k in kfx.step("b", bhip, (bxr, by), bvx_, bvy_, PUNCH4 + 0.52 <= t < PUNCH4 + 1.0 or
                                    STRIKE10 + 0.52 <= t < STRIKE10 + 1.0, False):
                events.append(("kfx", n_out, "b", kind, k))
                if kind == "crash":
                    shake_left, shake_amp = max(shake_left, int(10 + 6 * k)), max(shake_amp, 1.2 + 1.0 * k)
                elif kind == "settle":
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1.0 * k)
            # ==== 召喚
            xb0 = CX - 86
            if f_src == fr(0.12):
                fx.add(Circle(xb0, 36, fr(1.6), grow=14))
                fx.add(fx5.Ring(mhand[0], mhand[1], 14, KI[1], 12, sq=1.0))
            if 0.15 <= t < BEL_IN and f_src % 2 == 0:
                fx.add(smoke(rng, xb0 + rng.uniform(-14, 14), GROUND - 2, 2, r=4, up=1.2, life=(20, 36)))
            if 0.3 <= t < BEL_IN and f_src % 5 == 0:
                xx = xb0 + rng.uniform(-24, 24)
                fx.add(Bolt((xx, GROUND), (xx + rng.uniform(-6, 6), GROUND - rng.uniform(20, 50)), life=5, w=1, seed=f_src,
                            branches=1, jit=3, col=DCOL))
            if f_src == fr(BEL_IN):
                for j in range(5):
                    fx.add(Bolt((xb0 + (j - 2) * 6, GROUND), (xb0 + (j - 2) * 3 + rng.uniform(-6, 6), -20), life=12, w=2,
                                seed=40 + j, branches=3, jit=4, col=DCOL))
                fx.add(smoke(rng, xb0, GROUND - 20, 50, r=18, up=1.0, front=True))
                fx.add(fx5.Ring(xb0, GROUND, 50, DARK[1], 18, sq=0.25))
                quake(fx, rng, xb0, 1.3)
                fx.add(burst(rng, xb0, GROUND - 30, 50, 3.4, [DARK[0], DARK[1], DARK[2], (255, 170, 60)], (14, 30)))
                shake_left, shake_amp = 16, 2.4
            if f_src == fr(1.00):                                          # 咆哮
                shocks.append([ochest[0], ochest[1] - 8, 0, 0.7, DARK[1]])
                shake_left, shake_amp = 14, 2.0
            # ==== ミアの拳・蹴りの軌跡（連打の一発ずつ）
            for j, tj in enumerate(JABS + [x for i_, x in enumerate(DUO) if i_ % 2 == 0]):
                if f_src == fr(tj) - 1:
                    fx.add(Streak(mhand[0] + 3, mhand[1], 1, 18, 6, 2, KCOL))
            if f_src == fr(STRAIGHT) - 1 or f_src == fr(DUO_F) - 1:
                fx.add(Streak(mhand[0] + 4, mhand[1], 1, 30, 10, 3, KCOL))
                fx.add(fx5.Ring(mhand[0] + 8, mhand[1], 14, KI[0], 8, sq=0.5))
            if f_src == fr(1.36):
                fx.add(burst(rng, mhip[0], GROUND - 2, 18, 2.4, KI, (8, 16), dir=-math.pi / 2 - 0.6, spread=0.5))
            for j, tk in enumerate(KICKS + [LAUNCH]):
                if f_src == fr(tk) - 2:
                    hi = j % 2 == 1 or tk == LAUNCH
                    fx.add(Arc(mhip[0] + 2, mhip[1] - (10 if hi else 2), 18 if tk != LAUNCH else 24,
                               110 if hi else 150, -70 if hi else 10, 8 if tk != LAUNCH else 12, 3 if tk != LAUNCH else 5, KCOL,
                               sq=0.8))
            # ==== 天墜撃
            if f_src == fr(JUMP3):
                fx.add(fx5.Ring(mhip[0], GROUND, 24, KI[1], 12, sq=0.25))
                fx.add(burst(rng, mhip[0], GROUND - 2, 20, 2.6, KI, (8, 16), dir=-math.pi / 2, spread=0.9))
            if DIVE3 <= t < IMPACT3 and f_src % 1 == 0:
                fx.add(fx5.Particles([(mhand[0] + rng.uniform(-3, 3), mhand[1] - rng.uniform(0, 10), 0, -0.3, 8,
                                       KI[int(rng.integers(0, 3))], 1)], drag=0.9))
            if f_src == fr(IMPACT3):
                x_ = bc[0]
                quake(fx, rng, x_, 1.8)
                fx.add(vb.Levitate(x_, rng, n=10, spread=34, life=60))
                for r_, l_ in ((40, 16), (80, 22)):
                    fx.add(fx5.Ring(x_, GROUND, r_, KI[1], l_, sq=0.25))
                fx.add(burst(rng, x_, GROUND - 4, 70, 4.6, [(150, 140, 160), (110, 104, 120), KI[1], KI[0]], (14, 32),
                             dir=-math.pi / 2, spread=1.4, front=True))
            # ==== 冥王砕拳
            if f_src == fr(DASH4[0]):
                fx.add(smoke(rng, ohip[0], GROUND - 4, 14, r=8))
            if fr(DASH4[1]) <= f_src < fr(PUNCH4) and f_src % 2 == 0:       # 拳に闇が集まる
                a_ = rng.uniform(0, math.tau)
                fx.add(fx5.Particles([(ohand[0] + math.cos(a_) * 14, ohand[1] + math.sin(a_) * 14, -math.cos(a_) * 1.2,
                                       -math.sin(a_) * 1.2, 10, DARK[int(rng.integers(0, 3))], 1)], drag=1.0))
                fx.add(Crackle(lambda: ohand_live[0], 4, r=6, n=1, seed=f_src, h=8))
            if f_src == fr(PUNCH4) - 1:
                fx.add(Streak(ohand[0] + 4, ohand[1], 1, 40, 12, 4, [DARK[0], DARK[1], DARK[2]]))
            if f_src == fr(PUNCH4):
                fx.add(smoke(rng, bc[0], bc[1], 30, r=14, up=0.8, front=True))
            # ==== 黒翼突進
            if f_src == fr(5.90):
                fx.add(Wings(lambda: (ochest[0] - bd * 4, ochest[1] - 2, bd), fr(6.55 - 5.90), size=30))
            if RAM5[0] <= t < RAM5[1] + 0.1 and f_src % 2 == 0:
                fx.add(smoke(rng, ohip[0] - bd * 10, ohip[1] - 10, 4, r=8, up=0.2, life=(16, 26), front=False))
            # ==== 床の割れ・土埃（踏み込み・着地・叩きつけ）
            for tq, xq, kq in ((4.02, None, 0.8), (6.80, None, 1.0), (7.72, None, 0.7), (BOT_FALL, None, 1.4),
                               (UPPER8, "o", 1.5), (9.56, "o", 0.7), (PUNCH4, "o", 0.9), (IMPACT3 + 0.12, "m", 0.6)):
                if f_src == fr(tq):
                    quake(fx, rng, bc[0] if xq is None else (ohip[0] if xq == "o" else mhip[0]), kq)
            for tq, who_, d_, kq in ((1.36, "m", 1, 1.0), (DASH4[0] + 0.05, "o", 1, 1.4), (RAM5[0], "o", 1, 1.6),
                                     (4.46, "m", -1, 1.0), (7.78, "m", 1, 1.0), (CUT1 + 0.06, "o", -1, 1.3),
                                     (9.30, "m", 1, 0.8), (11.62, "m", 1, 1.4), (11.62, "o", 1, 1.6), (JUMP3, "m", 1, 1.0)):
                if f_src == fr(tq):
                    kick_dust(fx, rng, (mhip if who_ == "m" else ohip)[0], d_, kq)
            if RAM5[0] <= t < RAM5[1] + 0.15 and f_src % 2 == 0:
                fx.add(vb.GroundCrack(ohip[0], rng, grow=4, n=1, reach=8, life=120))
            # ==== 魔骸投砕
            if f_src == fr(SLAM6):
                x_ = bc[0]
                quake(fx, rng, x_, 2.2)
                fx.add(vb.Levitate(x_, rng, n=8, spread=30, life=50))
                fx.add(smoke(rng, x_, GROUND - 6, 30, r=16, up=0.8))
                fx.add(burst(rng, x_, GROUND - 4, 60, 4.2, [(150, 140, 160), (110, 104, 120), DARK[1], DARK[0]], (14, 30),
                             dir=-math.pi / 2, spread=1.4))
                fx.add(fx5.Ring(x_, GROUND, 60, DARK[1], 18, sq=0.25))
            if GRAB6 <= t < SLAM6 and f_src % 4 == 0:
                fx.add(Crackle(lambda: live["bot"], 4, r=8, n=1, seed=f_src, h=10))
            # ==== 双影連破：ベリアルの拳の軌跡
            for j, tj in enumerate(DUO):
                if j % 2 == 1 and f_src == fr(tj) - 1:
                    fx.add(Streak(ohand[0] - 3, ohand[1], -1, 20, 6, 2, [DARK[0], DARK[1], DARK[2]]))
            if f_src == fr(DUO_F) - 1:
                fx.add(Streak(ohand[0] - 4, ohand[1], -1, 30, 10, 3, [DARK[0], DARK[1], DARK[2]]))
            # ==== 轟魔天衝
            if f_src == fr(KICKUP8) - 2:
                fx.add(Arc(mhip[0], mhip[1] - 6, 20, 140, -40, 10, 4, KCOL, sq=1.0))
            if f_src == fr(UPPER8):
                x_ = bc[0]
                for j in range(4):
                    fx.add(Bolt((x_ + (j - 1.5) * 5, GROUND), (x_ + rng.uniform(-8, 8), -30), life=14, w=2, seed=90 + j,
                                branches=2, jit=4, col=DCOL))
                fx.add(smoke(rng, x_, GROUND - 20, 30, r=12, up=1.6))
                fx.add(fx5.Ring(x_, GROUND, 44, DARK[1], 16, sq=0.25))
            if UPPER8 <= t < 9.6 and f_src % 2 == 0:
                fx.add(fx5.Particles([(bc[0] + rng.uniform(-4, 4), bc[1] + 10, 0, 1.0, 14, DARK[int(rng.integers(0, 3))], 1)],
                                     drag=0.96))
            # ==== 魔神共鳴
            if RESO[0] <= t < RESO[1]:
                for who_, q_, cols in (("m", mchest, KI), ("o", ochest, DARK)):
                    if f_src % 2 == 0:
                        a_ = rng.uniform(0, math.tau)
                        r_ = 22 if who_ == "o" else 16
                        fx.add(fx5.Particles([(q_[0] + math.cos(a_) * r_, q_[1] + 6 + math.sin(a_) * r_ * 0.6, -math.cos(a_) * 0.8,
                                               -math.sin(a_) * 0.8 - 0.6, 18, cols[int(rng.integers(0, 3))], 1)], drag=0.98))
                if f_src % 6 == 0:
                    mid = ((mchest[0] + ochest[0]) / 2, (mchest[1] + ochest[1]) / 2)
                    fx.add(Bolt(mchest, ochest, life=4, w=1, seed=f_src, branches=1, jit=3, col=DCOL if f_src % 12 else KCOL))
                    fx.add(fx5.Ring(mid[0], GROUND, 30 + 10 * ((f_src // 6) % 3), KI[1] if f_src % 12 else DARK[1], 10, sq=0.25))
            if f_src == fr(BOT_FALL):
                fx.add(burst(rng, bc[0], GROUND - 2, 30, 2.6, [(150, 140, 160), (110, 104, 120)], (12, 24),
                             dir=-math.pi / 2, spread=1.4))
                shake_left, shake_amp = 10, 1.6
            if f_src == fr(BEAM[0]):
                y_ = (mhand[1] + ohand[1]) / 2
                fx.add(Beam(mhand[0] + 2, y_, bc[0] + 30, fr(BEAM[1] - BEAM[0]), w=8))
            # ==== 終焉ノ双王
            if f_src == fr(DEMON[0]):
                demon = GiantDemon(CX + 10, GROUND - 92, 48, fr(DEMON[1] - DEMON[0]))
                fx.add(demon)
                fx.add(smoke(rng, CX + 10, GROUND - 40, 40, r=40, up=0.6))
            if DEMON[0] <= t < 11.6 and f_src % 3 == 0:
                for q_, cols in ((mchest, KI), (ochest, DARK)):
                    fx.add(Crackle(lambda q_=q_: q_, 3, r=10, n=1, seed=f_src, h=20))
                    a_ = rng.uniform(0, math.tau)
                    fx.add(fx5.Particles([(q_[0] + math.cos(a_) * 14, q_[1] + math.sin(a_) * 10, 0, -0.8, 14,
                                           cols[int(rng.integers(0, 3))], 1)], drag=0.98))
            if f_src == fr(11.62):
                fx.add(burst(rng, mhip[0], GROUND - 2, 24, 2.6, KI, (8, 16), dir=-math.pi / 2 - 0.6, spread=0.5))
                fx.add(smoke(rng, ohip[0], GROUND - 4, 14, r=8))
            if f_src == fr(STRIKE10) - 1:
                fx.add(Streak(mhand[0] + 4, mhand[1], 1, 46, 14, 4, KCOL))
                fx.add(Streak(ohand[0] + 4, ohand[1], 1, 46, 14, 4, [DARK[0], DARK[1], DARK[2]]))
            if fr(STRIKE10 + 0.5) <= f_src < fr(END) and f_src % 4 == 0:      # 爆心から上る煙と氣の粒
                xx = CX + 84 + rng.uniform(-14, 14)
                fx.add(fx5.Particles([(xx, GROUND - 4, rng.uniform(-0.2, 0.2), -rng.uniform(0.4, 0.9), 44,
                                       [KI[1], DARK[1], (90, 80, 110), (90, 80, 110)][int(rng.integers(4))], 1.5)], drag=0.99))
            # ==== 決め：ベリアルが闇になって陣へ還る
            if f_src == fr(GONE - 0.35):
                fx.add(Circle(ohip[0], 30, fr(1.0), grow=10))
            if f_src == fr(GONE):
                fx.add(smoke(rng, ohip[0], ohip[1] - 20, 60, r=16, up=1.2, front=True))
                fx.add(fx5.Ring(ohip[0], GROUND, 30, DARK[1], 14, sq=0.25))
            fx.update()
            vb.step_warps()
        ohand_live[0] = ohand

        # ---- カメラ（縦）
        tx_, tw_ = cam_target(t, mhip[0], bx, ohip[0])
        tx_ += max(-14.0, min(14.0, (mvx + bvx) * 5))          # 突進の向きへ先回り
        camx += (tx_ - camx) * (0.3 if t < 0.2 else 0.12)
        camw += (tw_ - camw) * 0.12
        w_ = camw / (1 + zpunch + (0.04 if stopped else 0.0))
        if not stopped:
            zpunch *= 0.86
        cx_, cy_off = camx, 0.0
        if 3.25 <= t < 3.75:                                              # 天墜撃：上を見上げる
            cy_off -= 40 * math.sin(math.pi * (t - 3.25) / 0.5)
        if UPPER8 <= t < CUT1:
            cy_off -= 50 * min(1.0, (t - UPPER8) / 0.2)
        if hshake is not None:
            hx_, hy_, age_, len_ = hshake
            dec = math.exp(-age_ / (len_ / 2.6))
            ph = math.cos(age_ * math.pi * 0.85)
            cx_ += hx_ * dec * ph
            cy_off += hy_ * dec * ph * 0.6
            hshake[2] += 1
            if hshake[2] >= len_:
                hshake = None
        if shake_left > 0:
            dx, dy = SHAKE[sh_i % len(SHAKE)]
            sh_i += 1
            cx_ += dx * shake_amp * min(1, shake_left / 10)
            cy_off += dy * shake_amp * min(1, shake_left / 10)
            shake_left -= 1
        h_ = min(SH - 1.0, w_ * VH_ / VW_)
        w_ = min(SW - 1.0, h_ * VW_ / VH_)
        x0 = min(max(0.0, cx_ - w_ / 2), SW - w_)
        y1 = min(SH, GROUND + 26 + cy_off)
        y0 = max(0.0, y1 - h_)
        box = (x0, y0, x0 + w_, y0 + h_)

        if only is None or f_src in only:
            fl_ = 0.0
            for tb, s_ in [(BEL_IN, 0.5), (IMPACT3, 0.4), (PUNCH4, 0.5), (SLAM6, 0.4), (UPPER8, 0.5), (STRIKE10, 1.0)]:
                if tb <= t < tb + 0.2:
                    fl_ = max(fl_, s_ * (1 - (t - tb) / 0.2))
            dk = 0.0
            if CUT1 <= t < 12.6:
                dk = min(1.0, (t - CUT1) / 0.3) * (1 - max(0.0, (t - 12.2) / 0.4))
            a = np.asarray(bg).astype(np.float32)
            a[..., :3] = a[..., :3] * 0.8 + np.array([40, 24, 70]) * 0.2
            a[..., :3] *= (1 - 0.5 * dk)
            if fl_ > 0:
                a[..., :3] += (np.array([255, 236, 190]) - a[..., :3]) * (0.45 * fl_)
            bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            bim, (bax, bay) = bot.sprite(bP)
            if brr:
                bim = bim.rotate(-brr, resample=Image.NEAREST, center=(bax, bay - 12))
            st.alpha_composite(bim, (int(round(bx - bax)), int(round(GROUND + by - bay - 2 + bot.lying_offset(bP)))))
            if bel_visible(t):
                if hist["o"] and hist["o"][-1][2] > 2.0 and not stopped:          # 闇の残像
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(hist["o"]) > j:
                            gim, gxy, _ = hist["o"][-1 - j]
                            st.alpha_composite(speedfx.tint(gim, DARK[1], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                body = oim
                if t < BEL_IN + 0.25:
                    body = Image.blend(oim, silhouette(oim, (120, 60, 200, 255)), 1 - (t - BEL_IN) / 0.25)
                elif t >= GONE - 0.1:
                    u_ = min(1.0, (t - GONE + 0.1) / 0.35)
                    body = Image.blend(oim, silhouette(oim, (60, 30, 100, 255)), u_)
                    body.putalpha(Image.fromarray((np.asarray(body.getchannel("A")) * (1 - u_)).astype(np.uint8)))
                elif (RESO[0] <= t < RESO[1] or DEMON[0] <= t < 11.6) and (n_out // 3) % 3 == 0:
                    body = Image.blend(oim, silhouette(oim, (190, 130, 255, 255)), 0.4)
                st.alpha_composite(body, (int(round(oxy[0])), int(round(oxy[1]))))
            if hist["m"] and hist["m"][-1][2] > 2.0 and not stopped:              # 氣の残像
                for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                    if len(hist["m"]) > j:
                        gim, gxy, _ = hist["m"][-1 - j]
                        st.alpha_composite(speedfx.tint(gim, KI[1], 0.7, a_), (int(round(gxy[0])), int(round(gxy[1]))))
            body = im
            if (RESO[0] <= t < RESO[1] or DEMON[0] <= t < 11.6 or 0.12 <= t < 0.9) and (n_out // 3) % 3 == 0:
                body = Image.blend(im, silhouette(im, (255, 236, 150, 255)), 0.4)
            st.alpha_composite(body, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bgf, st)
            st = vb.apply_warps(st)
            frame = st.resize((VW_, VH_), Image.NEAREST, box=box)
            sc_ = VW_ / w_
            for gx, gy, rad, strength in L.glows:
                if strength > 0.04 and rad > 0:
                    frame.alpha_composite(bloom((VW_, VH_), (gx - box[0]) * sc_, (gy - box[1]) * sc_, rad * sc_,
                                                min(0.5, strength * 0.5)))
            for sk_ in shocks:
                ux = sk_[2] / 14
                sx_, sy_ = (sk_[0] - box[0]) * sc_, (sk_[1] - box[1]) * sc_
                rad = 60 + VW_ * 1.1 * (1 - (1 - ux) ** 2.2)
                a_ = int(255 * sk_[3] * (1 - ux) ** 1.4)
                lay = Image.new("RGBA", frame.size)
                w2 = int(8 + 30 * sk_[3] * (1 - ux))
                ImageDraw.Draw(lay).ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62],
                                            outline=tuple(sk_[4]) + (a_ // 2,), width=max(2, w2 // 2))
                frame.alpha_composite(lay)
            if new_hit is not None and new_hit[1] >= 2 and not invert:
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (255, 244, 214, 255)), 0.16)
            if invert:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            for a0, a1, pl in plates:                                       # 名前の板（右下）
                if a0 <= t < a1:
                    u = min(1.0, (t - a0) / 0.18)
                    ox = int(VW_ - (pl.width + 24) * (1 - (1 - u) ** 3))
                    pp = pl
                    if t >= a1 - 0.15:
                        pp = pl.copy()
                        pp.putalpha(Image.fromarray((np.asarray(pl.getchannel("A")) * (1 - (t - a1 + 0.15) / 0.15)).astype(np.uint8)))
                    frame.alpha_composite(pp, (ox, VH_ - pl.height - 30))
            cur = [x_ for x_ in titles if x_[0] <= t]
            if cur:
                t0, tt, side, hold = cur[-1]
                if t < t0 + (hold + 30) / FPS:
                    tt.draw(frame, int(round((t - t0) * FPS)), hold, side=side, y=40, margin=24)
            fade = max(0.0, min(1.0, (t - (END - 0.5)) / 0.5))
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            full = bands.copy()
            full.alpha_composite(frame, (0, VTOP))
            if cut_left > 0:                                        # 必殺技：画面全体を使う縦のカットイン
                full.alpha_composite(cut.frame(CUT_N - cut_left))
            if only is None:
                write(full.convert("RGB").tobytes())
            else:
                write((f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src + (0.5 if stop_left > 0 else 0), full))
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, {"m": mhip[0], "o": ohip[0], "b": bx}, cx_, w_))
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


ohand_live = [(0, 0)]


def _cover(im, w, h, fx_=0.5, fy=0.5):
    """絵を w×h を覆う大きさにして切り抜く（fx_, fy は残す中心）"""
    s_ = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s_ + 0.5), int(im.height * s_ + 0.5)), Image.LANCZOS)
    x = int((im.width - w) * fx_)
    y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


class VCut:
    """縦の画面専用のカットイン（1080×1920 全体に重ねる）。
    reso：超必殺技（1 本の大きな斜めの帯）／final：最終奥義（ミアの帯が左から・ベリアルの帯が右から入る）"""
    SK = 70                                                    # 帯の傾き（上辺と下辺の横ずれ）

    def __init__(self, kind):
        self.kind = kind
        d = Image.open(os.path.join(HERE, "ref", "mia_design.png")).convert("RGB")
        k = Image.open(os.path.join(HERE, "ref", "mia_belial_skills.png")).convert("RGB")
        if kind == "reso":
            self.bands = [(_cover(d.crop((0, 60, 630, 560)), OW + 2 * self.SK, 820, 0.5, 0.4), 360, -1,
                           (240, 196, 60), (150, 90, 230))]
            self.label, self.lab_bg, self.name, self.ty = "超必殺技", (110, 50, 200), "魔神共鳴", 1220
        else:
            self.bands = [(_cover(k.crop((0, 10, 560, 279)), OW + 2 * self.SK, 500, 0.3, 0.5), 320, -1,
                           (240, 196, 60), (255, 240, 180)),
                          (_cover(k.crop((1150, 10, 1672, 260)), OW + 2 * self.SK, 500, 0.6, 0.5), 1060, 1,
                           (150, 90, 230), (220, 190, 255))]
            self.label, self.lab_bg, self.name, self.ty = "最終奥義", (170, 30, 40), "終焉ノ双王", 846
        self.lab = ui_kit.dot_label(self.label, 50, (255, 255, 255), bg=self.lab_bg)
        self.title = ui_kit.text(self.name, ui_kit.MINCHO, 150 if kind == "final" else 140, bands=ui_kit.GOLD_SOFT,
                                 edge=ui_kit.INK, rim=(120, 60, 210))
        if self.title.width > OW - 60:
            self.title = self.title.resize((OW - 60, int(self.title.height * (OW - 60) / self.title.width)), Image.LANCZOS)
        self.masks = {}

    def _mask(self, h):
        if h not in self.masks:
            m = Image.new("L", (OW + 2 * self.SK, h), 0)
            ImageDraw.Draw(m).polygon([(self.SK * 2, 0), (OW + 2 * self.SK, 0), (OW, h), (0, h)], fill=255)
            self.masks[h] = m
        return self.masks[h]

    def frame(self, i):
        N = CUT_N
        out = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
        dim = min(1.0, i / 5) * (1 - max(0.0, (i - (N - 5)) / 5))
        out.alpha_composite(Image.new("RGBA", (OW, OH), (6, 4, 12, int(215 * dim))))
        d = ImageDraw.Draw(out)
        rng = np.random.default_rng(100 + i // 2)
        for _ in range(int(28 * dim)):                          # 流れる速度線（斜め）
            y = rng.uniform(0, OH)
            ln = rng.uniform(200, 700)
            x = rng.uniform(-200, OW)
            c = (240, 196, 60) if rng.random() < 0.5 else (150, 90, 230)
            d.line([(x, y), (x + ln, y - ln * 0.12)], fill=c + (int(90 * dim),), width=int(rng.integers(2, 6)))
        for art, y0, side, edge, light in self.bands:
            h = art.height
            u_in = min(1.0, max(0.0, (i - 2) / 8))
            u_out = max(0.0, (i - (N - 9)) / 8)
            e_in = 1 - (1 - u_in) ** 3
            x = side * (1 - e_in) * (OW + 200) - side * u_out ** 2 * (OW + 200)
            drift = side * -24 * (i / N)                        # 止まっている間もゆっくり流す
            band = art.convert("RGBA")
            band.putalpha(self._mask(h))
            bx = int(-self.SK + x + drift)
            out.alpha_composite(band, (bx, y0))
            for dy, col, w in ((-8, (0, 0, 0), 8), (-4, edge, 6), (2, light, 2)):   # 帯の縁
                d.line([(bx + self.SK * 2, y0 + dy), (bx + OW + 2 * self.SK + 400, y0 + dy)], fill=col + (255,), width=w)
                d.line([(bx - 400, y0 + h - dy), (bx + OW, y0 + h - dy)], fill=col + (255,), width=w)
            if 2 <= i < 7:                                      # 入りの一閃：帯の先頭を走る白い線
                fx_ = bx + (OW + 2 * self.SK if side < 0 else 0)
                d.polygon([(fx_ - side * 6, y0), (fx_ + side * 60, y0 + h // 2), (fx_ - side * 6, y0 + h)],
                          fill=(255, 250, 230, int(230 * (1 - (i - 2) / 5))))
        if i >= 9:                                              # 技名：少し大きく出て、締まって止まる
            u = min(1.0, (i - 9) / 5)
            sc = 1.35 - 0.35 * (1 - (1 - u) ** 3)
            al = min(1.0, (i - 9) / 3) * (1 - max(0.0, (i - (N - 6)) / 6))
            t_ = self.title.resize((int(self.title.width * sc), int(self.title.height * sc)), Image.LANCZOS)
            t_.putalpha(Image.fromarray((np.asarray(t_.getchannel("A")) * al).astype(np.uint8)))
            jx = int(rng.integers(-6, 7)) if 14 <= i < 18 else 0
            out.alpha_composite(t_, ((OW - t_.width) // 2 + jx, self.ty + (self.title.height - t_.height) // 2 + 30))
            lb = self.lab.copy()
            lb.putalpha(Image.fromarray((np.asarray(lb.getchannel("A")) * al).astype(np.uint8)))
            out.alpha_composite(lb, ((OW - lb.width) // 2, self.ty - 18))
        return out


def quake(fx, rng, x, k, d=0):
    """床が割れて土埃が上がる：くぼみ・走るひび・横へ爆ぜる土煙のドーム・立ちのぼる土煙の柱・飛び散る石（k が強さ）"""
    fx.add(Crater(rng, x, 0.8 + 0.6 * k))
    fx.add(vb.GroundCrack(x, rng, grow=10, n=int(6 + 4 * k), reach=40 + 30 * k))
    pts = []
    for _ in range(int(10 + 6 * k)):
        an = rng.uniform(-0.1, 1.2)
        side = (d if (d and rng.random() < 0.65) else (1 if rng.random() < 0.5 else -1))
        v = rng.uniform(1.2, 3.0) * k
        pts.append((x + rng.uniform(-5, 5), GROUND - rng.uniform(1, 5), side * v * math.cos(an), -v * math.sin(an) * 0.35,
                    rng.uniform(1.5, 3), rng.uniform(4, 7) * (0.6 + 0.25 * k)))
    fx.add(Puffs(rng, pts, front=True, life=(28, 54)))
    fx.add(Puffs(rng, [(x + rng.uniform(-10, 10) * k, GROUND - rng.uniform(2, 10), rng.uniform(-0.4, 0.4),
                        -rng.uniform(0.5, 1.2) * k, 2, rng.uniform(6, 10) * (0.5 + 0.4 * k)) for _ in range(int(3 * k))],
                 front=False, life=(40, 70), drag=0.94))
    fx.add(Rocks(rng, [(x + rng.uniform(-8, 8), GROUND - 2, rng.uniform(-2.2, 2.2) * k * 0.8, -rng.uniform(2, 4.5) * k,
                        rng.uniform(1, 2.2)) for _ in range(int(8 + 8 * k))]))
    fx.add(fx5.Ring(x, GROUND, 20 + 16 * k, DUST[3], 14, sq=0.22))


def kick_dust(fx, rng, x, d, k=1.0):
    """踏み込み・着地の土埃（小）"""
    fx.add(Puffs(rng, [(x + rng.uniform(-4, 4), GROUND - rng.uniform(1, 4), -d * rng.uniform(0.6, 1.8) * k,
                        -rng.uniform(0.1, 0.6), rng.uniform(1.5, 2.5), rng.uniform(4, 7) * k) for _ in range(int(6 * k) + 2)],
                 front=False, life=(24, 44)))


class GiantFist(fx5.Effect):
    """冥王砕拳の着弾：闇でできた巨大な拳の影が一瞬重なって砕ける"""

    def __init__(self, x, y, d):
        self.x, self.y, self.d, self.life = x, y, d, 12

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        s = 16 + 10 * u
        al = 220 * (1 - u)
        x, y = self.x - self.d * 6, self.y
        L.front.rounded_rectangle([x - s, y - s * 0.7, x + s * 0.6, y + s * 0.7], radius=int(s * 0.3),
                                  fill=fx5.rgba(DARK[2], al), outline=fx5.rgba(DARK[0], al))
        for k in range(3):
            yy = y - s * 0.45 + k * s * 0.45
            L.front.line([(x + s * 0.1, yy), (x + s * 0.6, yy)], fill=fx5.rgba(DARK[0], al))
        L.glows.append((x, y, s * 1.5, 0.4 * (1 - u)))


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(0.12, "r.circle.appear", "o", 0.9)
    add(0.15, "s.col.rumble", "o", 0.6, BEL_IN)
    add(BEL_IN, "r.final", "o", 0.8)
    add(BEL_IN, "r.laser.impact", "o", 0.9)
    add(1.00, "r.ult.riser", "o", 0.6)
    add(1.00, "s.col.crack", "o", 0.6)
    add(0.20, "ui.name", "c", 0.7)
    add(1.00, "ui.name", "c", 0.7)
    add(1.36, "k.dash", "m", 0.9)
    add(1.36, "r.windstep", "m", 0.8)
    for t_ in JABS + [x for i_, x in enumerate(DUO) if i_ % 2 == 0]:
        add(t_ - 0.03, "c.swing", "m", 0.5)
    for t_ in KICKS + [LAUNCH]:
        add(t_ - 0.03, "c.swing", "m", 0.6)
    add(JUMP3, "c.jump", "m", 1.0)
    add(DIVE3, "k.dash", "m", 0.8)
    add(4.16, "c.jump", "m", 0.6)
    add(4.46, "c.land", "m", 0.8)
    add(DASH4[0], "k.dash", "o", 0.9)
    add(DASH4[1], "r.laser.charge", "o", 0.7, PUNCH4)
    add(PUNCH4 - 0.04, "c.swing_heavy", "o", 1.0)
    add(5.90, "r.windstep", "o", 1.0)
    add(RAM5[0], "k.dash", "o", 1.0)
    add(GRAB6, "k.guard", "o", 0.7)
    add(7.24, "c.swing_heavy", "o", 0.8)
    add(7.78, "k.dash", "m", 0.9)
    for i_, t_ in enumerate(DUO):
        if i_ % 2 == 1:
            add(t_ - 0.03, "c.swing_heavy", "o", 0.5)
    add(8.72, "c.jump", "m", 0.8)
    add(9.06, "c.jump", "o", 0.8)
    add(UPPER8 + 0.05, "r.laser.travel", "b", 0.7)
    add(RESO[0], "r.ult.charge", "c", 0.9, RESO[1])
    add(RESO[0], "x.clash.loop", "c", 0.4, RESO[1])
    add(BOT_FALL, "c.crash", "b", 0.9)
    add(BEAM[0], "k.beam.fire", "c", 1.1)
    add(BEAM[0] + 0.05, "k.beam.loop", "c", 0.6, BEAM[1])
    add(BEAM[1], "k.beam.fade", "c", 0.6)
    add(DEMON[0], "r.ult.riser", "c", 1.0)
    add(DEMON[0] + 0.1, "r.ult.charge", "c", 0.9, 11.6)
    add(11.62, "r.windstep", "c", 1.1)
    add(11.62, "k.dash", "c", 1.0)
    add(STRIKE10 + 0.3, "r.rain", "c", 0.25, END - 0.4)
    add(GONE - 0.35, "r.circle.appear", "o", 0.7)
    add(GONE, "r.vanish", "o", 0.9)
    add(13.0, "hit.light", "b", 0.4)
    add(13.6, "r.laser.fade", "b", 0.6)
    return C


HIT_SOUNDS = {
    "jab": [("k.palm.hit", 0.8)], "djab": [("k.palm.hit", 0.9), ("k.shard.hit", 0.4)],
    "straight": [("k.palm.hit", 1.2), ("k.wave.hit", 0.7)],
    "kick": [("k.kick.hit", 0.9)], "kick2": [("k.kick.hit", 1.2), ("k.wave.hit", 0.6)],
    "smash": [("k.palm.hit", 1.2), ("r.laser.impact", 1.2), ("c.crash", 0.9)],
    "dpunch": [("k.palm.hit", 1.3), ("r.laser.impact", 1.3), ("k.star.shatter", 0.6)],
    "ram": [("k.palm.hit", 1.2), ("c.crash", 0.8)],
    "slam": [("c.crash", 1.3), ("r.laser.impact", 1.1), ("k.palm.hit", 0.8)],
    "duo": [("k.palm.hit", 1.2), ("k.wave.hit", 0.9)],
    "upper": [("k.palm.hit", 1.2), ("r.laser.impact", 1.1)],
    "beam": [("hit.light", 0.6)], "beam2": [("k.wave.hit", 1.1), ("r.laser.impact", 0.9)],
    "final": [("r.final", 1.3), ("k.star.shatter", 1.0), ("r.laser.impact", 1.4), ("c.crash", 0.9)],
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
    for t, kind, fl, stop in HITS:
        i = out_frame(t)
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, i / FPS, pan_at(i, "b"), s)
    last = {}
    for ev in events:
        if len(ev) == 4:
            i, who, kind, _ = ev
            if kind == "step":
                if i - last.get(who, -99) >= 6:
                    mix.play("c.step", i / FPS, pan_at(i, who), 0.3 if who == "m" else 0.45)
                    last[who] = i
            else:
                mix.play("c.land", i / FPS, pan_at(i, who), 0.5 if who == "m" else 0.8)
        elif len(ev) == 5:
            _, i, who, kind, k = ev
            if kind == "crash":
                mix.play("c.crash", i / FPS, pan_at(i, who), min(1.2, 0.5 + 0.3 * k))
            elif kind == "skid":
                mix.play("c.skid", i / FPS, pan_at(i, who), min(1.1, 0.4 + 0.2 * k))
            elif kind == "settle":
                mix.play("c.rubble", i / FPS, pan_at(i, who), 0.5 * k)
        elif len(ev) == 2:
            ic = ev[1]
            mix.play("ui.seam", ic / FPS, 0.0, 1.0)
            mix.play("ui.whoosh", (ic + 2) / FPS, 0.0, 0.9)
            mix.play("ui.name", (ic + 12) / FPS, 0.0, 1.1)
            mix.play("ui.whoosh", (ic + CUT_N - 8) / FPS, 0.0, 0.7)
    return mix.render(wav, n / FPS)


def sheet(times, path):
    want = {fr(t) for t in times}
    got = {}
    build(lambda x: got.__setitem__(x[0], x[1].resize((270, 480))) if x[0] == int(x[0]) else None, only=want)
    cols = 8
    keys = sorted(got)
    rows = (len(keys) + cols - 1) // cols
    out = Image.new("RGB", (270 * cols, 500 * rows), (0, 0, 0))
    d = ImageDraw.Draw(out)
    for i, k in enumerate(keys):
        out.paste(got[k].convert("RGB"), ((i % cols) * 270, (i // cols) * 500 + 20))
        d.text(((i % cols) * 270 + 4, (i // cols) * 500 + 4), f"t={int(k) / FPS:.2f}", fill=(255, 255, 255))
    out.save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.4, 0.75, 1.05, 1.50, 1.66, 2.0, 2.55, 2.92, 3.45, 3.70, 4.30, 4.95,
                                                      5.30, 6.10, 7.15, 7.42, 8.10, 8.18, 8.56, 9.20, 10.1, 10.6, 11.4, 11.82,
                                                      12.3, 12.9, 13.4, 13.9]
        sheet(ts, os.path.join(out, "mia_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_mia_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "17", silent], stdin=subprocess.PIPE)
    n, track, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    wav = os.path.join(out, "mia_showcase_sfx.wav")
    print("音：", make_audio(track, n, events, wav))
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    a, b = first[fr(COLD[0])], first[fr(COLD[1])]
    fc = (f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v1];"
          f"[0:v]trim=start_frame=0,setpts=PTS-STARTPTS[v2];"
          f"[1:a]atrim=start={a / FPS}:end={b / FPS},asetpts=PTS-STARTPTS[a1];"
          f"[1:a]atrim=start=0,asetpts=PTS-STARTPTS[a2];"
          f"[v1][a1][v2][a2]concat=n=2:v=1:a=1[v][a]")
    dst = os.path.join(out, "mia_showcase.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", dst], check=True)
    os.remove(silent)
    print(f"{n + b - a}フレーム = {(n + b - a) / FPS:.2f}秒 → {dst}")


if __name__ == "__main__":
    main()
