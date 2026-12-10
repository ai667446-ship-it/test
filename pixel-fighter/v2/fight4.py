# -*- coding: utf-8 -*-
"""第4戦：影環ルミナ（えいかん るみな）vs 紺星（こんせい）— 約30秒・60fps・横 1920×1080・効果音つき。

  python3 fight4.py   → out/fight4.mp4

左：影環ルミナ（幻・風の中距離魔道士。魔法陣からの細い光線で制圧する／冷静）
右：紺星（蒼い魔力と結晶の魔術師。体術も使う）。勝つのはルミナ。お互いに見せ場を作る。
■ 流れ（動きの時計。実際の動画はヒットストップ込みで約30秒）
  0.0–2.6    「影環ルミナ VS 紺星」：2人の1枚絵（設定資料の立ち絵）が斜めに並ぶ → FIGHT!
  3.4–4.2    紺星の結晶の矢3本 → ルミナは風の足さばきで全部かわす
  4.3–6.0    ルミナ「魔法陣射撃」2発を紺星は六角の障壁で受ける → 3発目「連環陣」で障壁ごと撃ち抜く
  6.6–11.1   紺星の見せ場：結晶の速さで踏み込み掌打 → 魔法陣展開の棘 → 跳んで結晶の雨 → 掌・掌・蹴りの連撃。ルミナは膝をつく
  11.1–13.3  紺星「蒼耀の奔流」がルミナを呑む … が、それは幻。ルミナの姿はライムの光の欠片になって風に散る
  13.9–16.3  ルミナの見せ場：宙に現れ「環状展開」（6つの陣が紺星を囲み、四方から収束）→ 幻の分身2体と3方向から射撃
  16.6–18.1  紺星の猛攻（踏み込みの掌打）をルミナは風の転移でかわし、宙から撃ち抜く
  18.6–22.6  必殺のぶつかり合い：紺星「蒼耀の奔流」vs ルミナ「万環レーザー」。紺星が押す → ルミナが押し返す →
             紺星の頭上に巨大な陣が開き、光線が降り注いで最後の一本が貫く
  22.6–     紺星は吹き飛ばされて倒れる。決着・勝者 影環ルミナ
全フレームで2人（と分身）の関節の可動域を検査する。フレームは1枚ずつディスクへ書き出す（30秒ぶんを溜めない）。
"""
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import effects
import hud
import konsei
import poses
import rig7
import rumina
import speedfx
import stage
import vfx_layer
import fxconf
import motion
from motion import Strike
from fxconf import FX
import vs_intro
from anim import (FPS, GROUND, TOP, MKey, Spring, ease, lerp, silhouette, bloom, compose_stage, shift, SHAKE,
                  OUT_W, OUT_H)
from fight3 import (STANCE, WINDUP, CAST, CAST2, STRAIN, CHARGE, CHARGE_UP, CIRCLE, GUARD, HIT, SLIDE, CROUCH,
                    BACKSTEP, DASH, PALM, PALM2, CHAMBER, KICK, JUMP, AIR_THROW, AIR_CALL, BLOWN, LIE, W, LIE_Y,
                    text_c)
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
DURATION = 29.0    # 動きの時計の長さ（HITS の下で、ヒットストップ込みで出力がちょうど 30.00 秒になるように決め直す）
CX = stage.SW // 2
LEGS = (rig7.THIGH, rig7.SHIN)
NAME_L, NAME_R = "影環ルミナ", "紺星"
WINNER = NAME_L
LIME = (196, 244, 60)
INDIGO = (110, 120, 255)
INTRO_END = vs_intro.N / FPS            # VS 演出の長さ（2.6 秒）。この間はヒットストップを置かない

# ルミナ用のポーズ（共通の骨格に足す）
FLOAT = W(JUMP, f_thigh=150, f_shin=118, b_thigh=132, b_shin=104, f_up=120, f_low=150, b_up=100, b_low=130, lean=-2)
AIR_SHOT = W(AIR_THROW, f_up=146, f_low=146, b_up=110, b_low=150, lean=6)        # 宙から斜め下へ撃つ
KNEEL = W(CROUCH, hip=(0, -17.5), lean=22, face="closed", f_up=110, f_low=120)
COOL = W(STANCE, face="closed")
# 紺星の斬り上げ（溜め → 振り上げ）
UPCH = W(CROUCH, lean=20, hip=(0, -21), f_up=75, f_low=95)
UPSLASH = W(PALM, lean=-10, hip=(-4, -26), f_up=235, f_low=245, b_up=100, b_low=130)


# ------------------------------------------------------------------ タイムライン
def rumina_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (-46, 0))
    add(1.20, W(STANCE, hip=(0, -26.2)), (-46, 0))
    add(2.40, STANCE, (-46, 0))
    add(3.40, STANCE, (-46, 0))
    add(3.42, W(BACKSTEP, lean=-4), (-50, 0), ease="in2")              # 風の足さばき 1（矢 1 を大きく後ろへかわす）
    add(3.52, W(BACKSTEP, lean=-14), (-80, 0), ease="out2")
    add(3.64, STANCE, (-84, 0), ease="out")
    add(3.70, W(CROUCH, lean=10), (-85, 0))
    add(3.80, JUMP, (-106, -26), ease="out2")                          # 2：後ろ上へ大きく跳ぶ
    add(3.92, W(JUMP, lean=-4), (-114, -14))
    add(3.99, CROUCH, (-116, 0), ease="in2")
    add(4.05, DASH, (-92, 0), ease="in2")                              # 3：前へ一気に滑り込む
    add(4.12, W(DASH, lean=18), (-78, 0), ease="out2")
    add(4.20, STANCE, (-74, 0), ease="out")
    add(4.28, WINDUP, (-74, 0))
    add(4.38, CAST, (-74, 0), ease="in")                               # 魔法陣射撃 1
    add(4.60, W(CAST, lean=4), (-74, 0))
    add(4.70, WINDUP, (-74, 0))
    add(4.78, CAST, (-74, 0), ease="in")                               # 2
    add(5.02, W(CAST, lean=4), (-74, 0))
    add(5.14, W(WINDUP, b_up=60, b_low=150), (-75, 0))
    add(5.24, CAST2, (-76, 0), ease="in")                              # 連環陣
    add(5.85, W(CAST2, lean=10), (-76, 0))
    add(6.10, COOL, (-74, 0), ease="out")
    add(6.90, COOL, (-74, 0))
    add(6.94, W(HIT, face="shout"), (-72, 0), ease="in")              # 紺星の掌打：大きく吹き飛ぶ
    add(7.08, BLOWN, (-92, -14), ease="out2")
    add(7.26, W(BLOWN, lean=-14), (-100, -6))
    add(7.38, SLIDE, (-102, 0), ease="in2")
    add(7.60, CROUCH, (-100, 0), ease="out")
    add(8.20, STANCE, (-96, 0))
    add(8.40, HIT, (-96, 0), ease="in")                                # 足もとの棘
    add(8.54, BLOWN, (-98, -24), ease="out2")
    add(8.74, W(BLOWN, lean=-12), (-99, -14))
    add(8.90, CROUCH, (-100, 0), ease="in2")
    add(9.12, STANCE, (-100, 0), ease="out")
    add(9.30, GUARD, (-100, 0))                                        # 結晶の雨を受ける
    add(9.66, W(HIT, face="shout"), (-101, 0), ease="in")
    add(9.80, GUARD, (-100, 0), ease="out")
    add(10.12, HIT, (-104, 0), ease="in")                              # 掌：押し込まれる
    add(10.24, GUARD, (-108, 0))
    add(10.32, HIT, (-110, 0), ease="in")                              # 掌
    add(10.44, GUARD, (-114, 0))
    add(10.52, HIT, (-116, 0), ease="in")                              # 斬り上げ：上へ打ち上げられる
    add(10.62, BLOWN, (-124, -30), ease="out2")
    add(10.76, W(BLOWN, lean=-14), (-130, -22))
    add(10.90, SLIDE, (-134, 0), ease="in2")
    add(11.06, KNEEL, (-132, 0), ease="out")                           # 膝をつく（これが幻）
    add(16.0, KNEEL, (-132, 0))
    return k


def rumina_keys_real():
    """幻が呑まれた後の本物のルミナ（13.9 秒から見える）"""
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, FLOAT, (-100, -46))
    add(13.90, FLOAT, (-100, -46))
    add(14.10, W(FLOAT, lean=-6), (-100, -48))
    add(14.22, AIR_CALL, (-100, -50), ease="out")                      # 環状展開
    add(14.90, W(AIR_CALL, lean=-2), (-100, -48))
    add(15.04, JUMP, (-102, -24), ease="in2")
    add(15.20, CROUCH, (-104, 0), ease="in2")
    add(15.36, STANCE, (-104, 0), ease="out")
    add(15.42, WINDUP, (-104, 0))
    add(15.50, CAST, (-104, 0), ease="in")                             # 分身と 3 方向から射撃
    add(16.06, W(CAST, lean=4), (-104, 0))
    add(16.12, GUARD, (-104, 0))                                       # 紺星の反撃を受ける
    add(16.18, HIT, (-106, 0), ease="in")
    add(16.32, BLOWN, (-118, -8), ease="out2")
    add(16.46, SLIDE, (-122, 0), ease="in2")
    add(16.62, STANCE, (-118, 0), ease="out")
    add(16.80, STANCE, (-118, 0))
    add(16.82, W(STANCE, lean=8), (-118, 0))                           # 魔力の斬撃を風の転移でかわす
    add(16.96, FLOAT, (-132, -56))                                     # 宙の、攻撃から大きく離れた所に現れる
    add(17.04, AIR_SHOT, (-132, -56), ease="out")
    add(17.40, W(AIR_SHOT, lean=0), (-128, -50))
    add(17.56, JUMP, (-112, -20), ease="in2")
    add(17.70, CROUCH, (-108, 0), ease="in2")
    add(17.90, STANCE, (-108, 0), ease="out")
    add(18.60, CHARGE, (-108, 0))                                      # 万環レーザーの溜め
    add(19.20, CHARGE_UP, (-108, 0))
    add(19.75, W(WINDUP, b_up=60, b_low=150), (-108, 0))
    add(19.90, CAST2, (-108, 0), ease="in")
    add(20.60, STRAIN, (-110, 0))                                      # 押される
    add(21.10, CAST2, (-108, 0))                                       # 押し返す
    add(21.80, W(CAST2, lean=20, hip=(-5, -24.5), f_foot=(-14, G_)), (-104, 0))
    add(22.62, W(CAST2, lean=20, hip=(-5, -24.5), f_foot=(-14, G_)), (-102, 0))   # 押し切る
    add(23.00, W(CAST, lean=6), (-102, 0), ease="out")
    add(23.80, COOL, (-102, 0))
    add(DURATION, COOL, (-102, 0))
    return k


G_ = poses.ANKLE_Y


