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
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import effects
import hud
import konsei
import poses
import rig7
import rumina
import sound
import speedfx
import stage
import vfx_layer
import vs_intro
from anim import (FPS, GROUND, TOP, MKey, Spring, ease, lerp, silhouette, bloom, compose_stage, shift, SHAKE,
                  OUT_W, OUT_H)
from fight3 import (STANCE, WINDUP, CAST, CAST2, STRAIN, CHARGE, CHARGE_UP, CIRCLE, GUARD, HIT, SLIDE, CROUCH,
                    BACKSTEP, DASH, PALM, PALM2, CHAMBER, KICK, JUMP, AIR_THROW, AIR_CALL, BLOWN, LIE, W, LIE_Y,
                    text_c)
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
DURATION = 28.6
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


# ------------------------------------------------------------------ タイムライン
def rumina_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, STANCE, (-46, 0))
    add(1.20, W(STANCE, hip=(0, -26.2)), (-46, 0))
    add(2.40, STANCE, (-46, 0))
    add(3.40, STANCE, (-46, 0))
    add(3.44, W(BACKSTEP, lean=-4), (-52, 0), ease="in2")              # 風の足さばき 1（矢 1 をかわす）
    add(3.54, BACKSTEP, (-68, 0), ease="out2")
    add(3.64, STANCE, (-68, 0))
    add(3.70, W(CROUCH, lean=10), (-68, 0))
    add(3.78, JUMP, (-82, -18), ease="out2")                           # 2：後ろへ跳ぶ
    add(3.90, W(JUMP, lean=-4), (-88, -10))
    add(3.99, CROUCH, (-90, 0), ease="in2")
    add(4.06, DASH, (-80, 0), ease="in2")                              # 3：前へ滑る
    add(4.16, STANCE, (-74, 0), ease="out")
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
    add(6.94, W(HIT, face="shout"), (-72, 0), ease="in")              # 紺星の掌打
    add(7.08, BLOWN, (-86, -10), ease="out2")
    add(7.26, W(BLOWN, lean=-14), (-92, -6))
    add(7.38, SLIDE, (-94, 0), ease="in2")
    add(7.60, CROUCH, (-96, 0), ease="out")
    add(8.20, STANCE, (-96, 0))
    add(8.40, HIT, (-96, 0), ease="in")                                # 足もとの棘
    add(8.54, BLOWN, (-98, -24), ease="out2")
    add(8.74, W(BLOWN, lean=-12), (-99, -14))
    add(8.90, CROUCH, (-100, 0), ease="in2")
    add(9.12, STANCE, (-100, 0), ease="out")
    add(9.30, GUARD, (-100, 0))                                        # 結晶の雨を受ける
    add(9.66, W(HIT, face="shout"), (-101, 0), ease="in")
    add(9.80, GUARD, (-100, 0), ease="out")
    add(10.12, HIT, (-102, 0), ease="in")                              # 掌
    add(10.24, GUARD, (-102, 0))
    add(10.32, HIT, (-104, 0), ease="in")                              # 掌
    add(10.44, GUARD, (-104, 0))
    add(10.52, HIT, (-106, 0), ease="in")                              # 蹴り
    add(10.66, BLOWN, (-116, -8), ease="out2")
    add(10.86, SLIDE, (-122, 0), ease="in2")
    add(11.06, KNEEL, (-124, 0), ease="out")                           # 膝をつく（これが幻）
    add(16.0, KNEEL, (-124, 0))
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
    add(16.10, W(CAST, lean=4), (-104, 0))
    add(16.40, COOL, (-104, 0), ease="out")
    add(16.80, STANCE, (-104, 0))
    add(16.82, W(STANCE, lean=8), (-104, 0))                           # 風の転移で消える
    add(16.96, FLOAT, (-118, -48))                                     # 宙に現れる
    add(17.04, AIR_SHOT, (-118, -48), ease="out")
    add(17.40, W(AIR_SHOT, lean=0), (-116, -44))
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
    add(5.56, HIT, (56, 0), ease="in")                                 # 連環陣が障壁ごと撃ち抜く
    add(5.74, SLIDE, (64, 0), ease="out")
    add(6.00, CROUCH, (66, 0))
    add(6.40, STANCE, (66, 0), ease="out")
    add(6.58, W(CROUCH, lean=16, hip=(0, -21)), (66, 0))               # 紺星の見せ場：踏み込む
    add(6.72, DASH, (20, 0), ease="in2")
    add(6.88, W(PALM, f_up=150, f_low=220), (-50, 0), ease="out")
    add(6.94, PALM, (-52, 0), ease="in")                               # 掌打
    add(7.10, STANCE, (-50, 0), ease="out")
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
    add(10.00, DASH, (-82, 0), ease="in2")
    add(10.12, PALM, (-82, 0), ease="in")                              # 掌
    add(10.22, W(STANCE, lean=10), (-83, 0))
    add(10.32, PALM2, (-84, 0), ease="in")                             # 掌
    add(10.44, CHAMBER, (-86, 0))
    add(10.52, KICK, (-86, 0), ease="in")                              # 蹴り
    add(10.66, STANCE, (-86, 0), ease="out")
    add(10.90, BACKSTEP, (-62, 0), ease="out2")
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
    add(15.66, HIT, (-43, 0), ease="in")                               # 3 方向の射撃
    add(15.78, W(HIT, lean=-22), (-42, 0), ease="in")
    add(15.90, HIT, (-40, 0), ease="in")
    add(16.20, KNEEL, (-40, 0), ease="out")
    add(16.50, KNEEL, (-40, 0))
    add(16.58, W(CROUCH, lean=16, hip=(0, -21), face="shout"), (-40, 0))   # 猛攻
    add(16.72, DASH, (-70, 0), ease="in2")
    add(16.88, PALM, (-84, 0), ease="in")                              # 空を切る
    add(17.00, W(STANCE, lean=10), (-84, 0))
    add(17.12, W(GUARD, lean=-14, face="shout"), (-84, 0))             # 頭上を見上げる
    add(17.28, HIT, (-82, 0), ease="in")                               # 宙からの一射
    add(17.42, BLOWN, (-60, -12), ease="out2")
    add(17.62, SLIDE, (-36, 0), ease="in2")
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
HITS = [(4.46, "k", "block", 0, 3, 1), (4.86, "k", "block", 0, 3, 1), (5.56, "k", "break", 2, 6, 2),
        (6.94, "r", "blast", 2, 6, 2), (8.40, "r", "spike", 2, 5, 2),
        (9.42, "r", "gblock", 0, 2, 1), (9.54, "r", "gblock", 0, 2, 1), (9.66, "r", "shard", 1, 4, 1),
        (10.12, "r", "palm", 1, 4, 1), (10.32, "r", "palm", 1, 4, 1), (10.52, "r", "kick", 2, 6, 2),
        (12.66, "r", "illusion", 0, 4, 1),
        (14.70, "k", "ring", 2, 7, 2), (15.66, "k", "laser", 1, 3, 1), (15.78, "k", "laser", 1, 3, 1),
        (15.90, "k", "laser_big", 2, 5, 2), (17.28, "k", "laser_big", 2, 6, 2),
        (22.62, "k", "final", 3, 10, 3)]
