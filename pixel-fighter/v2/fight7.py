# -*- coding: utf-8 -*-
"""第7戦：影環ルミナ（えいかん るみな）vs 鳴海 しずく（なるみ しずく）— 二部構成・60fps・横 1920×1080・効果音つき。

  python3 fight7.py 1                 → out/fight7_part1.mp4（第一部：しずく劣勢 → 共鳴の兆し → TO BE CONTINUED）
  python3 fight7.py 2                 → out/fight7_part2.mp4（第二部：共鳴状態で圧倒 → 共鳴崩で決着）
  python3 fight7.py 1 --sheet [時刻…] → out/fight7_part1_sheet.png（確認用のコマ一覧）

左：ルミナ（幻・風の中距離魔道士。魔法陣からの細いレーザー・幻の身代わり）。
右：しずく（音・振動。響刃＝音の刃、音壁＝音の壁、無響＝振動を打ち消す、共鳴崩＝必殺）。勝つのはしずく。

■ 第一部（動きの時計）
  0.0–2.6    VS → FIGHT
  3.0–3.7    ルミナ「魔法陣射撃」2 発 → しずく「音壁」で受ける
  3.9–4.7    ルミナ「連環陣」：3 つの陣を連ねた光線が音壁ごと撃ち抜く
  5.1–5.9    しずく「響刃」→ 当たったルミナは幻。光の欠片になって風に散る
  6.1–7.0    宙に本物。「環状展開」：6 つの陣がしずくを囲み、一斉に撃つ → 右端まで吹き飛ぶ
  8.1–10.4   ルミナの必殺「万環レーザー」：頭上の巨大な陣から光線の雨 → 最後の極太の一撃でしずくは倒れる
  11.4–13.5  しずくが膝で起き上がる。鼓動の波紋が 2 度 → 瞳が白く光り、オーラが漏れる → ルミナが振り向く
  13.5–      画面が止まり「TO BE CONTINUED」（鼓動の波形）
■ 第二部
  0.0–2.2    「第二部 共鳴」
  2.4–3.4    しずくが立ち上がり、共鳴状態へ（イメージカラーのオーラ・浮く髪・白く光る瞳・魔力の脈動）
  3.5–4.5    ルミナの連射 → しずく「無響」：光線が音のない球に触れて色を失い消える（画面も音も一瞬消える）
  4.6–5.6    ルミナが幻の分身 2 体 → しずくの音の探知（波紋）で幻だけが崩れ、本物が浮かび上がる
  5.6–7.6    「響刃・三連」→ ルミナは左端まで吹き飛ぶ
  7.7–8.7    ルミナ「環状展開」→ しずくの「音壁」が光線を跳ね返す
  8.9–       必殺カットイン「共鳴崩」→ 巨大な波紋がルミナを包んで共振 → ひびが走って砕ける → 決着・勝者 しずく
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
import rumina
import shizuku
import speedfx
import stage
import vfx_layer
import vs_intro
import ui_kit
from legs import LegSolver
from cutin import CutIn, N as CUT_N
from phantom_title import PhantomTitle
from sound_title import SoundTitle
import vibe_fx as vb
from motion import Strike
from fxconf import FX
from anim import FPS, GROUND, TOP, MKey, Spring, ease, bloom, compose_stage, SHAKE, OUT_W, OUT_H
from fight3 import (STANCE, WINDUP, CAST, CAST2, CHARGE, CHARGE_UP, GUARD, HIT, SLIDE, CROUCH, BACKSTEP, PALM, PALM2,
                    BLOWN, LIE, W, LIE_Y)
from fight4 import FLOAT, AIR_SHOT, KNEEL, COOL
from fight5 import ksample, draw_char, LEGS, CX, fr

HERE = os.path.dirname(os.path.abspath(__file__))
PART = 2 if "2" in sys.argv[1:2] else 1
CONT = "--cont" in sys.argv          # 一本につなげる（第一部は「つづく」なし、第二部は札なしで 2.2 秒から）
START2 = 2.2
LIMEC = (196, 244, 60)
SKY = (150, 196, 250)
CORAL = (246, 150, 168)
GOLDC = (255, 214, 110)
LIMEP = [(47, 90, 8), (127, 210, 26), (196, 244, 60), (242, 255, 184), (255, 255, 255)]
SOUND = [(70, 96, 170), (150, 196, 250), (214, 232, 255), (255, 255, 255)]

# 共鳴状態の顔（瞳が白く光る）
_n = shizuku.HEADS["normal"].strip("\n").split("\n")
_n[11] = "SLSSLL" + _n[11][6:]
_n[10] = "NNSSNN" + _n[10][6:]
shizuku.HEADS["reso"] = "\n" + "\n".join(_n) + "\n"
shizuku.PAL.setdefault("L", (255, 255, 255))

INTRO_END = vs_intro.N / FPS if PART == 1 else 2.2

# ------------------------------------------------------------------ ポーズ
R_HIT = W(HIT, skid=True)
R_SLIDE = W(SLIDE, skid=True)
R_SKID = W(CROUCH, lean=22, skid=True)
S_HIT = W(HIT, skid=True)
S_SLIDE = W(SLIDE, skid=True)
S_SKID = W(CROUCH, lean=22, skid=True)
PR = dict(blown=BLOWN, slide=R_SLIDE, skid=R_SKID, stand=STANCE)
PS = dict(blown=BLOWN, slide=S_SLIDE, skid=S_SKID, stand=STANCE)
S_WALL = W(PALM, face="normal")
S_RESO = W(STANCE, face="reso")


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
    add(t0 + 1.12, end or P["stand"], (x0 + d, 0), ease="out")


# ================================================================== 第一部
if PART == 1:
    WALL = (3.08, 4.28)
    LASERS = [(3.20, 3.26), (3.56, 3.62)]                # (撃つ, 音壁に当たる)
    CHAIN = (4.04, 4.22, 4.28)                           # 陣 → 光線 → 撃ち抜く
    BLADES = [(5.42, 5.86, 1.0)]                         # (放つ, 当たる, 大きさ)
    PHANTOM = (5.86, 6.10)                               # 幻が散る → 本物が現れる
    RING = (6.38, 6.86, 6.92)                            # 陣が囲む → 撃つ → 当たる
    ULT = dict(charge=8.15, circle=8.25, rain=(9.06, 9.24, 9.42, 9.60), big=9.84, hit=9.90)
    BEATS = (12.40, 12.95)
    AWAKE_HINT = 13.18
    FREEZE = 13.50
    END_CLOCK = FREEZE
    CALLOUTS = [(3.00, "音術", "音壁", 1, "s"), (3.86, "幻術", "連環陣", -1, "r"), (5.10, "音術", "響刃", 1, "s"),
                (6.18, "幻術", "環状展開", -1, "r"), (8.10, "必殺", "万環レーザー", -1, "r")]
    CUTS = []

    def r_keys():
        k = []
        add = lambda *a, **kw: k.append(MKey(*a, **kw))
        add(0.00, STANCE, (-46, 0))
        add(1.20, W(STANCE, hip=(0, -25.6)), (-46, 0))
        add(2.40, STANCE, (-46, 0))
        add(3.00, STANCE, (-46, 0))
        add(3.08, WINDUP, (-46, 0), ease="out")
        add(3.18, CAST, (-46, 0), ease="in")                    # 魔法陣射撃 1
        add(3.40, W(CAST, lean=4), (-46, 0))
        add(3.46, WINDUP, (-46, 0), ease="out")
        add(3.54, CAST, (-46, 0), ease="in")                    # 2
        add(3.76, STANCE, (-46, 0), ease="out")
        add(3.90, W(WINDUP, b_up=60, b_low=150), (-46, 0), ease="out")
        add(4.02, CAST2, (-48, 0), ease="in")                   # 連環陣
        add(4.62, W(CAST2, lean=10), (-48, 0))
        add(4.85, COOL, (-46, 0), ease="out")
        add(PHANTOM[0], COOL, (-46, 0))                         # ここで幻が散る
        add(PHANTOM[0] + 0.001, FLOAT, (-86, -50))
        add(6.25, W(AIR_SHOT, face="normal", f_up=225, f_low=245, b_up=215, b_low=240), (-86, -52), ease="out")
        add(RING[1] - 0.04, AIR_SHOT, (-86, -50), ease="in")    # 環状展開
        add(7.05, FLOAT, (-82, -40), ease="out")
        add(7.28, CROUCH, (-74, 0), ease="in2")
        add(7.50, COOL, (-72, 0), ease="out")
        add(8.00, COOL, (-44, 0), ease="io")                    # 悠々と歩く
        add(ULT["charge"], W(CHARGE_UP, face="closed"), (-44, 0), ease="out")   # 万環レーザー
        add(8.95, W(CHARGE_UP, face="normal"), (-44, 0))
        add(9.02, CAST2, (-44, 0), ease="in")
        add(9.80, CAST2, (-44, 0))
        add(ULT["big"], W(CAST2, lean=16), (-46, 0), ease="in")
        add(10.30, W(CAST2, lean=8), (-46, 0))
        add(10.60, COOL, (-44, 0), ease="out")
        add(13.10, COOL, (-44, 0))
        add(13.30, W(GUARD, face="shout"), (-46, 0), ease="out")    # 振り向く
        add(20.0, W(GUARD, face="shout"), (-46, 0))
        return k

    def s_keys():
        k = []
        add = lambda *a, **kw: k.append(MKey(*a, **kw))
        add(0.00, STANCE, (46, 0))
        add(1.20, W(STANCE, hip=(0, -25.6)), (46, 0))
        add(2.40, STANCE, (46, 0))
        add(3.00, STANCE, (46, 0))
        add(WALL[0], S_WALL, (46, 0), ease="out")               # 音壁
        add(LASERS[0][1], W(S_WALL, lean=4), (48, 0), ease="out")
        add(3.40, S_WALL, (48, 0))
        add(LASERS[1][1], W(S_WALL, lean=4), (50, 0), ease="out")
        add(4.20, W(S_WALL, face="shout"), (50, 0))
        add(CHAIN[2], W(S_HIT, face="shout"), (52, 0), ease="in")    # 撃ち抜かれる
        add(4.44, S_SLIDE, (80, 0), ease="out2")
        add(4.70, S_SKID, (92, 0), ease="out")
        add(5.00, STANCE, (92, 0), ease="out")
        add(5.22, WINDUP, (92, 0), ease="out")                  # 響刃
        add(BLADES[0][0], PALM, (90, 0), ease="in")
        add(5.70, STANCE, (92, 0), ease="out")
        add(5.95, W(STANCE, face="shout"), (92, 0))             # 幻だった
        add(6.25, W(GUARD, face="shout"), (92, 0), ease="out")
        add(RING[2], W(S_HIT, face="shout"), (94, 0), ease="in")
        knock(add, RING[2], 94, 34, PS, h=20)
        add(8.30, STANCE, (128, 0))
        add(8.60, W(GUARD, face="shout"), (128, 0), ease="out")  # 頭上の陣
        for j, tr in enumerate(ULT["rain"]):
            add(tr, W(S_HIT, face="shout"), (128, 0), ease="in")
            add(tr + 0.10, W(GUARD, lean=-12), (128, 0), ease="out")
        add(ULT["hit"], W(S_HIT, face="shout"), (128, 0), ease="in")
        add(10.06, BLOWN, (122, -26), ease="out2")
        add(10.24, W(BLOWN, lean=-14), (126, -12))
        add(10.36, LIE, (130, LIE_Y), rot=-90, squash=0.25, ease="in2")
        add(10.48, W(LIE, f_up=220, f_low=240), (130, LIE_Y - 5), rot=-92, squash=-0.08, ease="out2")
        add(10.60, LIE, (130, LIE_Y), rot=-90, squash=0.1, ease="in2")
        add(10.80, LIE, (130, LIE_Y), rot=-90, ease="out")
        add(11.40, LIE, (130, LIE_Y), rot=-90)
        add(11.95, KNEEL, (128, 0), rot=0, ease="io")           # 膝で起き上がる
        add(12.90, W(KNEEL, lean=24), (128, 0))
        add(AWAKE_HINT, W(KNEEL, lean=12, face="reso"), (128, 0), ease="out")
        add(20.0, W(KNEEL, lean=12, face="reso"), (128, 0))
        return k

    HITS = [(LASERS[0][1], "s", "block", 0, 2, 1), (LASERS[1][1], "s", "block", 0, 2, 1),
            (CHAIN[2], "s", "pierce", 2, 5, 2), (RING[2], "s", "ring", 2, 6, 2)] + \
        [(tr, "s", "rain", 1, 2, 1) for tr in ULT["rain"]] + [(ULT["hit"], "s", "ult", 3, 9, 3)]
    HP0 = {"r": 1.0, "s": 1.0}
    STRIKES = {"r": [Strike(LASERS[0][0], "punch", 0.9, 0.08), Strike(LASERS[1][0], "punch", 0.9, 0.08),
                     Strike(CHAIN[1], "punch", 1.1, 0.10)],
               "s": [Strike(BLADES[0][0], "throw", 1.1, 0.12)]}

# ================================================================== 第二部
else:
    AWAKE = 3.00
    MUKYO = (3.62, 4.55)                                 # 無響の球
    R_SHOTS = [(3.74, 3.88), (3.84, 3.98), (3.94, 4.08)]  # (撃つ, 球に触れて消える)
    SILENCE = (3.90, 4.50)
    CLONE_T = 4.86
    PING = 5.20                                          # 音の探知（波紋）
    PING_V = 9.0                                         # 波紋の速さ（ドット/フレーム）
    BLADES = [(5.72, 6.09, 0.85), (5.88, 6.25, 1.2), (6.04, 6.41, 1.9)]   # 3 発目をいちばん大きく
    RING = (7.92, 8.32, 8.38)                            # 陣が囲む → 撃つ → 跳ね返す
    REFLECT_HIT = 8.60
    CUT_T = 8.92
    COL = dict(start=9.00, crack=9.50, final=10.00)
    END_CLOCK = 13.4
    CALLOUTS = [(AWAKE + 0.05, "覚醒", "共鳴状態", 1, "s"), (3.80, "音術", "無響", 1, "s"),
                (4.70, "幻術", "幻ノ分身", -1, "r"), (5.62, "音術", "響刃・三連", 1, "s"),
                (7.80, "幻術", "環状展開", -1, "r"), (8.05, "音術", "音壁", 1, "s")]
    CUTS = [(CUT_T, "shizuku", "共鳴崩", SKY, 1)]
    CLONES = [(-96, 0.9), (-12, 0.4)]                    # (x, 消える順の係数)

    def r_keys():
        k = []
        add = lambda *a, **kw: k.append(MKey(*a, **kw))
        add(0.00, W(GUARD, face="shout"), (-46, 0))
        add(2.60, W(GUARD, face="shout"), (-46, 0))
        add(AWAKE + 0.05, W(BACKSTEP, face="shout"), (-50, 0), ease="out")    # 気圧される
        add(3.40, STANCE, (-52, 0), ease="out")
        add(3.56, W(WINDUP, b_up=60, b_low=150), (-52, 0), ease="out")
        add(R_SHOTS[0][0], CAST2, (-54, 0), ease="in")          # 連射
        add(R_SHOTS[2][0] + 0.06, W(CAST2, lean=6), (-54, 0))
        add(4.40, CAST2, (-54, 0))
        add(4.62, W(BACKSTEP, face="shout"), (-56, 0), ease="out")   # 消された
        add(CLONE_T, CAST, (-52, 0), ease="out")                # 幻の分身
        add(5.50, CAST, (-52, 0))
        add(5.56, W(GUARD, face="shout"), (-52, 0), ease="out")    # 見破られた
        for j, (_, th, _) in enumerate(BLADES):
            x = -52 - 3 * j
            add(th, W(R_HIT, face="shout"), (x, 0), ease="in")
            if j < 2:
                add(th + 0.10, W(GUARD, lean=-12), (x - 1, 0), ease="out")
        knock(add, BLADES[-1][1], -58, -76, PR, h=26, spin=True)
        add(7.70, W(STANCE, face="shout"), (-134, 0))
        add(RING[0] - 0.08, W(AIR_SHOT, face="shout", f_up=225, f_low=245, b_up=215, b_low=240), (-134, 0), ease="out")
        add(RING[1], CAST2, (-134, 0), ease="in")              # 環状展開
        add(REFLECT_HIT, W(R_HIT, face="shout"), (-134, 0), ease="in")   # 跳ね返された光線
        add(8.80, W(GUARD, face="shout", lean=-14), (-134, 0), ease="out")
        add(COL["start"], W(R_HIT, face="shout"), (-132, -4), ease="out")   # 共鳴崩：波紋に捕まって浮く
        add(COL["final"] - 0.02, W(R_HIT, face="closed", lean=-22), (-128, -10))
        add(COL["final"], W(R_HIT, face="shout"), (-128, -10), ease="in")
        add(COL["final"] + 0.14, BLOWN, (-136, -30), rot=40, ease="out2")
        add(COL["final"] + 0.30, W(BLOWN, lean=-14), (-140, -16), rot=80)
        add(COL["final"] + 0.40, LIE, (-142, LIE_Y), rot=90, squash=0.25, ease="in2")
        add(COL["final"] + 0.52, W(LIE, f_up=220, f_low=240), (-142, LIE_Y - 5), rot=92, squash=-0.08, ease="out2")
        add(COL["final"] + 0.64, LIE, (-142, LIE_Y), rot=90, squash=0.1, ease="in2")
        add(END_CLOCK + 1, LIE, (-142, LIE_Y), rot=90)
        return k

    def s_keys():
        k = []
        add = lambda *a, **kw: k.append(MKey(*a, **kw))
        add(0.00, W(KNEEL, lean=12, face="reso"), (128, 0))
        add(2.30, W(KNEEL, lean=12, face="reso"), (128, 0))
        add(2.70, W(CROUCH, face="reso"), (126, 0), ease="io")   # 立ち上がる
        add(AWAKE - 0.04, W(CHARGE_UP, face="reso"), (124, 0), ease="out")   # 共鳴
        add(3.30, W(CHARGE_UP, face="reso"), (124, 0))
        add(3.50, S_RESO, (122, 0), ease="out")
        add(MUKYO[0], W(PALM, face="reso"), (126, 0), ease="out")   # 無響
        add(4.50, W(PALM, face="reso"), (126, 0))
        add(4.70, S_RESO, (124, 0), ease="out")
        add(PING - 0.12, W(CHARGE, face="reso"), (124, 0), ease="out")   # 音の探知
        add(PING + 0.06, W(CHARGE_UP, face="reso"), (124, 0), ease="in")
        add(5.50, S_RESO, (124, 0), ease="out")
        for j, (tb, _, _) in enumerate(BLADES):                  # 響刃・三連
            add(tb - 0.10, W(WINDUP, face="reso"), (124, 0), ease="out")
            add(tb, W(PALM if j != 1 else PALM2, face="reso"), (120 - 2 * j, 0), ease="in")
        add(6.40, S_RESO, (116, 0), ease="out")
        add(RING[0], W(GUARD, face="reso"), (116, 0), ease="out")
        add(RING[1] - 0.06, W(PALM, face="reso"), (116, 0), ease="out")   # 音壁で跳ね返す
        add(8.70, S_RESO, (116, 0), ease="out")
        add(CUT_T, W(PALM, face="reso"), (112, 0), ease="out")   # 共鳴崩
        add(COL["final"] - 0.10, W(PALM2, face="reso"), (110, 0), ease="out")
        add(COL["final"], W(PALM, face="reso", lean=18), (108, 0), ease="in")
        add(10.60, S_RESO, (110, 0), ease="out")
        add(11.20, W(STANCE, face="closed"), (110, 0), ease="out")
        add(END_CLOCK + 1, W(STANCE, face="closed"), (110, 0))
        return k

    HITS = [(th, "r", "blade" if j < 2 else "blade3", 1 if j < 2 else 2, 3 if j < 2 else 6, 1 if j < 2 else 2)
            for j, (_, th, _) in enumerate(BLADES)] + \
        [(REFLECT_HIT, "r", "reflect", 2, 5, 2), (COL["crack"], "r", "crack", 1, 3, 1), (COL["final"], "r", "final", 3, 11, 3)]
    HP0 = {"r": 1.0, "s": 0.03}
    STRIKES = {"r": [Strike(sh, "punch", 0.9, 0.06) for sh, _ in R_SHOTS],
               "s": [Strike(tb, "throw", 1.1, 0.10) for tb, _, _ in BLADES] + [Strike(COL["final"], "punch", 1.3, 0.10)]}

HP_DMG = {"block": 0.0, "pierce": 0.14, "ring": 0.2, "rain": 0.08, "ult": 0.50, "blade": 0.14, "blade3": 0.2,
          "reflect": 0.18, "crack": 0.08, "final": 1.0}
REACTS = {"r": [], "s": []}
for _t, _w, _k, _fl, _st, _amp in HITS:
    REACTS[_w].append((_t, {"block": 0.3, "rain": 0.4}.get(_k, 0.55 * _amp)))
HUD_ = hud.HUD(dict(name="影環ルミナ", mod=rumina, color=LIMEC, flip=True,       # 顔はイラスト（右向きに裏返す）
                    art=Image.open(os.path.join(HERE, "ref", "rumina_vs.png")), face=(600, 430, 380)),
               dict(name="鳴海 しずく", mod=shizuku, color=SKY,
                    art=Image.open(os.path.join(HERE, "ref", "shizuku_vs_art.png")), face=(535, 320, 300)))


# ================================================================== エフェクト（舞台の解像度で描く）
def lerp_c(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))


class Circle(fx5.Effect):
    """ルミナの魔法陣。kx, ky：横・縦のつぶれ（立てた陣は kx を小さく、寝かせた陣は ky を小さく）"""

    def __init__(self, x, y, r, kx=0.32, ky=1.0, life=40, grow=8, front=True, spin=0.06):
        self.x, self.y, self.r, self.kx, self.ky, self.life, self.grow = x, y, r, kx, ky, life, grow
        self.front, self.spin = front, spin
        self.ended = None

    def end(self):
        if self.ended is None:
            self.ended = self.t

    def update(self):
        self.t += 1
        if (self.ended is not None and self.t - self.ended > 8) or self.t >= self.life:
            self.dead = True

    def P(self, a, r):
        return (self.x + math.cos(a) * r * self.kx, self.y + math.sin(a) * r * self.ky)

    def draw(self, L):
        d = L.front if self.front else L.back
        g = 1 - (1 - min(1.0, self.t / self.grow)) ** 3
        fade = 1.0 if self.ended is None else max(0.0, 1 - (self.t - self.ended) / 8)
        fade *= min(1.0, (self.life - self.t) / 8)
        r = self.r * g
        a = 240 * fade
        rot = self.t * self.spin
        n = 40
        draw_n = int(n * min(1.0, self.t / self.grow))
        for rr, col in ((r, LIMEP[2]), (r * 0.8, LIMEP[3])):
            pts = [self.P(rot + k / n * math.tau, rr) for k in range(draw_n + 1)]
            if len(pts) > 1:
                d.line(pts, fill=fx5.rgba(col, a), width=1)
        for k in range(12):                                     # 目盛り
            an = -rot * 1.4 + k / 12 * math.tau
            d.line([self.P(an, r * 0.82), self.P(an, r * 0.96)], fill=fx5.rgba(LIMEP[2], a))
        if g > 0.6:
            for tri in (0, 1):                                  # 六芒星
                pts = [self.P(rot * 0.8 + tri * math.pi / 3 + k * math.tau / 3, r * 0.74) for k in range(3)]
                d.line(pts + [pts[0]], fill=fx5.rgba(LIMEP[1], a))
            c = (self.x, self.y)
            d.polygon([(c[0], c[1] - 2 * self.ky), (c[0] + 2 * self.kx, c[1]), (c[0], c[1] + 2 * self.ky),
                       (c[0] - 2 * self.kx, c[1])], fill=fx5.rgba(LIMEP[4], a))
        L.glows.append((self.x, self.y, r * 1.1, 0.30 * fade))


class Laser(fx5.Effect):
    """ルミナの光線：針のように細くまっすぐ。芯は白・本体はライム。grey＝そのフレームから色を失って消える（無響）"""

    def __init__(self, p0, p1, w=2.5, life=16, grow=3, grey_at=None, cols=None):
        self.p0, self.p1, self.w, self.life, self.grow, self.grey_at = p0, p1, w, life, grow, grey_at
        self.cols = cols or LIMEP

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = min(1.0, (self.t + 1) / self.grow)
        fade = 1.0 if self.t < self.life - 5 else max(0.0, (self.life - self.t) / 5)
        grey = 0.0
        if self.grey_at is not None and self.t >= self.grey_at:
            grey = min(1.0, (self.t - self.grey_at) / 5)
            fade *= max(0.0, 1 - (self.t - self.grey_at) / 9)
        (x0, y0), (x1, y1) = self.p0, self.p1
        xe, ye = x0 + (x1 - x0) * g, y0 + (y1 - y0) * g
        w = self.w * (0.85 + 0.15 * math.sin(self.t * 1.7))
        gy = (150, 150, 158)
        c0, c1, c2 = (lerp_c(self.cols[1], gy, grey), lerp_c(self.cols[2], gy, grey), lerp_c(self.cols[4], gy, grey))
        L.front.line([(x0, y0), (xe, ye)], fill=fx5.rgba(c0, 110 * fade), width=max(1, int(w * 2.2)))
        L.front.line([(x0, y0), (xe, ye)], fill=fx5.rgba(c1, 255 * fade), width=max(1, int(w)))
        L.front.line([(x0, y0), (xe, ye)], fill=fx5.rgba(c2, 255 * fade), width=1)
        L.front.point((xe, ye), fill=fx5.rgba((255, 255, 255), 255 * fade))
        if grey < 0.5:
            L.glows.append((xe, ye, w * 4, 0.45 * fade))
            L.glows.append(((x0 + xe) / 2, (y0 + ye) / 2, w * 3, 0.18 * fade))


class SoundWall(fx5.Effect):
    """音壁：顔の前に立つ 3 重の音の弧（脈打つ）。face=-1 で左を向く。break_() で砕ける"""

    def __init__(self, x, y, face=-1, life=60, big=1.0, rng=None):
        self.x, self.y, self.f, self.life, self.big = x, y, face, life, big
        self.rng = rng or np.random.default_rng(5)
        self.spawn = []
        self.hit = -99

    def ping(self):
        self.hit = self.t

    def break_(self):
        self.spawn.append(fx5.Particles(fx5.burst(self.rng, self.x + self.f * 14, self.y, 40, 3.5, SOUND[1:], (12, 26)), grav=0.03))
        self.spawn.append(fx5.Ring(self.x + self.f * 14, self.y, 34, SOUND[2], 14, sq=1.2))
        self.dead = True

    def update(self):
        self.t += 1
        self.dead = self.dead or self.t >= self.life

    def draw(self, L):
        g = 1 - (1 - min(1.0, self.t / 6)) ** 3
        fade = min(1.0, (self.life - self.t) / 8)
        hp = max(0.0, 1 - (self.t - self.hit) / 8)
        for k in range(3):
            ph = (self.t * 0.25 + k * 2.1)
            rx = (9 + 4 * k + 1.2 * math.sin(ph) + 3 * hp) * g * self.big
            ry = (22 + 5 * k + 1.5 * math.sin(ph)) * g * self.big
            cx = self.x + self.f * (6 + 3 * k)
            box = [cx - rx, self.y - ry, cx + rx, self.y + ry]
            a0, a1 = (130, 230) if self.f < 0 else (-50, 50)
            col = [SOUND[3], SOUND[2], SOUND[1]][k]
            L.front.arc(box, a0, a1, fill=fx5.rgba(col, (230 - 50 * k) * fade), width=2 if k == 0 else 1)
            if k == 0:
                L.front.arc([b + (1 if j < 2 else -1) for j, b in enumerate(box)], a0 + 10, a1 - 10,
                            fill=fx5.rgba(CORAL, 150 * fade))
        L.glows.append((self.x + self.f * 10, self.y, 18 * self.big, (0.2 + 0.3 * hp) * fade))


class SoundBlade(fx5.Effect):
    """響刃：音を刃状に圧縮した衝撃波。進む向きに弧を重ね、後ろに音の波形を残す"""

    def __init__(self, x0, x1, y, frames, size=1.0, rng=None):
        self.x0, self.x1, self.y, self.n, self.s = x0, x1, y, frames, size
        self.trail = []
        self.rng = rng or np.random.default_rng(6)
        self.spawn = []

    def pos(self, t):
        return self.x0 + (self.x1 - self.x0) * min(1.0, t / self.n)

    def update(self):
        self.t += 1
        self.trail = (self.trail + [self.pos(self.t)])[-10:]
        if self.t == self.n:
            self.spawn.append(fx5.Particles(fx5.burst(self.rng, self.x1, self.y, int(20 * self.s), 3.0,
                                                      SOUND[1:] + [CORAL], (10, 22)), grav=0.02))
        self.dead = self.t >= self.n + 1

    def draw(self, L):
        if self.t >= self.n:
            return
        x = self.pos(self.t)
        dirn = 1 if self.x1 > self.x0 else -1
        s = self.s
        for k, (col, wd) in enumerate(((CORAL, 3), (SOUND[1], 3), (SOUND[2], 2), (SOUND[3], 1))):
            rx, ry = (10 - k * 1.5) * s, (20 - k * 2) * s
            cx = x - dirn * (k * 2.5) * s
            box = [cx - rx, self.y - ry, cx + rx, self.y + ry]
            a0, a1 = (120, 240) if dirn < 0 else (-60, 60)
            L.front.arc(box, a0, a1, fill=fx5.rgba(col, 255), width=wd)
        for j, tx in enumerate(self.trail[:-1]):                # 後ろの波形
            u = j / max(1, len(self.trail))
            for q in range(4):
                xx = tx + dirn * q * 1.5
                yy = self.y + math.sin(xx * 0.9 + self.t) * 4 * s * u
                L.front.point((xx, yy), fill=fx5.rgba(SOUND[1] if q % 2 else CORAL, 200 * u))
        L.glows.append((x, self.y, 16 * s, 0.4))


class Sphere(fx5.Effect):
    """無響：振動を打ち消す球。点線の輪がゆっくり回り、中は静か（色が抜ける）"""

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
        n = 48
        for k in range(n):
            if k % 3 == 2:
                continue
            an = k / n * math.tau + self.t * 0.03
            L.front.point((self.x + math.cos(an) * r, self.y + math.sin(an) * r), fill=fx5.rgba((240, 244, 255), 230 * fade))
        for k in range(24):
            an = k / 24 * math.tau - self.t * 0.05
            L.front.point((self.x + math.cos(an) * r * 0.8, self.y + math.sin(an) * r * 0.8),
                          fill=fx5.rgba(SOUND[1], 160 * fade))


class Ping(fx5.Effect):
    """音の探知：しずくから画面いっぱいに広がる点線の波紋（横に長い楕円）"""

    def __init__(self, x, y, v, life=40):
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
            col = [vb.WHITE, vb.PALE, vb.SKYB][k % 3]
            vb.ring_px(L.front, x, y, r, 0.8, col, a, dotted=1 if k % 3 == 2 else 0)
        sh = 1 + 2 * u
        for pts in self.cracks:
            jit = [(px + self.rng.uniform(-0.4, 0.4) * sh, py) for px, py in pts]
            L.front.line(jit, fill=fx5.rgba((255, 255, 255), 255), width=1)
            L.glows.append((jit[-1][0], jit[-1][1], 6, 0.3))
        L.glows.append((x, y, 30 + 30 * u, 0.25 + 0.4 * u))


class FloorCrack(fx5.Effect):
    """床のひび（共鳴崩の締め）"""

    def __init__(self, x, rng, life=200):
        self.life = life
        self.lines = []
        for k in range(7):
            an = math.pi + rng.uniform(-1.2, 1.2) if k % 2 else rng.uniform(-1.2, 1.2)
            pts = [(x, GROUND + 1)]
            for j in range(5):
                pts.append((pts[-1][0] + math.cos(an) * rng.uniform(4, 10), GROUND + 1 + rng.uniform(0, 3)))
            self.lines.append(pts)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 40)
        for pts in self.lines:
            L.back.line(pts, fill=fx5.rgba((40, 36, 56), 230 * f), width=1)
            L.back.line([(p[0], p[1] - 1) for p in pts], fill=fx5.rgba(SOUND[2], 120 * f), width=1)


class Scrape(fx5.Effect):
    def __init__(self, x0, x1, y, life=150):
        self.x0, self.x1, self.y, self.life = x0, x1, y, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        f = min(1.0, (self.life - self.t) / 50)
        L.back.line([(self.x0, self.y), (self.x1, self.y)], fill=fx5.rgba((120, 116, 130), 200 * f), width=1)


def dissolve(im, xy, rng, n=220, wind=(1.4, -0.5)):
    """幻：スプライトの画素を光の欠片に変えて風下へ散らす"""
    a = np.asarray(im)
    ys, xs = np.nonzero(a[..., 3] > 0)
    if not len(xs):
        return fx5.Particles([])
    idx = rng.choice(len(xs), size=min(n, len(xs)), replace=False)
    pts = []
    for i in idx:
        x, y = xy[0] + xs[i], xy[1] + ys[i]
        pts.append((x, y, wind[0] * rng.uniform(0.2, 1.4) + rng.uniform(-0.4, 0.4), wind[1] * rng.uniform(0.2, 1.4),
                    int(rng.uniform(14, 40)), LIMEP[int(rng.integers(1, 5))], rng.uniform(0.8, 1.6)))
    return fx5.Particles(pts, drag=0.97)


def converge(cx, cy, rng, n=60):
    pts = []
    for _ in range(n):
        an, r = rng.uniform(0, math.tau), rng.uniform(18, 34)
        life = int(rng.uniform(8, 14))
        pts.append((cx + math.cos(an) * r, cy + math.sin(an) * r, -math.cos(an) * r / life, -math.sin(an) * r / life,
                    life, LIMEP[int(rng.integers(2, 5))], 1.2))
    return fx5.Particles(pts, drag=1.0)


def aura(im, n, power):
    """共鳴状態のオーラ：体の輪郭を太らせた形を、炎のように上へ揺らめかせる（外：淡い水色、先：コーラル、内：白）"""
    pad = 10
    a = np.zeros((im.height + 2 * pad, im.width + 2 * pad), np.uint8)
    a[pad:pad + im.height, pad:pad + im.width] = (np.asarray(im)[..., 3] > 0) * 255
    m = Image.fromarray(a)
    outer = np.asarray(m.filter(ImageFilter.MaxFilter(7))) > 0
    inner = np.asarray(m.filter(ImageFilter.MaxFilter(3))) > 0
    H, Wd = outer.shape
    out = np.zeros((H, Wd, 4), np.uint8)
    xs = np.arange(Wd)
    # 炎の舌：列ごとに上へ伸ばす
    lift = (2.5 + 2.5 * np.sin(xs * 0.9 + n * 0.45) + 2 * np.sin(xs * 0.37 - n * 0.3)).clip(0, None) * power
    tongue = outer.copy()
    for x in range(Wd):
        col = outer[:, x]
        if col.any():
            top = int(np.argmax(col))
            L_ = int(lift[x])
            tongue[max(0, top - L_):top, x] = True
    flick = 0.75 + 0.25 * math.sin(n * 0.6)
    body = tongue & ~inner
    out[body] = SKY + (max(0, min(255, int(150 * power * flick))),)
    tips = tongue & ~outer
    out[tips] = CORAL + (max(0, min(255, int(170 * power * flick))),)
    rim = inner & ~(np.asarray(m) > 0)
    out[rim] = (255, 255, 255, max(0, min(255, int(200 * power))))
    # ちらつく粒（金）
    rng = np.random.default_rng(n)
    ys_, xs_ = np.nonzero(body)
    if len(xs_):
        for i in rng.choice(len(xs_), size=min(6, len(xs_)), replace=False):
            out[ys_[i], xs_[i]] = GOLDC + (255,)
    return Image.fromarray(out, "RGBA"), pad


def dusk_stage():
    """夕暮れの遺跡（紫に寄せる）"""
    bg = stage.background_ruins(TOP).convert("RGB")
    tint = Image.new("RGB", bg.size, (120, 104, 170))
    from PIL import ImageChops
    bg = Image.blend(bg, ImageChops.multiply(bg, tint), 0.45)
    return bg.convert("RGBA")


# ================================================================== 画面の札（VS・第二部・つづく）
def make_intro():
    ref = os.path.join(HERE, "ref")
    ru = ImageOps.mirror(Image.open(os.path.join(ref, "rumina_vs.png")).convert("RGB"))   # 左に立つので右を向かせる
    sz = Image.open(os.path.join(ref, "shizuku_vs_art.png")).convert("RGB")
    sz = sz.crop((79, 0, 79 + 720, 696))       # 顔が上の名前の板に隠れないよう、寄って顔を画面の中ほどへ
    return vs_intro.VSIntro(ru, "影環ルミナ", LIMEC, sz, "鳴海 しずく", SKY, left_focus=(0.55, 0.32),
                            right_focus=(0.5, 0.5),
                            plates=(ui_kit.name_plate("rumina", "影環ルミナ", -1), ui_kit.name_plate("shizuku", "鳴海 しずく", 1)),
                            vs_img=ui_kit.vs_text())


def heartbeat_line(d, x0, x1, y, u, col, w=6, beat_at=(0.42, 0.62)):
    """心電図のような波形（平らな線 → 鼓動 2 つ）。u：左から描かれた割合"""
    pts = []
    xe = x0 + (x1 - x0) * u
    for x in range(int(x0), int(xe), 4):
        v = (x - x0) / (x1 - x0)
        yy = y
        for b in beat_at:
            k = (v - b) / 0.025
            if -1.5 < k < 2.5:
                yy = y - (90 * math.exp(-((k - 0.3) ** 2) * 3) - 40 * math.exp(-((k - 1.4) ** 2) * 4))
        pts.append((x, yy))
    if len(pts) > 1:
        d.line(pts, fill=(0, 0, 0, 255), width=w + 8, joint="curve")
        d.line(pts, fill=col + (255,), width=w, joint="curve")
        d.ellipse([pts[-1][0] - 10, pts[-1][1] - 10, pts[-1][0] + 10, pts[-1][1] + 10], fill=(255, 255, 255, 255))


class ToBeContinued:
    """画面が止まって色が沈み、右下から黒い帯 → 「TO BE CONTINUED」→ 鼓動の波形 → 「第二部へ つづく」"""

    def __init__(self):
        self.big = ui_kit.text("TO BE CONTINUED", ui_kit.MINCHO, 120, bands=ui_kit.SILVER_SOFT, edge=(10, 10, 16),
                               rim=SKY, shear=0.12, spacing=6)
        self.sub = ui_kit.text("第二部へ つづく", ui_kit.MINCHO, 64, fill=(255, 255, 255), edge=(10, 10, 16), rim=CORAL)

    def draw(self, frame, frozen, u):
        """frozen：止めた画面、u：止めてからの秒"""
        W_, H_ = frame.size
        k = min(1.0, u / 0.35)
        g = ImageOps.grayscale(frozen.convert("RGB"))
        tone = ImageOps.colorize(g, (16, 18, 40), (226, 232, 255)).convert("RGBA")
        frame.paste(Image.blend(frozen, tone, 0.8 * k))
        if u < 0.08:
            frame.alpha_composite(Image.new("RGBA", frame.size, (255, 255, 255, int(220 * (1 - u / 0.08)))))
        lay = Image.new("RGBA", frame.size)
        d = ImageDraw.Draw(lay)
        b = ui_kit.ease_out(min(1.0, max(0.0, (u - 0.25) / 0.3)), 3)
        if b > 0:
            y0, y1 = 700, 960
            x = W_ - (W_ + 200) * b
            d.polygon([(x + 140, y0), (W_ + 40, y0), (W_ + 40, y1), (x, y1)], fill=(8, 8, 14, 235))
            d.line([(x + 140, y0), (W_ + 40, y0)], fill=SKY + (255,), width=8)
            d.line([(x, y1), (W_ + 40, y1)], fill=CORAL + (255,), width=6)
        frame.alpha_composite(lay)
        t = (u - 0.45) / 0.25
        if t > 0:
            s = 1 + 0.25 * max(0.0, 1 - t) ** 2
            im = self.big.resize((int(self.big.width * s), int(self.big.height * s)), Image.BILINEAR) if s > 1.001 else self.big
            frame.alpha_composite(im, (W_ - 120 - im.width, 720 - (im.height - self.big.height) // 2))
        hb = (u - 0.7) / 0.8
        if hb > 0:
            lay = Image.new("RGBA", frame.size)
            heartbeat_line(ImageDraw.Draw(lay), 300, W_ - 120, 905, min(1.0, hb), SKY)
            frame.alpha_composite(lay)
        sb = (u - 1.3) / 0.3
        if sb > 0:
            sub = self.sub.copy()
            sub.putalpha(Image.eval(sub.getchannel("A"), lambda v: int(v * min(1.0, sb))))
            frame.alpha_composite(sub, (W_ - 140 - sub.width, 600))


class PartTwo:
    """第二部の始まり：黒地に「第二部」→ 鼓動の波形が走る → 副題「共鳴」→ 走査線で横に裂けて消える"""

    def __init__(self):
        self.big = ui_kit.text("第二部", ui_kit.MINCHO, 220, bands=ui_kit.SILVER_SOFT, edge=(10, 10, 16), rim=SKY,
                               shear=0.08, spacing=30)
        self.sub = ui_kit.text("共 鳴", ui_kit.MINCHO, 130, fill=(255, 255, 255), edge=(10, 10, 16), rim=CORAL, spacing=20)
        self.em = ui_kit.emblem("shizuku", 12)

    def draw(self, frame, u, dur=2.2):
        if u >= dur:
            return
        W_, H_ = frame.size
        out = 1.0 if u < dur - 0.35 else max(0.0, (dur - u) / 0.35)
        lay = Image.new("RGBA", frame.size, (6, 6, 12, 255))
        k = min(1.0, u / 0.25)
        s = 1 + 0.3 * (1 - k) ** 2
        big = self.big.resize((int(self.big.width * s), int(self.big.height * s)), Image.BILINEAR) if s > 1.001 else self.big
        big = big.copy()
        big.putalpha(Image.eval(big.getchannel("A"), lambda v: int(v * k)))
        lay.alpha_composite(big, (W_ // 2 - big.width // 2, 250 - (big.height - self.big.height) // 2))
        d = ImageDraw.Draw(lay)
        hb = (u - 0.3) / 0.9
        if hb > 0:
            heartbeat_line(d, 160, W_ - 160, 640, min(1.0, hb), SKY, beat_at=(0.47, 0.55))
        sb = (u - 1.0) / 0.3
        if sb > 0:
            sub = self.sub.copy()
            sub.putalpha(Image.eval(sub.getchannel("A"), lambda v: int(v * min(1.0, sb))))
            lay.alpha_composite(sub, (W_ // 2 - sub.width // 2 + 50, 720))
            lay.alpha_composite(self.em, (W_ // 2 - sub.width // 2 - self.em.width - 10, 730))
        if out < 1:                                            # 走査線ごとに横へ裂けて消える
            a = np.array(lay)
            rng = np.random.default_rng(int(u * 60))
            for y in range(0, H_, 12):
                dx = int((1 - out) * rng.uniform(-900, 900))
                a[y:y + 12] = np.roll(a[y:y + 12], dx, 1)
            a[..., 3] = (a[..., 3] * out).astype(np.uint8)
            lay = Image.fromarray(a, "RGBA")
        frame.alpha_composite(lay)


FINISH = None


def overlay(frame, t, t_ko):
    global FINISH
    if PART == 1 and INTRO_END - 0.05 <= t < INTRO_END + 0.55:
        ui_kit.fight_card(frame, t - (INTRO_END - 0.05))
    if t >= t_ko:
        if FINISH is None:
            FINISH = ui_kit.Finish("shizuku", "鳴海 しずく")
        FINISH.draw(frame, t - t_ko)


# ================================================================== 組み立て
def build(write, only=None):
    rk, sk = r_keys(), s_keys()
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    intro = make_intro() if PART == 1 else None
    p2card = PartTwo() if PART == 2 else None
    tbc = ToBeContinued() if PART == 1 else None
    bg = dusk_stage()
    SW, SH = bg.size
    rng = np.random.default_rng(77 + PART)
    fx = fx5.FXSet()
    vb.reset()
    bfx = vfx_layer.BattleFX()
    solvers = {"r": LegSolver(LEGS, True), "s": LegSolver(LEGS, False)}
    springs = {c: (Spring(0.12, 0.10), Spring(0.09, 0.09)) for c in "rs"}
    prev_lean = {"r": None, "s": None}
    prev = {"r": None, "s": None}
    hist = {"r": [], "s": []}
    zoom = Spring(0.10, 0.30, 1.9 if (CONT and PART == 2) else 1.2)
    hp = dict(HP0)
    lag = dict(HP0)
    lag_wait = {"r": 0, "s": 0}
    flash = {"r": 0, "s": 0}
    kb_w, kb_amp = None, 0
    hshake = None
    shake_left = shake_amp = sh_i = 0
    invert = False
    zpunch = 0.0
    shocks = []
    impact_now = None
    camx, camy = float(CX), float(GROUND - 52)
    if CONT and PART == 2:
        camx, camy = float(CX + 128 - 12), float(GROUND - 30)
    live = {}
    obj = {}
    t_final_out = None
    track = []
    events = []
    f_src, stop_left, n_out = (fr(START2) if (CONT and PART == 2) else 0), 0, 0
    cut_ims = {fr(tc): CutIn(nm, "必殺", ti, col, side=sd) for tc, nm, ti, col, sd in CUTS}
    cut, cut_left = None, 0
    plates_ = {}
    total_src = fr(END_CLOCK)
    frozen = None
    tbc_n = int(2.6 * FPS) if (PART == 1 and not CONT) else 0
    r_hidden = (lambda t: PHANTOM[0] <= t < PHANTOM[1]) if PART == 1 else (lambda t: False)
    clone_gone = {}
    real_mark = None
    mute_done = False
    mute_n0 = None

    while f_src <= total_src or (frozen is not None and n_out < frozen[1] + tbc_n):
        if frozen is not None:                                   # 第一部の終わり：止めた画面に「つづく」
            fu = (n_out - frozen[1]) / FPS
            frame = Image.new("RGBA", (OUT_W, OUT_H))
            tbc.draw(frame, frozen[0], fu)
            fade = max(0.0, (fu - 2.3) / 0.3)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * fade))))
            if only is None:
                write(frame.convert("RGB").tobytes())
            elif (total_src + n_out - frozen[1]) in only:
                write((total_src + n_out - frozen[1], frame))
            track.append(track[-1])
            n_out += 1
            continue
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if FX["hitstop"] else 0
            kb_w, kb_amp = new_hit[0], new_hit[4]
            zoom.v += 0.010 * kb_amp
            if new_hit[2] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[2])
            hd_ = math.pi if kb_w == "r" else 0.0
            A_ = 1.0 + 1.2 * kb_amp
            hshake = [math.cos(hd_) * A_, 0.4 * A_, 0, int(6 + 4 * kb_amp)]
            invert = new_hit[2] >= 3
        if PART == 2 and f_src == fr(SILENCE[0]) and stop_left == 0 and not mute_done:   # 無響：動きも一瞬止まる
            stop_left, mute_done, mute_n0 = 14, True, n_out
        if f_src in cut_ims and cut_left == 0 and stop_left == 0:
            cut, cut_left = cut_ims.pop(f_src), CUT_N
        stopped = stop_left > 0 or cut_left > 0
        reso = PART == 2 and t >= AWAKE - 0.05
        reso_hint = (PART == 1 and t >= AWAKE_HINT) or (PART == 2 and CONT and t < AWAKE)

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("r", rk, rumina, True), ("s", sk, shizuku, False)):
            p, pos, rot, sq = ksample(ks, t)
            rot = (rot + 180) % 360 - 180
            p = dict(p)
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, []), LEGS)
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
            if c == "r" and PART == 2 and COL["start"] <= t < COL["final"]:      # 共振で震える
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
            p["hair"] = hsp.x + 0.6 * math.sin(n_out * 0.05 + (0 if c == "r" else 2))
            if c == "s" and reso:                                # 共鳴：髪が魔力で浮く
                p["hair"] += 3.5 + 1.2 * math.sin(n_out * 0.22)
            p["cape"] = csp.x
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, 1 + sq * 0.6, 1 - sq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-6:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, rot=rot, spd=spd, pos=pos, p=p, vx=vx)
            live[c + "hand"], live[c + "chest"], live[c + "hip"] = hand, chest, hip
        rh_, sh_ = S["r"]["hip"], S["s"]["hip"]
        rc, sc_ = S["r"]["chest"], S["s"]["chest"]

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.03, hp[who] - HP_DMG.get(kind, 0.05))
            lag_wait[who] = 24
            at = S[who]["chest"]
            front = 1 if who == "r" else -1
            hit_pt = (at[0] + front * 5, at[1] - 1)
            hdir = math.pi if who == "r" else 0.0
            if kind == "block":
                if "wall" in obj:
                    w_ = obj["wall"]
                    w_.block(w_.x - w_.rx, S["r"]["hand"][1])
                hp_ = (sc_[0] - 16, sc_[1])
                fx.add(fx5.Particles(fx5.burst(rng, *hp_, 16, 2.6, [LIMEP[3], LIMEP[4], SOUND[2]], (8, 16),
                                               dir=math.pi, spread=1.1)))
                bfx.add("impact_light", "lime", f_src, hp_, 0.6)
            elif who == "s":                                     # ルミナの光線が当たった
                big = fl >= 2
                bfx.add("impact_heavy" if big else "impact_light", "lime", f_src, hit_pt, 1.0 if big else 0.7)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 28 if big else 12, 3.6 if big else 2.4,
                                               [(255, 255, 240)] + LIMEP[2:], (10, 24), dir=hdir, spread=1.1), grav=0.04))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.6, LIMEC])
                if kind == "ult":
                    for j in range(3):
                        fx.add(fx5.Ring(hit_pt[0], GROUND - 2, 30 + 14 * j, LIMEP[2 + j % 2], 16 + 4 * j, sq=0.3))
                    shake_left, shake_amp = 24, 3.0
            else:                                                # しずくの音が当たった
                big = fl >= 2
                bfx.add("impact_heavy" if big else "impact_light", "white", f_src, hit_pt, 1.0 if big else 0.7)
                fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 30 if big else 14, 3.8 if big else 2.6,
                                               [vb.WHITE, vb.PALE, vb.SKYB], (10, 24), dir=hdir, spread=1.1), grav=0.03))
                if kind != "blade" and kind != "blade3":          # 響刃は衝撃波そのものが着弾の波紋を出す
                    fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 30 if big else 20, life=16, sq=1.1, rings=2 + big, warp=1.0 + big))
                if big:
                    shocks.append([hit_pt[0], hit_pt[1], 0, 0.7, SKY])
                if kind == "final":
                    for j in range(3):
                        fx.add(vb.Ripple(hit_pt[0], hit_pt[1], 70 + 50 * j, life=20 + 6 * j, sq=0.85, rings=3, lag=3,
                                         warp=1.4 - 0.5 * j, delay=4 * j, bold=True))
                    if "lev" in obj:
                        obj.pop("lev").release()
                    fx.add(fx5.Particles(fx5.burst(rng, *hit_pt, 90, 5.5, [LIMEP[2], LIMEP[3], (255, 255, 255)] + SOUND[1:],
                                                   (18, 40)), grav=0.05))
                    fx.add(FloorCrack(hit_pt[0], rng))
                    shake_left, shake_amp = 30, 3.5
                    t_final_out = n_out / FPS
            if kind in ("pierce", "ring", "ult", "blade3", "reflect", "final"):
                ag = "r" if who == "s" else "s"
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if kind != "block":
                flash[who] = 2 if fl > 1 else 1

        if not stopped:
            # ---- 床を削る
            for c in "rs":
                pc = S[c]
                if pc["p"].get("skid") and pc["pos"][1] > -0.5 and abs(pc["vx"]) > 0.5:
                    x = pc["hip"][0]
                    fx.add(Scrape(x - pc["vx"], x, GROUND + 1 + (f_src % 3)))
                    if f_src % 2 == 0:
                        fx.add(fx5.Particles(fx5.burst(rng, x, GROUND - 1, 3, 1.0 + abs(pc["vx"]) * 0.3,
                                                       [(160, 150, 170), (128, 120, 140)], (12, 22), dir=-math.pi / 2,
                                                       spread=1.2, up=0.2), grav=0.02, front=False))
            if PART == 1:
                part1_fx(f_src, t, fx, bfx, obj, live, rng, S)
                if f_src == fr(PHANTOM[0]):                          # 幻が散る
                    fx.add(dissolve(S["r"]["im"], S["r"]["xy"], rng, n=260))
                    shocks.append([rc[0], rc[1], 0, 0.4, LIMEC])
                if f_src == fr(PHANTOM[1]) - 8:
                    fx.add(converge(CX - 86, GROUND - 76, rng))
                for b in BEATS:                                       # 鼓動
                    if f_src == fr(b):
                        fx.add(fx5.Ring(sc_[0], sc_[1], 40 if b == BEATS[0] else 70, SOUND[3], 22, sq=0.9))
                        fx.add(fx5.Ring(sc_[0], sc_[1], 28 if b == BEATS[0] else 50, CORAL, 18, sq=0.9))
                        zpunch = max(zpunch, 0.06 if b == BEATS[0] else 0.12)
                        if b == BEATS[1]:
                            shake_left, shake_amp = 10, 1.2
                if f_src == fr(AWAKE_HINT):
                    shocks.append([sc_[0], sc_[1], 0, 0.5, SKY])
            else:
                if f_src == fr(AWAKE):                                # 共鳴状態へ
                    for j in range(4):
                        fx.add(fx5.Ring(sc_[0], sc_[1], 40 + 26 * j, [SOUND[3], CORAL, SOUND[2], GOLDC][j], 18 + 6 * j, sq=0.8))
                    fx.add(fx5.Particles(fx5.burst(rng, *sc_, 70, 4.5, SOUND[1:] + [CORAL, GOLDC], (20, 44), up=0.5),
                                         grav=-0.02))
                    shocks.append([sc_[0], sc_[1], 0, 0.9, SKY])
                    bfx.add("impact_heavy", "white", f_src, sc_, 1.3)
                    shake_left, shake_amp = 26, 2.6
                    zpunch = max(zpunch, 0.18)
                part2_fx(f_src, t, fx, bfx, obj, live, rng, S, clone_gone)
                if f_src == fr(COL["crack"]):
                    shake_left, shake_amp = 14, 1.8
            # ---- 共鳴状態：立ちのぼる粒と足もとの脈動
            if reso or (reso_hint and f_src % 3 == 0):
                if f_src % 2 == 0:
                    x_ = sh_[0] + rng.uniform(-10, 10)
                    fx.add(fx5.Particles([(x_, GROUND - rng.uniform(0, 40), rng.uniform(-0.2, 0.2), -rng.uniform(0.6, 1.4),
                                           int(rng.uniform(18, 34)), [SOUND[2], SOUND[3], CORAL, GOLDC][int(rng.integers(4))],
                                           rng.uniform(1, 1.8))], drag=0.99))
                if reso and (f_src - fr(AWAKE)) % 36 == 0:
                    fx.add(fx5.Ring(sh_[0], GROUND - 1, 26, SOUND[2], 22, sq=0.25))
                    fx.add(fx5.Ring(sc_[0], sc_[1], 22, CORAL, 16, sq=1.0))
            fx.update()
            vb.step_warps()
        live["t"] = t

        # ---- カメラ
        top_y = min(rh_[1], sh_[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (rh_[0] + sh_[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        dd = abs(sh_[0] - rh_[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        if PART == 1 and t >= BEATS[0] - 0.3:                    # 鼓動：しずくに寄る
            k_ = min(1.0, (t - BEATS[0] + 0.3) / 0.8)
            tx_ += (sh_[0] - 12 - tx_) * k_
            ty_ += (GROUND - 30 - ty_) * k_
            zt += 0.9 * k_
        if PART == 2 and CONT and t < AWAKE + 0.4:              # 一本のとき：第一部の寄りのまま覚醒へ
            k_ = 1 if t < AWAKE + 0.1 else max(0.0, 1 - (t - AWAKE - 0.1) / 0.3)
            tx_ += (sh_[0] - 12 - tx_) * k_
            ty_ += (GROUND - 30 - ty_) * k_
            zt += 0.9 * k_
        elif PART == 2 and 2.0 <= t < AWAKE + 0.4:               # 覚醒：しずくに寄る
            k_ = min(1.0, (t - 2.0) / 0.6) * (1 if t < AWAKE + 0.1 else max(0.0, 1 - (t - AWAKE - 0.1) / 0.3))
            tx_ += (sh_[0] - 16 - tx_) * k_
            zt += 0.7 * k_
        camx += (tx_ - camx) * 0.12
        camy += (ty_ - camy) * 0.15
        intro_z = (max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0) if PART == 1 else 0.0
        z = zoom.step(zt - 0.1 * intro_z - lift * 0.006 + (0.07 if stopped else 0.0))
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
        for c in "rs":
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12

        is_last = f_src == total_src and PART == 1 and not CONT
        if only is None or f_src in only or is_last:
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            # 第二部：幻の分身
            if PART == 2 and CLONE_T <= t:
                for cxo, _ in CLONES:
                    if clone_gone.get(cxo):
                        continue
                    u = min(1.0, (t - CLONE_T) / 0.25)
                    cpos = (-52 + (cxo + 52) * ease("out", u), 0)
                    cp = CAST if t > CLONE_T + 0.1 else STANCE
                    cim, cxy, _, _, _ = draw_char(rumina, dict(cp, hair=springs["r"][0].x, cape=0), cpos, 0, 1, 1, True)
                    live["clone" + str(cxo)] = (cim, cxy)
                    if n_out % 9 < 1:
                        cim = speedfx.tint(cim, LIMEC, 0.5, 0.9)
                    st.alpha_composite(cim, (int(round(cxy[0])), int(round(cxy[1]))))
            for c in ("r", "s"):
                if c == "r" and r_hidden(t):
                    continue
                H_ = hist[c]
                if H_ and H_[-1][2] > 2.2 and not stopped:
                    col = LIMEC if c == "r" else SKY
                    for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                        if len(H_) > j:
                            gim, gxy, _ = H_[-1 - j]
                            st.alpha_composite(speedfx.tint(gim, col, 0.6, a_), (int(round(gxy[0])), int(round(gxy[1]))))
                im, xy = S[c]["im"], S[c]["xy"]
                if c == "s" and (reso or reso_hint):                 # 共鳴のオーラ
                    pw = 1.0 if reso else (0.55 if PART == 2 else min(0.55, 0.2 + 0.35 * (t - AWAKE_HINT) / 0.3))
                    if PART == 2 and AWAKE - 0.05 <= t < AWAKE + 0.4:
                        pw = 0.4 + 0.6 * min(1.0, (t - AWAKE + 0.05) / 0.2) + 0.5 * max(0.0, 1 - (t - AWAKE) / 0.4)
                    a_im, pad = aura(im, n_out if not (PART == 2 and SILENCE[0] <= t < SILENCE[1] and stopped) else fr(SILENCE[0]),
                                     min(1.4, pw))
                    st.alpha_composite(a_im, (int(round(xy[0])) - pad, int(round(xy[1])) - pad))
                if c == "r" and real_mark is not None and 0 <= n_out - real_mark < 30:   # 見破られた本物
                    if (n_out - real_mark) % 6 < 3:
                        st.alpha_composite(speedfx.tint(im, CORAL, 0.9, 0.7), (int(round(xy[0])), int(round(xy[1]))))
                        continue
                st.alpha_composite(im, (int(round(xy[0])), int(round(xy[1]))))
            st.alpha_composite(L.front_im)
            st = compose_stage(bg, st)
            st = vb.apply_warps(st)                              # 音の振動で空間が歪む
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
            if PART == 2 and fr(SILENCE[0]) <= f_src < fr(SILENCE[1]):     # 無響：色が抜ける
                u = (t - SILENCE[0]) / (SILENCE[1] - SILENCE[0])
                k_in = min(1.0, (n_out - mute_n0 + 1) / 4) if mute_n0 is not None else min(1.0, u / 0.15)   # 止まった瞬間から色が抜ける
                k = k_in * min(1.0, (1 - u) / 0.25)
                g = ImageOps.grayscale(frame.convert("RGB")).convert("RGBA")
                frame = Image.blend(frame, g, 0.92 * k)
                frame.alpha_composite(Image.new("RGBA", frame.size, (8, 10, 20, int(60 * k))))
            if invert and impact_now is None:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            for t0, attr, name, side, who in CALLOUTS:            # 技名（キャラ専用の演出）
                key = (t0, name)
                if key not in plates_:
                    plates_[key] = (PhantomTitle(name, attr, q=4) if who == "r" else SoundTitle(name, attr, q=4))
                hold = 70 if name == "万環レーザー" else 20 if name == "共鳴状態" else 48
                plates_[key].draw(frame, int(round((t - t0) * FPS)), hold, side=side, y=178, margin=40)
            t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
            t_out = n_out / FPS
            hud_t0 = INTRO_END + 0.4 if PART == 1 else (0.0 if CONT else INTRO_END)
            timer = 99 - max(0.0, t_out - hud_t0) if PART == 1 else 99 - (END_P1 + max(0.0, t_out - hud_t0))
            HUD_.draw(frame, hp["r"], hp["s"], lag["r"], lag["s"], timer,
                      alpha=max(0.0, min(1.0, (t_out - hud_t0) / 0.2)) if PART == 1 else 1.0)
            if cut_left > 0:
                frame.alpha_composite(cut.frame(CUT_N - cut_left))
            if PART == 1 and n_out < vs_intro.N:
                frame.alpha_composite(intro.frame(n_out))
            if PART == 2 and not CONT:
                p2card.draw(frame, t_out)
            overlay(frame, t_out, t_ko)
            if PART == 2:
                fade = max(0.0, min(1.0, (f_src - (total_src - 36)) / 36))
                if fade > 0:
                    frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * fade))))
            if is_last:
                frozen = (frame.copy(), n_out + 1)
            if only is None:
                write(frame.convert("RGB").tobytes())
            elif f_src in only:
                write((f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src, frame))
        elif new_hit is not None or not stopped:
            bfx.items = [it for it in bfx.items if f_src - it["start"] < 200]
        if PART == 2 and f_src == fr(PING) + 1:
            real_mark = None
        if PART == 2 and "ping_real" in obj and obj["ping_real"] == f_src:
            real_mark = n_out
        impact_now = None
        invert = False
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, rh_[0], sh_[0], cx_, vw))
        for c in "rs":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stopped:
            stop_left -= 1
        else:
            f_src += 1
            if is_last:
                f_src = total_src + 1
    t_ko = (t_final_out + 1.2) if t_final_out is not None else None
    return n_out, track, t_ko, events


END_P1 = 12.0      # 第一部で進んだタイマー（第二部はその続きから数える）


def part1_fx(f_src, t, fx, bfx, obj, live, rng, S):
    rh, sh = live["rhand"], live["shand"]
    sc = live["schest"]
    # 音壁
    if f_src == fr(WALL[0]):
        obj["wall"] = fx.add(vb.VibeWall(sc[0] - 13, sc[1] + 1, 10, 25, life=fr(WALL[1] - WALL[0]) + 30, rng=rng))
    if f_src == fr(CHAIN[2]) and "wall" in obj:
        obj.pop("wall").break_()
    # 魔法陣射撃
    for t0, th in LASERS:
        if f_src == fr(t0) - 6:
            obj["c" + str(t0)] = fx.add(Circle(rh[0] + 4, rh[1], 9, life=30))
        if f_src == fr(t0):
            fx.add(Laser((rh[0] + 5, rh[1]), (sc[0] - 22, rh[1] + 1), w=2.5, life=fr(th - t0) + 8, grow=fr(th - t0)))
            bfx.add("muzzle", "lime", f_src, (rh[0] + 5, rh[1]), 0.6)
        if f_src == fr(th) + 6 and "c" + str(t0) in obj:
            obj.pop("c" + str(t0)).end()
    # 連環陣
    a, b, c = CHAIN
    for j in range(3):
        if f_src == fr(a) + 4 * j:
            obj["ch" + str(j)] = fx.add(Circle(rh[0] + 6 + 14 * j, rh[1] - 1, 8 + 3 * j, life=60, spin=0.1 + 0.05 * j))
    if f_src == fr(b):
        fx.add(Laser((rh[0] + 6, rh[1] - 1), (sc[0] + 4, rh[1]), w=4.5, life=22, grow=fr(c - b)))
        bfx.add("muzzle", "lime", f_src, (rh[0] + 40, rh[1]), 0.9)
    if f_src == fr(c) + 10:
        for j in range(3):
            obj.pop("ch" + str(j)).end()
    # 響刃（幻に当たる）
    for tb, th, s in BLADES:
        if f_src == fr(tb):
            fx.add(vb.SonicWave(sh[0] - 4, live["rchest"][0] + 4, sh[1] - 2, fr(th) - fr(tb), s, rng))
    # 環状展開
    a, b, c = RING
    if f_src == fr(a):
        obj["ring"] = []
        for j in range(6):
            an = math.pi / 2 + j * math.tau / 6
            cx_, cy_ = sc[0] + math.cos(an) * 30, sc[1] + math.sin(an) * 24
            obj["ring"].append((fx.add(Circle(cx_, cy_, 7, kx=0.9, ky=0.9, life=80, grow=6 + 2 * j)), (cx_, cy_)))
    if f_src == fr(b):
        for cobj, (cx_, cy_) in obj["ring"]:
            fx.add(Laser((cx_, cy_), (sc[0], sc[1]), w=2.0, life=14, grow=fr(c - b)))
    if f_src == fr(c) + 4:
        for cobj, _ in obj.pop("ring"):
            cobj.end()
    # 万環レーザー
    if f_src == fr(ULT["charge"]):
        fx.add(converge(rh[0], rh[1] - 10, rng, n=80))
    if f_src == fr(ULT["circle"]):
        obj["sky"] = fx.add(Circle(sc[0] - 4, GROUND - 92, 40, kx=1.0, ky=0.26, life=200, grow=30, spin=0.03))
        obj["sky2"] = fx.add(Circle(sc[0] - 4, GROUND - 92, 26, kx=1.0, ky=0.26, life=200, grow=40, spin=-0.05))
        obj["skyring"] = []
        for j in range(6):
            an = j * math.tau / 6
            obj["skyring"].append(fx.add(Circle(sc[0] - 4 + math.cos(an) * 52, GROUND - 92 + math.sin(an) * 14, 6,
                                                kx=1.0, ky=0.4, life=200, grow=20 + 4 * j)))
    for j, tr in enumerate(ULT["rain"]):
        if f_src == fr(tr) - 4:
            x_ = sc[0] - 4 + (-14, 10, -4, 16)[j]
            fx.add(Laser((x_ + (j - 1.5) * 10, GROUND - 88), (sc[0] + (j % 2) * 4 - 2, sc[1]), w=2.5, life=12, grow=4))
    if f_src == fr(ULT["big"]):
        fx.add(Laser((sc[0] - 4, GROUND - 88), (sc[0], GROUND), w=10, life=30, grow=4))
        fx.add(Laser((live["rhand"][0] + 6, live["rhand"][1]), (sc[0] - 4, sc[1]), w=6, life=30, grow=4))
    if f_src == fr(ULT["hit"]) + 30:
        for k in ("sky", "sky2"):
            obj.pop(k).end()
        for cobj in obj.pop("skyring"):
            cobj.end()


def part2_fx(f_src, t, fx, bfx, obj, live, rng, S, clone_gone):
    rh, sh = live["rhand"], live["shand"]
    sc = live["schest"]
    rc = live["rchest"]
    # 無響
    if f_src == fr(MUKYO[0]):
        fx.add(Sphere(sc[0] - 2, sc[1], 22, fr(MUKYO[1] - MUKYO[0])))
    if f_src == fr(SILENCE[0]) - 12:                             # 音が吸い込まれる
        fx.add(vb.Hush(sc[0] - 2, sc[1], 90, 16))
    for j, (ts, tg) in enumerate(R_SHOTS):
        if f_src == fr(ts) - 4:
            obj["mc" + str(j)] = fx.add(Circle(rh[0] + 4, rh[1] - 6 + 6 * j, 8, life=40))
        if f_src == fr(ts):
            p0 = (rh[0] + 5, rh[1] - 6 + 6 * j)
            p1 = (sc[0] - 24, sc[1] - 6 + 6 * j)
            fx.add(Laser(p0, p1, w=3.0, life=fr(tg - ts) + 14, grow=fr(tg - ts), grey_at=fr(tg - ts)))
        if f_src == fr(tg) + 8 and "mc" + str(j) in obj:
            obj.pop("mc" + str(j)).end()
    # 幻の分身 → 音の探知
    if f_src == fr(CLONE_T):
        for cxo, _ in CLONES:
            fx.add(fx5.Particles(fx5.burst(rng, rc[0], rc[1], 20, 2.0, LIMEP[2:], (10, 20)), drag=0.9))
    if f_src == fr(PING):
        fx.add(Ping(sc[0], sc[1], PING_V, life=40))
        vb.add_warp(sc[0], sc[1], PING_V, 1.2, 26, sq=0.45, width=5)
    for cxo, _ in CLONES + [(None, 0)]:
        x_ = CX + cxo if cxo is not None else rc[0]
        arrive = fr(PING) + int(abs(sc[0] - x_) / PING_V)
        if f_src == arrive:
            if cxo is None:
                obj["ping_real"] = f_src
                fx.add(fx5.Ring(rc[0], rc[1], 22, CORAL, 14, sq=1.2))
            else:
                cim, cxy = live.get("clone" + str(cxo), (None, None))
                if cim is not None:
                    fx.add(dissolve(cim, cxy, rng, n=200, wind=(-1.2, -0.6)))
                clone_gone[cxo] = True
    # 響刃・三連
    for tb, th, s in BLADES:
        if f_src == fr(tb):
            fx.add(vb.SonicWave(sh[0] - 4, rc[0] + 6, sh[1] - 2, fr(th) - fr(tb), s, rng))
    # 環状展開 → 音壁で跳ね返す
    a, b, c = RING
    if f_src == fr(a):
        obj["ring"] = []
        for j in range(6):
            an = math.pi / 2 + j * math.tau / 6
            cx_, cy_ = sc[0] + math.cos(an) * 30, sc[1] + math.sin(an) * 24
            obj["ring"].append((fx.add(Circle(cx_, cy_, 7, kx=0.9, ky=0.9, life=60, grow=6 + 2 * j)), (cx_, cy_)))
    if f_src == fr(a) + 8:
        obj["wall"] = fx.add(vb.VibeWall(sc[0], sc[1], 17, 21, life=50, rng=rng))
    if f_src == fr(b):
        for cobj, (cx_, cy_) in obj["ring"]:
            fx.add(Laser((cx_, cy_), (sc[0] + (cx_ - sc[0]) * 0.55, sc[1] + (cy_ - sc[1]) * 0.55), w=2.0, life=8,
                         grow=fr(c - b)))
    if f_src == fr(c):
        w_ = obj["wall"]
        for an in (math.pi * 0.85, math.pi * 1.15, math.pi * 1.5):          # 受け止めた所から衝撃波
            w_.block(w_.x + math.cos(an) * w_.rx, w_.y + math.sin(an) * w_.ry, 0.8)
        fx.add(vb.Ripple(sc[0], sc[1], 60, life=18, sq=0.9, rings=3, warp=1.8, bold=True))
        for cobj, (cx_, cy_) in obj.pop("ring"):
            cobj.end()
        n = fr(REFLECT_HIT) - f_src
        for j in range(4):                                       # 跳ね返った光線（音の色に変わる）
            fx.add(Laser((sc[0] - 16, sc[1] - 9 + 6 * j), (rc[0] + 2, rc[1] - 3 + 2 * j), w=2.5, life=n + 10, grow=n,
                         cols=[SOUND[0], SOUND[1], SOUND[2], SOUND[3], (255, 255, 255)]))
    # 共鳴崩
    if f_src == fr(COL["start"]):
        fx.add(Collapse(lambda: live["rchest"], fr(COL["final"] - COL["start"]) + 6, fr(COL["crack"] - COL["start"]), rng))
        bfx.add("ult_converge", "aqua", f_src, lambda fs: live["rchest"], 1.0, time=0.9)
        fx.add(vb.SonicWave(sh[0] - 4, rc[0] + 10, sh[1] - 2, 14, 2.0, rng))
    if fr(COL["start"]) <= f_src < fr(COL["final"]) and (f_src - fr(COL["start"])) % 10 == 0:   # 寄せる波で空間が縮む
        vb.add_warp(rc[0], rc[1], -1.6, 1.3, 40, sq=0.8, r0=84, width=5)
    if f_src == fr(COL["crack"]):                                   # 床に亀裂、破片が振動で浮く
        fx.add(vb.GroundCrack(rc[0], rng, grow=20, n=9, reach=120))
        obj["lev"] = fx.add(vb.Levitate(rc[0], rng, n=18, spread=42))
        fx.add(vb.Ripple(rc[0], GROUND - 1, 60, life=18, sq=0.25, rings=2, warp=1.0))


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    if PART == 1:
        add(WALL[0], "s.wall.up", "s", 1.0)                       # 音壁：発生 → 持続のうなり
        add(WALL[0] + 0.08, "s.wall.hum", "s", 1.0, WALL[1])
        for t0, th in LASERS:
            add(t0 - 0.10, "r.laser.charge", "r", 0.6, t0)
            add(t0, "r.laser.fire", "r", 1.0)
            add(th, "r.laser.block", "s", 1.0)
        add(CHAIN[0], "r.circle.appear", "r", 1.0)
        add(CHAIN[0] + 0.07, "r.chain.pass", "r", 0.9)
        add(CHAIN[1], "r.laser.fire", "r", 1.3)
        add(CHAIN[2], "k.barrier.break", "s", 0.9)
        add(CHAIN[2], "s.wall.break", "s", 1.0)
        add(5.24, "c.swing", "s", 0.9)
        add(BLADES[0][0], "s.cast", "s", 1.0)                      # 響刃：発生 → 幻に命中 → 余韻
        add(BLADES[0][1], "s.hit", "r", 0.8)
        add(BLADES[0][1] + 0.12, "s.tail", "r", 0.8)
        add(PHANTOM[0], "illusion.pierce", "r", 1.1)
        add(PHANTOM[0] + 0.02, "r.vanish", "r", 1.0)
        add(PHANTOM[1] - 0.12, "r.appear", "r", 1.0)
        add(RING[0], "r.ring.open", "s", 1.1)
        add(RING[0] + 0.04, "r.circle.spin", "s", 0.9, RING[1])
        add(RING[1], "r.laser.fire", "s", 1.2)
        add(ULT["charge"], "r.ult.charge", "r", 1.0, ULT["rain"][0])
        add(ULT["circle"], "r.circle.appear", "s", 1.2)
        add(ULT["circle"] + 0.1, "r.ult.riser", "r", 0.9)
        add(ULT["circle"] + 0.05, "r.circle.spin", "s", 1.1, ULT["big"])
        for tr in ULT["rain"]:
            add(tr - 0.06, "r.laser.fire", "s", 0.9)
        add(ULT["big"] - 0.04, "r.ult.fire", "r", 1.2)
        add(10.36, "c.bodyfall", "s", 1.2)
        add(10.48, "c.bounce", "s", 0.8)
        for b in BEATS:
            add(b, "c.bodyfall", "s", 0.7)
            add(b + 0.16, "c.bodyfall", "s", 0.45)
        add(AWAKE_HINT, "r.ring.open", "s", 0.8)
        add(13.30, "c.swing", "r", 0.4)
    else:
        add(2.7, "c.step", "s", 0.5)
        add(AWAKE - 0.6, "r.ult.riser", "s", 0.9)
        add(AWAKE, "r.final", "s", 0.9)
        add(AWAKE, "r.ring.open", "s", 1.3)
        add(AWAKE + 0.05, "k.ult.loop", "s", 0.35, AWAKE + 1.6)
        add(MUKYO[0], "s.wall.up", "s", 0.8)
        add(SILENCE[0], "s.mukyo.in", "s", 1.0)                    # 吸い込まれて、ぷつりと消える
        for ts, tg in R_SHOTS:
            add(ts, "r.laser.fire", "r", 1.0)
        # 無響の間（SILENCE）は音を置かない → 無音
        add(SILENCE[1], "r.laser.fade", "s", 0.8)
        add(SILENCE[1], "s.mukyo.out", "s", 1.0)
        add(CLONE_T, "r.clone", "r", 1.0)
        add(PING, "s.ping", "s", 1.0)
        add(PING + 0.3, "illusion.pierce", "r", 1.0)
        for j, (tb, th, s) in enumerate(BLADES):                   # 三連：発生（音程が上がる）→ 命中（HITS）→ 余韻
            add(tb - 0.06, "c.swing", "s", 0.9)
            add(tb, ("s.cast", "s.cast2", "s.cast3")[j], "s", (0.9, 1.0, 1.2)[j])
            add(th + 0.12, "s.tail", "r", (0.6, 0.75, 1.1)[j])
        add(RING[0], "r.ring.open", "s", 1.0)
        add(RING[0] + 0.13, "s.wall.up", "s", 1.0)
        add(RING[0] + 0.2, "s.wall.hum", "s", 1.0, RING[2] + 0.25)
        add(RING[1], "r.laser.fire", "s", 1.1)
        add(RING[2], "r.laser.block", "s", 1.0)
        add(RING[2], "s.wall.block", "s", 1.3)
        add(RING[2] + 0.1, "s.tail", "s", 0.7)
        add(COL["start"], "s.cast3", "s", 1.2)                     # 共鳴崩：発生 → 地鳴りと共鳴が高まる
        add(COL["start"] + 0.05, "s.col.rumble", "r", 1.0, COL["final"])
        add(COL["start"] + 0.05, "s.col.rise", "r", 1.0, COL["final"])
        add(COL["start"] + 0.1, "r.ult.riser", "r", 0.7)
        add(COL["crack"] + 0.12, "s.col.float", "r", 1.0)            # 破片が浮く
        add(COL["final"] + 0.15, "s.col.tail", "r", 1.0)             # 余韻
        add(COL["final"] + 0.40, "c.bodyfall", "r", 1.2)
        add(COL["final"] + 0.52, "c.bounce", "r", 0.8)
    return C


HIT_SOUNDS = {
    "block": [("r.guard", 0.6), ("s.wall.block", 1.0)], "pierce": [("r.laser.impact", 1.2), ("k.barrier.break", 0.6)],
    "ring": [("r.ring.hit", 1.3)], "rain": [("r.laser.impact", 0.9)], "ult": [("r.final", 1.3), ("r.laser.impact", 1.0)],
    "blade": [("s.hit", 1.0)], "blade3": [("s.hit3", 1.2), ("k.palm.hit", 0.6)],
    "reflect": [("r.laser.impact", 1.1), ("k.palm.hit", 0.7)], "crack": [("s.col.crack", 1.1)],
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
        _, xr, xs, cam, vw = track[min(i, len(track) - 1)]
        x = {"r": xr, "s": xs}.get(who, cam)
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        if CONT and PART == 2 and t < START2:
            continue
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, pan_at(i, who), s, dur)
    for t, who, kind, fl, stop, amp in HITS:
        i = out_frame(t)
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, i / FPS, pan_at(i, who), s)
    last = {}
    sil = (out_frame(SILENCE[0]) / FPS, out_frame(SILENCE[1]) / FPS) if PART == 2 else (99, 99)
    for i, who, ev, _ in events:
        if sil[0] <= i / FPS < sil[1]:
            continue
        if ev == "step":
            if i - last.get(who, -99) >= 6:
                mix.play("c.step", i / FPS, pan_at(i, who), 0.35)
                last[who] = i
        else:
            mix.play("c.land", i / FPS, pan_at(i, who), 0.8)
    vf = lambda k: k / FPS
    if PART == 1:
        mix.play("ui.whoosh", 0.0, 0.0, 1.0)
        mix.play("ui.seam", vf(vs_intro.F_SEAM), 0.1, 1.0)
        mix.play("ui.name", vf(vs_intro.F_NAME), -0.6, 1.0)
        mix.play("ui.name", vf(vs_intro.F_NAME + 5), 0.6, 1.0)
        mix.play("ui.vs", vf(vs_intro.F_VS), 0.0, 1.2)
        mix.play("ui.whoosh", vf(vs_intro.F_OUT), 0.0, 1.0)
        mix.play("ui.fight", INTRO_END - 0.05, 0.0, 1.0)
        if not CONT:                                           # 「つづく」の音
            tf = out_frame(FREEZE) / FPS
            mix.play("ui.seam", tf, 0.0, 1.2)
            mix.play("ui.whoosh", tf + 0.25, 0.4, 1.0)
            mix.play("ui.name", tf + 0.45, 0.4, 1.2)
            mix.play("c.bodyfall", tf + 0.7 + 0.8 * 0.42, 0.0, 0.8)
            mix.play("c.bodyfall", tf + 0.7 + 0.8 * 0.62, 0.0, 0.8)
            mix.play("ui.name", tf + 1.3, 0.4, 0.8)
    elif not CONT:
        mix.play("ui.seam", 0.05, 0.0, 1.1)
        mix.play("c.bodyfall", 0.3 + 0.9 * 0.47, 0.0, 0.8)
        mix.play("c.bodyfall", 0.3 + 0.9 * 0.55, 0.0, 0.8)
        mix.play("ui.name", 1.0, 0.0, 1.1)
        mix.play("ui.whoosh", 1.85, 0.0, 1.0)
    for tc, _, _, _, sd in CUTS:
        ic = out_frame(tc)
        mix.play("ui.seam", vf(ic), 0.3 * sd, 1.0)
        mix.play("ui.whoosh", vf(ic + 2), 0.3 * sd, 0.9)
        mix.play("ui.name", vf(ic + 12), -0.3 * sd, 1.1)
        mix.play("ui.whoosh", vf(ic + CUT_N - 8), 0.0, 0.7)
    if t_ko is not None:
        mix.play("ko", t_ko, 0.0, 1.0)
    res = mix.render(wav, n / FPS)
    if PART == 2:                                    # 無響：その間は全体の音（持続音・残響まで）をほぼ無音に落とす
        import wave as _w
        with _w.open(wav) as w_:
            sr_, x_ = w_.getframerate(), np.frombuffer(w_.readframes(w_.getnframes()), np.int16).reshape(-1, 2).astype(np.float32)
        a_, b_ = int(sil[0] * sr_), int(sil[1] * sr_)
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
    if "full" in sys.argv[1:2]:                                 # 第一部と第二部を一本につなげる → out/fight7.mp4
        me = os.path.abspath(__file__)
        for p_ in ("1", "2"):
            subprocess.run([sys.executable, me, p_, "--cont"], check=True)
        lst = os.path.join(out, "_fight7_list.txt")
        with open(lst, "w") as f:
            f.write(f"file '_fight7_cont1_video.mp4'\nfile '_fight7_cont2_video.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        os.path.join(out, "_fight7_full_video.mp4")], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(out, "_fight7_cont1_sfx.wav"),
                        "-i", os.path.join(out, "_fight7_cont2_sfx.wav"), "-filter_complex",
                        "[0:a][1:a]concat=n=2:v=0:a=1[a]", "-map", "[a]", os.path.join(out, "fight7_sfx.wav")], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(out, "_fight7_full_video.mp4"),
                        "-i", os.path.join(out, "fight7_sfx.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        "-shortest", os.path.join(out, "fight7.mp4")], check=True)
        for f in os.listdir(out):
            if f.startswith("_fight7_"):
                os.remove(os.path.join(out, f))
        return
    tag = f"fight7_part{PART}" if not CONT else f"_fight7_cont{PART}"
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]]
        if not ts:
            ts = ([1.5, 2.9, 3.27, 3.6, 4.1, 4.3, 4.6, 5.3, 5.6, 5.88, 6.1, 6.5, 6.88, 6.93, 7.4, 8.0, 8.4, 8.9, 9.3, 9.6,
                   9.87, 9.95, 10.5, 11.5, 12.2, 12.5, 13.0, 13.3, 13.5, 14.5, 15.5] if PART == 1 else
                  [0.5, 1.4, 2.1, 2.6, 3.0, 3.1, 3.4, 3.8, 4.0, 4.3, 4.7, 5.0, 5.35, 5.5, 5.9, 6.1, 6.25, 6.42, 6.8, 7.4,
                   8.0, 8.35, 8.5, 8.62, 8.92, 9.2, 9.6, 9.9, 10.02, 10.4, 11.2, 12.5])
        sheet(ts, os.path.join(out, f"{tag}_sheet.png"))
        return
    silent = os.path.join(out, f"_{tag}_video.mp4" if not CONT else f"{tag}_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, track, t_ko, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, f"{tag}_sfx.wav")
    print("音：", make_audio(track, t_ko, n, events, wav))
    if CONT:
        return
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "256k", "-shortest", os.path.join(out, f"{tag}.mp4")], check=True)
    os.remove(silent)


if __name__ == "__main__":
    main()