def konsei_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (46, 0))
    add(1.20, W(STANCE, hip=(0, -26.2)), (46, 0))
    add(2.40, STANCE, (46, 0))
    add(3.30, STANCE, (46, 0))
    for t0 in (3.40, 3.62, 3.86):                                      # 結晶の矢 3 本（左右の手で交互に）
        add(t0 - 0.08, W(CAST, f_up=60, f_low=150, lean=0), (46, 0))
        add(t0, CAST, (46, 0), ease="in")
    add(4.06, STANCE, (46, 0))
    add(4.22, GUARD, (46, 0))                                          # 六角の障壁
    add(4.46, W(GUARD, lean=-10), (48, 0), ease="out")
    add(4.58, GUARD, (48, 0))
    add(4.86, W(GUARD, lean=-10), (50, 0), ease="out")
    add(5.00, GUARD, (50, 0))
    add(5.56, HIT, (58, 0), ease="in")                                 # 連環陣が障壁ごと撃ち抜く：大きく押し戻される
    add(5.70, W(BLOWN, lean=-20), (72, -6), ease="out2")
    add(5.82, SLIDE, (80, 0), ease="in2")
    add(6.00, CROUCH, (82, 0), ease="out")
    add(6.40, STANCE, (80, 0), ease="out")
    add(6.60, W(CROUCH, lean=16, hip=(0, -21)), (84, 0))               # 紺星の見せ場：後ろへ沈んでから
    add(6.70, DASH, (56, 0), ease="in2")                               # 一瞬で間合いを詰める（約 8 フレームで 100 ドット）
    add(6.80, W(DASH, lean=30), (-36, 0), ease="lin")
    add(6.88, W(PALM, f_up=150, f_low=220), (-46, 0), ease="out")
    add(6.94, PALM, (-48, 0), ease="in")                               # 掌打
    add(7.02, W(PALM, lean=24, hip=(-6, -24)), (-55, 0), ease="out2")   # 振り抜いて体が前へ流れる
    add(7.20, STANCE, (-50, 0), ease="out")
    add(7.50, CIRCLE, (-50, 0))                                        # 魔法陣展開（ルミナの足もと）
    add(8.36, CHARGE_UP, (-50, 0), ease="in")
    add(8.60, STANCE, (-50, 0))
    add(8.96, W(CROUCH, lean=10, hip=(0, -21)), (-52, 0))
    add(9.10, JUMP, (-70, -44), ease="out2")                           # 跳んで結晶の雨
    for t0 in (9.28, 9.40, 9.52):
        add(t0 - 0.06, W(AIR_THROW, f_up=110, f_low=150), (-72, -46))
        add(t0, AIR_THROW, (-72, -46), ease="in")
    add(9.70, JUMP, (-76, -24), ease="in2")
    add(9.92, CROUCH, (-80, 0), ease="in2")
    add(10.00, DASH, (-70, 0), ease="in2")
    add(10.12, PALM, (-78, 0), ease="in")                              # 掌（踏み込みながら）
    add(10.18, W(PALM, lean=22, hip=(-5, -24)), (-81, 0), ease="out2")
    add(10.24, W(STANCE, lean=10), (-82, 0))
    add(10.32, PALM2, (-86, 0), ease="in")                             # 掌（さらに一歩）
    add(10.38, W(PALM2, lean=24, hip=(-6, -24)), (-89, 0), ease="out2")
    add(10.44, UPCH, (-90, 0))                                         # 沈んで
    add(10.52, UPSLASH, (-92, 0), ease="in")                           # 斬り上げ
    add(10.66, W(STANCE, lean=14), (-96, 0), ease="out")
    add(10.90, BACKSTEP, (-68, 0), ease="out2")
    add(11.10, STANCE, (-52, 0))
    add(11.25, CIRCLE, (-50, 0))                                       # 蒼耀の奔流の溜め
    add(11.90, CHARGE_UP, (-50, 0))
    add(12.45, W(WINDUP, b_up=60, b_low=150), (-50, 0))
    add(12.60, CAST2, (-50, 0), ease="in")
    add(13.30, W(CAST, lean=6), (-50, 0), ease="out")
    add(13.60, STANCE, (-50, 0))                                       # 手応えがない…
    add(14.00, W(GUARD, lean=-12, face="shout"), (-50, 0))             # 頭上に気づく
    add(14.70, HIT, (-48, 0), ease="in")                               # 環状展開の収束
    add(14.86, W(HIT, lean=-24), (-44, 0))
    add(15.10, W(STANCE, lean=8), (-44, 0), ease="out")
    add(15.46, GUARD, (-44, 0))                                        # 本物の射撃は障壁で受ける
    add(15.66, W(GUARD, lean=-10), (-46, 0), ease="out")
    add(15.72, W(CROUCH, lean=10, hip=(0, -21)), (-46, 0))
    add(15.80, JUMP, (-50, -30), ease="out2")                          # 分身の射撃を跳んでかわす
    add(15.94, W(JUMP, lean=-4), (-56, -22))
    add(16.04, CROUCH, (-62, 0), ease="in2")
    add(16.10, DASH, (-72, 0), ease="in2")                             # 着地から一気に反撃の斬撃
    add(16.18, PALM, (-84, 0), ease="in")
    add(16.26, W(PALM, lean=24, hip=(-6, -24)), (-88, 0), ease="out2")
    add(16.40, STANCE, (-82, 0), ease="out")
    add(16.56, W(CROUCH, lean=16, hip=(0, -21), face="shout"), (-78, 0))   # 魔力を込めて
    add(16.70, DASH, (-86, 0), ease="in2")
    add(16.80, W(DASH, lean=30), (-100, 0), ease="lin")                # 一瞬で詰める
    add(16.88, PALM, (-106, 0), ease="out")                            # 魔力の斬撃（転移でかわされる）
    add(16.98, W(PALM, lean=26, hip=(-6, -24)), (-110, 0), ease="out2")   # 勢いのまま前へ流れる
    add(17.10, W(STANCE, lean=10), (-106, 0), ease="out")
    add(17.16, W(GUARD, lean=-14, face="shout"), (-106, 0))            # 頭上を見上げる
    add(17.28, HIT, (-104, 0), ease="in")                              # 宙からの一射
    add(17.42, BLOWN, (-76, -16), ease="out2")
    add(17.62, SLIDE, (-44, 0), ease="in2")
    add(17.80, CROUCH, (-30, 0), ease="out")
    add(18.10, STANCE, (-28, 0))
    add(18.22, BACKSTEP, (6, 0), ease="out2")
    add(18.42, STANCE, (16, 0))
    add(18.60, CIRCLE, (16, 0))                                        # 蒼耀の奔流
    add(19.20, CHARGE_UP, (16, 0))
    add(19.75, W(WINDUP, b_up=60, b_low=150), (16, 0))
    add(19.90, CAST2, (16, 0), ease="in")
    add(20.60, W(CAST2, lean=18, hip=(-5, -24.5), f_foot=(-14, G_)), (12, 0))   # 押す
    add(21.10, CAST2, (14, 0))
    add(21.60, STRAIN, (17, 0))                                        # 押し返される
    add(22.10, STRAIN, (19, 0))                                        # 降り注ぐ光線
    add(22.55, W(STRAIN, lean=0, hip=(2, -24)), (21, 0))
    add(22.62, HIT, (22, 0), ease="in")                                # 貫かれる
    add(22.76, BLOWN, (40, -18), rot=-30, ease="out2")
    add(23.04, W(BLOWN, lean=-20), (58, -8), rot=-70)
    add(23.22, LIE, (64, LIE_Y), rot=-90, squash=0.25, ease="in2")
    add(23.32, W(LIE, f_up=220, f_low=240), (65, LIE_Y - 5), rot=-96, squash=-0.08, ease="out2")
    add(23.44, LIE, (66, LIE_Y), rot=-90, squash=0.1, ease="in2")
    add(23.60, LIE, (66, LIE_Y), rot=-90, ease="out")
    add(DURATION, LIE, (66, LIE_Y), rot=-90)
    return k


def clone_keys(pos, fire_t):
    k = [MKey(0.0, FLOAT, pos), MKey(fire_t - 0.14, W(FLOAT, lean=-4), pos),
         MKey(fire_t - 0.02, AIR_SHOT, pos, ease="out"), MKey(fire_t + 0.4, W(AIR_SHOT, lean=0), pos),
         MKey(DURATION, W(AIR_SHOT, lean=0), pos)]
    return k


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
    """(画像, 左上の舞台座標, 腰の舞台座標, 前の手の舞台座標, 胸の舞台座標)"""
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
    lean = r["lean"]
    up = math.radians(-90 - lean)
    shx = r["hip"][0] + math.cos(up) * 13.2 + math.cos(up + math.pi / 2) * -0.6
    shy = r["hip"][1] + math.sin(up) * 13.2 + math.sin(up + math.pi / 2) * -0.6
    ex, ey = shx + math.cos(math.radians(r["f_up"])) * 7.2, shy + math.sin(math.radians(r["f_up"])) * 7.2
    hx2, hy2 = ex + math.cos(math.radians(r["f_low"])) * 8.5, ey + math.sin(math.radians(r["f_low"])) * 8.5
    hand = (CX + pos[0] + sgn * hx2, GROUND + pos[1] + hy2)
    chest = (CX + pos[0] + sgn * (r["hip"][0] + math.cos(up) * 8), GROUND + pos[1] + r["hip"][1] + math.sin(up) * 8)
    return im, (sx - piv[0], sy - piv[1]), (sx, sy), hand, chest


def tips_of(mod, pose, pos, flipped, rot=0.0):
    """手足・髪・衣装の先の舞台座標（軌跡用）。回転して倒れている間は出さない"""
    if abs(rot) > 1:
        return {}
    r = resolve(pose, *LEGS)
    sgn = -1 if flipped else 1
    hx, hy = r["hip"]
    up = math.radians(-90 - r["lean"])
    T = lambda d, side: (hx + math.cos(up) * d + math.cos(up + math.pi / 2) * side,
                         hy + math.sin(up) * d + math.sin(up + math.pi / 2) * side)
    P_ = lambda a, L, ang: (a[0] + math.cos(math.radians(ang)) * L, a[1] + math.sin(math.radians(ang)) * L)
    sh = T(13.2, -0.6)
    out = {}
    for k in "fb":
        el = P_(sh, 7.2, r[k + "_up"])
        out[k + "hand"] = P_(el, 8.5, r[k + "_low"])
        hj = (hx - 0.8, hy + 0.5) if k == "f" else (hx + 1.2, hy + 0.5)
        kn = P_(hj, rig7.THIGH, r[k + "_thigh"])
        out[k + "foot"] = P_(kn, rig7.SHIN, r[k + "_shin"])
    L = mod.LOOK
    out["hair"] = T(L["hair_len"], L.get("hair_vol", 6) + pose.get("hair", 0) + 1.2)
    if L["outfit"] == "coat":
        out["cape"] = T(-14, 9 + pose.get("cape", 0) * 1.2)
    return {n: (CX + pos[0] + sgn * x, GROUND + pos[1] + y) for n, (x, y) in out.items()}


_NOISE = {}


def noise_of(size, seed=3):
    key = (size, seed)
    if key not in _NOISE:
        _NOISE[key] = np.random.default_rng(seed).random((size[1], size[0]))
    return _NOISE[key]


def phase_mask(im, u, mode):
    """幻の現れ・消え：ドットごとの乱数で、消える（out）／現れる（in）。u：0→1 の進み"""
    a = np.array(im)
    nz = noise_of(im.size)
    if mode == "out":
        keep = nz > u
    else:
        keep = nz < u
    a[..., 3] = np.where(keep, a[..., 3], 0)
    # 消える境目のドットはライムに光らせる
    edge = (np.abs(nz - u) < 0.08) & (a[..., 3] > 0)
    a[edge, :3] = (230, 255, 150)
    return Image.fromarray(a, "RGBA")


def vanished_pixels(im, xy, u0, u1):
    """この 1 フレームで消えたドットの舞台座標"""
    a = np.array(im)[..., 3] > 0
    nz = noise_of(im.size)
    ys, xs = np.nonzero(a & (nz > u0) & (nz <= u1))
    return [(xy[0] + x, xy[1] + y) for x, y in zip(xs, ys)]


# ------------------------------------------------------------------ 出来事
# 当たり：(時刻, 誰が受けるか r/k, 種類, 光る F, 止める F, 揺れ)
# ヒットストップは 2〜4 フレーム（受け流し・軽い 2・中 3・重い 4）。決着の一撃だけは「強烈な一撃の画面停止」として 8 フレーム
HITS = [(4.46, "k", "block", 0, 2, 1), (4.86, "k", "block", 0, 2, 1), (5.56, "k", "break", 2, 4, 2),
        (6.94, "r", "dslash", 2, 4, 2), (8.40, "r", "spike", 2, 3, 2),
        (9.42, "r", "gblock", 0, 2, 1), (9.54, "r", "gblock", 0, 2, 1), (9.66, "r", "shard", 1, 2, 1),
        (10.12, "r", "slash", 1, 3, 1), (10.32, "r", "slash", 1, 3, 1), (10.52, "r", "upslash", 2, 4, 2),
        (12.66, "r", "illusion", 0, 2, 1),
        (14.70, "k", "ring", 2, 4, 2), (15.66, "k", "block", 0, 2, 1),
        (16.18, "r", "counter", 2, 4, 2), (17.28, "k", "laser_big", 2, 4, 2),
        (22.62, "k", "final", 3, 8, 3)]
