# -*- coding: utf-8 -*-
"""特別戦：銀霆（ぎんてい）vs 紺星（こんせい）— 約15秒・60fps・横 1920×1080・効果音つき。

  python3 fight3.py   → out/fight3.mp4（＋コマ送りシート）

左：銀霆（雷の魔術師・余裕の笑み）／右：紺星（蒼い魔力と結晶の魔術師・冷静）。2人とも体術も使う。
■ 流れ（動きの時計）
  0.0–1.3   にらみ合い＋対戦表示
  1.3–2.2   銀霆「雷の奔流」→ 紺星は跳んでかわし、空中から結晶の矢を3本 → 銀霆は雷の身のこなしでかわす
  2.2–3.1   銀霆が雷の速さで踏み込み3連撃 → 紺星は六角の障壁で2発受けるが、蹴りで障壁ごと割られる
  3.1–4.2   紺星の反撃「魔力掌打」→ 銀霆は吹き飛ぶが、着地して笑う
  4.2–5.8   紺星「魔法陣展開」→ 結晶の棘が噴き出す前に銀霆は跳ぶ → 空から落雷3発（障壁で2発防ぐが3発目が通る）
  5.8–7.1   2人が同時に踏み込み、掌と掌がぶつかって弾き合う
  7.1–8.6   銀霆「電磁展開」／紺星は足もとに魔法陣 → 力を溜める
  8.6–11.0  必殺のぶつかり合い：銀霆「雷霆の咆哮」vs 紺星「蒼耀の奔流」。押し合いの点が行き来し、最後に紺星が押し切る
  11.0–14.2 銀霆は吹き飛ばされて倒れる。決着の表示（実際の動画はヒットストップ込みで約15秒）
全フレームで2人とも関節の可動域を検査する。
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim
import effects
import hud
import speedfx
import vfx_layer
import ginei
import konsei
import poses
import rig7
import sound
import stage
from anim import (FPS, GROUND, TOP, MKey, Spring, ease, lerp, silhouette, bloom, compose_stage, shift, SHAKE,
                  BODY_FAST, OUT_W, OUT_H)
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
DURATION = 14.2
CX = stage.SW // 2            # 舞台の中央（世界の x=0）
G = poses.ANKLE_Y
LEGS = (rig7.THIGH, rig7.SHIN)
NAME_L, NAME_R = "銀霆", "紺星"
TITLE = "特別戦"
WINNER = NAME_R

# ------------------------------------------------------------------ ポーズ（2人共通の骨格。左向き＝前が -x）
B = rig7.STAND


def Pz(**o):
    p = dict(B)
    p.update(o)
    return p


STANCE = Pz(lean=4, hip=(0, -26.5), f_foot=(-7, G), b_foot=(7, G), f_up=140, f_low=230, b_up=110, b_low=200)
WINDUP = Pz(lean=-6, hip=(1, -26.5), f_foot=(-8, G), b_foot=(7, G), f_up=60, f_low=160, b_up=120, b_low=200)
CAST = Pz(lean=8, hip=(-2, -26), f_foot=(-10, G), b_foot=(7, G), f_up=180, f_low=184, b_up=70, b_low=110, face="shout")
CAST2 = Pz(lean=14, hip=(-3, -25), f_foot=(-12, G), b_foot=(8, G), f_up=178, f_low=182, b_up=172, b_low=178, face="shout")
STRAIN = Pz(lean=4, hip=(1, -24), f_foot=(-10, G), b_foot=(10, G), f_up=176, f_low=180, b_up=170, b_low=176, face="shout")
CHARGE = Pz(lean=-4, hip=(0, -26), f_foot=(-8, G), b_foot=(8, G), f_up=140, f_low=150, b_up=45, b_low=50, face="closed")
CHARGE_UP = Pz(lean=-8, hip=(0, -27.5), f_foot=(-6, G), b_foot=(6, G), f_up=215, f_low=240, b_up=210, b_low=238, face="closed")
CIRCLE = Pz(lean=8, hip=(-1, -26), f_foot=(-8, G), b_foot=(7, G), f_up=150, f_low=165, b_up=140, b_low=150, face="closed")
GUARD = Pz(lean=-6, hip=(1, -26), f_foot=(-6, G), b_foot=(7, G), f_up=170, f_low=200, b_up=120, b_low=200)
HIT = Pz(lean=-18, hip=(2, -25.5), f_foot=(-4, G), b_foot=(8, G), f_up=140, f_low=170, b_up=120, b_low=150, face="shout")
SLIDE = Pz(lean=14, hip=(0, -20), f_foot=(-9, G), b_foot=(9, G), f_up=110, f_low=130, b_up=60, b_low=90)
CROUCH = Pz(lean=18, hip=(0, -19.5), f_foot=(-8, G), b_foot=(6, G), f_up=100, f_low=110, b_up=70, b_low=95)
BACKSTEP = Pz(lean=-10, hip=(3, -24.5), f_foot=(-5, G), b_foot=(10, G), f_up=120, f_low=200, b_up=80, b_low=120)
DASH = Pz(lean=28, hip=(-5, -23), f_foot=(-14, G), b_foot=(10, G), f_up=70, f_low=95, b_up=60, b_low=85)
PALM = Pz(lean=14, hip=(-3, -25), f_foot=(-12, G), b_foot=(7, G), f_up=182, f_low=186, b_up=130, b_low=230, face="shout")
PALM2 = Pz(lean=16, hip=(-4, -25), f_foot=(-12, G), b_foot=(7, G), b_up=180, b_low=186, f_up=140, f_low=240, face="shout")
CHAMBER = dict(B, lean=-10, hip=(1, -28), b_foot=(5, G), f_thigh=175, f_shin=100, f_up=150, f_low=240, b_up=120, b_low=220)
KICK = dict(B, lean=-20, hip=(1.5, -28.5), b_foot=(5, G), f_thigh=216, f_shin=212, f_up=165, f_low=185, b_up=58, b_low=80,
            face="shout")
JUMP = dict(B, lean=4, hip=(0, -28.5), f_thigh=160, f_shin=95, b_thigh=125, b_shin=70, f_up=150, f_low=200,
            b_up=110, b_low=170)
AIR_THROW = dict(B, lean=10, hip=(0, -28.5), f_thigh=130, f_shin=90, b_thigh=100, b_shin=70, f_up=150, f_low=152,
                 b_up=90, b_low=130, face="shout")
AIR_CALL = dict(B, lean=-6, hip=(0, -28.5), f_thigh=140, f_shin=90, b_thigh=110, b_shin=80, f_up=225, f_low=245,
                b_up=215, b_low=240, face="shout")
BLOWN = dict(B, lean=-28, hip=(0, -28.5), f_thigh=110, f_shin=90, b_thigh=95, b_shin=80, f_up=200, f_low=215,
             b_up=150, b_low=170, face="closed")
LIE = dict(B, lean=0, hip=(0, -28.5), f_thigh=96, f_shin=92, b_thigh=86, b_shin=84, f_up=200, f_low=214,
           b_up=150, b_low=170, face="closed")


def W(p, **o):
    q = dict(p)
    q.update(o)
    return q


# ------------------------------------------------------------------ タイムライン
GX0, KX0 = -46, 46
LIE_Y = 25            # 横たわったとき（rot 90）に腰が床すれすれになる原点の高さ


# ------------------------------------------------------------------ 中盤の攻防（20 秒版で 7.0 秒に差し込む 5 秒）
INS_T, INS = 7.0, 5.0


def _shift(keys, new):
    """INS_T 以降の元のキーを INS 秒後ろへずらし、差し込みのキー new（相対時刻）を足す"""
    for k in keys:
        if k.t >= INS_T - 1e-9:
            k.t += INS
    keys += [MKey(INS_T + t, p, pos, rot, sq, e) for t, p, pos, rot, sq, e in new]
    keys.sort(key=lambda k: k.t)
    return keys


def ginei_mid():
    return [  # (相対秒, ポーズ, 位置, 回転, つぶれ, 緩急)
        (0.00, STANCE, (-40, 0), 0, 0, "io"),
        (0.20, W(CROUCH, lean=22, face="shout"), (-40, 0), 0, 0, "out"),       # 低く構えて
        (0.32, DASH, (-14, 0), 0, 0, "in2"),                                    # 雷速で踏み込む（矢の下をくぐる）
        (0.42, W(JUMP, lean=10), (-4, -18), 0, 0, "out2"),                      # 最後の矢を跳んでかわす
        (0.56, DASH, (14, 0), 0, 0, "in2"),
        (0.66, PALM, (18, 0), 0, 0, "in"),                                      # 掌打（障壁）
        (0.74, W(STANCE, lean=10), (18, 0), 0, 0, "io"),
        (0.82, PALM2, (18, 0), 0, 0, "in"),                                     # 掌打 2（障壁）
        (0.90, CHAMBER, (18, 0), 0, 0, "io"),
        (1.00, KICK, (18, 0), 0, 0, "in"),                                      # 蹴り（障壁に押し返される）
        (1.14, W(STANCE, lean=-8), (14, 0), 0, 0, "out"),
        (1.36, W(STANCE, face="normal"), (14, 0), 0, 0, "io"),
        (1.46, W(CROUCH, lean=20), (14, 0), 0, 0, "io"),                        # 足もとの陣に気づいて沈む
        (1.56, JUMP, (2, -34), 0, 0, "out2"),                                   # 跳んで棘をかわす
        (1.78, AIR_CALL, (-8, -46), 0, 0, "out"),                               # 空から雷を呼ぶ
        (2.30, W(AIR_CALL, lean=-2), (-12, -44), 0, 0, "io"),
        (2.50, JUMP, (-16, -16), 0, 0, "in2"),
        (2.60, CROUCH, (-18, 0), 0, 0, "in2"),
        (2.85, STANCE, (-18, 0), 0, 0, "out"),
        (3.20, W(STANCE, face="shout"), (-18, 0), 0, 0, "io"),                  # 笑う
        (3.34, W(CROUCH, lean=20), (-18, 0), 0, 0, "io"),
        (3.46, JUMP, (-8, -30), 0, 0, "out2"),                                  # 2 人とも跳ぶ
        (3.62, AIR_THROW, (2, -38), 0, 0, "in"),
        (3.70, AIR_THROW, (4, -38), 0, 0, "in"),                                # 空中で掌がぶつかる
        (3.86, BLOWN, (-14, -26), 0, 0, "out2"),
        (4.10, JUMP, (-30, -8), 0, 0, "in2"),
        (4.22, SLIDE, (-36, 0), 0, 0, "in2"),
        (4.60, STANCE, (-40, 0), 0, 0, "out"),
        (4.99, STANCE, (-40, 0), 0, 0, "io"),
    ]


def konsei_mid():
    return [
        (0.00, STANCE, (56, 0), 0, 0, "io"),
        (0.18, W(CAST, f_up=60, f_low=160), (56, 0), 0, 0, "io"),              # 結晶の矢を 3 本
        (0.25, CAST, (56, 0), 0, 0, "in"),
        (0.33, W(CAST, f_up=150, f_low=200), (56, 0), 0, 0, "io"),
        (0.41, CAST, (56, 0), 0, 0, "in"),
        (0.52, GUARD, (54, 0), 0, 0, "io"),                                     # 六角の障壁
        (0.66, GUARD, (54, 0), 0, 0, "io"),
        (0.72, W(GUARD, lean=-10), (56, 0), 0, 0, "out"),
        (0.82, GUARD, (56, 0), 0, 0, "io"),
        (0.88, W(GUARD, lean=-10), (58, 0), 0, 0, "out"),
        (1.00, GUARD, (58, 0), 0, 0, "io"),
        (1.10, W(GUARD, lean=-12), (62, 0), 0, 0, "out"),                      # 蹴りを受けて押されるが、障壁で弾く
        (1.24, CIRCLE, (62, 0), 0, 0, "io"),                                    # 銀霆の足もとに魔法陣
        (1.52, CHARGE_UP, (62, 0), 0, 0, "in"),                                 # 棘
        (1.86, STANCE, (62, 0), 0, 0, "io"),
        (1.95, BACKSTEP, (70, 0), 0, 0, "out2"),                                # 落雷をかわす
        (2.12, STANCE, (70, 0), 0, 0, "io"),
        (2.16, SLIDE, (56, 0), 0, 0, "out2"),                                   # 2 発目は前へ滑ってかわす
        (2.42, STANCE, (54, 0), 0, 0, "io"),
        (3.20, STANCE, (54, 0), 0, 0, "io"),
        (3.34, W(CROUCH, lean=20), (54, 0), 0, 0, "io"),
        (3.46, JUMP, (40, -30), 0, 0, "out2"),
        (3.62, AIR_THROW, (30, -38), 0, 0, "in"),
        (3.70, AIR_THROW, (28, -38), 0, 0, "in"),
        (3.86, BLOWN, (46, -26), 0, 0, "out2"),
        (4.10, JUMP, (52, -8), 0, 0, "in2"),
        (4.22, SLIDE, (56, 0), 0, 0, "in2"),
        (4.60, STANCE, (56, 0), 0, 0, "out"),
        (4.99, STANCE, (56, 0), 0, 0, "io"),
    ]


def ginei_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (GX0, 0))
    add(0.70, W(STANCE, hip=(0, -26.2)), (GX0, 0))
    add(1.20, STANCE, (GX0, 0))
    add(1.30, WINDUP, (GX0, 0))                                       # 雷の奔流：手を引く
    add(1.40, CAST, (GX0, 0), ease="in")                              # 放つ
    add(1.72, CAST, (GX0, 0))
    add(1.84, BACKSTEP, (-60, 0), ease="out2")                        # 結晶の矢をかわす
    add(2.02, W(BACKSTEP, lean=-4), (-62, 0))
    add(2.16, STANCE, (-56, 0))
    add(2.26, DASH, (-30, 0), ease="in2")                             # 雷の速さで踏み込む
    add(2.42, W(PALM, f_up=150, f_low=220), (10, 0), ease="out")
    add(2.48, PALM, (12, 0), ease="in")                               # 掌打 1（障壁）
    add(2.56, W(STANCE, lean=10), (12, 0))
    add(2.64, PALM2, (12, 0), ease="in")                              # 掌打 2（障壁）
    add(2.72, CHAMBER, (12, 0))
    add(2.80, KICK, (12, 0), ease="in")                               # 蹴りで障壁ごと割る
    add(2.92, STANCE, (12, 0), ease="out")
    add(3.22, W(STANCE, face="normal"), (12, 0))
    add(3.30, HIT, (10, 0), ease="in")                                # 魔力掌打を受ける
    add(3.44, BLOWN, (-2, -14), ease="out2")
    add(3.64, W(BLOWN, lean=-14), (-16, -10))
    add(3.78, SLIDE, (-22, 0), ease="in2")
    add(4.00, CROUCH, (-27, 0), ease="out")
    add(4.30, W(CROUCH, face="shout", lean=12), (-27, 0))             # 笑う
    add(4.55, W(CROUCH, hip=(0, -17.5), lean=20), (-27, 0))           # 足もとの魔法陣に気づき、沈む
    add(4.66, JUMP, (-25, -28), ease="out2")                          # 跳ぶ（棘をかわす）
    add(4.86, AIR_CALL, (-23, -44), ease="out")                       # 空から雷を呼ぶ
    add(5.32, W(AIR_CALL, lean=-2), (-21, -42))
    add(5.46, JUMP, (-20, -18), ease="in2")
    add(5.56, CROUCH, (-19, 0), ease="in2")
    add(5.78, STANCE, (-18, 0), ease="out")
    add(6.00, DASH, (-12, 0), ease="in2")                             # 同時に踏み込む
    add(6.18, PALM, (-6, 0), ease="in")                               # 掌と掌がぶつかる
    add(6.32, HIT, (-12, 0), ease="out")
    add(6.58, SLIDE, (-34, 0), ease="out")
    add(7.00, STANCE, (-40, 0))
    add(7.20, CHARGE, (-40, 0))                                       # 電磁展開
    add(8.00, CHARGE_UP, (-40, 0))
    add(8.45, W(WINDUP, b_up=60, b_low=150), (-40, 0))
    add(8.60, CAST2, (-40, 0), ease="in")                             # 雷霆の咆哮
    add(9.80, W(CAST2, lean=16), (-38, 0))
    add(10.50, STRAIN, (-44, 0))                                      # 押し返される
    add(10.95, W(STRAIN, lean=0, hip=(2, -24)), (-48, 0))
    add(11.02, HIT, (-50, 0), ease="in")                              # 呑まれる
    add(11.16, BLOWN, (-62, -18), rot=30, ease="out2")
    add(11.44, W(BLOWN, lean=-20), (-78, -8), rot=70)
    add(11.62, LIE, (-84, LIE_Y), rot=90, squash=0.25, ease="in2")
    add(11.72, W(LIE, f_up=220, f_low=240), (-86, LIE_Y - 5), rot=96, squash=-0.08, ease="out2")
    add(11.84, LIE, (-87, LIE_Y), rot=90, squash=0.1, ease="in2")
    add(12.0, LIE, (-87, LIE_Y), rot=90, ease="out")
    add(DURATION, LIE, (-87, LIE_Y), rot=90)
    return _shift(k, ginei_mid())


def konsei_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (KX0, 0))
    add(0.70, W(STANCE, hip=(0, -26.2)), (KX0, 0))
    add(1.20, STANCE, (KX0, 0))
    add(1.32, W(CROUCH, lean=10, hip=(0, -21)), (KX0, 0))             # 光線を見て沈む
    add(1.44, JUMP, (44, -40), ease="out2")                          # 跳んでかわす
    add(1.62, AIR_THROW, (42, -46), ease="out")                       # 空中から結晶の矢
    add(1.72, W(AIR_THROW, b_up=150, b_low=152, f_up=100, f_low=150), (42, -46))
    add(1.84, W(AIR_THROW, f_up=150, f_low=152), (41, -44))
    add(1.98, JUMP, (40, -30))
    add(2.14, CROUCH, (40, 0), ease="in2")
    add(2.30, STANCE, (40, 0), ease="out")
    add(2.42, GUARD, (40, 0))                                         # 六角の障壁
    add(2.48, GUARD, (40, 0))
    add(2.56, W(GUARD, lean=-10), (43, 0), ease="out")
    add(2.64, GUARD, (43, 0))
    add(2.72, W(GUARD, lean=-10), (46, 0), ease="out")
    add(2.80, GUARD, (46, 0))
    add(2.92, HIT, (54, 0), ease="out")                               # 障壁ごと蹴り割られる
    add(3.06, SLIDE, (58, 0), ease="out")
    add(3.18, W(PALM, f_up=60, f_low=160), (52, 0), ease="in2")       # 反撃：踏み込んで掌を引き
    add(3.30, PALM, (48, 0), ease="in")                               # 魔力掌打
    add(3.46, STANCE, (48, 0), ease="out")
    add(4.20, CIRCLE, (48, 0))                                        # 魔法陣展開（銀霆の足もと）
    add(4.62, CHARGE_UP, (48, 0), ease="in")                          # 棘を噴き出させる
    add(4.92, GUARD, (48, 0))                                         # 落雷を障壁で受ける
    add(5.15, W(GUARD, lean=-10), (49, 0))
    add(5.30, W(GUARD, lean=-10), (49, 0))
    add(5.40, HIT, (53, 0), ease="out")                               # 3発目が通る
    add(5.56, SLIDE, (55, 0), ease="out")
    add(5.80, STANCE, (54, 0))
    add(6.00, DASH, (46, 0), ease="in2")
    add(6.18, PALM, (38, 0), ease="in")
    add(6.32, HIT, (44, 0), ease="out")
    add(6.58, SLIDE, (54, 0), ease="out")
    add(7.00, STANCE, (56, 0))
    add(7.20, CIRCLE, (56, 0))                                        # 魔法陣を足もとに
    add(8.00, CHARGE_UP, (56, 0))
    add(8.45, W(WINDUP, b_up=60, b_low=150), (56, 0))
    add(8.60, CAST2, (56, 0), ease="in")                              # 蒼耀の奔流
    add(9.10, STRAIN, (58, 0))                                        # 押される
    add(9.80, STRAIN, (61, 0))
    add(10.20, CAST2, (57, 0))                                        # 押し返す
    add(10.80, W(CAST2, lean=20, hip=(-5, -24.5), f_foot=(-14, G)), (50, 0))
    add(11.02, W(CAST2, lean=20, hip=(-5, -24.5), f_foot=(-14, G)), (47, 0))   # 押し切る
    add(11.40, W(CAST, lean=6), (47, 0), ease="out")
    add(12.20, W(STANCE, face="closed"), (47, 0))
    add(DURATION, W(STANCE, face="closed"), (47, 0))
    return _shift(k, konsei_mid())


def ksample(ks, t):
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    if i + 1 >= len(ks):
        return a.pose, a.pos, a.rot, a.squash
    b = ks[i + 1]
    u = ease(b.ease, (t - a.t) / (b.t - a.t))
    mix = lambda x, y: x + (y - x) * u
    return (lerp(a.pose, b.pose, u, LEGS), (mix(a.pos[0], b.pos[0]), mix(a.pos[1], b.pos[1])),
            mix(a.rot, b.rot), mix(a.squash, b.squash))


# ------------------------------------------------------------------ 描画
def draw_char(mod, pose, pos, rot, sq_x, sq_y, flipped, flash=False):
    """(画像, 左上の舞台座標, 腰の舞台座標, 前の手の舞台座標)"""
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
    # 前の手（肩→肘→手首→手）
    lean = r["lean"]
    up = math.radians(-90 - lean)
    shx = r["hip"][0] + math.cos(up) * 13.2 + math.cos(up + math.pi / 2) * -0.6
    shy = r["hip"][1] + math.sin(up) * 13.2 + math.sin(up + math.pi / 2) * -0.6
    ex, ey = shx + math.cos(math.radians(r["f_up"])) * 7.2, shy + math.sin(math.radians(r["f_up"])) * 7.2
    hx2, hy2 = ex + math.cos(math.radians(r["f_low"])) * 8.5, ey + math.sin(math.radians(r["f_low"])) * 8.5
    hand = (CX + pos[0] + sgn * hx2, GROUND + pos[1] + hy2)
    return im, (sx - piv[0], sy - piv[1]), (sx, sy), hand


# ------------------------------------------------------------------ 出来事
# 当たり：(時刻, 誰が受けるか g/k, 種類, 光る F, 止める F, 揺れ)
HITS = [(2.48, "k", "barrier", 0, 3, 1), (2.64, "k", "barrier", 0, 3, 1), (2.80, "k", "break", 2, 5, 2),
        (3.30, "g", "blast", 2, 6, 2), (5.00, "k", "bolt_block", 0, 2, 1), (5.15, "k", "bolt_block", 0, 2, 1),
        (5.30, "k", "bolt_hit", 2, 5, 2), (6.18, "both", "clash", 1, 9, 3), (11.02, "g", "final", 3, 10, 3)]
SHARDS = [(1.66, 1.86, -40), (1.76, 1.96, -50), (1.86, 2.06, -58)]       # (撃つ, 着く, 着く場所の x)
BOLTS = [5.00, 5.15, 5.30]                                               # 落雷
G_BEAM = (1.40, 1.74)                                                    # 雷の奔流
CIRCLE_G, SPIKES_G = 4.30, 4.70                                          # 銀霆の足もとの魔法陣・棘
FIELD = (7.20, 8.60)                                                     # 電磁展開
ULT = (8.60, 11.02)                                                      # 必殺のぶつかり合い
SLAMS = [(11.62, 1.2), (11.84, 0.6)]
DUSTS = [(1.44, "k", 1.0), (2.14, "k", 0.9), (2.26, "g", 1.1), (3.78, "g", 1.0), (4.66, "g", 1.0), (5.56, "g", 0.9),
         (6.00, "g", 0.8), (6.00, "k", 0.8), (6.58, "g", 1.0), (6.58, "k", 1.0)]
SFX = [(1.30, "zap", 1.0, "g"), (1.40, "thunder", 0.6, "g"), (1.40, "beam", 0.34, "g"), (1.44, "step", 1.0, "k"),
       (2.26, "dash", 1.0, "g"), (2.27, "zap", 1.0, "g"), (2.42, "barrier", 1.0, "k"), (2.72, "swing", 1.3, "g"),
       (3.18, "cast", 1.0, "k"), (4.20, "circle", 1.0, "g"), (4.66, "step", 1.0, "g"), (4.86, "zap", 1.0, "g"),
       (6.00, "dash", 1.0, "g"), (7.20, "zap", 1.0, "g"), (7.25, "circle", 1.0, "k"), (7.80, "zap", 1.0, "g"),
       (8.30, "zap", 1.0, "g"), (8.60, "thunder", 1.2, "g"), (8.60, "clash", 2.45, "c"), (11.40, "zap", 1.0, "k")]


def clash_x(t, gh, kh):
    """必殺のぶつかり合いの点（世界ではなく舞台の x）。行ったり来たりして、最後に紺星が押し切る"""
    mid = (gh + kh) / 2
    u = t - ULT[0]
    if u < 1.2:
        return mid + 22 * ease("io", min(1, u / 1.2)) + math.sin(u * 23) * 1.5          # 銀霆が押す
    if u < 1.9:
        return mid + 22 - 22 * ease("io", (u - 1.2) / 0.7) + math.sin(u * 29) * 2       # 押し返す
    v = min(1, (u - 1.9) / (ULT[1] - ULT[0] - 1.9))
    return mid - (mid - gh - 4) * ease("in", v) + math.sin(u * 31) * 1.5                # 紺星が押し切る


# 20 秒版：差し込みより後の出来事を INS 秒ずらし、中盤の出来事を足す
_sh = lambda t: t + INS if t >= INS_T - 1e-9 else t
DURATION += INS
FIELD = tuple(_sh(t) for t in FIELD)
ULT = tuple(_sh(t) for t in ULT)
HITS = [(_sh(h[0]),) + tuple(h[1:]) for h in HITS]
SLAMS = [(_sh(t), a) for t, a in SLAMS]
DUSTS = [(_sh(t), w, z) for t, w, z in DUSTS]
SFX = [(_sh(t), k, z, w) for t, k, z, w in SFX]
I0 = INS_T
HITS += [(I0 + 0.66, "k", "barrier", 0, 3, 1), (I0 + 0.82, "k", "barrier", 0, 3, 1),
         (I0 + 1.00, "k", "barrier", 0, 5, 2), (I0 + 3.70, "both", "clash", 1, 9, 3)]
SHARDS += [(I0 + 0.25, I0 + 0.45, -30), (I0 + 0.33, I0 + 0.53, -22), (I0 + 0.41, I0 + 0.61, -6)]
BARRIERS = [2.42, 4.92, I0 + 0.58]                    # 障壁を出す時刻
SPIKE_TIMES = [SPIKES_G, I0 + 1.58]                   # 結晶の棘が噴き出す時刻
STRIKES_MISS = [(I0 + 1.95, 60), (I0 + 2.15, 70)]     # かわされる落雷：(時刻, 落ちる x)
DUSTS += [(I0 + 0.32, "g", 1.0), (I0 + 1.56, "g", 1.0), (I0 + 2.60, "g", 0.9), (I0 + 3.46, "g", 1.0),
          (I0 + 3.46, "k", 1.0), (I0 + 4.22, "g", 1.0), (I0 + 4.22, "k", 1.0), (I0 + 1.95, "k", 0.8)]
SFX += [(I0 + 0.30, "dash", 1.0, "g"), (I0 + 0.31, "zap", 1.0, "g"), (I0 + 0.56, "dash", 1.0, "g"),
        (I0 + 0.92, "swing", 1.3, "g"), (I0 + 1.30, "circle", 1.0, "g"), (I0 + 1.80, "zap", 1.0, "g"),
        (I0 + 3.40, "dash", 1.0, "g"), (I0 + 3.40, "dash", 1.0, "k")]


# ------------------------------------------------------------------ 文字
FONT = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"


def text_c(frame, txt, cx, cy, size, fill, alpha=255, stroke=8):
    lay = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(lay)
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(txt, font=f)
    d.text((cx - w / 2, cy - size / 2), txt, font=f, fill=fill + (alpha,), stroke_width=stroke, stroke_fill=(14, 16, 32, alpha))
    frame.alpha_composite(lay)


def _ease_out_back(u, k=1.6):
    u = max(0.0, min(1.0, u)) - 1
    return 1 + (k + 1) * u ** 3 + k * u ** 2


def intro_card(frame, t):
    """対戦表示：画面を暗く落とし、2人の色の帯が斜めに滑り込む → 名前が叩きつけられる → 稲妻で画面が裂けて VS"""
    if t >= 0.95:
        return
    Wf, Hf = frame.size
    lay = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(lay)
    out = max(0.0, (t - 0.75) / 0.2)                       # はける
    dim = int(120 * min(1, t / 0.1) * (1 - out))
    d.rectangle([0, 0, Wf, Hf], fill=(6, 8, 20, dim))
    slide = (1 - _ease_out_back(t / 0.16, 1.0)) * Wf + out ** 2 * Wf
    yb0, yb1, sl = 200, 400, 120                           # 帯の上下と傾き
    # 左の帯（銀霆の水色）と右の帯（紺星の青）
    d.polygon([(-slide, yb0), (Wf / 2 + 60 - slide, yb0), (Wf / 2 - 60 - slide, yb1), (-slide, yb1)],
              fill=(40, 120, 200, int(190 * (1 - out))))
    d.polygon([(Wf / 2 + 60 + slide, yb0), (Wf + slide, yb0), (Wf + slide, yb1), (Wf / 2 - 60 + slide, yb1)],
              fill=(40, 52, 170, int(190 * (1 - out))))
    for k in range(3):                                     # 帯の縁の細い光の線
        y = yb0 - 10 - k * 8
        d.line([(-slide, y), (Wf / 2 + 70 - slide - k * 20, y)], fill=(170, 230, 255, int(160 * (1 - out))), width=3)
        y = yb1 + 10 + k * 8
        d.line([(Wf / 2 - 70 + slide + k * 20, y), (Wf + slide, y)], fill=(120, 150, 255, int(160 * (1 - out))), width=3)
    frame.alpha_composite(lay)

    def slam(txt, cx, cy, t0, size, col, sx=0):
        if t < t0:
            return
        u = (t - t0) / 0.09
        sc = 1 + 1.6 * (1 - min(1, u)) ** 2               # 大きな文字から叩きつける
        jit = (8 * math.sin(t * 130) * max(0, 1 - (t - t0) / 0.14)) if u >= 1 else 0
        a = int(255 * min(1, u * 2) * (1 - out))
        text_c(frame, txt, cx + jit + sx, cy, int(size * sc), col, a, 10)
        if 1 <= u < 2.2:                                   # 着地の閃光
            fl = Image.new("RGBA", frame.size)
            ImageDraw.Draw(fl).rectangle([cx - 330, cy - 110, cx + 330, cy + 110],
                                         fill=(255, 255, 255, int(150 * (1 - (u - 1) / 1.2))))
            frame.alpha_composite(fl)

    so = out ** 2 * Wf
    text_c(frame, TITLE, Wf / 2, 150, 60, (230, 236, 250), int(255 * min(1, t / 0.2) * (1 - out)), 6)
    slam(NAME_L, Wf / 2 - 470, yb0 + (yb1 - yb0) / 2, 0.12, 160, (200, 240, 255), -so)
    slam(NAME_R, Wf / 2 + 470, yb0 + (yb1 - yb0) / 2, 0.24, 160, (150, 180, 255), so)
    tv = 0.38
    if t >= tv - 0.03:                                     # 画面を斜めに裂く稲妻
        u = min(1, (t - tv + 0.03) / 0.06)
        a = int(255 * max(0, 1 - (t - tv) / 0.5) * (1 - out))
        lay = Image.new("RGBA", frame.size)
        d = ImageDraw.Draw(lay)
        rng = np.random.default_rng(int(t * 60))
        x0, y0, x1, y1 = Wf / 2 + 240, -40, Wf / 2 - 240, Hf + 40
        pts = effects.jag(rng, x0, y0, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, 14, 40)
        d.line(pts, fill=(140, 220, 255, a), width=18, joint="curve")
        d.line(pts, fill=(255, 255, 255, a), width=6, joint="curve")
        for k in range(16):                                # 放射状の光
            ang = k * math.tau / 16 + t * 0.6
            r0, r1 = 150, 150 + 420 * min(1, (t - tv + 0.03) / 0.15)
            cx, cy = Wf / 2, yb0 + (yb1 - yb0) / 2
            d.line([(cx + math.cos(ang) * r0, cy + math.sin(ang) * r0), (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1)],
                   fill=(255, 236, 170, int(a * 0.5)), width=5)
        frame.alpha_composite(lay)
    if t >= tv:
        u = (t - tv) / 0.08
        sc = 1 + 2.2 * (1 - min(1, u)) ** 2
        a = int(255 * (1 - out))
        cy = yb0 + (yb1 - yb0) / 2
        size = int(200 * sc)
        text_c(frame, "VS", Wf / 2 - 7, cy, size, (110, 220, 255), int(a * 0.8), 0)     # 色ずれ（水色）
        text_c(frame, "VS", Wf / 2 + 7, cy, size, (255, 80, 110), int(a * 0.8), 0)      # 色ずれ（赤）
        text_c(frame, "VS", Wf / 2, cy, size, (255, 236, 160), a, 12)


# 技名の一覧（画面には出さない。チープに見えるため。演出・効果音の目安として残す）：(時刻, 誰, 属性, 技名, 必殺か)
SPELLS = [(1.28, "g", "雷魔法", "雷の奔流", False), (1.58, "k", "星晶魔法", "蒼晶の矢", False),
          (2.24, "g", "雷魔法", "迅雷", False), (2.40, "k", "星晶魔法", "六花の盾", False),
          (3.14, "k", "星晶魔法", "魔力掌打", False), (4.18, "k", "星晶魔法", "魔法陣展開", False),
          (4.70, "g", "雷魔法", "天雷招来", False), (7.18, "g", "雷魔法", "電磁展開", False),
          (7.22, "k", "星晶魔法", "星陣・蒼耀", False),
          (8.40, "g", "雷魔法", "雷霆の咆哮", True), (8.40, "k", "星晶魔法", "蒼耀の奔流", True)]
SPELL_COL = {"g": (90, 200, 255), "k": (100, 130, 255)}
HP_DMG = {"barrier": 0.02, "break": 0.14, "blast": 0.18, "bolt_block": 0.02, "bolt_hit": 0.14, "clash": 0.08}
HUD_ = hud.HUD(dict(name=NAME_L, mod=ginei, color=(150, 225, 255), flip=True),
               dict(name=NAME_R, mod=konsei, color=(110, 140, 255)))


def overlay(frame, t, t_ko):
    intro_card(frame, t)
    if 0.88 <= t < 1.45:
        hud.fight_card(frame, t - 0.88)
    if t >= t_ko:
        u = min(1, (t - t_ko) / 0.12)
        s = 1 + (1 - u) * 1.2
        text_c(frame, "決着", OUT_W / 2, 230, int(190 * s), (255, 236, 160), int(255 * u), 10)
        if t >= t_ko + 0.6:
            v = min(1, (t - t_ko - 0.6) / 0.25)
            text_c(frame, f"勝者　{WINNER}", OUT_W / 2, 400, 96, (110, 150, 255), int(255 * v), 7)


# ------------------------------------------------------------------ 組み立て
def fr(t):
    return round(t * FPS)


def build_frames():
    gk, kk = ginei_keys(), konsei_keys()
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    sfx_at = {}
    for t, kind, size, who in SFX:
        sfx_at.setdefault(fr(t), []).append((kind, size, who))
    dust_at = {}
    for t, who, size in DUSTS:
        dust_at.setdefault(fr(t), []).append((who, size))
    slam_at = {fr(t): a for t, a in SLAMS}

    springs = {c: (Spring(0.10, 0.16), Spring(0.08, 0.14)) for c in "gk"}     # 髪・コート/スカート
    zoom = Spring(0.10, 0.30, 1.2)
    bg = stage.background_ruins(TOP)
    SW, SH = bg.size
    hp = {"g": 1.0, "k": 1.0}
    lag = {"g": 1.0, "k": 1.0}
    lag_wait = {"g": 0, "k": 0}
    spells_at = {}
    for t_, who, attr, name, big in SPELLS:
        spells_at.setdefault(fr(t_), []).append((who, attr, name, big))
    active = []          # (出力時刻, 誰, 属性, 技名, 大きいか)
    fx = effects.FX(SW, SH, GROUND)
    rng = np.random.default_rng(41)
    frames, info, log = [], [], []
    hist = {"g": [], "k": []}
    prev = {"g": None, "k": None}
    flash = {"g": 0, "k": 0}
    pulse = {"g": 0.0, "k": 0.0}
    shake_left = shake_amp = sh_i = 0
    glow = None
    screen = None
    barrier = None
    circle = circle_k = None
    beams = None
    t_final_out = None
    camx, camy = float(CX), float(GROUND - 52)
    # ---- SVG のエフェクト（vfx/）と共通の高速表現（speedfx）
    clips = vfx_layer.Clips()
    bursts = vfx_layer.Bursts()
    speed = {"g": speedfx.Speed((150, 225, 255), seed=5), "k": speedfx.Speed((110, 140, 255), seed=8)}
    prev_hand = {"g": None, "k": None}
    live = {}                 # クリップが毎フレーム読む位置（手・ぶつかり合いの点など）
    impact_now = None
    KB, KC, KS, KP = 0.14, 0.16, 0.19, 0.11     # 画像 1px が舞台の何ドットか（光線・ぶつかり・落雷・魔法陣）
    B_ = vfx_layer.BEAM_PHASE
    f_src, stop_left, n_out = 0, 0, 0
    while f_src <= int(DURATION * FPS):
        f = n_out
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3]
            shake_left = max(stop_left + 4, 8)
            shake_amp = new_hit[4]
        stopped = stop_left > 0
        t = f_src / FPS

        # ---- 2人
        S = {}
        for c, ks, mod, flipped in (("g", gk, ginei, True), ("k", kk, konsei, False)):
            p, pos, rot, sq = ksample(ks, t)
            p = dict(p)
            hip_w = (pos[0] + (-1 if flipped else 1) * p["hip"][0], pos[1] + p["hip"][1])
            vx = vy = 0.0
            if prev[c] is not None and not stopped:
                vx, vy = hip_w[0] - prev[c][0], hip_w[1] - prev[c][1]
            prev[c] = hip_w
            fwd = vx if flipped else -vx            # 前へ進む速さ
            hsp, csp = springs[c]
            if not stopped:
                hsp.step(max(-4, min(9, fwd * 2.6 + abs(vy) * 1.4)))
                csp.step(max(-3, min(9, fwd * 3.0 + abs(vy) * 1.6)))
            p["hair"] = hsp.x + 0.6 * math.sin(f * 0.05 + (0 if c == "g" else 2))
            p["cape"] = csp.x
            pu = pulse[c]
            sxq, syq = (1 - pu) * (1 + sq * 0.6), (1 + pu * 0.5) * (1 - sq)
            im, xy, hip, hand = draw_char(mod, p, pos, rot, sxq, syq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            if stopped and hist[c]:
                spd = hist[c][-1][2]
            hist[c].append((im, xy, spd))
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, pose=p)
            if not stopped:
                pulse[c] *= 0.72
        gh, kh = S["g"]["hip"], S["k"]["hip"]
        fx.center2 = (gh[0], gh[1])
        live["ghand"], live["khand"] = S["g"]["hand"], S["k"]["hand"]
        live["cy"] = (S["g"]["hand"][1] + S["k"]["hand"][1]) / 2
        if fr(ULT[0]) <= f_src <= fr(ULT[1]):
            live["cxp"] = clash_x(t, S["g"]["hand"][0], S["k"]["hand"][0])
        elif f_src > fr(ULT[1]):
            live["cxp"] = gh[0] - 10                          # 押し切った光線が銀霆を呑む
        else:
            live["cxp"] = (S["g"]["hand"][0] + S["k"]["hand"][0]) / 2

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            for c in (("g", "k") if who == "both" else (who,)):
                hp[c] = 0.0 if kind == "final" else max(0.02, hp[c] - HP_DMG.get(kind, 0.1))
                lag_wait[c] = 24
            tg = "k" if who in ("k", "both") else "g"
            at = S[tg]["hip"]
            front = -1 if tg == "k" else 1       # 受ける側から見て、相手のいる向き
            hit_pt = (at[0] + front * 7, at[1] - 9)
            hdir = 0.0 if tg == "k" else math.pi  # 打たれた向き
            if fl > 0:
                ag = "g" if tg == "k" else "k"
                bp = hit_pt
                if kind == "clash":
                    bp = ((S["g"]["hand"][0] + S["k"]["hand"][0]) / 2, (S["g"]["hand"][1] + S["k"]["hand"][1]) / 2)
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[tg]["im"], S[tg]["xy"]), bp, hdir)
                bursts.add(f_src, bp, hdir, 1.8 if kind in ("final", "clash") else 1.2)
            else:
                bursts.add(f_src, hit_pt, hdir, 0.6)
            if kind in ("barrier", "bolt_block"):
                if barrier is not None and not barrier.dead:
                    pass
                fx.add(effects.Sparks(*hit_pt, math.pi if front < 0 else 0.0, 12, 4.0, 70, rng))
                glow = (hit_pt[0], hit_pt[1], 4, 4, 24)
                log.append((f, "barrier", hit_pt[0], 1.0))
            if kind == "break":
                if barrier is not None:
                    barrier.break_()
                    barrier = None
                flash["k"], pulse["k"] = fl + 1, 0.22
                fx.add(effects.Explosion(*hit_pt, 0.6, rng, color="elec"))
                fx.add(effects.Shockwave(*hit_pt, 0.0, 0.9, rng))
                glow = (hit_pt[0], hit_pt[1], 6, 6, 34)
                log += [(f, "crystal", hit_pt[0], 1.0), (f, "hit", hit_pt[0], 1.0)]
            if kind == "blast":
                fx.add(effects.Explosion(*hit_pt, 1.0, rng, color="ice"))
                fx.add(effects.Shockwave(*hit_pt, math.pi, 1.2, rng))
                fx.add(effects.Shards(*hit_pt, 14, 4.0, rng, dir=math.pi, spread=0.8))
                flash["g"], pulse["g"] = fl + 1, 0.25
                glow = (hit_pt[0], hit_pt[1], 8, 8, 40)
                log += [(f, "hit", hit_pt[0], 1.0), (f, "crystal", hit_pt[0], 1.0)]
            if kind == "bolt_hit":
                flash["k"], pulse["k"] = fl + 1, 0.22
                fx.add(effects.Explosion(at[0], at[1] - 8, 0.8, rng, color="elec"))
                log.append((f, "hit", at[0], 1.0))
            if kind == "clash":
                mid = ((S["g"]["hand"][0] + S["k"]["hand"][0]) / 2, (S["g"]["hand"][1] + S["k"]["hand"][1]) / 2)
                flash["g"] = flash["k"] = fl + 1
                pulse["g"] = pulse["k"] = 0.18
                fx.add(effects.Shockwave(*mid, 0.0, 1.6, rng))
                fx.add(effects.Shockwave(*mid, math.pi, 1.6, rng))
                fx.add(effects.Explosion(mid[0] - 3, mid[1], 0.8, rng, color="elec"))
                fx.add(effects.Explosion(mid[0] + 3, mid[1], 0.8, rng, color="ice"))
                for k in range(4):
                    a = rng.uniform(0, math.tau)
                    fx.add(effects.Bolt(*mid, mid[0] + math.cos(a) * 26, mid[1] + math.sin(a) * 18, 10, 2, 2, rng))
                glow = (mid[0], mid[1], 10, 10, 60)
                pass   # 画面全体の色は使わない（インパクトフレームで見せる）
                log += [(f, "big", mid[0], 1.0), (f, "thunder", mid[0], 0.8)]
            if kind == "final":
                fx.add(effects.Explosion(at[0], at[1] - 6, 2.6, rng, GROUND, color="ice"))
                fx.add(effects.Explosion(at[0] - 10, at[1] + 4, 1.2, rng, GROUND, color="ice"))
                fx.add(effects.Shards(at[0], at[1] - 6, 30, 6.0, rng))
                flash["g"], pulse["g"] = fl + 1, 0.3
                glow = (at[0], at[1], 12, 12, 80)
                pass
                log += [(f, "final", at[0], 1.0), (f, "crystal", at[0], 1.0)]
                t_final_out = n_out / FPS

        if not stopped:
            # ---- 雷の奔流（銀霆）
            if f_src == fr(G_BEAM[0]) - (B_["release"] - 15):
                clips.add("thunder", f_src, lambda fs: live["ghand"], KB, first=15, loop=B_["loop"],
                          hold_until=fr(G_BEAM[1]), outro=B_["outro"], length=150)
            # ---- 結晶の矢（紺星）→ 銀霆のいた所に刺さる
            for t0, t1, xg in SHARDS:
                if f_src == fr(t0):
                    h = S["k"]["hand"]
                    fx.add(effects.ShardShot(*h, CX + xg, GROUND - 2, fr(t1 - t0)))
                    log.append((f, "cast", h[0], 1.0))
                if f_src == fr(t1):
                    fx.add(effects.Spikes(CX + xg, GROUND, 3, 3, 12, rng))
                    fx.add(effects.Shards(CX + xg, GROUND - 4, 6, 3.0, rng))
                    log.append((f, "crystal", CX + xg, 1.0))
            # ---- 雷の踏み込み：通った跡に稲妻
            if (fr(2.26) <= f_src <= fr(2.42) or fr(I0 + 0.20) <= f_src <= fr(I0 + 0.66)) and f_src % 2 == 0:
                fx.add(effects.Bolt(gh[0] - 14, gh[1] + rng.uniform(-8, 8), gh[0], gh[1] + rng.uniform(-8, 8), 6, 1, 1, rng))
            # ---- 障壁
            if f_src in [fr(b) for b in BARRIERS]:
                barrier = fx.add(effects.Barrier(kh[0] - 9, kh[1] - 8, -1, 30, rng))
            # ---- 魔力掌打の光弾
            if f_src == fr(3.24):
                h = S["k"]["hand"]
                fx.add(effects.Orb(*h, gh[0] + 6, gh[1] - 8, 4, 4.5))
            # ---- 魔法陣（銀霆の足もと）→ 棘
            for ts in SPIKE_TIMES:
                if f_src == fr(ts) - 30:                      # 0.5 秒で陣を描き、棘が噴き出す
                    clips.add("spikes", f_src, (gh[0], GROUND), KP)
                if f_src == fr(ts):
                    log.append((f, "crystal", gh[0], 1.3))
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1)
            for tb, xb in STRIKES_MISS:                       # かわされる落雷（地面を打つ）
                if f_src == fr(tb) - 4:
                    clips.add("strike", f_src, (CX + xb, GROUND), KS)
                    log.append((f + 2, "thunder", CX + xb, 1.0))
                if f_src == fr(tb):
                    fx.add(effects.Dust(CX + xb, GROUND - 1, 0, 1.2, rng))
                    shake_left, shake_amp = max(shake_left, 6), max(shake_amp, 1)
            # ---- 落雷
            for tb in BOLTS:  # noqa
                if f_src == fr(tb) - 4:                          # 4 フレーム目で本流が地面に届く
                    tx = kh[0] + rng.uniform(-3, 3) - (7 if tb < BOLTS[-1] else 0)
                    clips.add("strike", f_src, (tx, GROUND), KS)
                    log.append((f + 2, "thunder", tx, 1.0))
            # ---- 電磁展開（銀霆のまわりに立つ稲妻）と紺星の魔法陣
            if f_src == fr(FIELD[0]):
                fx.add(effects.ElecField(fr(FIELD[1] - FIELD[0]) + 10, rng))
                circle_k = fx.add(effects.MagicCircle(kh[0], GROUND, 22, rng))
            if fr(FIELD[0]) < f_src < fr(FIELD[1]) and f_src % 5 == 0:
                x = gh[0] + rng.uniform(-26, 26)
                fx.add(effects.Bolt(x, GROUND - 1, x + rng.uniform(-6, 6), GROUND - rng.uniform(20, 46), 6, 1, 2, rng, 0.6))
            if fr(FIELD[0]) < f_src < fr(FIELD[1]) and f_src % 6 == 3:
                fx.add(effects.Shards(kh[0] + rng.uniform(-18, 18), GROUND - 2, 1, 2.0, rng, dir=-math.pi / 2, spread=0.3))
            # ---- 必殺のぶつかり合い
            if f_src == fr(ULT[0]) - B_["release"]:              # 溜めから見せる
                clips.add("thunder", f_src, lambda fs: live["ghand"], KB, loop=B_["loop"], hold_until=fr(ULT[1]),
                          outro=B_["outro"], length=lambda fs: max(4.0, live["cxp"] - live["ghand"][0]))
                clips.add("crystal", f_src, lambda fs: live["khand"], KB, loop=B_["loop"], hold_until=fr(ULT[1]) + 14,
                          outro=B_["outro"], flip=True, length=lambda fs: max(4.0, live["khand"][0] - live["cxp"]))
                if circle_k is not None:
                    circle_k.end()
            if f_src == fr(ULT[0]) + 4:
                clips.add("clash", f_src, lambda fs: (live["cxp"], live["cy"]), KC, loop=(0, 36), hold_until=fr(ULT[1]), outro=36)
            if fr(ULT[0]) <= f_src <= fr(ULT[1]):
                shake_left, shake_amp = max(shake_left, 2), max(shake_amp, 1)
                zoom.v += 0.002
                if f_src % 4 == 0:
                    fx.add(effects.Shards(live.get("cxp", CX), live.get("cy", GROUND - 30), 2, 3.5, rng))
        # ---- 床の土煙・叩きつけ・時刻で鳴る音
        if not stopped and f_src in dust_at:
            for who, size in dust_at.pop(f_src):
                x = S[who]["hip"][0]
                fx.add(effects.Dust(x, GROUND - 1, 0, size, rng))
                if size >= 0.95:
                    log.append((f, "step", x, size))
        if not stopped and f_src in slam_at:
            amp = slam_at.pop(f_src)
            fx.add(effects.Dust(gh[0], GROUND - 1, 0, amp * 1.3, rng))
            log.append((f, "slam", gh[0], amp))
            shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
        if not stopped and f_src in sfx_at:
            for kind, size, who in sfx_at.pop(f_src):
                x = CX if who == "c" else S[who]["hip"][0]
                log.append((f, kind, x, size))
        fx.update()
        fx.events.clear()
        fx_back, fx_front = fx.render()

        # ---- 重ねる
        st = Image.new("RGBA", bg.size)
        st.alpha_composite(fx_back)
        for c in ("k", "g"):
            ks_, mod_, fl_ = (kk, konsei, False) if c == "k" else (gk, ginei, True)
            hd = S[c]["hand"]
            tip = 0.0 if (prev_hand[c] is None or stopped) else math.hypot(hd[0] - prev_hand[c][0], hd[1] - prev_hand[c][1])
            prev_hand[c] = hd
            H_ = hist[c]
            v = (0.0, 0.0) if (len(H_) < 2 or stopped) else (H_[-1][1][0] - H_[-2][1][0], H_[-1][1][1] - H_[-2][1][1])
            sp = speed[c]
            sp.feed(S[c]["im"], S[c]["xy"], v, tip, stopped)
            subs = None
            if sp.wants_smear():                       # 多重の手足：直前のフレームから今までの途中の姿
                subs = []
                for j in (3, 2, 1):
                    q, qpos, qrot, qsq = ksample(ks_, max(0.0, t - j / (4 * FPS)))
                    q = dict(q)
                    q["hair"], q["cape"] = S[c]["pose"]["hair"], S[c]["pose"]["cape"]
                    qim, qxy, _, _ = draw_char(mod_, q, qpos, qrot, 1, 1, fl_)
                    subs.append((qim, qxy))
            back_, body_ = sp.layers(st.size, subs)
            for L_ in back_:
                st.alpha_composite(L_)
            st.alpha_composite(body_)
        st.alpha_composite(fx_front)
        st = compose_stage(bg, st)
        if impact_now is not None:
            st = speedfx.impact_frame(st.size, impact_now[0], impact_now[1], impact_now[2], impact_now[3])

        # ---- カメラ：2人の間。離れるほど引く
        top_y = min(gh[1], kh[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (gh[0] + kh[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        camx += (tx_ - camx) * 0.10
        camy += (ty_ - camy) * 0.15
        dist = abs(kh[0] - gh[0])
        zt = max(1.0, min(1.5, 300 / (dist + 130)))
        intro = max(0.0, 1 - t / 1.2)
        ult = 1.0 if ULT[0] - 0.2 < t < ULT[1] + 0.6 else 0.0
        z = zoom.step(zt - 0.1 * intro - lift * 0.006 + (0.07 if stopped else 0.0) - 0.06 * ult)
        z = max(1.0, z)
        vw, vh = stage.SW / z, stage.SH / z
        cx_, cy_ = camx, camy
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
        frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
        to_scr = lambda q: ((q[0] - box[0]) * (OUT_W / vw), (q[1] - box[1]) * (OUT_W / vw))
        if impact_now is None:
            clips.draw(frame, f_src, to_scr, OUT_W / vw)
        bursts.draw(frame, f_src, to_scr, OUT_W / vw)
        impact_now = None
        sc = OUT_W / vw
        for gx, gy, rad, strength in fx.glows:
            frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc, min(0.9, strength)))
        if glow:
            gx, gy, left, total, rad = glow
            frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc,
                                        0.95 * (left / total) ** 0.7))
            glow = (gx, gy, left - 1, total, rad) if left > 1 else None
        if screen:
            k, total, col = screen
            ov = Image.new("RGBA", frame.size, (255, 252, 248, 70) if k >= total - 1 else col + (int(80 * (k / total) ** 1.5),))
            frame.alpha_composite(ov)
            screen = (k - 1, total, col) if k > 1 else None
        t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
        t_out = n_out / FPS
        for c in "gk":                       # 赤いゲージは少し遅れて追いつく
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12
        HUD_.draw(frame, hp["g"], hp["k"], lag["g"], lag["k"], 99 - max(0.0, t_out - 1.3),
                  alpha=max(0.0, min(1.0, (t_out - 1.3) / 0.2)))
        overlay(frame, t_out, t_ko)
        frames.append(frame.convert("RGB"))
        info.append((t, "s", False, stopped, False))
        for c in "gk":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    log += [(fr(0.10), "zap", CX, 1.0), (fr(0.21), "hit", CX - 80, 1.0), (fr(0.33), "hit", CX + 80, 1.0),
            (fr(0.35), "thunder", CX, 1.2), (fr(0.38), "intro", CX, 1.0)]
    if t_final_out is not None:
        log.append((round((t_final_out + 1.2) * FPS), "ko", CX, 1.0))
    return frames, info, log


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    frames, info, log = build_frames()
    print(f"{len(frames)}フレーム = {len(frames) / FPS:.2f}秒（{FPS}fps）")
    tmp = os.path.join(out, "_frames3")
    os.makedirs(tmp, exist_ok=True)
    for i, fm in enumerate(frames):
        fm.save(os.path.join(tmp, f"{i:04d}.png"))
    wav = os.path.join(out, "fight3_sfx.wav")
    sound.render(log, len(frames), FPS, wav, stage.SW)
    print(f"効果音 {len(log)} 個")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(out, "fight3.mp4")], check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)


if __name__ == "__main__":
    main()