HP_DMG = {"block": 0.02, "break": 0.18, "blast": 0.18, "spike": 0.14, "gblock": 0.01, "shard": 0.06, "palm": 0.06,
          "kick": 0.14, "illusion": 0.0, "ring": 0.16, "laser": 0.05, "laser_big": 0.11}
ARROWS = [(3.40, 3.60), (3.62, 3.82), (3.86, 4.06)]                    # 結晶の矢（撃つ, 着く）。ルミナのいた所へ
SHOTS_R = [4.40, 4.80]                                                 # 魔法陣射撃（光線が出る時刻）
CHAIN = 5.20                                                           # 連環陣（クリップの開始。放出は +0.3 秒）
DASH_K = (6.72, 6.88)                                                  # 紺星の踏み込み（結晶の跡）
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
GUSTS = [(3.44, "r", -1), (3.74, "r", -1), (4.06, "r", 1), (16.82, "r", -1)]   # 風の踏み込み（時刻, 誰, 向き）
DUSTS = [(3.99, "r", 0.8), (6.72, "k", 1.1), (7.38, "r", 1.0), (8.90, "r", 1.0), (9.10, "k", 1.0), (9.92, "k", 0.9),
         (10.86, "r", 1.0), (15.20, "r", 0.8), (16.72, "k", 1.1), (17.62, "k", 1.0), (17.70, "r", 0.8), (18.22, "k", 0.9)]