# 紺星の斬撃 → 見た目の当たり（打撃の枝）
VIS = {"dslash": "blast", "slash": "palm", "upslash": "kick", "counter": "blast"}
DURATION = (30 * FPS - 1 - sum(h[4] for h in HITS)) / FPS   # ヒットストップ込みで出力がちょうど 30.00 秒
# 減り方は威力に合わせる（受けた・かすった < 連続斬り < 接近斬り・反撃・斬り上げ・棘 < 障壁破り・環状展開）
HP_DMG = {"block": 0.02, "break": 0.15, "dslash": 0.12, "spike": 0.10, "gblock": 0.01, "shard": 0.04, "slash": 0.06,
          "upslash": 0.12, "counter": 0.10, "illusion": 0.0, "ring": 0.15, "laser": 0.05, "laser_big": 0.12}
ARROWS = [(3.40, 3.60), (3.62, 3.82), (3.86, 4.06)]                    # 結晶の矢（撃つ, 着く）。ルミナのいた所へ
SHOTS_R = [4.40, 4.80]                                                 # 魔法陣射撃（光線が出る時刻）
CHAIN = 5.20                                                           # 連環陣（クリップの開始。放出は +0.3 秒）
DASH_K = (6.70, 6.86)                                                  # 紺星の踏み込み（結晶の跡）
SPIKES_R = 8.40                                                        # 魔法陣展開の棘
RAIN_K = [(9.28, 9.42), (9.40, 9.54), (9.52, 9.66)]                    # 宙からの結晶の雨
BEAM_K = (12.60, 13.30)                                                # 蒼耀の奔流（幻を呑む）
ILLUSION = 12.66
APPEAR = (13.62, 13.90)                                                # 本物が現れる（光の欠片が集まる）
RING = 14.20                                                           # 環状展開（クリップの開始。収束は +0.5 秒）
CLONES = [((-120, -30), 15.78), ((-84, -58), 15.90)]                   # 分身（位置, 当たる時刻）
CLONE_SHOW = (15.20, 16.10)
SHOT_RR = 15.66                                                        # 本物の射撃が当たる時刻
TELE = (16.82, 16.96)                                                  # 風の転移（消える → 現れる）
AIR_HIT = 17.28                                                        # 宙からの一射が当たる
ULT = (19.90, 22.62)
RAIN_CLIP = ULT[1] - 0.82                                              # 降り注ぐ光線のクリップの開始
RAIN_HITS = [22.12, 22.24, 22.36, 22.48]
SLAMS = [(23.22, 1.2), (23.44, 0.6)]
GUSTS = [(3.42, "r", -1), (3.76, "r", -1), (4.05, "r", 1), (16.82, "r", -1)]   # 風の踏み込み（時刻, 誰, 向き）
DUSTS = [(3.99, "r", 0.8), (6.70, "k", 1.1), (7.38, "r", 1.0), (8.90, "r", 1.0), (9.10, "k", 1.0), (9.92, "k", 0.9),
         (10.90, "r", 1.0), (15.20, "r", 0.8), (16.04, "k", 0.9), (16.46, "r", 0.9), (16.70, "k", 1.1), (17.62, "k", 1.0), (17.70, "r", 0.8), (18.22, "k", 0.9)]
# 攻撃モーションの上乗せ（motion.py）：当たる（腕が伸び切る）時刻・種類・強さ・予備動作の長さ
STRIKES = {
    "k": [Strike(3.40, "cast", 0.6, 0.07), Strike(3.62, "cast", 0.6, 0.07), Strike(3.86, "cast", 0.6, 0.07),
          Strike(6.70, "dash", 1.0, 0.13), Strike(6.94, "punch", 1.2, 0.05),
          Strike(9.28, "throw", 0.6, 0.06), Strike(9.40, "throw", 0.6, 0.05), Strike(9.52, "throw", 0.7, 0.05),
          Strike(10.00, "dash", 0.7, 0.07), Strike(10.12, "punch", 1.0, 0.07), Strike(10.32, "palm2", 1.0, 0.08),
          Strike(10.52, "upslash", 1.1, 0.08), Strike(12.60, "cast2", 1.0, 0.15),
          Strike(16.10, "dash", 0.9, 0.06), Strike(16.18, "punch", 1.1, 0.05),
          Strike(16.70, "dash", 1.0, 0.12), Strike(16.88, "punch", 1.1, 0.06), Strike(19.90, "cast2", 1.3, 0.15)],
    "r": [Strike(4.05, "dash", 0.8, 0.06), Strike(4.38, "cast", 0.7, 0.08), Strike(4.78, "cast", 0.7, 0.07),
          Strike(5.24, "cast2", 0.9, 0.09), Strike(14.22, "cast", 0.6, 0.10), Strike(15.50, "cast", 0.8, 0.07),
          Strike(17.04, "throw", 0.8, 0.07), Strike(19.90, "cast2", 1.3, 0.15)],
}
REACTS = {"r": [], "k": []}                 # 受けた側ののけぞり：(時刻, 強さ)
RECOILS = {"r": [], "k": []}                # 撃った側の反動（遠距離の当たり）：(時刻, 強さ)
MELEE = ("blast", "palm", "kick", "spike", "shard", "dslash", "slash", "upslash", "counter")
# 紺星の斬撃の軌跡（当たる時刻, 組み合わせ, 大きさ）。軌跡は当たりの 4 フレーム前から出る
K_SLASHES = [(6.94, "k_slash", 0.8), (10.12, "k_slash", 0.62), (10.32, "k_slash2", 0.62), (10.52, "k_upslash", 0.75),
             (16.18, "k_slash2", 0.75), (16.88, "k_mslash", 0.85)]
K_WAVE = (16.90, 17.10)                     # 魔力の斬撃から飛ぶ斬撃（出る, 奥の壁に当たる）
# ルミナの魔法の発射（光線が手もとから出る時刻, 撃つもの, 大きさ）。撃つもの：r＝本人 / 数字＝分身
MAGIC = [(ts - 0.14, "r", 0.85) for ts in SHOTS_R] + [(CHAIN + 0.30, "r", 1.2)] + \
    [(SHOT_RR - 0.17, "r", 0.9)] + [(ft - 0.17, j, 0.85) for j, (_, ft) in enumerate(CLONES)] + [(AIR_HIT - 0.17, "r", 1.1)]
for _t, _w, _k, _fl, _st, _amp in HITS:
    if _k != "illusion":
        REACTS[_w].append((_t, {"block": 0.3, "gblock": 0.3, "shard": 0.5}.get(_k, 0.55 * _amp)))
        if _k not in MELEE and _k != "final":
            RECOILS["r" if _w == "k" else "k"].append((_t, 0.35 + 0.15 * _amp))


HUD_ = hud.HUD(dict(name=NAME_L, mod=rumina, color=LIME, flip=True), dict(name=NAME_R, mod=konsei, color=INDIGO))


def clash_x(t, rh, kh):
    """必殺のぶつかり合いの点（舞台の x）。紺星が押す → ルミナが押し返す → 降り注ぐ光線とともに押し切る"""
    mid = (rh + kh) / 2
    u = t - ULT[0]
    if u < 1.2:
        return mid - 24 * ease("io", min(1, u / 1.2)) + math.sin(u * 23) * 1.5
    if u < 1.9:
        return mid - 24 + 24 * ease("io", (u - 1.2) / 0.7) + math.sin(u * 29) * 2
    v = min(1, (u - 1.9) / (ULT[1] - ULT[0] - 1.9))
    return mid + (kh - 4 - mid) * ease("in", v) + math.sin(u * 31) * 1.5


def overlay(frame, t, t_ko):
    if INTRO_END - 0.05 <= t < INTRO_END + 0.55:
        hud.fight_card(frame, t - (INTRO_END - 0.05))
    if t >= t_ko:
        u = min(1, (t - t_ko) / 0.12)
        s = 1 + (1 - u) * 1.2
        text_c(frame, "決着", OUT_W / 2, 230, int(190 * s), (255, 236, 160), int(255 * u), 10)
        if t >= t_ko + 0.6:
            v = min(1, (t - t_ko - 0.6) / 0.25)
            text_c(frame, f"勝者　{WINNER}", OUT_W / 2, 400, 96, (200, 250, 110), int(255 * v), 7)


def fr(t):
    return round(t * FPS)


def ang_to(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


# ------------------------------------------------------------------ 組み立て
def build(write, window=None):
    """フレームを 1 枚ずつ write(RGB の bytes) へ流す（ffmpeg の標準入力）。
    戻り値：(フレーム数, 出力フレームごとの記録（音の時刻・左右の位置の換算用）, 決着表示の出力時刻)"""
    rk_ill, rk_real, kk = rumina_keys(), rumina_keys_real(), konsei_keys()
    ck = [clone_keys(p, ft - 0.2) for p, ft in CLONES]
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    beats = {fr(ULT[0] + u): a for u, a in ((0.0, 1.0), (0.6, 0.6), (1.2, 1.0), (1.55, 0.6), (1.9, 1.2))}
    dust_at = {}
    for t, who, size in DUSTS:
        dust_at.setdefault(fr(t), []).append((who, size))
    slam_at = {fr(t): a for t, a in SLAMS}
    intro = vs_intro.make_intro()

    springs = {c: ((Spring(0.12, 0.10), Spring(0.09, 0.09)) if FX["secondary"] else (Spring(0.10, 0.16), Spring(0.08, 0.14)))
               for c in "rk"}                    # 遅延運動：少し柔らかく、行き過ぎて戻る
    prev_lean = {"r": None, "k": None}
    zoom = Spring(0.10, 0.30, 1.2)
    bg = stage.background_ruins(TOP)
    SW, SH = bg.size
    hp = {"r": 1.0, "k": 1.0}
    lag = {"r": 1.0, "k": 1.0}
    lag_wait = {"r": 0, "k": 0}
    fx = effects.FX(SW, SH, GROUND)
    rng = np.random.default_rng(44)
    track = []                 # 出力フレームごと：(動きの時計のフレーム, ルミナの x, 紺星の x, カメラの中心 x, 見える幅)
    hist = {"r": [], "k": []}
    prev = {"r": None, "k": None}
    flash = {"r": 0, "k": 0}
    pulse = {"r": 0.0, "k": 0.0}
    shake_left = shake_amp = sh_i = 0
    hshake = None              # 当たりの揺れ：(x の振れ, y の振れ, 経過, 長さ)
    scr_flash = 0.0            # 画面の白いフラッシュ（その 1 フレームだけ）
    shocks = []                # 大きな着弾の画面全体へ広がる衝撃の輪：[x, y（舞台）, 経過, 強さ]
    lead = 0.0                 # 高速移動の向きへのカメラの先読み
    zpunch = 0.0               # 必殺の発動の一瞬のズーム
    glow = None
    barrier = None
    circle_k = circle_r = None
    t_final_out = None
    camx, camy = float(CX), float(GROUND - 52)
    clips = vfx_layer.Clips()
    bursts = vfx_layer.Bursts()
    bfx = vfx_layer.BattleFX()          # Battle VFX Pack（全キャラ共通）：攻撃ごとの組み合わせ（vfx/battle_presets.js）
    PAL = {"k": "konsei", "r": "lime"}
    speed = {"r": speedfx.Speed(LIME, seed=5, opts=FX), "k": speedfx.Speed(INDIGO, seed=8, opts=FX)}
    prev_hand = {"r": None, "k": None}
    live = {}
    impact_now = None
    ghost_r = None             # 幻が消えていく途中：(絵, 位置, 開始 f_src, 長さ)
    KB, KC, KP, KR, KH, KG = 0.14, 0.16, 0.11, 0.075, 0.06, 0.09   # 光線・ぶつかり・陣・環状展開・当たり・風
    B_ = vfx_layer.BEAM_PHASE
    f_src, stop_left, n_out = 0, 0, 0
    recoil = {"r": [0.0, 0.0], "k": [0.0, 0.0]}      # ノックバックのずれ（位置, 速さ）
    kb_w, kb_amp = None, 0

    def r_state(t):
        """ルミナの見え方：('show'|'hide'|'in'|'out', 進み)"""
        if t < ILLUSION:
            return "show", 1.0
        if t < APPEAR[0]:
            return "hide", 0.0
        if t < APPEAR[1]:
            return "in", (t - APPEAR[0]) / (APPEAR[1] - APPEAR[0])
        if TELE[0] <= t < TELE[0] + 0.07:
            return "out", (t - TELE[0]) / 0.07
        if TELE[0] + 0.07 <= t < TELE[1]:
            return "hide", 0.0
        if TELE[1] <= t < TELE[1] + 0.08:
            return "in", (t - TELE[1]) / 0.08
        return "show", 1.0

    def clone_state(t):
        if t < CLONE_SHOW[0]:
            return "hide", 0.0
        if t < CLONE_SHOW[0] + 0.22:
            return "in", (t - CLONE_SHOW[0]) / 0.22
        if t < CLONE_SHOW[1]:
            return "show", 1.0
        if t < CLONE_SHOW[1] + 0.35:
            return "out", (t - CLONE_SHOW[1]) / 0.35
        return "hide", 0.0

    def converge_motes(center, n, spread, frames):
        pts = []
        for _ in range(n):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.4, 1.0) * spread
            pts.append((center[0] + math.cos(a) * d, center[1] + math.sin(a) * d * 0.8, 0, 0, frames,
                        int(rng.uniform(0, frames * 0.4))))
        fx.add(effects.Motes(pts, converge=center))

    def scatter_motes(pixels, wind=(0.03, -0.025), sp=(0.2, 0.9)):
        if not pixels:
            return
        pts = []
        for x, y in pixels:
            a = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)
            s = rng.uniform(*sp)
            pts.append((x, y, math.cos(a) * s * 0.6 + 0.3, math.sin(a) * s, int(rng.uniform(18, 40)), 0))
        fx.add(effects.Motes(pts, wind=wind))

    total_src = int(DURATION * FPS)
    while f_src <= total_src:
        f = n_out
        t = f_src / FPS
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if FX["hitstop"] else 0
            kb_w, kb_amp = new_hit[0], new_hit[4]
            if FX["knockback"]:                         # 攻撃の向きへ大きく押し出され、ゆっくり滑って戻る
                sg_ = 1 if kb_w == "k" else -1
                recoil[kb_w] = [recoil[kb_w][0], sg_ * (1.6 + 2.2 * kb_amp)]
                ag_ = "r" if kb_w == "k" else "k"       # 攻撃した側も動かす：打撃は手応えの押し返し、遠距離は反動
                recoil[ag_] = [recoil[ag_][0], -sg_ * (0.5 + 0.5 * kb_amp)]
            if FX["cam_zoom"]:
                zoom.v += 0.010 * kb_amp                                              # 強さに比例した寄り
                if new_hit[2] >= 2:                                                   # 強い攻撃：短く寄る
                    zpunch = max(zpunch, 0.05 * new_hit[2])
            if FX["shake"]:                             # 打たれた向きへ振れて減衰する揺れ（強さで振れ幅と長さ）
                hd_ = 0.0 if kb_w == "k" else math.pi
                A_ = 1.0 + 1.2 * kb_amp
                hshake = [math.cos(hd_) * A_, math.sin(hd_) * A_ + 0.4 * A_, 0, int(6 + 4 * kb_amp)]
            if FX["hit_flash"]:
                scr_flash = 0.10 + 0.10 * new_hit[2] + (0.15 if new_hit[1] == "final" else 0.0)
        stopped = stop_left > 0

        # ---- 2人（と分身）
        S = {}
        r_mode, r_u = r_state(t)
        rks = rk_ill if t < ILLUSION + 0.5 else rk_real
        for c, ks, mod, flipped in (("r", rks, rumina, True), ("k", kk, konsei, False)):
            p, pos, rot, sq = ksample(ks, t)
            p = dict(p)
            p = motion.apply(p, motion.offsets(t, STRIKES[c], REACTS[c], FX, RECOILS[c]), LEGS)     # 予備動作・フォロー・のけぞり
            dl = p["lean"] - prev_lean[c] if prev_lean[c] is not None and not stopped else 0.0
            prev_lean[c] = p["lean"]
            rc = recoil[c]
            if stopped and c == kb_w:                  # ヒットストップ中：受けた側が小刻みに震える
                pos = (pos[0] + (1 if n_out % 2 else -1) * min(2, kb_amp), pos[1])
            pos = (pos[0] + rc[0], pos[1])
            if not stopped:
                rc[0] += rc[1]
                rc[1] *= 0.62
                rc[0] = max(-18.0, min(18.0, rc[0] * 0.965))
            hip_w = (pos[0] + (-1 if flipped else 1) * p["hip"][0], pos[1] + p["hip"][1])
            vx = vy = 0.0
            if prev[c] is not None and not stopped:
                vx, vy = hip_w[0] - prev[c][0], hip_w[1] - prev[c][1]
            if abs(vx) > 30 or abs(vy) > 30:           # 転移・入れ替わり（幻→本物）は速さに数えない
                vx = vy = 0.0
                speed[c] = speedfx.Speed(LIME if c == "r" else INDIGO, seed=5, opts=FX)
                hist[c] = []
            prev[c] = hip_w
            fwd = vx if flipped else -vx
            hsp, csp = springs[c]
            if not stopped:
                sec = 1.0 if FX["secondary"] else 0.0       # 体の傾きの速さ・上下の動きにも遅れてついていく
                hsp.step(max(-4, min(9, fwd * 2.6 + abs(vy) * 1.4 + sec * (dl * 1.3 - vy * 0.8))))
                csp.step(max(-3, min(9, fwd * 3.0 + abs(vy) * 1.6 + sec * (dl * 1.0 - vy * 0.6))))
            p["hair"] = hsp.x + 0.6 * math.sin(f * 0.05 + (0 if c == "r" else 2))
            p["cape"] = csp.x
            if c == "r" and r_mode != "show" and t > ILLUSION:          # 宙に浮くときは髪を風になびかせる
                p["hair"] += 2.0
            pu = pulse[c]
            sxq, syq = (1 - pu) * (1 + sq * 0.6), (1 + pu * 0.5) * (1 - sq)
            im, xy, hip, hand, chest = draw_char(mod, p, pos, rot, sxq, syq, flipped, flash[c] > 0)
            spd = math.hypot(vx, vy)
            if stopped and hist[c]:
                spd = hist[c][-1][2]
            hist[c].append((im, xy, spd))
            hist[c] = hist[c][-20:]
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, pose=p, ks=ks, mod=mod, flipped=flipped,
                        tips=tips_of(mod, p, pos, flipped, rot))
            if not stopped:
                pulse[c] *= 0.72
        clones = []
        c_mode, c_u = clone_state(t)
        if c_mode != "hide":
            for j, ks in enumerate(ck):
                p, pos, rot, sq = ksample(ks, t)
                p = dict(p, hair=2.5 + 0.8 * math.sin(f * 0.07 + j), cape=1.0)
                im, xy, hip, hand, chest = draw_char(rumina, p, pos, rot, 1, 1, True)
                clones.append(dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest))
                live[("chand", j)] = hand
        rh, kh = S["r"]["hip"], S["k"]["hip"]
        live["rhand"], live["khand"] = S["r"]["hand"], S["k"]["hand"]
        live["kchest"] = S["k"]["chest"]
        live["cy"] = (S["r"]["hand"][1] + S["k"]["hand"][1]) / 2
        if fr(ULT[0]) <= f_src <= fr(ULT[1]):
            live["cxp"] = clash_x(t, S["r"]["hand"][0], S["k"]["hand"][0])
        elif f_src > fr(ULT[1]):
            live["cxp"] = kh[0] + 12
        else:
            live["cxp"] = (S["r"]["hand"][0] + S["k"]["hand"][0]) / 2

        # ---- 当たり
        if new_hit:
            who, kind, fl, stop, amp = new_hit
            hp[who] = 0.0 if kind == "final" else max(0.02, hp[who] - HP_DMG.get(kind, 0.1))
            kind = VIS.get(kind, kind)              # 斬撃は打撃の枝で描く（青い軌跡は K_SLASHES）
            lag_wait[who] = 24
            at = S[who]["hip"]
            front = -1 if who == "k" else 1
            hit_pt = (at[0] + front * 7, at[1] - 9)
            hdir = 0.0 if who == "k" else math.pi
            ag = "r" if who == "k" else "k"
            laser = kind in ("break", "ring", "laser", "laser_big", "final", "block")
            if fl > 1 and kind not in ("ring",) and FX["hit_flash"]:
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if not laser and kind != "illusion" and not FX["fx_layers"]:
                bursts.add(f_src, hit_pt, hdir, 0.75 if fl > 1 else (0.55 if fl else 0.4))   # 旧：放射の閃光（多層エフェクトを切ったとき）
            col_ = (196, 244, 60) if ag == "r" else (140, 170, 255)
            if FX["sparks"] and kind != "illusion":        # 火花：大きさ・速さ・寿命にばらつき。強さで数と勢い
                n_ = {0: 10, 1: 16, 2: 24, 3: 40}[fl]
                fx.add(effects.HitSparks(*hit_pt, hdir, n_, 3.2 + 1.0 * amp, 50 if kind != "ring" else 180, rng, col_))
            if FX["shockwave"] and kind in ("block", "gblock", "palm", "shard", "spike", "laser"):
                fx.add(effects.Shockwave(*hit_pt, hdir, 0.45 + 0.15 * fl, rng, span=140, thick=0.7))
            atk_flip = who == "r"                    # 紺星（右）の攻撃は左向き
            if kind == "block":
                bfx.add("impact_light" if FX["fx_layers"] else "hit_small", "lime", f_src, hit_pt, 0.7)
                bfx.add("toxic_small", "lime", f_src, hit_pt, 0.55)
                fx.add(effects.Sparks(*hit_pt, math.pi, 10, 3.5, 70, rng))
                clips.add("ru_hit", f_src, hit_pt, KH * 0.7)
                glow = (hit_pt[0], hit_pt[1], 4, 4, 24)
                pass
            if kind == "break":
                if barrier is not None:
                    barrier.break_()
                    barrier = None
                flash["k"], pulse["k"] = fl + 1, 0.22
                fx.add(effects.Explosion(*hit_pt, 0.8, rng, color="lime"))
                FX["shockwave"] and fx.add(effects.Shockwave(*hit_pt, 0.0, 1.0, rng))
                bfx.add("barrier_break", "orig", f_src, hit_pt, 1.0)
                if FX["magic_fx"]:                      # 命中：大きな爆発と衝撃波
                    bfx.add("impact_heavy", "lime", f_src, hit_pt, 1.05)
                    fx.add(effects.Explosion(*hit_pt, 0.9, rng, color="lime"))
                    FX["shockwave"] and fx.add(effects.Shockwave(*hit_pt, 0.0, 1.5, rng, span=360, flat=0.8))
                    if FX["cam_impact"]:
                        shocks.append([hit_pt[0], hit_pt[1], 0, 0.6])
                bfx.add("toxic_small", "lime", f_src, hit_pt, 0.9)
                clips.add("ru_hit", f_src, hit_pt, KH * 1.2)
                glow = (hit_pt[0], hit_pt[1], 6, 6, 34)
                pass
            if kind in ("blast", "palm", "kick", "spike", "shard"):
                d_ = math.pi if kind != "spike" else -math.pi / 2
                pt = hit_pt if kind != "spike" else (at[0], at[1] + 6)
                if kind == "spike":
                    bfx.add("ground", "konsei", f_src, (at[0], GROUND), 1.3)
                    bfx.add("ice_heavy", "konsei", f_src, (at[0], GROUND - 10), 0.9)
                else:
                    if FX["fx_layers"]:                 # 中心光・割れ形 3 枚・暈・ばらつく火花の多層の閃光
                        bfx.add("impact_light" if kind in ("palm", "shard") else "impact_heavy", "konsei", f_src, pt,
                                {"palm": 0.85, "shard": 0.7, "blast": 0.9, "kick": 1.0}[kind], flip=atk_flip)
                    else:
                        bfx.add({"palm": "hit_small", "shard": "hit_small"}.get(kind, "hit_heavy"), "konsei", f_src, pt,
                                {"palm": 0.8, "shard": 0.6, "blast": 0.9, "kick": 0.95}[kind], flip=atk_flip)
                # 属性（氷・結晶）：水圧の三日月と氷片が打った向きへ
                bfx.add("ice_small" if kind in ("palm", "shard") else "ice_heavy", "konsei", f_src, pt,
                        {"palm": 1.0, "shard": 0.8, "blast": 1.0, "kick": 1.1, "spike": 1.0}[kind] * (0.8 if FX["fx_layers"] else 1.0),
                        flip=atk_flip)
                fx.add(effects.Explosion(*pt, {"blast": 1.0, "kick": 0.9, "spike": 0.8}.get(kind, 0.5) * (0.6 if FX["fx_layers"] else 1.0),
                                         rng, color="ice"))
                fx.add(effects.Shards(*pt, 10 if kind != "palm" else 6, 4.0, rng, dir=d_, spread=0.8))
                if kind in ("blast", "kick"):
                    FX["shockwave"] and fx.add(effects.Shockwave(*pt, math.pi, 1.2, rng))
                flash["r"], pulse["r"] = fl + 1, 0.25 if fl > 1 else 0.15
                glow = (pt[0], pt[1], 8, 8, 40 if fl > 1 else 24)
                pass
                if kind in ("blast", "spike", "shard"):
                    pass
            if kind == "gblock":
                bfx.add("impact_light" if FX["fx_layers"] else "hit_small", "lime", f_src, hit_pt, 0.55, flip=True)
                fx.add(effects.Shards(*hit_pt, 5, 3.0, rng))
                scatter_motes([(hit_pt[0] + rng.uniform(-2, 2), hit_pt[1] + rng.uniform(-6, 6)) for _ in range(8)])
                pass
            if kind == "illusion":                      # 幻：光の欠片になって風に散る
                ghost_r = (S["r"]["im"], S["r"]["xy"], f_src, 30)
                fx.add(effects.Shards(*hit_pt, 6, 3.0, rng))
                glow = (rh[0], rh[1] - 10, 10, 10, 50)
                pass
            if kind == "ring":
                flash["k"], pulse["k"] = fl + 1, 0.25
                c_ = S["k"]["chest"]
                fx.add(effects.Explosion(*c_, 1.2, rng, color="lime"))
                bfx.add("ring_hit", "lime", f_src, c_, 1.0)
                if FX["cam_impact"]:
                    shocks.append([c_[0], c_[1], 0, 0.6])
                bfx.add("toxic_heavy", "lime", f_src, c_, 0.75)
                FX["shockwave"] and fx.add(effects.Shockwave(*c_, 0.0, 1.2, rng, span=360, flat=0.8))
                glow = (c_[0], c_[1], 10, 10, 60)
                pass
            if kind in ("laser", "laser_big"):
                big = kind == "laser_big"
                flash["k"], pulse["k"] = fl + 1, 0.2 if big else 0.1
                c_ = live.get("shot_at", S["k"]["chest"])
                fx.add(effects.Explosion(*c_, 0.9 if big else 0.4, rng, color="lime"))
                bfx.add("hit_heavy" if big else "hit_small", "lime", f_src, c_, 0.9 if big else 0.7)
                if FX["fx_layers"]:
                    bfx.add("impact_heavy" if big else "impact_light", "lime", f_src, c_,
                            (1.05 if FX["magic_fx"] else 0.7) if big else 0.55)
                if big and FX["magic_fx"]:              # 命中：大きな爆発と衝撃波
                    fx.add(effects.Explosion(*c_, 0.9, rng, color="lime"))
                    FX["shockwave"] and fx.add(effects.Shockwave(*c_, 0.0, 1.5, rng, span=360, flat=0.8))
                    if FX["cam_impact"]:
                        shocks.append([c_[0], c_[1], 0, 0.6])
                bfx.add("toxic_heavy" if big else "toxic_small", "lime", f_src, c_, 0.6 if big else 0.7)
                if big:
                    FX["shockwave"] and fx.add(effects.Shockwave(*c_, 0.0, 1.0, rng))
                glow = (c_[0], c_[1], 6, 6, 40 if big else 22)
                pass
            if kind == "final":
                fx.add(effects.Explosion(at[0], at[1] - 6, 2.6, rng, GROUND, color="lime"))
                fx.add(effects.Explosion(at[0] + 10, at[1] + 4, 1.2, rng, GROUND, color="ice"))
                bfx.add("final", "lime", f_src, (at[0], at[1] - 6), 1.0)
                if FX["cam_impact"]:
                    shocks.append([at[0], at[1] - 6, 0, 1.0])
                if FX["ult_stages"]:                    # 余韻：爆発のあとに、地面の光の溜まり・崩れる煙・冷える残り火
                    bfx.add("ult_afterglow", "lime", f_src + 14, (at[0] + 14, GROUND), 1.1)
                bfx.add("toxic_heavy", "lime", f_src, (at[0], at[1] - 6), 1.3)
                fx.add(effects.Shards(at[0], at[1] - 6, 30, 6.0, rng))
                flash["k"], pulse["k"] = fl + 1, 0.3
                glow = (at[0], at[1], 12, 12, 80)
                pass
                t_final_out = n_out / FPS
            # 白いフラッシュ：受けた側は 1 フレーム（重い当たりは 2）だけ白く
            flash[who] = (2 if fl > 1 else 1) if (FX["hit_flash"] and kind not in ("block", "gblock", "illusion")) else 0

        if not stopped:
            # ---- 結晶の矢 → ルミナのいた所に刺さる
            for t0, t1 in ARROWS:
                if f_src == fr(t0):
                    h = S["k"]["hand"]
                    tgt = (rh[0], GROUND - 4)
                    live[("arrow", t0)] = tgt
                    fx.add(effects.ShardShot(*h, *tgt, fr(t1 - t0)))
                    pass
                if f_src == fr(t1):
                    x = live[("arrow", t0)][0]
                    fx.add(effects.Spikes(x, GROUND, 3, 3, 12, rng))
                    bfx.add("ground_small", "konsei", f_src, (x, GROUND), 1.0)
                    fx.add(effects.Shards(x, GROUND - 4, 6, 3.0, rng))
                    pass
            # ---- 風の踏み込み
            for tg, who, d_ in GUSTS:
                if f_src == fr(tg):
                    clips.add("ru_gust", f_src, (S[who]["hip"][0], GROUND), KG, flip=d_ < 0)
                    hp_ = S[who]["hip"]
                    bfx.add("trail", PAL[who], f_src, (hp_[0], hp_[1] - 4), 0.9, flip=d_ < 0)
            # ---- 障壁
            if f_src == fr(4.24):
                barrier = fx.add(effects.Barrier(kh[0] - 9, kh[1] - 8, -1, 82, rng))
            if f_src == fr(15.46):                # 本物の射撃を受ける障壁（受けたらすぐ消す）
                fx.add(effects.Barrier(kh[0] - 9, kh[1] - 8, -1, 16, rng))
            # ---- 魔法陣射撃（2 発）・連環陣
            for ts in SHOTS_R:
                if f_src == fr(ts - 0.14):
                    tgt = (kh[0] - 9, kh[1] - 8)
                    clips.add("ru_shot", f_src, lambda fs: live["rhand"], KB,
                              length=lambda fs, tg=tgt: max(4.0, tg[0] - live["rhand"][0]))
                    pass
            if f_src == fr(CHAIN):
                tgt = kh[0] - 9
                clips.add("ru_chain", f_src, lambda fs: live["rhand"], 0.1,
                          length=lambda fs, tg=tgt: max(4.0, tg - live["rhand"][0]))
                for j in range(3):
                    pass
            # ---- 紺星の踏み込み：結晶の跡
            if fr(DASH_K[0]) <= f_src <= fr(DASH_K[1]) and f_src % 2 == 0:
                fx.add(effects.Shards(kh[0] + 6, kh[1] - rng.uniform(0, 14), 2, 1.5, rng, dir=0.0, spread=0.5))
            # ---- 魔法陣展開（ルミナの足もと）→ 棘
            if f_src == fr(SPIKES_R) - 30:
                clips.add("spikes", f_src, (rh[0], GROUND), KP)
            if f_src == fr(SPIKES_R):
                pass
            # ---- 宙からの結晶の雨
            for t0, t1 in RAIN_K:
                if f_src == fr(t0):
                    h = S["k"]["hand"]
                    fx.add(effects.ShardShot(*h, rh[0] + 4, rh[1] - 10, fr(t1 - t0)))
                    pass
            # ---- 蒼耀の奔流（幻を呑む）
            if f_src == fr(11.90):              # 溜め：手もとの魔法陣（放出まで回る）
                bfx.add("circle_charge", "konsei", f_src, lambda fs: live["khand"], 1.0, time=0.8)
            if f_src == fr(7.50):               # 紺星の詠唱：足もとの陣
                bfx.add("circle_floor", "konsei", f_src, (kh[0], GROUND), 0.9, time=0.9)
            if f_src == fr(18.90):              # 必殺の溜め：ルミナの手もとの陣（解放まで）
                bfx.add("circle_charge", "lime", f_src, lambda fs: live["rhand"], 1.4, time=1.0)
            if f_src == fr(19.20):
                bfx.add("circle_charge", "konsei", f_src, lambda fs: live["khand"], 1.2, time=0.7)
            for td in (DASH_K[0], 10.0, 16.10, 16.70):  # 紺星の踏み込み：残像（左へ）
                if f_src == fr(td):
                    bfx.add("trail", "konsei", f_src, (kh[0] + 4, kh[1] - 14), 1.0, flip=True)
            for tg_ in (6.54, 9.84, 10.14, 16.02, 16.54):   # 予備動作：踏み込み・打撃の直前に力が手もとへ集まる
                if f_src == fr(tg_):
                    bfx.add("anticip", "konsei", f_src, lambda fs: live["khand"], 1.4)
            r_glints = [ts - 0.22 for ts in SHOTS_R] + [CHAIN + 0.10, RING - 0.05] + \
                [th - 0.30 for th in [SHOT_RR] + [ft for _, ft in CLONES] + [AIR_HIT]]
            for tg_ in r_glints:
                if f_src == fr(tg_):
                    bfx.add("anticip", "lime", f_src, lambda fs: live["rhand"], 1.2)
            if f_src == fr(ULT[0] - 0.22):
                bfx.add("anticip", "lime", f_src, lambda fs: live["rhand"], 2.4)
                bfx.add("anticip", "konsei", f_src, lambda fs: live["khand"], 2.0)
            if f_src == fr(ULT[0]):            # 必殺の発動：一瞬のズーム
                if FX["cam_zoom"]:
                    zoom.v += 0.05
                    zpunch = 0.16
                if FX["ult_stages"]:            # 発動：白い閃光＋光柱＋六角の輪＋揺らぐ光芒（両者）
                    bfx.add("ult_ignite", "lime", f_src, lambda fs: live["rhand"], 0.9)
                    bfx.add("ult_ignite", "konsei", f_src, lambda fs: live["khand"], 0.8)
                    scr_flash = max(scr_flash, 0.35) if FX["hit_flash"] else scr_flash
                if FX["cam_impact"]:
                    shocks.append([live["cxp"], live["cy"], 0, 0.7])
            if FX["ult_stages"] and f_src == fr(ULT[0] - 0.95):   # エネルギー収束：らせんで吸い込む粒・縮む輪・脈打つ球
                bfx.add("ult_converge", "lime", f_src, lambda fs: live["rhand"], 1.0, time=1.0)
                bfx.add("ult_converge", "konsei", f_src + 6, lambda fs: live["khand"], 0.85, time=0.95)
            for th_, pre_, s_ in K_SLASHES:     # 紺星の斬撃：手の魔力の刃が描く青い軌跡（左向き）
                if f_src == fr(th_) - 4:
                    h_ = S["k"]["hand"]
                    if FX["k_slashes"]:
                        if pre_ == "k_upslash":         # 斬り上げ：二人の間（打ち上げる所）に置く
                            at_ = (S["r"]["hip"][0] + 2, h_[1] - 6)
                        else:
                            at_ = (h_[0] - 10, h_[1])
                        bfx.add(pre_, "konsei", f_src, at_, s_, flip=True)
                    else:
                        bfx.add("strike", "konsei", f_src, (h_[0] - 2, h_[1]), 0.8, flip=True)
            if FX["k_slashes"] and f_src == fr(K_WAVE[0]):   # 魔力の斬撃：刃が飛んで奥の壁に当たる
                x0_, f0_ = S["k"]["hand"][0] - 14, f_src
                wx_ = lambda fs, x0=x0_, f0=f0_: max(4.0, x0 - (fs - f0) * (x0 - 4.0) / max(1, fr(K_WAVE[1]) - f0))
                bfx.add("k_wave", "konsei", f_src, lambda fs: (wx_(fs), GROUND - 22), 0.7, flip=True)
            if FX["k_slashes"] and f_src == fr(K_WAVE[1]):
                pw_ = (6.0, GROUND - 22)
                bfx.add("impact_heavy", "konsei", f_src, pw_, 0.8)
                bfx.add("ice_heavy", "konsei", f_src, pw_, 0.8)
                fx.add(effects.Shards(*pw_, 14, 4.5, rng, dir=0.0, spread=1.0))
                FX["shockwave"] and fx.add(effects.Shockwave(*pw_, 0.0, 1.0, rng))
                if FX["shake"]:
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 2)
                if FX["cam_impact"]:
                    shocks.append([pw_[0], pw_[1], 0, 0.5])
            # ---- ルミナの魔法：魔法陣 3 枚（時間差・回る速さが違う）→ 収束 → 発射の中心光 → 光線の周りの不規則なエネルギー
            if FX["magic_fx"]:
                for tf_, src_, s_ in MAGIC:
                    f0_ = fr(tf_)
                    if not f0_ - 27 <= f_src <= f0_ + 2 or f_src not in (f0_ - 27, f0_ - 18, f0_, f0_ + 2):
                        continue
                    hfn_ = (lambda fs: live["rhand"]) if src_ == "r" else \
                        (lambda fs, j=src_: live.get(("chand", j), (CX + CLONES[j][0][0] + 8, GROUND + CLONES[j][0][1] - 20)))
                    h0_ = hfn_(0)
                    aim_ = live.get("shot_at") if (f_src >= f0_ and tf_ > 15) else (S["k"]["chest"][0], S["k"]["chest"][1] - 2)
                    if tf_ < 15:
                        aim_ = (kh[0] - 9, h0_[1])
                    rot_ = ang_to(h0_, aim_)
                    if f_src == f0_ - 27:
                        bfx.add("ult_converge", "lime", f_src, hfn_, 0.4 * s_, time=0.5)
                    elif f_src == f0_ - 18:
                        bfx.add("ru_circles", "lime", f_src, hfn_, s_, rot=rot_)
                    elif f_src == f0_:
                        bfx.add("muzzle", "lime", f_src, hfn_, 0.8 * s_)
                    else:
                        L_ = max(10.0, dist(h0_, aim_))
                        bfx.add("arc_laser", "lime", f_src, hfn_, L_ * 6 / 680, rot=rot_)
            if f_src == fr(BEAM_K[0]) - B_["release"]:
                circle_k = fx.add(effects.MagicCircle(kh[0], GROUND, 22, rng, color=(130, 140, 255)))
                clips.add("crystal", f_src, lambda fs: live["khand"], KB, loop=B_["loop"], hold_until=fr(BEAM_K[1]),
                          outro=B_["outro"], flip=True, length=lambda fs: max(4.0, live["khand"][0] - 18))
            if f_src == fr(BEAM_K[0]) and circle_k is not None:
                circle_k.end()
            if fr(BEAM_K[0]) <= f_src <= fr(BEAM_K[1]):
                shake_left, shake_amp = max(shake_left, 2), max(shake_amp, 1)
            # ---- 幻が消える：消えたドットを光の欠片にする
            if ghost_r is not None:
                gim, gxy, g0, glen = ghost_r
                u0, u1 = (f_src - g0 - 1) / glen, (f_src - g0) / glen
                scatter_motes(vanished_pixels(gim, gxy, max(-1, u0), u1))
                if u1 >= 1:
                    ghost_r = None
            # ---- 本物が現れる・風の転移
            if f_src == fr(APPEAR[0]):
                converge_motes((rh[0], rh[1] - 12), 90, 40, fr(APPEAR[1] - APPEAR[0]))
            if f_src == fr(TELE[0]):
                pass
            if fr(TELE[0]) <= f_src < fr(TELE[0] + 0.07):
                im_, xy_ = S["r"]["im"], S["r"]["xy"]
                u0, u1 = (f_src - fr(TELE[0])) / (0.07 * FPS), (f_src - fr(TELE[0]) + 1) / (0.07 * FPS)
                scatter_motes(vanished_pixels(im_, xy_, u0, u1), wind=(-0.05, -0.02), sp=(0.5, 1.4))
            if f_src == fr(TELE[1]) - 6:
                converge_motes((CX - 132, GROUND - 56 - 14), 50, 22, 8)
            # ---- 環状展開
            if f_src == fr(RING):
                clips.add("ru_ring", f_src, lambda fs: live["kchest"], KR)
                for j in range(6):
                    pass
            # ---- 分身の現れ・消え
            if f_src == fr(CLONE_SHOW[0]):
                for j, (p_, _) in enumerate(CLONES):
                    converge_motes((CX + p_[0], GROUND + p_[1] - 26), 40, 26, 14)
            if fr(CLONE_SHOW[1]) <= f_src < fr(CLONE_SHOW[1] + 0.35):
                for cl in clones:
                    u0, u1 = (t - CLONE_SHOW[1]) / 0.35, (t + 1 / FPS - CLONE_SHOW[1]) / 0.35
                    scatter_motes(vanished_pixels(cl["im"], cl["xy"], u0, u1)[::2])
            # ---- 3 方向の射撃（本物＋分身）と宙からの一射：光線は相手の胸へ向けて回す
            shots = [(SHOT_RR, "r", None)] + [(ft, "c", j) for j, (_, ft) in enumerate(CLONES)] + [(AIR_HIT, "r", None)]
            for th, src, j in shots:
                if f_src == fr(th - 0.2):
                    if src == "r":
                        hand_fn = lambda fs: live["rhand"]
                    else:
                        hp_ = clones[j]["hand"] if j < len(clones) else rh
                        hand_fn = lambda fs, h=hp_: h
                    tgt = (S["k"]["chest"][0], S["k"]["chest"][1] - 2)
                    h0 = hand_fn(0)
                    clips.add("ru_shot", f_src, hand_fn, KB, rot=ang_to(h0, tgt), length=dist(h0, tgt) + 2)
                    live["shot_at"] = tgt
                    pass
                if f_src == fr(th) and src == "c":          # 分身の射撃は跳んでかわされる：狙った所で光が散る
                    p_ = live.get("shot_at", S["k"]["chest"])
                    bfx.add("impact_light", "lime", f_src, p_, 0.35)
                    scatter_motes([(p_[0] + rng.uniform(-3, 3), p_[1] + rng.uniform(-4, 4)) for _ in range(10)])
                elif f_src == fr(th):
                    clips.add("ru_hit", f_src, live.get("shot_at", S["k"]["chest"]), KH,
                              rot=ang_to(live["rhand"] if src == "r" else clones[j]["hand"] if j is not None and j < len(clones) else rh,
                                         live.get("shot_at", S["k"]["chest"])))
            # ---- 必殺のぶつかり合い
            if f_src == fr(18.60):
                circle_k = fx.add(effects.MagicCircle(kh[0], GROUND, 22, rng, color=(130, 140, 255)))
                circle_r = fx.add(effects.MagicCircle(rh[0], GROUND, 22, rng, color=(190, 240, 70)))
            if fr(18.6) < f_src < fr(ULT[0]) and f_src % 4 == 0:            # 溜め：ルミナに光の欠片が集まる
                converge_motes((rh[0], rh[1] - 10), 6, 30, 14)
            if fr(18.6) < f_src < fr(ULT[0]) and f_src % 6 == 3:
                fx.add(effects.Shards(kh[0] + rng.uniform(-18, 18), GROUND - 2, 1, 2.0, rng, dir=-math.pi / 2, spread=0.3))
            if f_src == fr(ULT[0]) - B_["release"]:
                clips.add("ru_ult", f_src, lambda fs: live["rhand"], KB, loop=B_["loop"], hold_until=fr(ULT[1]) + 10,
                          outro=B_["outro"], length=lambda fs: max(4.0, live["cxp"] - live["rhand"][0]))
                clips.add("crystal", f_src, lambda fs: live["khand"], KB, loop=B_["loop"], hold_until=fr(ULT[1]),
                          outro=B_["outro"], flip=True, length=lambda fs: max(4.0, live["khand"][0] - live["cxp"]))
            if f_src == fr(ULT[0]):
                for c_ in (circle_k, circle_r):
                    if c_ is not None:
                        c_.end()
            if f_src == fr(ULT[0]) + 4:
                clips.add("clash", f_src, lambda fs: (live["cxp"], live["cy"]), KC, loop=(0, 36), hold_until=fr(ULT[1]), outro=36)
            if f_src == fr(RAIN_CLIP):
                clips.add("ru_rain", f_src, (kh[0] + 2, GROUND), 0.11)
            if fr(ULT[0]) <= f_src <= fr(ULT[1]):
                shake_left, shake_amp = max(shake_left, 2), max(shake_amp, 1)
                zoom.v += 0.002
                if f_src % 4 == 0:
                    fx.add(effects.Shards(live["cxp"], live["cy"], 2, 3.5, rng))
                if f_src in beats:
                    bx, by = live["cxp"], live["cy"]
                    a_ = beats[f_src]
                    fx.add(effects.Shockwave(bx, by, 0, 0.35 + 0.25 * a_, rng, span=360, flat=0.85, thick=0.35))
                    bfx.add("clash", "orig", f_src, (bx, by), 0.6 + 0.4 * a_)
                    bfx.add("ice_small", "konsei", f_src, (bx, by), 0.6 + 0.3 * a_, flip=True)
                    bfx.add("toxic_small", "lime", f_src, (bx, by), 0.4 + 0.3 * a_)
                    fx.add(effects.Shards(bx, by, int(6 + 6 * a_), 4.5, rng))
                    shake_left, shake_amp = max(shake_left, 7), max(shake_amp, 1 + round(a_))
                    zoom.v += 0.012 * a_
                    pass
                if any(f_src == fr(x) for x in RAIN_HITS):
                    flash["k"], pulse["k"] = 2, 0.12
                    pr_ = (kh[0] + rng.uniform(-6, 6), kh[1] - rng.uniform(0, 16))
                    fx.add(effects.Explosion(*pr_, 0.5, rng, color="lime"))
                    bfx.add("hit_small", "lime", f_src, pr_, 0.6)
                    bfx.add("toxic_small", "lime", f_src, pr_, 0.6)
                    shake_left, shake_amp = max(shake_left, 6), max(shake_amp, 2)
                    pass
        # ---- 床の土煙・叩きつけ・時刻で鳴る音
        if not stopped and f_src in dust_at:
            for who, size in dust_at.pop(f_src):
                x = S[who]["hip"][0]
                fx.add(effects.Dust(x, GROUND - 1, 0, size, rng))
                if size >= 0.95:
                    bfx.add("land", "orig", f_src, (x, GROUND), min(1.4, size))
                    pass
        if not stopped and f_src in slam_at:
            amp = slam_at.pop(f_src)
            fx.add(effects.Dust(kh[0], GROUND - 1, 0, amp * 1.3, rng))
            bfx.add("land", "orig", f_src, (kh[0], GROUND), min(1.6, amp * 1.2))
            pass
            shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
        if not stopped:
            fx.update()
        fx.events.clear()
        comp = window is None or window[0] - 20 <= f_src <= window[1]
        if comp:
            fx_back, fx_front = fx.render()

            # ---- 重ねる
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(fx_back)
            if ghost_r is not None:                       # 消えていく幻
                gim, gxy, g0, glen = ghost_r
                u = (f_src - g0) / glen
                st.alpha_composite(phase_mask(gim, u, "out"), (int(round(gxy[0])), int(round(gxy[1]))))
            for cl in clones:                             # 分身：ライムに寄せた半透明・走査線のちらつき
                im_ = speedfx.tint(cl["im"], LIME, 0.42, 0.82)
                a = np.array(im_)
                a[(np.arange(a.shape[0]) + f) % 3 == 0, :, 3] //= 2
                im_ = Image.fromarray(a, "RGBA")
                if c_mode in ("in", "out"):
                    im_ = phase_mask(im_, c_u, c_mode)
                st.alpha_composite(im_, (int(round(cl["xy"][0])), int(round(cl["xy"][1]))))
            for c in ("k", "r"):
                if c == "r" and r_mode == "hide":
                    continue
                hd = S[c]["hand"]
                tip = 0.0 if (prev_hand[c] is None or stopped) else math.hypot(hd[0] - prev_hand[c][0], hd[1] - prev_hand[c][1])
                prev_hand[c] = hd
                H_ = hist[c]
                v = (0.0, 0.0) if (len(H_) < 2 or stopped) else (H_[-1][1][0] - H_[-2][1][0], H_[-1][1][1] - H_[-2][1][1])
                if abs(v[0]) > 30 or abs(v[1]) > 30:
                    v = (0.0, 0.0)
                sp = speed[c]
                im_ = S[c]["im"]
                if c == "r" and r_mode in ("in", "out"):
                    im_ = phase_mask(im_, r_u, r_mode)
                sp.feed(im_, S[c]["xy"], v, min(tip, 12.0), stopped,
                        tips=S[c]["tips"] if not (c == "r" and r_mode != "show") else {})
                subs = None
                if sp.wants_smear():
                    subs = []
                    for j in (3, 2, 1):
                        q, qpos, qrot, qsq = ksample(S[c]["ks"], max(0.0, t - j / (4 * FPS)))
                        q = dict(q)
                        q["hair"], q["cape"] = S[c]["pose"]["hair"], S[c]["pose"]["cape"]
                        qim, qxy, _, _, _ = draw_char(S[c]["mod"], q, qpos, qrot, 1, 1, S[c]["flipped"])
                        if abs(qxy[0] - S[c]["xy"][0]) > 30:
                            continue
                        subs.append((qim, qxy))
                back_, body_ = sp.layers(st.size, subs)
                for L_ in back_:
                    st.alpha_composite(L_)
                st.alpha_composite(body_)
            st.alpha_composite(fx_front)
            st = compose_stage(bg, st)
            if impact_now is not None:
                st = speedfx.impact_frame(st.size, impact_now[0], impact_now[1], impact_now[2], impact_now[3])

        # ---- カメラ
        vis_r = r_mode != "hide" or t < ILLUSION
        top_y = min(rh[1] if vis_r else GROUND, kh[1])
        lift = max(0.0, GROUND - 26 - top_y)
        tx_ = (rh[0] + kh[0]) / 2
        ty_ = GROUND - 50 - lift * 0.55
        fast_ = max(speed["r"].cur[2] if hasattr(speed["r"], "cur") else 0, speed["k"].cur[2] if hasattr(speed["k"], "cur") else 0)
        if FX["cam_follow"]:                     # 高速移動：動く向きへ先回りし、追従も速める
            vxs = [speed[c].cur[3][0] for c in "rk" if hasattr(speed[c], "cur") and speed[c].cur[2] > 1.6]
            tl = max(-14.0, min(14.0, (max(vxs, key=abs) if vxs else 0.0) * 4.0))
            lead += (tl - lead) * (0.25 if abs(tl) > abs(lead) else 0.08)
            tx_ += lead
            camx += (tx_ - camx) * min(0.30, 0.10 + 0.05 * fast_)
        else:
            camx += (tx_ - camx) * 0.10
        camy += (ty_ - camy) * 0.15
        dd = abs(kh[0] - rh[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        intro_z = max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0
        ult = 1.0 if ULT[0] - 0.2 < t < ULT[1] + 0.6 else 0.0
        push = ease("in", min(1.0, max(0.0, (t - ULT[0]) / (ULT[1] - ULT[0])))) if ult else 0.0
        # 大規模攻撃（降り注ぐ光線）：寄りをいったん引いて全体を見せる → 決着で戻す
        wide = ease("io", min(1.0, max(0.0, (t - RAIN_CLIP - 0.1) / 0.35))) * (1.0 if t < ULT[1] else 0.0)
        z = zoom.step(zt - 0.1 * intro_z - lift * 0.006 + (0.07 if stopped else 0.0) - 0.06 * ult + 0.16 * push * (1 - 0.8 * wide))
        if FX["ult_pull"] and ULT[0] + 0.05 < t < ULT[0] + 0.9:            # 必殺の発動中：いったん引いて全体を見せる
            z -= 0.22 * math.sin(math.pi * (t - ULT[0] - 0.05) / 0.85)
        z = max(1.0, z + zpunch)
        zpunch *= 0.84
        vw, vh = stage.SW / z, stage.SH / z
        cx_, cy_ = camx, camy
        if hshake is not None:                    # 当たりの揺れ：打たれた向きへ大きく振れ、逆へ戻りながら減衰
            hx_, hy_, age_, len_ = hshake
            dec = math.exp(-age_ / (len_ / 2.6))
            ph = math.cos(age_ * math.pi * 0.85)
            cx_ += hx_ * dec * ph + hy_ * 0.0
            cy_ += hy_ * dec * ph * 0.6 + abs(hx_) * 0.25 * dec * math.sin(age_ * 2.2)
            hshake[2] += 1
            if hshake[2] >= len_:
                hshake = None
        if shake_left > 0 and FX["shake"]:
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
        for c in "rk":
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12
        if comp:
            frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
            to_scr = lambda q: ((q[0] - box[0]) * (OUT_W / vw), (q[1] - box[1]) * (OUT_W / vw))
            if impact_now is None:
                clips.draw(frame, f_src, to_scr, OUT_W / vw)
                bfx.draw(frame, f_src, to_scr, OUT_W / vw)
            bursts.draw(frame, f_src, to_scr, OUT_W / vw)
            for sk in shocks:                     # 大きな着弾：画面全体へ広がる衝撃の輪（白い芯＋外の淡い帯）
                ux = sk[2] / 14
                sx_, sy_ = to_scr((sk[0], sk[1]))
                rad = 60 + OUT_W * 1.1 * (1 - (1 - ux) ** 2.2)
                a_ = int(255 * sk[3] * (1 - ux) ** 1.4)
                lay = Image.new("RGBA", frame.size)
                dr = ImageDraw.Draw(lay)
                w_ = int(10 + 40 * sk[3] * (1 - ux))
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(200, 230, 255, a_ // 3), width=w_ * 2)
                dr.ellipse([sx_ - rad, sy_ - rad * 0.62, sx_ + rad, sy_ + rad * 0.62], outline=(255, 255, 245, a_), width=max(2, w_ // 3))
                frame.alpha_composite(lay)
            if scr_flash > 0 and impact_now is None:   # 画面の瞬間的な白いフラッシュ（1 フレーム。インパクトフレームとは重ねない）
                frame.alpha_composite(Image.new("RGBA", frame.size, (255, 252, 240, int(255 * min(0.6, scr_flash)))))
            sc = OUT_W / vw
            for gx, gy, rad, strength in fx.glows:
                frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc, min(0.9, strength)))
            if glow:
                gx, gy, left, total, rad = glow
                frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc,
                                            0.95 * (left / total) ** 0.7))
                glow = (gx, gy, left - 1, total, rad) if left > 1 else None
            t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
            t_out = n_out / FPS
            hud_t0 = INTRO_END + 0.4
            HUD_.draw(frame, hp["r"], hp["k"], lag["r"], lag["k"], 99 - max(0.0, t_out - hud_t0),
                      alpha=max(0.0, min(1.0, (t_out - hud_t0) / 0.2)))
            if n_out < vs_intro.N:
                frame.alpha_composite(intro.frame(n_out))
            overlay(frame, t_out, t_ko)
            if window is None or window[0] <= f_src <= window[1]:
                write(frame.convert("RGB").tobytes())
        impact_now = None
        scr_flash = 0.0
        for sk in shocks:
            sk[2] += 1
        shocks = [sk for sk in shocks if sk[2] < 14]
        track.append((f_src, rh[0], kh[0], cx_, vw))
        for c in "rk":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    t_ko = (t_final_out + 1.2) if t_final_out is not None else None
    return n_out, track, t_ko


# ------------------------------------------------------------------ 音（sfx/engine.py・sfx/profiles.py）
# 音の出来事は、動きの時計の時刻で 1 か所にまとめて書く（予備動作・発生・命中・余韻を別々の出来事にする）。
# 書き出しのときに、ヒットストップ込みの出力の時刻へ換算して鳴らす。
# (時刻, 出来事, 誰の位置で鳴らすか r/k/c, 強さ, 持続音なら終わりの時刻)
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))

    def circle(c, t_app, t_fire, who, size=1.0, count=1):
        """魔法陣の 4 段階：出現 → 回転（持続）→ 完成 → 発動。厚み＝大きさ×数"""
        th = min(2.0, size * (1 + 0.25 * (count - 1)))
        add(t_app, f"{c}.circle.appear", who, th)
        if t_fire - t_app > 0.12:
            add(t_app + 0.03, f"{c}.circle.spin", who, th, t_fire)
        add(max(t_app + 0.04, min(t_app + 0.6 * (t_fire - t_app), t_fire - 0.05)), f"{c}.circle.complete", who, th)
        add(t_fire, f"{c}.circle.fire", who, th)

    def laser(t_charge, t_fire, t_hit, who, at_hit, s=1.0, fade=True):
        """光線の 5 段階：溜め（低い振動）→ 発射の破裂 → 飛翔（持続）→（命中は当たりの表）→ 消失の残響"""
        add(t_charge, "r.laser.charge", who, s, t_fire)
        add(t_fire, "r.laser.fire", who, s)
        add(t_fire, "r.laser.travel", who, s * 0.9, t_hit)
        if fade:
            add(t_hit + 0.10, "r.laser.fade", at_hit, s)

    # 序盤：結晶の矢を風の足さばきでかわす
    for t0, t1 in ARROWS:
        add(t0 - 0.08, "c.swing", "k", 0.7)
        add(t0, "k.arrow.cast", "k")
        add(t1, "k.arrow.land", ("r", t0), 0.9)
    for tg, who, d_ in GUSTS[:3]:
        add(tg, "r.windstep", who, 0.9)
    add(3.70, "c.jump", "r", 0.7)
    add(3.99, "c.land", "r", 0.7)
    add(4.24, "k.barrier.up", "k")
    # 魔法陣射撃 2 発（陣 4 段階＋光線 5 段階。命中＝障壁で受ける）
    for ts, th in zip(SHOTS_R, (4.46, 4.86)):
        circle("r", ts - 0.14, ts, "r", 0.8)
        laser(ts - 0.12, ts, th, "r", "k", 0.9)
    # 連環陣：陣が 3 つ順に開く（数の厚み）→ 1 本の太い光線が 3 つを通る
    for j in range(3):
        add(CHAIN + 0.08 * j, "r.circle.appear", "r", 0.8 + 0.15 * j)
    add(CHAIN + 0.03, "r.circle.spin", "r", 1.5, CHAIN + 0.30)
    add(CHAIN + 0.24, "r.circle.complete", "r", 1.5)
    add(CHAIN + 0.30, "r.circle.fire", "r", 1.5)
    laser(CHAIN + 0.18, CHAIN + 0.30, 5.56, "r", "k", 1.2)
    for j in range(3):
        add(CHAIN + 0.31 + 0.02 * j, "r.chain.pass", "r", 0.8 + 0.2 * j)
    add(5.74, "c.land", "k", 0.8)
    # 紺星の見せ場（予備動作 → 急加速 → 打撃）
    add(6.60, "c.swing", "k", 0.6)
    add(6.70, "k.dash", "k", 1.1)
    add(6.86, "k.slash.swing", "k", 1.1)
    add(7.08, "c.jump", "r", 0.6)
    add(7.38, "c.land", "r", 1.0)
    circle("k", 7.50, 7.90, "k", 1.0)                    # 紺星の足もとの陣 → ルミナの足もとへ
    circle("k", 7.90, SPIKES_R, "r", 1.3)                # ルミナの足もとの陣 → 棘
    add(8.54, "c.jump", "r", 0.6)
    add(8.90, "c.land", "r", 1.0)
    add(9.10, "c.jump", "k", 1.0)
    for t0, _ in RAIN_K:
        add(t0, "k.shardrain.cast", "k")
    add(9.92, "c.land", "k", 1.0)
    add(10.00, "k.dash", "k", 0.8)
    add(10.06, "k.slash.swing", "k", 0.9)
    add(10.26, "k.slash.swing", "k", 0.9)
    add(10.44, "c.swing", "k", 0.7)
    add(10.47, "k.slash.swing", "k", 1.1)
    add(10.62, "c.jump", "r", 0.6)
    add(10.90, "c.land", "r", 1.0)
    add(10.90, "c.backstep", "k", 0.9)
    # 蒼耀の奔流：陣と溜め（低い振動）→ 発射 → 持続 → 幻を貫く → 消える残響
    circle("k", 11.90, BEAM_K[0], "k", 1.1)
    add(11.90, "k.beam.charge", "k", 1.0, BEAM_K[0])
    add(BEAM_K[0], "k.beam.fire", "k", 1.1)
    add(BEAM_K[0], "k.beam.loop", "k", 1.0, BEAM_K[1])
    add(BEAM_K[1], "k.beam.fade", "r", 1.0)
    # ルミナの見せ場
    add(APPEAR[0], "r.appear", "r")
    circle("r", RING, RING + 0.42, "k", 1.0, 6)          # 環状展開：陣 6 つ（いちばん厚い通常の陣）
    for j in range(6):
        add(RING + 0.42 + 0.01 * j, "r.laser.fire", "k", 0.6)
    add(RING + 0.42, "r.laser.travel", "k", 1.0, 14.70)
    add(14.80, "r.laser.fade", "k", 1.3)
    add(15.04, "c.jump", "r", 0.6)
    add(15.20, "c.land", "r", 0.8)
    add(CLONE_SHOW[0], "r.clone", "r", 1.0)
    shots = [SHOT_RR] + [ft for _, ft in CLONES] + [AIR_HIT]
    for th in shots:
        big = th in (CLONES[-1][1], AIR_HIT)
        circle("r", th - 0.20, th - 0.06, "r", 0.8)
        laser(th - 0.16, th - 0.06, th, "r", "k", 1.1 if big else 0.85, fade=th in (CLONES[-1][1], AIR_HIT))
    add(15.46, "k.barrier.up", "k", 0.7)
    add(15.74, "c.jump", "k", 0.9)
    add(16.04, "c.land", "k", 0.9)
    add(16.10, "k.dash", "k", 1.0)
    add(16.13, "k.slash.swing", "k", 1.0)
    add(16.46, "c.land", "r", 0.9)
    add(CLONE_SHOW[1], "r.vanish", "r", 0.7)
    add(16.58, "c.swing", "k", 0.6)
    add(16.70, "k.dash", "k", 1.1)
    add(16.84, "k.slash.heavy", "k", 1.0)
    add(K_WAVE[1], "k.wave.hit", "k", 1.0)
    add(TELE[0], "r.windstep", "r", 1.1)
    add(TELE[0] + 0.02, "r.vanish", "r", 0.6)
    add(TELE[1] - 0.06, "r.clone", "r", 0.8)
    add(17.62, "c.land", "k", 1.1)
    add(17.70, "c.land", "r", 0.8)
    add(18.22, "c.backstep", "k", 0.9)
    # 必殺（ult バス）：両者の陣（大・複数）と溜め → 増幅 → 解放 → 押し合い（持続 3 層）→ 降り注ぐ光線 → 決着
    circle("k", 18.60, ULT[0], "k", 1.3, 2)
    circle("r", 18.70, ULT[0], "r", 1.6, 2)
    add(18.90, "r.ult.charge", "r", 1.0, ULT[0])
    add(19.20, "k.beam.charge", "k", 1.1, ULT[0])
    add(19.42, "r.ult.riser", "r")
    add(ULT[0], "r.ult.fire", "r", 1.1)
    add(ULT[0], "k.ult.fire", "k", 1.0)
    add(ULT[0], "r.ult.loop", "r", 1.0, ULT[1] + 0.15)
    add(ULT[0], "k.ult.loop", "k", 0.9, ULT[1])
    add(ULT[0] + 0.05, "x.clash.loop", "c", 1.0, ULT[1])
    for u, a_ in ((0.0, 1.0), (0.6, 0.6), (1.2, 1.0), (1.55, 0.6), (1.9, 1.2)):
        add(ULT[0] + u, "x.clash.beat", "c", 0.7 + 0.3 * a_)
    circle("r", RAIN_CLIP, RAIN_CLIP + 0.30, "k", 1.6)    # 頭上の大きな陣 → 降り注ぐ光線
    for j in range(8):
        add(RAIN_CLIP + 0.30 + 0.055 * j, "r.rain", "k", 0.6 + 0.05 * j)
    add(ULT[1] + 0.20, "r.laser.fade", "k", 1.6)
    add(ULT[1] + 0.15, "k.beam.fade", "k", 1.0)
    add(23.22, "c.bodyfall", "k", 1.2)
    add(23.44, "c.bounce", "k", 0.8)
    add(23.00, "r.windstep", "r", 0.4)
    return C