SFX = [(3.44, "wind", 1.0, "r"), (3.74, "wind", 1.0, "r"), (4.06, "wind", 1.0, "r"),
       (4.26, "circle", 0.6, "r"), (4.66, "circle", 0.6, "r"), (5.20, "circle", 1.0, "r"),
       (4.22, "barrier", 0.8, "k"), (6.58, "cast", 1.0, "k"), (6.72, "dash", 1.0, "k"), (7.50, "circle", 1.0, "k"),
       (9.10, "step", 1.0, "k"), (10.00, "dash", 1.0, "k"), (10.44, "swing", 1.3, "k"), (10.90, "step", 1.0, "k"),
       (11.25, "circle", 1.0, "k"), (11.90, "cast", 1.0, "k"), (12.60, "beam", 0.7, "k"), (12.60, "crystal", 1.0, "k"),
       (13.62, "wind", 1.2, "r"), (14.20, "circle", 1.2, "r"), (15.20, "wind", 1.0, "r"), (15.30, "circle", 0.8, "r"),
       (16.58, "cast", 1.0, "k"), (16.72, "dash", 1.0, "k"), (16.84, "swing", 1.2, "k"), (16.82, "wind", 1.2, "r"),
       (16.96, "zap", 0.6, "r"), (18.60, "circle", 1.0, "k"), (18.70, "circle", 1.0, "r"), (19.20, "cast", 1.0, "r"),
       (19.50, "wind", 1.0, "r"), (19.90, "beam", 1.2, "r"), (19.90, "crystal", 1.0, "k"), (19.90, "clash", 2.75, "c"),
       (21.80, "circle", 1.4, "k"), (23.00, "wind", 0.8, "r")]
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
def build(write):
    """フレームを 1 枚ずつ write(RGB の bytes) へ流す（ffmpeg の標準入力）。戻り値：(フレーム数, 効果音のログ)"""
    rk_ill, rk_real, kk = rumina_keys(), rumina_keys_real(), konsei_keys()
    ck = [clone_keys(p, ft - 0.2) for p, ft in CLONES]
    hits = {fr(t): (who, kind, fl, stop, amp) for t, who, kind, fl, stop, amp in HITS}
    sfx_at = {}
    for t, kind, size, who in SFX:
        sfx_at.setdefault(fr(t), []).append((kind, size, who))
    beats = {fr(ULT[0] + u): a for u, a in ((0.0, 1.0), (0.6, 0.6), (1.2, 1.0), (1.55, 0.6), (1.9, 1.2))}
    dust_at = {}
    for t, who, size in DUSTS:
        dust_at.setdefault(fr(t), []).append((who, size))
    slam_at = {fr(t): a for t, a in SLAMS}
    intro = vs_intro.make_intro()

    springs = {c: (Spring(0.10, 0.16), Spring(0.08, 0.14)) for c in "rk"}
    zoom = Spring(0.10, 0.30, 1.2)
    bg = stage.background_ruins(TOP)
    SW, SH = bg.size
    hp = {"r": 1.0, "k": 1.0}
    lag = {"r": 1.0, "k": 1.0}
    lag_wait = {"r": 0, "k": 0}
    fx = effects.FX(SW, SH, GROUND)
    rng = np.random.default_rng(44)
    log = []
    hist = {"r": [], "k": []}
    prev = {"r": None, "k": None}
    flash = {"r": 0, "k": 0}
    pulse = {"r": 0.0, "k": 0.0}
    shake_left = shake_amp = sh_i = 0
    glow = None
    barrier = None
    circle_k = circle_r = None
    t_final_out = None
    camx, camy = float(CX), float(GROUND - 52)
    clips = vfx_layer.Clips()
    bursts = vfx_layer.Bursts()
    speed = {"r": speedfx.Speed(LIME, seed=5), "k": speedfx.Speed(INDIGO, seed=8)}
    prev_hand = {"r": None, "k": None}
    live = {}
    impact_now = None
    ghost_r = None             # 幻が消えていく途中：(絵, 位置, 開始 f_src, 長さ)
    KB, KC, KP, KR, KH, KG = 0.14, 0.16, 0.11, 0.075, 0.06, 0.09   # 光線・ぶつかり・陣・環状展開・当たり・風
    B_ = vfx_layer.BEAM_PHASE
    f_src, stop_left, n_out = 0, 0, 0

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
            stop_left = new_hit[3]
            shake_left = max(stop_left + 4, 8)
            shake_amp = new_hit[4]
        stopped = stop_left > 0

        # ---- 2人（と分身）
        S = {}
        r_mode, r_u = r_state(t)
        rks = rk_ill if t < ILLUSION + 0.5 else rk_real
        for c, ks, mod, flipped in (("r", rks, rumina, True), ("k", kk, konsei, False)):
            p, pos, rot, sq = ksample(ks, t)
            p = dict(p)
            hip_w = (pos[0] + (-1 if flipped else 1) * p["hip"][0], pos[1] + p["hip"][1])
            vx = vy = 0.0
            if prev[c] is not None and not stopped:
                vx, vy = hip_w[0] - prev[c][0], hip_w[1] - prev[c][1]
            if abs(vx) > 30 or abs(vy) > 30:           # 転移・入れ替わり（幻→本物）は速さに数えない
                vx = vy = 0.0
                speed[c] = speedfx.Speed(LIME if c == "r" else INDIGO, seed=5)
                hist[c] = []
            prev[c] = hip_w
            fwd = vx if flipped else -vx
            hsp, csp = springs[c]
            if not stopped:
                hsp.step(max(-4, min(9, fwd * 2.6 + abs(vy) * 1.4)))
                csp.step(max(-3, min(9, fwd * 3.0 + abs(vy) * 1.6)))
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
            S[c] = dict(im=im, xy=xy, hip=hip, hand=hand, chest=chest, pose=p, ks=ks, mod=mod, flipped=flipped)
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
            lag_wait[who] = 24
            at = S[who]["hip"]
            front = -1 if who == "k" else 1
            hit_pt = (at[0] + front * 7, at[1] - 9)
            hdir = 0.0 if who == "k" else math.pi
            ag = "r" if who == "k" else "k"
            laser = kind in ("break", "ring", "laser", "laser_big", "final", "block")
            if fl > 0 and kind not in ("ring",):
                impact_now = ((S[ag]["im"], S[ag]["xy"]), (S[who]["im"], S[who]["xy"]), hit_pt, hdir)
            if not laser and kind != "illusion":
                bursts.add(f_src, hit_pt, hdir, 1.4 if fl > 1 else (0.9 if fl else 0.6))
            if kind == "block":
                fx.add(effects.Sparks(*hit_pt, math.pi, 10, 3.5, 70, rng))
                clips.add("ru_hit", f_src, hit_pt, KH * 0.7)
                glow = (hit_pt[0], hit_pt[1], 4, 4, 24)
                log += [(f, "barrier", hit_pt[0], 1.0), (f, "laser", hit_pt[0], 0.6)]
            if kind == "break":
                if barrier is not None:
                    barrier.break_()
                    barrier = None
                flash["k"], pulse["k"] = fl + 1, 0.22
                fx.add(effects.Explosion(*hit_pt, 0.8, rng, color="lime"))
                fx.add(effects.Shockwave(*hit_pt, 0.0, 1.0, rng))
                clips.add("ru_hit", f_src, hit_pt, KH * 1.2)
                glow = (hit_pt[0], hit_pt[1], 6, 6, 34)
                log += [(f, "crystal", hit_pt[0], 1.0), (f, "hit", hit_pt[0], 1.0), (f, "laser", hit_pt[0], 1.2)]
            if kind in ("blast", "palm", "kick", "spike", "shard"):
                d_ = math.pi if kind != "spike" else -math.pi / 2
                pt = hit_pt if kind != "spike" else (at[0], at[1] + 6)
                fx.add(effects.Explosion(*pt, {"blast": 1.0, "kick": 0.9, "spike": 0.8}.get(kind, 0.5), rng, color="ice"))
                fx.add(effects.Shards(*pt, 10 if kind != "palm" else 6, 4.0, rng, dir=d_, spread=0.8))
                if kind in ("blast", "kick"):
                    fx.add(effects.Shockwave(*pt, math.pi, 1.2, rng))
                flash["r"], pulse["r"] = fl + 1, 0.25 if fl > 1 else 0.15
                glow = (pt[0], pt[1], 8, 8, 40 if fl > 1 else 24)
                log += [(f, "hit", pt[0], 1.0 if fl > 1 else 0.8)]
                if kind in ("blast", "spike", "shard"):
                    log.append((f, "crystal", pt[0], 1.0))
            if kind == "gblock":
                fx.add(effects.Shards(*hit_pt, 5, 3.0, rng))
                scatter_motes([(hit_pt[0] + rng.uniform(-2, 2), hit_pt[1] + rng.uniform(-6, 6)) for _ in range(8)])
                log.append((f, "barrier", hit_pt[0], 0.8))
            if kind == "illusion":                      # 幻：光の欠片になって風に散る
                ghost_r = (S["r"]["im"], S["r"]["xy"], f_src, 30)
                fx.add(effects.Shards(*hit_pt, 6, 3.0, rng))
                glow = (rh[0], rh[1] - 10, 10, 10, 50)
                log += [(f, "crystal", rh[0], 0.8), (f, "wind", rh[0], 1.3)]
            if kind == "ring":
                flash["k"], pulse["k"] = fl + 1, 0.25
                c_ = S["k"]["chest"]
                fx.add(effects.Explosion(*c_, 1.2, rng, color="lime"))
                fx.add(effects.Shockwave(*c_, 0.0, 1.2, rng, span=360, flat=0.8))
                glow = (c_[0], c_[1], 10, 10, 60)
                log += [(f, "big", c_[0], 1.0), (f, "laser", c_[0], 1.4)]
            if kind in ("laser", "laser_big"):
                big = kind == "laser_big"
                flash["k"], pulse["k"] = fl + 1, 0.2 if big else 0.1
                c_ = live.get("shot_at", S["k"]["chest"])
                fx.add(effects.Explosion(*c_, 0.9 if big else 0.4, rng, color="lime"))
                if big:
                    fx.add(effects.Shockwave(*c_, 0.0, 1.0, rng))
                glow = (c_[0], c_[1], 6, 6, 40 if big else 22)
                log += [(f, "hit", c_[0], 1.0 if big else 0.7)]
            if kind == "final":
                fx.add(effects.Explosion(at[0], at[1] - 6, 2.6, rng, GROUND, color="lime"))
                fx.add(effects.Explosion(at[0] + 10, at[1] + 4, 1.2, rng, GROUND, color="ice"))
                fx.add(effects.Shards(at[0], at[1] - 6, 30, 6.0, rng))
                flash["k"], pulse["k"] = fl + 1, 0.3
                glow = (at[0], at[1], 12, 12, 80)
                log += [(f, "final", at[0], 1.0), (f, "laser", at[0], 1.5)]
                t_final_out = n_out / FPS

        if not stopped:
            # ---- 結晶の矢 → ルミナのいた所に刺さる
            for t0, t1 in ARROWS:
                if f_src == fr(t0):
                    h = S["k"]["hand"]
                    tgt = (rh[0], GROUND - 4)
                    live[("arrow", t0)] = tgt
                    fx.add(effects.ShardShot(*h, *tgt, fr(t1 - t0)))
                    log.append((f, "cast", h[0], 1.0))
                if f_src == fr(t1):
                    x = live[("arrow", t0)][0]
                    fx.add(effects.Spikes(x, GROUND, 3, 3, 12, rng))
                    fx.add(effects.Shards(x, GROUND - 4, 6, 3.0, rng))
                    log.append((f, "crystal", x, 0.9))
            # ---- 風の踏み込み
            for tg, who, d_ in GUSTS:
                if f_src == fr(tg):
                    clips.add("ru_gust", f_src, (S[who]["hip"][0], GROUND), KG, flip=d_ < 0)
            # ---- 障壁
            if f_src == fr(4.24):
                barrier = fx.add(effects.Barrier(kh[0] - 9, kh[1] - 8, -1, 82, rng))
            # ---- 魔法陣射撃（2 発）・連環陣
            for ts in SHOTS_R:
                if f_src == fr(ts - 0.14):
                    tgt = (kh[0] - 9, kh[1] - 8)
                    clips.add("ru_shot", f_src, lambda fs: live["rhand"], KB,
                              length=lambda fs, tg=tgt: max(4.0, tg[0] - live["rhand"][0]))
                    log.append((f + 8, "laser", rh[0], 0.9))
            if f_src == fr(CHAIN):
                tgt = kh[0] - 9
                clips.add("ru_chain", f_src, lambda fs: live["rhand"], 0.1,
                          length=lambda fs, tg=tgt: max(4.0, tg - live["rhand"][0]))
                for j in range(3):
                    log.append((f + 18 + j, "laser", rh[0] + 30 * j, 0.8 + 0.3 * j))
            # ---- 紺星の踏み込み：結晶の跡
            if fr(DASH_K[0]) <= f_src <= fr(DASH_K[1]) and f_src % 2 == 0:
                fx.add(effects.Shards(kh[0] + 6, kh[1] - rng.uniform(0, 14), 2, 1.5, rng, dir=0.0, spread=0.5))
            # ---- 魔法陣展開（ルミナの足もと）→ 棘
            if f_src == fr(SPIKES_R) - 30:
                clips.add("spikes", f_src, (rh[0], GROUND), KP)
            if f_src == fr(SPIKES_R):
                log.append((f, "crystal", rh[0], 1.3))
            # ---- 宙からの結晶の雨
            for t0, t1 in RAIN_K:
                if f_src == fr(t0):
                    h = S["k"]["hand"]
                    fx.add(effects.ShardShot(*h, rh[0] + 4, rh[1] - 10, fr(t1 - t0)))
                    log.append((f, "cast", h[0], 1.0))
            # ---- 蒼耀の奔流（幻を呑む）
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
                converge_motes((CX - 118, GROUND - 48 - 14), 50, 22, 8)
            # ---- 環状展開
            if f_src == fr(RING):
                clips.add("ru_ring", f_src, lambda fs: live["kchest"], KR)
                for j in range(6):
                    log.append((f + 25 + 3 * j, "laser", kh[0] + (j - 2.5) * 8, 0.7))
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
                    log.append((f + 8, "laser", h0[0], 1.0 if th in (CLONES[-1][1], AIR_HIT) else 0.8))
                if f_src == fr(th):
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
                    fx.add(effects.Shards(bx, by, int(6 + 6 * a_), 4.5, rng))
                    shake_left, shake_amp = max(shake_left, 7), max(shake_amp, 1 + round(a_))
                    zoom.v += 0.012 * a_
                    log += [(f, "punch", bx, 0.7 + 0.4 * a_), (f, "laser", bx, 0.6 + 0.3 * a_)]
                if any(f_src == fr(x) for x in RAIN_HITS):
                    flash["k"], pulse["k"] = 2, 0.12
                    fx.add(effects.Explosion(kh[0] + rng.uniform(-6, 6), kh[1] - rng.uniform(0, 16), 0.5, rng, color="lime"))
                    shake_left, shake_amp = max(shake_left, 6), max(shake_amp, 2)
                    log += [(f, "laser", kh[0], 1.0), (f, "hit", kh[0], 0.6)]
        # ---- 床の土煙・叩きつけ・時刻で鳴る音
        if not stopped and f_src in dust_at:
            for who, size in dust_at.pop(f_src):
                x = S[who]["hip"][0]
                fx.add(effects.Dust(x, GROUND - 1, 0, size, rng))
                if size >= 0.95:
                    log.append((f, "step", x, size))
        if not stopped and f_src in slam_at:
            amp = slam_at.pop(f_src)
            fx.add(effects.Dust(kh[0], GROUND - 1, 0, amp * 1.3, rng))
            log.append((f, "slam", kh[0], amp))
            shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
        if not stopped and f_src in sfx_at:
            for kind, size, who in sfx_at.pop(f_src):
                x = CX if who == "c" else S[who]["hip"][0]
                log.append((f, kind, x, size))
        if not stopped:
            fx.update()
        fx.events.clear()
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
            sp.feed(im_, S[c]["xy"], v, min(tip, 12.0), stopped)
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
        camx += (tx_ - camx) * 0.10
        camy += (ty_ - camy) * 0.15
        dd = abs(kh[0] - rh[0])
        zt = max(1.0, min(1.5, 300 / (dd + 130)))
        intro_z = max(0.0, 1 - max(0.0, t - INTRO_END + 0.4) / 1.0) if t > INTRO_END - 0.4 else 1.0
        ult = 1.0 if ULT[0] - 0.2 < t < ULT[1] + 0.6 else 0.0
        push = ease("in", min(1.0, max(0.0, (t - ULT[0]) / (ULT[1] - ULT[0])))) if ult else 0.0
        z = zoom.step(zt - 0.1 * intro_z - lift * 0.006 + (0.07 if stopped else 0.0) - 0.06 * ult + 0.16 * push)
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
        t_ko = (t_final_out + 1.2) if t_final_out is not None else 99
        t_out = n_out / FPS
        for c in "rk":
            if lag_wait[c] > 0:
                lag_wait[c] -= 1
            else:
                lag[c] += (hp[c] - lag[c]) * 0.12
        hud_t0 = INTRO_END + 0.4
        HUD_.draw(frame, hp["r"], hp["k"], lag["r"], lag["k"], 99 - max(0.0, t_out - hud_t0),
                  alpha=max(0.0, min(1.0, (t_out - hud_t0) / 0.2)))
        if n_out < vs_intro.N:
            frame.alpha_composite(intro.frame(n_out))
        overlay(frame, t_out, t_ko)
        write(frame.convert("RGB").tobytes())
        for c in "rk":
            flash[c] = max(0, flash[c] - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    log += list(intro.sfx)
    if t_final_out is not None:
        log.append((round((t_final_out + 1.2) * FPS), "ko", CX, 1.0))
    return n_out, log


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    silent = os.path.join(out, "_fight4_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "16", silent], stdin=subprocess.PIPE)
    n, log = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    print(f"{n}フレーム = {n / FPS:.2f}秒（{FPS}fps）")
    wav = os.path.join(out, "fight4_sfx.wav")
    sound.render(log, n, FPS, wav, stage.SW)
    print(f"効果音 {len(log)} 個")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(out, "fight4.mp4")], check=True)
    os.remove(silent)


if __name__ == "__main__":
    main()