# 当たりの種類 → 命中の出来事（強さ）
HIT_SOUNDS = {
    "block": [("r.laser.block", 1.0), ("k.guard", 0.9)],
    "break": [("r.chain.break", 1.2), ("k.barrier.break", 1.1), ("hit.light", 0.9)],
    "blast": [("k.palm.hit", 1.2)], "palm": [("k.palm.hit", 0.9)], "kick": [("k.kick.hit", 1.2)],
    "dslash": [("k.slash.hit", 1.2), ("k.palm.hit", 0.6)], "slash": [("k.slash.hit", 0.9)],
    "upslash": [("k.slash.hit", 1.1), ("k.kick.hit", 0.7)], "counter": [("k.slash.hit", 1.2), ("k.palm.hit", 0.5)],
    "spike": [("k.spikes", 1.2), ("hit.crystal", 1.0)], "gblock": [("r.guard", 0.9)], "shard": [("k.shard.hit", 1.0)],
    "illusion": [("illusion.pierce", 1.0), ("r.vanish", 1.2)],
    "ring": [("r.ring.hit", 1.2)], "laser": [("r.laser.impact", 0.85)],
    "laser_big": [("r.laser.impact", 1.25), ("hit.light", 1.0)],
    "final": [("r.final", 1.2), ("k.star.shatter", 1.0)],
}


def make_audio(track, t_ko, n, wav):
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, "sfx"))          # profiles.py をここから読む
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(HERE, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    last_src = max(first)

    def out_frame(t):
        return first.get(min(fr(t), last_src), len(track) - 1)

    def pan(x, i):
        _, _, _, cam, vw = track[i]
        return max(-1.0, min(1.0, (x - cam) / (vw / 2)))

    def where(who, t):
        i = out_frame(t)
        if isinstance(who, tuple):
            who, t2 = who
            j = out_frame(t2)
        else:
            j = i
        x = {"r": track[j][1], "k": track[j][2]}.get(who, track[i][3])
        return pan(x, i)

    mix = engine.Mixer()
    for t, name, who, s, end in cues():
        i = out_frame(t)
        dur = (out_frame(end) - i) / FPS if end else None
        mix.play(name, i / FPS, where(who, t), s, dur)
    for t, who, kind, fl, stop, amp in HITS:                # 命中は当たりの表から（ヒットストップの始まりに合わせる）
        for name, s in HIT_SOUNDS.get(kind, []):
            mix.play(name, out_frame(t) / FPS, where(who, t), s)
    # 対戦表示（出力のフレームで決まっている）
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
    info = mix.render(wav, n / FPS)
    with open(os.path.join(HERE, "out", "fight4_sfx_events.txt"), "w") as f:
        for e in sorted(mix.log):
            f.write(f"{e[0]:7.3f}s  {e[1]:18s} pan{e[2]:+.2f}  強さ{e[3]:.2f}\n")
    return info


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    wav = os.path.join(out, "fight4_sfx.wav")
    rng_, prev_ = fxconf.parse()
    if rng_ is not None:                                  # 比較用：動きの時計の一部だけを書き出す（音なし）
        prev_ = prev_ or os.path.join(out, "_preview.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                               "-crf", "18", prev_], stdin=subprocess.PIPE)
        n, track, _ = build(ff.stdin.write, window=(fr(rng_[0]), fr(rng_[1])))
        ff.stdin.close()
        ff.wait()
        import json
        w0, w1 = fr(rng_[0]), fr(rng_[1])
        json.dump([x[0] for x in track if w0 <= x[0] <= w1], open(prev_ + ".json", "w"))   # 書いたフレームの動きの時計
        print("preview:", prev_, "OFF:", [k for k, v in FX.items() if not v])
        return
    if "--audio-only" in sys.argv:                        # 映像はそのまま、音だけ作り直す（記録が必要）
        import pickle
        n, track, t_ko = pickle.load(open(os.path.join(out, "_fight4_track.pkl"), "rb"))
    else:
        silent = os.path.join(out, "_fight4_video.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                               "-crf", "16", silent], stdin=subprocess.PIPE)
        n, track, t_ko = build(ff.stdin.write)
        ff.stdin.close()
        ff.wait()
        import pickle
        pickle.dump((n, track, t_ko), open(os.path.join(out, "_fight4_track.pkl"), "wb"))
        os.replace(silent, os.path.join(out, "_fight4_video_keep.mp4"))
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    info = make_audio(track, t_ko, n, wav)
    print("音：", info)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(out, "_fight4_video_keep.mp4"), "-i", wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", os.path.join(out, "fight4.mp4")], check=True)


if __name__ == "__main__":
    main()
