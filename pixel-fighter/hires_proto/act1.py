# -*- coding: utf-8 -*-
"""紺星 VS 影環ルミナ　第一幕「月下の初撃」（15 秒・1920×1080・60fps・音付き）。

proto.py（接近斬りの試作）を土台に、絵コンテの 8 つの場面をつなぐ：
  0.0  対峙　　　：境内で構える。カメラが少しずつ寄る。風と衣擦れ
  1.0  踏み込み　：紺星が一気に詰める（溜めのスロー → 加速・残像・速度線）
  1.6  斬撃　　　：振り抜く。ルミナは黄緑の障壁で受け止める（インパクトフレーム・ヒットストップ・揺れ）
  2.6  残心　　　：紺星は障壁に弾かれて下がり、低く構える。石畳に斬撃の跡。土煙がルミナを隠す
  4.2  相手の反応：煙が晴れると無傷のルミナ。障壁が砕け、黄緑の瞳が光る（魔力の充填音）
  6.5  反撃の予兆：ルミナが浮き、まわりに魔法陣。カメラが寄る。「……今度はこちらの番よ。」
  9.0  魔法攻撃　：魔法陣から光線が次々に放たれる。紺星は迎撃の構え
  12.0 次の衝突へ：紺星が光線へ踏み込む → ぶつかる直前で暗転・衝突音 → TO BE CONTINUED

ルミナは届いた原画（A：構え・R3：しゃがみ）を使う。マゼンタの背景を抜く。

  python3 act1.py                      → out/act1.mp4（音付き）と out/act1_sheet.png
  python3 act1.py --frames 0,100,110   → 指定フレームだけ out/a_XXXX.png
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "..", "v2")
SRC = os.path.join(HERE, "..", "parts_request", "届いた画像")
OUT = os.path.join(HERE, "out")
sys.path.insert(0, V2)

FPS, W, H = 60, 1920, 1080
WORLD_W = 3240                     # 背景レイヤーを高さ 1080 にしたときの横幅
GROUND_Y = 1000                    # 足もとの高さ（世界座標）
MASTER = 1.40                      # 拡大しても粗くならないよう、絵はこの倍率の大きさで持っておく
rng = np.random.default_rng(5)


# ------------------------------------------------------------------ 時間
def piecewise(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            u = 0 if x1 == x0 else (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * max(0.0, u)
    return pts[-1][1] + (x - pts[-1][0])


# 出力の時刻 → 動きの時刻（st）。溜めの終わりはスロー、命中でヒットストップ、命中直後もややスロー
T_IMP = 1.46                       # 命中（動きの時刻）
TIME = [(0.00, 0.00), (1.05, 1.05), (1.45, 1.25), (1.50, 1.30), (1.66, 1.46),
        (1.80, 1.46), (2.20, 1.66), (3.00, 2.46),
        (10.20, 9.66), (10.50, 9.76), (10.58, 9.76),             # 必殺の発射前：スローのタメ → 一瞬止める
        (11.20, 10.38), (12.60, 10.87)]                          # 光線が迫る所は再びスロー
OUT_IMP = 1.66                     # 命中（出力の時刻）
HITSTOP = 0.14
DUR = 15.0
T_CUT = 12.45                      # 暗転（出力の時刻）


def st_of(t):
    return piecewise(TIME, t)


def ease_in(u):
    return u * u * u


def ease_out(u):
    return 1 - (1 - u) ** 3


def ease_io(u):
    return u * u * (3 - 2 * u)


def clamp01(u):
    return max(0.0, min(1.0, u))


# ------------------------------------------------------------------ 素材
def key_green(path):
    """緑の背景を抜く。縁は緑と混ざった色を戻し、緑かぶりを取る"""
    a = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    key = np.array([2, 250, 2], np.float32)
    d = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    al = np.clip(1 - (d - 12) / 210, 0, 1)
    al[al < 0.04] = 0
    safe = np.maximum(al, 0.05)[..., None]
    fg = np.where(al[..., None] < 0.999, (a - (1 - al[..., None]) * key) / safe, a)
    fg = np.clip(fg, 0, 255)
    fg[..., 1] = np.minimum(fg[..., 1], np.maximum(fg[..., 0], fg[..., 2]) + 4)      # 緑かぶりを消す
    lab, n = nd.label(al > 0.5)                                                     # 小さなゴミを消す
    if n > 1:
        sizes = nd.sum(np.ones_like(al), lab, range(1, n + 1))
        keep = np.isin(lab, 1 + np.nonzero(sizes >= 60)[0])
        al = np.where(nd.binary_dilation(keep, iterations=2), al, 0)
    return Image.fromarray(np.dstack([fg, al * 255]).astype(np.uint8), "RGBA")


def grade(im):
    """夜の光に合わせる：少し暗く青く"""
    a = np.array(im).astype(np.float32)
    a[..., 0] *= 0.84
    a[..., 1] *= 0.89
    a[..., 2] = a[..., 2] * 0.97 + 8
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


class Pose:
    """原画 1 枚。scale：画面等倍での倍率。anchor：前の足の裏（原画の座標）"""

    def __init__(self, name, scale, pts=None):
        im = grade(key_green(os.path.join(SRC, "紺星", name + ".png")))
        bb = im.getchannel("A").getbbox()
        self.ox, self.oy = bb[0], bb[1]
        im = im.crop(bb)
        self.cw, self.ch = im.size
        self.scale = scale
        m = scale * MASTER
        self.master = im.resize((round(im.width * m), round(im.height * m)), Image.LANCZOS)
        al = np.array(im.getchannel("A")) > 128
        rows = np.nonzero(al.sum(1) > 3)[0]
        yb = rows.max()
        cols = np.nonzero(al[yb - 25:yb + 1].any(0))[0]
        gaps = np.nonzero(np.diff(cols) > 30)[0]
        first = cols[: gaps[0] + 1] if len(gaps) else cols
        self.anchor = (first.mean() + self.ox, yb + self.oy)     # 前の足（いちばん左の足）の裏
        self.pts = pts or {}
        self.name = name
        self.hair = None

    def setup_hair(self, head, reach):
        """髪の揺れ用：原画の頭の位置から、髪だけの重み（頭から遠いほど大きい）を作る"""
        from hairmask import hair_mask
        full = np.array(grade(key_green(os.path.join(SRC, "紺星", self.name + ".png"))))
        m = hair_mask(full, head, reach)[self.oy:self.oy + self.ch, self.ox:self.ox + self.cw]
        mi = Image.fromarray((m * 255).astype(np.uint8)).resize(self.master.size, Image.BILINEAR)
        mm = np.array(mi).astype(np.float32) / 255
        mm = nd.gaussian_filter(nd.grey_dilation(mm, size=9), 6)
        f = self.scale * MASTER
        hy, hx = (head[1] - self.oy) * f, (head[0] - self.ox) * f
        yy, xx = np.mgrid[:mm.shape[0], :mm.shape[1]].astype(np.float32)
        d = np.hypot(yy - hy, xx - hx)
        R = reach * f
        self.hair = (mm * np.clip(d / R, 0, 1) ** 1.3, d / R, yy, xx)

    def hair_sway(self, img, amp, t, freq, dirx=1.0, bias=0.0):
        """髪だけを波打たせる（頭の根元は止めて、毛先ほど大きく）。bias：衝撃・風で一方へ流す量（+x が右）"""
        if self.hair is None or (amp < 0.2 and abs(bias) < 0.2) or img.size != self.master.size:
            return img
        W, dn, yy, xx = self.hair
        ph = t * freq * 2 * math.pi - dn * 7.0
        dx = W * (amp * np.sin(ph) * dirx + bias)
        dy = W * (amp * 0.45 * np.cos(ph * 0.9 + 0.7) - abs(bias) * 0.15)
        a = np.array(img).astype(np.float32)
        out = np.empty_like(a)
        for c in range(4):
            out[..., c] = nd.map_coordinates(a[..., c], [yy - dy, xx - dx], order=1, mode="constant", cval=0)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

    def coat_sway(self, img, amp, phase, bias=0.0):
        """コートの裾だけを揺らす（脚・ブーツ・手・顔は動かさない）"""
        if (abs(amp) < 0.2 and abs(bias) < 0.2) or img.size != self.master.size:
            return img
        if not hasattr(self, "_coat"):
            self._coat = self._coat_weight()
        Wc, yy, xx, hn = self._coat
        dx = Wc * (amp * np.sin(phase + hn * 5.0) + bias)
        a = np.array(img).astype(np.float32)
        out = np.empty_like(a)
        for c in range(4):
            out[..., c] = nd.map_coordinates(a[..., c], [yy, xx - dx], order=1, mode="constant", cval=0)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

    def _coat_weight(self):
        a = np.array(self.master).astype(np.int32)
        r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
        h = a.shape[0]
        lum = (r + g + b) / 3
        sat = np.max(a[..., :3], -1) - np.min(a[..., :3], -1)
        if getattr(self, "kind", "konsei") == "konsei":
            coat = (al > 100) & (((lum > 140) & (sat < 60)) | ((r > 150) & (g > 110) & (b < 110)))   # 白地と金の縁
        else:
            coat = (al > 100) & (g > 140) & (r > 110) & (b < 110)                                      # 黄緑の裏地
        legs = (al > 100) & (lum < 75) & (np.abs(r - b) < 40)                                          # 黒いタイツ・ブーツ
        skin = (al > 100) & (r > 170) & (g > 120) & (b > 90) & (r > b + 25)                            # 手・顔
        coat = nd.binary_dilation(coat, iterations=10)
        Wc = nd.gaussian_filter(coat.astype(np.float32), 8)
        keep = 1 - nd.gaussian_filter(nd.binary_dilation(legs | skin, iterations=4).astype(np.float32), 3)
        Wc = Wc * np.clip(keep, 0, 1)
        yy, xx = np.mgrid[:h, :a.shape[1]].astype(np.float32)
        hn = yy / h
        Wc = Wc * np.clip((hn - 0.42) / 0.5, 0, 1) ** 1.5                                              # 下ほど大きく
        return Wc, yy, xx, hn

    def world(self, p, foot):
        """原画の点 p → 世界座標（前の足を foot に置いたとき）"""
        return (foot[0] + (p[0] - self.anchor[0]) * self.scale, foot[1] + (p[1] - self.anchor[1]) * self.scale)


# 花飾りの大きさ（原画で測った √面積）から、全部の原画で紺星が同じ大きさに見える倍率を決める
FLOWER = dict(A=64.4, K1=61.9, K2=68.5, K3=49.6, K4=48.2)
BASE = 0.50                                         # A を画面で身長約 740px にする


def load_konsei():
    P = {}
    # pts：刀の柄と先（原画の座標）。光が刀身を走る・斬撃の向きに使う
    pts = dict(A=dict(hilt=(450, 790), tip=(10, 445)),
               K1=dict(hilt=(560, 775), tip=(1115, 560)),
               K2=dict(hilt=(1000, 335), tip=(1640, 175)),
               K3=dict(hilt=(487, 267), tip=(15, 230), chest=(700, 330)),
               K4=dict(hilt=(497, 298), tip=(25, 255)))
    for k, f in FLOWER.items():
        P[k] = Pose(k, BASE * FLOWER["A"] / f, pts[k])
    head = {'A': (576, 222), 'K1': (398, 142), 'K2': (337, 154), 'K3': (910, 75), 'K4': (950, 60)}
    reach = {'A': 900, 'K1': 900, 'K2': 1400, 'K3': 800, 'K4': 800}
    for k in P:
        P[k].setup_hair(head[k], reach[k])
    return P


def key_magenta(path):
    """マゼンタ（#FF00FF）の背景を抜く。縁は混ざった色を戻し、マゼンタかぶりを取る"""
    a = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    key = np.array([252, 3, 252], np.float32)
    d = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    al = np.clip(1 - (d - 14) / 200, 0, 1)
    al[al < 0.04] = 0
    safe = np.maximum(al, 0.05)[..., None]
    fg = np.where(al[..., None] < 0.999, (a - (1 - al[..., None]) * key) / safe, a)
    fg = np.clip(fg, 0, 255)
    ex = np.clip(np.minimum(fg[..., 0], fg[..., 2]) - fg[..., 1] - 6, 0, None)        # かぶりを消す
    fg[..., 0] -= ex
    fg[..., 2] -= ex
    lab, n = nd.label(al > 0.5)
    if n > 1:
        sizes = nd.sum(np.ones_like(al), lab, range(1, n + 1))
        keep = np.isin(lab, 1 + np.nonzero(sizes >= 60)[0])
        al = np.where(nd.binary_dilation(keep, iterations=2), al, 0)
    return Image.fromarray(np.dstack([fg, al * 255]).astype(np.uint8), "RGBA")


class RPose(Pose):
    """ルミナの原画 1 枚。anchor：両足のまん中の足もと"""

    def __init__(self, name, scale, pts, head, reach, neck):
        self.full = grade(key_magenta(os.path.join(SRC, "ルミナ", name + ".png")))
        im = self.full
        bb = im.getchannel("A").getbbox()
        self.ox, self.oy = bb[0], bb[1]
        im = im.crop(bb)
        self.cw, self.ch = im.size
        self.scale = scale
        m = scale * MASTER
        self.master = im.resize((round(im.width * m), round(im.height * m)), Image.LANCZOS)
        al = np.array(im.getchannel("A")) > 128
        rows = np.nonzero(al.sum(1) > 3)[0]
        yb = rows.max()
        cols = np.nonzero(al[yb - 140:yb + 1].any(0))[0]
        gaps = np.nonzero(np.diff(cols) > 30)[0]
        last = cols[gaps[-1] + 1:] if len(gaps) else cols
        self.anchor = (last.mean() + self.ox, yb + self.oy)        # 前の足（相手に近い右の足）
        self.kind = "rumina"
        self.pts = pts
        self.name = name
        self._setup_hair(head, reach, neck)

    def _setup_hair(self, head, reach, neck):
        """黒〜黄緑の髪：頭のまわりで、首より上（横へ流れる毛先は含める）"""
        a = np.array(self.full).astype(np.int32)
        r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
        lum = (r + g + b) / 3
        hairish = (al > 120) & ((lum < 80) | ((g > 140) & (r > 110) & (b < 110)))
        yy, xx = np.ogrid[:a.shape[0], :a.shape[1]]
        dist = np.hypot(yy - head[1], xx - head[0])
        body = (yy > neck[1]) & (xx > neck[0])                       # 首から下の体（黒い服）
        m = hairish & (dist < reach) & ~body
        m = nd.binary_opening(m, iterations=1)
        m = m[self.oy:self.oy + self.ch, self.ox:self.ox + self.cw]
        mi = Image.fromarray((m * 255).astype(np.uint8)).resize(self.master.size, Image.BILINEAR)
        mm = np.array(mi).astype(np.float32) / 255
        mm = nd.gaussian_filter(nd.grey_dilation(mm, size=9), 6)
        f = self.scale * MASTER
        hy, hx = (head[1] - self.oy) * f, (head[0] - self.ox) * f
        Y, X = np.mgrid[:mm.shape[0], :mm.shape[1]].astype(np.float32)
        d = np.hypot(Y - hy, X - hx)
        R = reach * f
        self.hair = (mm * np.clip(d / R, 0, 1) ** 1.2, d / R, Y, X)


RUMINA_H = 700.0                   # A の身長（世界の px）


def load_rumina():
    A = Image.open(os.path.join(SRC, "ルミナ", "A.png"))
    s = RUMINA_H / 1428
    R = {}
    R["A"] = RPose("A", s, dict(eyes=[(567, 247), (510, 230)], hand=(990, 275)), head=(470, 200), reach=380, neck=(360, 300))
    R["R3"] = RPose("R3", s, dict(eyes=[(872, 490), (802, 476)], hand=(760, 1320)), head=(860, 380), reach=400, neck=(600, 540))
    R["R1"] = RPose("R1", s, dict(eyes=[(560, 150), (520, 140)], hand=(930, 470)), head=(500, 190), reach=420, neck=(400, 280))
    return R


def load_bg():
    s = 1080 / 724
    L = {}
    for i in range(1, 7):
        p = os.path.join(SRC, "背景", f"BG{i}.png")
        im = Image.open(p).convert("RGBA") if i == 1 else key_green(p)
        L[i] = im.resize((WORLD_W, 1080), Image.LANCZOS)
    hz = 478 * s
    off = {1: -120, 2: int(hz - 642 * s) + 8, 3: int(hz - 653 * s) + 14, 4: 0, 5: 0, 6: 0}
    return L, off


# ------------------------------------------------------------------ 振り付け（動きの時刻 st）
# 出力の時刻 t → 動きの時刻 st は 3.0〜11.2 秒で st = t - 0.54
K_START = 2400.0
R_X = 1620.0                       # ルミナの前の足（右足）
BX = R_X + 95                      # 障壁（ルミナの伸ばした手の先。Scene で手の位置から決め直す）
R_BODY = -170                      # ルミナの体の中心（前の足から）
K3_FOOT = 1790.0                   # 命中の足の位置（刀の先が障壁に届くように Scene で決め直す）
REB = 230                          # 障壁に弾かれて下がる距離
T_K4 = 2.06                        # 残心（t 2.6）
T_SMOKE = 2.30                     # 土煙が晴れ始める（t 2.84。全身を長く隠さない）
T_LAND = T_IMP + 0.45              # 反った姿勢 → しゃがんで踏みとどまる
T_BREAK = 4.46                     # 障壁が砕ける（t 5.0）
T_EYES = 4.96                      # 瞳が光る（t 5.5）
T_CIRC = 5.96                      # 魔法陣（t 6.5）
T_GUARD = 8.86                     # 紺星の迎撃の構え（t 9.4）
T_CHARGE = 9.06                    # 魔法陣に光が集まる（t 9.6）
T_TAME = 9.56                      # 必殺のタメ（t 10.1〜10.58）
T_FIRE = [9.762, 9.782, 9.802, 9.822, 9.842]         # 光線の一斉発射（t 10.58）
T_DASH2 = 10.66                    # 紺星が光線へ踏み込む（t 約 12.0）
ST_CUT = 10.8175                   # 暗転（t 12.45）


def konsei_x_after():
    return K3_FOOT + REB + 14


def konsei_at(st):
    """(原画, 前の足の世界座標, 縦の伸び縮み, 速さ px/s)"""
    if st < 0.80:
        br = math.sin(st * 2 * math.pi / 1.6) * 0.006                 # 呼吸
        return "A", (K_START, GROUND_Y), 1 + br, 0.0
    if st < 1.30:
        u = clamp01((st - 0.80) / 0.14)
        x = K_START + 30 * ease_out(u)                                 # 沈み込みながら後ろへ
        sq = 1 - 0.018 * math.sin(math.pi * u) - 0.006 * clamp01((st - 1.0) / 0.3)
        return "K1", (x, GROUND_Y), sq, 0.0
    if st < T_IMP:
        u = (st - 1.30) / (T_IMP - 1.30)
        x0, x1 = K_START + 30, K3_FOOT + 40
        e = 0.35 * u + 0.65 * u * u                                    # 一歩目から速く、最後にさらに伸びる
        x = x0 + (x1 - x0) * e
        v = (x1 - x0) / (T_IMP - 1.30) * (0.35 + 1.3 * u)
        return "K2", (x, GROUND_Y), 1.0, abs(v)
    if st < T_K4:
        u = clamp01((st - T_IMP) / 0.45)
        x = K3_FOOT + REB * ease_out(u)                                # 障壁に弾かれて後ろへ滑る
        return "K3", (x, GROUND_Y), 1.0, 0.0
    if st < T_GUARD:
        u = clamp01((st - T_K4) / 0.3)
        br = math.sin((st - T_K4) * 2 * math.pi / 2.2) * 0.005
        return "K4", (K3_FOOT + REB + 14 * ease_out(u), GROUND_Y), 1 + br, 0.0
    if st < T_DASH2:
        u = clamp01((st - T_GUARD) / 0.2)
        br = math.sin((st - T_GUARD) * 2 * math.pi / 1.4) * 0.005
        sq = 1 - 0.015 * math.sin(math.pi * u) + br                   # 構え直しで一度沈む
        return "K1", (konsei_x_after() + 20 * ease_out(u), GROUND_Y), sq, 0.0
    k = st - T_DASH2
    x = konsei_x_after() + 20 - 1500 * k - 900 * k * k
    return "K2", (x, GROUND_Y), 1.0, 1500 + 1800 * k


def rumina_hover(st):
    if st < T_CIRC:
        return 0.0
    u = clamp01((st - T_CIRC) / 0.8)
    return 34 * ease_io(u) + 6 * math.sin((st - T_CIRC) * 2 * math.pi / 1.8) * u


def rumina_at(st):
    """(原画, 足もとの世界座標, 回転, 白く光る強さ)
    構え（A）で障壁を張って受ける → 衝撃で上半身が反る（R1）→ しゃがんで踏みとどまる（R3）→ 立ち上がって浮く（A）"""
    x = R_X
    if st >= T_IMP - 0.01:
        x -= 95 * ease_out(clamp01((st - T_IMP) / 0.40))               # 受け止めた衝撃で押し下げられる
    if st < T_IMP:
        key = "A"
    elif st < T_LAND:
        key = "R1"
    elif st < T_CIRC:
        key = "R3"
    else:
        key = "A"
    return key, (x, GROUND_Y - rumina_hover(st)), 0.0, 0.0


# ------------------------------------------------------------------ 魔法陣（奥行き・回転つき）
def make_circle_layers(S=1000):
    """魔法陣を 3 つの輪に分けて描く（外輪・中の六芒星・内の星）。光の芯＋黄緑のにじみ。加算で重ねる"""
    k = S / 800
    c = S / 2
    layers = []
    for which in range(3):
        L = Image.new("L", (S, S))
        d = ImageDraw.Draw(L)
        circ = lambda r, w: d.ellipse((c - r * k, c - r * k, c + r * k, c + r * k), outline=255, width=max(1, int(w * k)))
        if which == 0:
            circ(330, 5)
            for a in range(0, 360, 6):                                       # 破線の輪
                a0, a1 = math.radians(a), math.radians(a + 3.2)
                d.arc((c - 285 * k, c - 285 * k, c + 285 * k, c + 285 * k), a, a + 3.2, fill=255, width=int(2 * k))
            for a in range(0, 360, 15):                                      # 目盛りと文字のような印
                t = math.radians(a)
                r0, r1 = (300, 322) if a % 45 else (296, 326)
                d.line((c + math.cos(t) * r0 * k, c + math.sin(t) * r0 * k, c + math.cos(t) * r1 * k, c + math.sin(t) * r1 * k),
                       fill=255, width=int(3 * k))
                if a % 30 == 15:
                    x, y = c + math.cos(t) * 308 * k, c + math.sin(t) * 308 * k
                    d.ellipse((x - 5 * k, y - 5 * k, x + 5 * k, y + 5 * k), outline=255, width=int(2 * k))
        elif which == 1:
            circ(220, 4)
            circ(236, 1.5)
            for off in (0, 180):
                pts = [(c + math.cos(math.radians(off - 90 + i * 120)) * 220 * k,
                        c + math.sin(math.radians(off - 90 + i * 120)) * 220 * k) for i in range(3)]
                d.line(pts + [pts[0]], fill=255, width=int(3 * k), joint="curve")
        else:
            pts = []
            for i in range(16):
                r = 175 if i % 2 == 0 else 62
                t = math.radians(-90 + i * 22.5)
                pts.append((c + math.cos(t) * r * k, c + math.sin(t) * r * k))
            d.line(pts + [pts[0]], fill=255, width=int(4 * k), joint="curve")
            circ(60, 3)
            circ(24, 2)
            d.line((c, c - 150 * k, c, c + 150 * k), fill=180, width=int(2 * k))
            d.line((c - 150 * k, c, c + 150 * k, c), fill=180, width=int(2 * k))
        core = np.array(L).astype(np.float32) / 255
        glow = np.array(L.filter(ImageFilter.GaussianBlur(9 * k))).astype(np.float32) / 255 * 2.2
        glow2 = np.array(L.filter(ImageFilter.GaussianBlur(26 * k))).astype(np.float32) / 255 * 1.6
        rgb = (core[..., None] * np.array([235, 255, 190]) + glow[..., None] * np.array([150, 225, 45])
               + glow2[..., None] * np.array([60, 120, 20]))
        layers.append(np.clip(rgb, 0, 255).astype(np.uint8))
    return layers


# 魔法陣（ルミナの体からの相対・大きさ・向き（横への傾き）・奥行き）
CIRCLES = [(-90, -700, 1.2), (330, -470, 0.9), (-260, -390, 1.0), (60, -930, 0.85), (300, -790, 0.85)]
CIRC_YAW = [62, 66, 58, 70, 64]          # 紺星（右）へ向いた陣を、斜め前から見た角度
CIRC_DEPTH = [0.9, 1.0, 0.85, 0.8, 0.95]  # 奥ほど暗く


def circle_pos(i, st):
    dx, dy, s = CIRCLES[i]
    return (R_X - 95 + R_BODY + dx, GROUND_Y + dy - rumina_hover(st)), s


# ------------------------------------------------------------------ カメラ（出力の時刻）
# 場面ごとに「誰を・どれくらい寄って」見るかを決め、キャラの位置を毎フレーム追う。
# 場面の切り替わりはなめらかにつなぐ（ガウスでならす）。揺れとズームの突きは最後に足す。
SHAKES = [(1.66, 24, 7), (5.00, 12, 8)]            # (時刻, 強さ, 減り方)
CAMPATH = None


def build_camera(sc):
    global CAMPATH
    n = int(DUR * FPS) + 1
    raw = np.zeros((n, 3))
    for i in range(n):
        t = i / FPS
        st = st_of(t)
        kx = konsei_at(st)[1][0] + 210                     # 紺星の体の中心（前の足から右）
        rk, rf, _, _ = rumina_at(st)
        rx = rf[0] + R_BODY
        mid = (kx + rx) / 2
        if t < 1.0:                                         # 対峙：少しずつ寄る
            v = (mid + 60, 570 - 20 * t, 1.0 + 0.08 * t)
        elif t < 1.50:                                      # 溜め：紺星へ
            v = (kx - 60, 610, 1.20)
        elif t < OUT_IMP:                                   # 踏み込み：紺星を追う（行き先を少し先に）
            v = (kx - 260, 615, 1.16)
        elif t < 2.25:                                      # 命中：ぶつかった所へ寄る
            v = (BX + 20, 600, 1.24)
        elif t < 2.60:
            v = (mid, 600, 1.10)
        elif t < 4.00:                                      # 残心：紺星と斬撃の跡
            v = (kx - 80, 640, 1.20)
        elif t < 5.20:                                      # しゃがんだルミナと障壁
            v = (rx + 120, 650, 1.25)
        elif t < 6.30:                                      # 光る瞳へ寄る
            e = sc.eye_points(st)[0]
            v = (e[0] - 40, e[1] + 140, 1.62)
        elif t < 7.00:                                      # 立ち上がり、陣が開く
            v = (rx + 40, 560, 1.12)
        elif t < 9.00:                                      # セリフ：上半身
            v = (rx + 60, GROUND_Y - 520 - rumina_hover(st), 1.50)
        elif t < 10.05:                                     # 両者
            v = (mid, 560, 1.00)
        elif t < 10.58:                                     # 必殺のタメ：ルミナへ寄る
            v = (rx + 120, GROUND_Y - 500, 1.34)
        elif t < 11.20:                                     # 発射：引いて全体
            v = (mid - 40, 560, 1.03)
        else:                                               # 迫る光線と踏み込む紺星
            v = (kx - 240, 590, 1.26)
        raw[i] = v
    sm = np.stack([nd.gaussian_filter1d(raw[:, j], 9, mode="nearest") for j in range(3)], 1)
    CAMPATH = sm


def out_of_st(st):
    for (t0, s0), (t1, s1) in zip(TIME, TIME[1:]):
        if s0 <= st <= s1 and s1 > s0:
            return t0 + (t1 - t0) * (st - s0) / (s1 - s0)
    return TIME[-1][0] + (st - TIME[-1][1])


def camera(t):
    i = min(len(CAMPATH) - 1, max(0, int(round(t * FPS))))
    cx, cy, z = (float(v) for v in CAMPATH[i])
    shakes = SHAKES + [(out_of_st(T_FIRE[0]), 20, 6)]
    r = np.random.default_rng(int(t * FPS))
    for t0, amp0, dec in shakes:
        k = t - t0
        if 0 <= k < 0.6:
            amp = amp0 * math.exp(-k * dec)
            cx += amp * (r.random() * 2 - 1)
            cy += amp * 0.7 * (r.random() * 2 - 1)
    for t0, zp in ((OUT_IMP, 0.06), (out_of_st(T_FIRE[0]), 0.05)):      # ズームの突き
        if 0 <= t - t0 < 0.6:
            z += zp * math.exp(-(t - t0) * 10)
    hw, hh = 960 / z, 540 / z
    cx = min(max(cx, hw), WORLD_W - hw)
    cy = min(max(cy, hh), 1080 - hh)
    return cx, cy, z


def to_screen(p, cam):
    cx, cy, z = cam
    return ((p[0] - cx) * z + 960, (p[1] - cy) * z + 540)


# ------------------------------------------------------------------ 描画の部品
def paste_scaled(frame, img, master_scale, z, at_world_tl, cam):
    """img（倍率 master_scale で持っている絵）を、ズーム z で世界座標 at_world_tl（左上）に重ねる"""
    s = z / master_scale
    im = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS if s < 1 else Image.BICUBIC)
    x, y = to_screen(at_world_tl, cam)
    frame.alpha_composite(im, (round(x), round(y))) if (0 <= round(x) and 0 <= round(y)) else _paste_clip(frame, im, x, y)
    return im, (x, y)


def _paste_clip(frame, im, x, y):
    x, y = round(x), round(y)
    x0, y0 = max(0, -x), max(0, -y)
    x1, y1 = min(im.width, frame.width - x), min(im.height, frame.height - y)
    if x1 > x0 and y1 > y0:
        frame.alpha_composite(im.crop((x0, y0, x1, y1)), (x + x0, y + y0))


def place(frame, im, x, y):
    _paste_clip(frame, im, x, y)


def motion_blur(im, length):
    """横方向のブレ（後ろへ流れる）"""
    if length < 2:
        return im
    a = np.array(im).astype(np.float32)
    al = a[..., 3:4] / 255
    pre = a[..., :3] * al
    L = int(length)
    pad = np.pad(np.concatenate([pre, al], 2), ((0, 0), (0, L), (0, 0)))
    out = nd.uniform_filter1d(pad, L, axis=1, origin=-(L // 2))
    out = np.maximum(out, np.pad(np.concatenate([pre, al], 2), ((0, 0), (0, L), (0, 0))) * 0.55)
    al2 = np.clip(out[..., 3:4], 1e-4, 1)
    rgb = out[..., :3] / al2
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al2 * 255]).astype(np.uint8), "RGBA")


def tint(im, rgb, k):
    a = np.array(im).astype(np.float32)
    for c in range(3):
        a[..., c] = a[..., c] * (1 - k) + rgb[c] * k
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def cloth_warp(im, amp, phase, top=0.52):
    """コートの裾（絵の下の方）だけを横に揺らす。下ほど大きく"""
    if abs(amp) < 0.3:
        return im
    a = np.array(im)
    h, w = a.shape[:2]
    y0 = int(h * top)
    yy = np.arange(h)
    k = np.clip((yy - y0) / max(1, h - y0), 0, 1) ** 2
    shift = amp * k * np.sin(phase + yy / h * 5.0)
    out = a.copy()
    for y in range(y0, h):
        s = shift[y]
        i = int(math.floor(s))
        f = s - i
        row = a[y].astype(np.float32)
        r1 = np.roll(row, i, axis=0)
        r2 = np.roll(row, i + 1, axis=0)
        out[y] = (r1 * (1 - f) + r2 * f).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def reflection(im, alpha=0.22, squash=0.55):
    r = im.transpose(Image.FLIP_TOP_BOTTOM)
    r = r.resize((r.width, max(1, int(r.height * squash))), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    a = np.array(r).astype(np.float32)
    g = np.linspace(1, 0, a.shape[0])[:, None] ** 1.6
    a[..., 3] *= alpha * g
    a[..., :3] = a[..., :3] * 0.6 + np.array([10, 20, 50]) * 0.4
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def glow_layer(size, pts, color):
    """点ごとの光（加算）。pts=[(x,y,r,強さ)]"""
    lay = np.zeros((size[1], size[0], 3), np.float32)
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    for x, y, r, s in pts:
        x0, x1 = int(max(0, x - 3 * r)), int(min(size[0], x + 3 * r))
        y0, y1 = int(max(0, y - 3 * r)), int(min(size[1], y + 3 * r))
        if x1 <= x0 or y1 <= y0:
            continue
        d2 = ((xx[y0:y1, x0:x1] - x) ** 2 + (yy[y0:y1, x0:x1] - y) ** 2) / (r * r)
        g = np.exp(-d2) * s
        for c in range(3):
            lay[y0:y1, x0:x1, c] += g * color[c]
    return lay


def add(frame, lay):
    a = np.array(frame).astype(np.float32)
    a[..., :3] = np.minimum(255, a[..., :3] + lay)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ 組み立て
class Scene:
    def __init__(self):
        import vfx_layer
        global K3_FOOT
        self.P = load_konsei()
        global BX
        self.R = load_rumina()
        ra = self.R["A"]
        BX = ra.world(ra.pts["hand"], (R_X, GROUND_Y))[0] + 45          # 障壁は伸ばした手の先
        p3 = self.P["K3"]
        K3_FOOT = BX - 20 - (p3.pts["tip"][0] - p3.anchor[0]) * p3.scale     # 刀の先が障壁に届く
        self.BG, self.OFF = load_bg()
        self.fx_sim = vfx_layer.BattleFX()       # 動きの時計で進む（ヒットストップで止まる）
        self.fx_out = vfx_layer.BattleFX()       # 出力の時計で進む（命中の閃光・衝撃波）
        self.fx_back = vfx_layer.BattleFX()      # ルミナの後ろ（魔法陣）
        self.crater = self._crater_mask()
        self.trail = []                          # 残像（K2 の過去の位置）
        self.parts = self._particles()
        self.barrier = self._make_barrier()
        self.puff = self._make_puff()
        self.puffs = self._plan_smoke()
        self.circ = make_circle_layers()
        self._circ_cache = {}
        build_camera(self)
        self.font_line = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-mincho.ttf", 58)
        self.font_tbc = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-mincho.ttf", 84)
        self._plan_fx()

    def _crater_mask(self):
        yy, xx = np.mgrid[0:1080, 0:WORLD_W]
        d = np.hypot((xx - 1492) / 560, (yy - 805) / 170)
        return d

    def _particles(self):
        """余韻の粒（舞う光）。命中点から散って、ゆっくり落ちて消える"""
        n = 90
        ang = rng.uniform(-math.pi * 0.95, -math.pi * 0.05, n) + math.pi * (rng.random(n) < 0.2)
        sp = rng.uniform(150, 900, n)
        return dict(vx=np.cos(ang) * sp - 250, vy=np.sin(ang) * sp, life=rng.uniform(0.6, 1.8, n),
                    r=rng.uniform(2.0, 5.5, n))

    def _plan_fx(self):
        f = lambda st: round(st * FPS)
        imp = self.impact_point()
        self.fx_sim.add("anticip", "konsei", f(1.12), self._blade_mid, scale=2.2)
        self.fx_sim.add("trail", "konsei", f(1.33), lambda fs: (konsei_at(fs / FPS)[1][0] + 260, GROUND_Y - 330),
                        scale=1.7, flip=True)
        self.fx_sim.add("land", "white", f(1.31), (K_START - 40, GROUND_Y), scale=1.4)
        self.fx_sim.add("k_mslash", "konsei", f(T_IMP) - 1, (imp[0] + 40, imp[1] + 10), scale=1.15, flip=True)
        self.fx_sim.add("land", "white", f(T_IMP + 0.40), (konsei_x_after() + 120, GROUND_Y), scale=1.1)   # 弾かれて着地
        self.fx_sim.add("barrier_break", "lime", f(T_BREAK), (BX - 30, GROUND_Y - 380), scale=1.7, flip=True)
        # 魔法陣は draw_circles で描く（奥行き・回転）。必殺のタメ（収束）と発動の光
        hand = lambda fs: self.hand_point(fs / FPS)
        self.fx_sim.add("ult_converge", "lime", f(T_TAME), hand, scale=0.8, time=(T_FIRE[0] - T_TAME) / 0.9)
        self.fx_sim.add("ult_ignite", "lime", f(T_FIRE[0]), hand, scale=0.6)
        self.fx_sim.add("land", "white", f(T_LAND), (R_X - 95 + R_BODY, GROUND_Y), scale=1.2)      # 踏みとどまる
        self.fx_sim.add("ground", "lime", f(T_CIRC - 0.04), (R_X - 95 + R_BODY, GROUND_Y), scale=1.3)  # 魔力が噴き上がる
        for i, tf in enumerate(T_FIRE):
            self.fx_sim.add("muzzle", "lime", f(tf), circle_pos(i, tf)[0], scale=1.1 * CIRCLES[i][2])
        self.fx_sim.add("trail", "konsei", f(T_DASH2), lambda fs: (konsei_at(fs / FPS)[1][0] + 260, GROUND_Y - 330),
                        scale=1.7, flip=True, time=2.0)
        g = lambda t: round(t * FPS)
        self.fx_out.add("impact_heavy", "konsei", g(OUT_IMP), imp, scale=1.5, flip=True)
        self.fx_out.add("hit_heavy", "lime", g(OUT_IMP) + 2, imp, scale=1.3, flip=True)

    def impact_point(self):
        return (BX, GROUND_Y - 390)

    # ---------------------------------------------------------- 障壁・煙・瞳・光線
    def _make_barrier(self):
        """縦長の楕円の障壁（六角の網目・縁が明るい）。世界の大きさ × MASTER で作る"""
        rx, ry = 95, 380
        m = MASTER
        Wb, Hb = int((rx * 2 + 80) * m), int((ry * 2 + 80) * m)
        cx, cy = Wb / 2, Hb / 2
        yy, xx = np.mgrid[0:Hb, 0:Wb].astype(np.float32)
        d = np.hypot((xx - cx) / (rx * m), (yy - cy) / (ry * m))
        inside = d < 1
        fill = np.clip((d - 0.35) / 0.65, 0, 1) ** 2 * 0.55 * inside                  # 縁ほど濃い
        rim = np.exp(-((d - 1) / 0.035) ** 2) * 1.0
        # 六角の網目（横に潰して、曲面に見せる）
        q = 26 * m
        u = (xx - cx) / np.maximum(0.25, np.sqrt(np.clip(1 - ((yy - cy) / (ry * m)) ** 2, 0.06, 1)))
        v = yy - cy
        hexd = np.zeros_like(u)
        for ang in (0, 60, 120):
            a = math.radians(ang)
            w = (u * math.cos(a) + v * math.sin(a)) / q
            hexd = np.maximum(hexd, np.abs(w - np.round(w)))
        grid = np.clip((hexd - 0.42) / 0.08, 0, 1) * inside * np.clip(d * 1.4, 0, 1) * 0.7
        al = np.clip(fill * 0.5 + rim + grid, 0, 1)
        rgb = np.zeros((Hb, Wb, 3), np.float32)
        rgb[:] = (170, 240, 70)
        rgb += (np.clip(rim + grid * 0.6, 0, 1)[..., None] * np.array([70, 15, 150]))
        base = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255]).astype(np.uint8), "RGBA")
        glow = base.filter(ImageFilter.GaussianBlur(14 * m))
        out = Image.alpha_composite(glow, base)
        # ひび（命中点から放射状）
        crack = Image.new("RGBA", out.size)
        dr = ImageDraw.Draw(crack)
        r = np.random.default_rng(9)
        hit = (cx + rx * m * 0.15, cy - 50 * m)
        for i in range(11):
            ang = r.uniform(0, 2 * math.pi)
            x, y = hit
            for _ in range(int(r.integers(4, 8))):
                ang += r.uniform(-0.5, 0.5)
                ln = r.uniform(25, 70) * m
                nx, ny = x + math.cos(ang) * ln * 0.45, y + math.sin(ang) * ln
                dr.line((x, y, nx, ny), fill=(245, 255, 220, 255), width=int(3 * m))
                x, y = nx, ny
        crack = Image.alpha_composite(crack.filter(ImageFilter.GaussianBlur(4 * m)), crack)
        ca = np.array(crack)
        ca[..., 3] = (ca[..., 3] * inside).astype(np.uint8)
        return dict(img=out, crack=Image.fromarray(ca, "RGBA"), size=(Wb, Hb))

    def draw_barrier(self, frame, st, cam):
        if st < T_IMP - 0.05 or st >= T_BREAK:
            return frame
        a = clamp01((st - (T_IMP - 0.05)) / 0.05)
        flash = max(0.0, 1 - (st - T_IMP) / 0.2) if st >= T_IMP else 0
        a = a * (0.55 + 0.45 * flash)
        if st > T_SMOKE:                                             # 割れる前のちらつき
            a *= 0.75 + 0.25 * math.sin(st * 47) * clamp01((st - T_SMOKE) / 0.5)
        if st > T_BREAK - 0.12:
            a *= 1.6
        B = self.barrier
        img = B["img"]
        if st >= T_IMP:
            img = Image.alpha_composite(img, B["crack"]) if st >= T_IMP + 0.02 else img
        z = cam[2]
        s = z / MASTER
        im = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.BILINEAR)
        arr = np.array(im)
        arr[..., 3] = np.clip(arr[..., 3] * min(1.0, a), 0, 255).astype(np.uint8)
        im = Image.fromarray(arr, "RGBA")
        c = to_screen((BX, GROUND_Y - 420), cam)
        place(frame, im, c[0] - im.width / 2, c[1] - im.height / 2)
        if flash > 0 or a > 1:                                        # 光の加算
            k = flash + max(0, a - 1)
            frame = add(frame, glow_layer((W, H), [(c[0], c[1] - 10 * z, 160 * z, 0.9 * k)], (150, 230, 60)))
        return frame

    def _make_puff(self):
        """土煙の 1 かたまり（ノイズで縁が崩れた丸）"""
        n = 256
        r = np.random.default_rng(4)
        noise = np.zeros((n, n), np.float32)
        for sc, w in ((4, 0.5), (8, 0.3), (16, 0.2)):
            g = r.random((sc, sc)).astype(np.float32)
            noise += np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)) / 255 * w
        yy, xx = np.mgrid[0:n, 0:n]
        d = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
        al = np.clip((1 - d) * 1.6 - 0.25 + (noise - 0.5) * 1.1, 0, 1) ** 1.3
        lum = 0.75 + 0.35 * noise - 0.25 * (yy / n)                              # 上が明るい（月）
        rgb = np.dstack([92 * lum, 106 * lum, 140 * lum])
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al * 255 * 0.85]).astype(np.uint8), "RGBA")

    def _plan_smoke(self):
        """土煙：足もとの低い所だけ。上半身は隠さない"""
        r = np.random.default_rng(21)
        P = []
        for i in range(22):
            P.append(dict(x=BX - 330 + r.uniform(-120, 420), y=GROUND_Y - r.uniform(40, 200), r=r.uniform(90, 170),
                          d=r.uniform(0, 0.12), vx=r.uniform(-120, 120), vy=-r.uniform(10, 50)))
        return P

    def draw_smoke(self, frame, st, cam):
        k0 = st - T_IMP
        if k0 < 0 or st > T_SMOKE + 0.9:
            return
        clear = clamp01((st - T_SMOKE) / 0.9)
        z = cam[2]
        for P in self.puffs:
            k = k0 - P["d"]
            if k <= 0:
                continue
            grow = 1 - math.exp(-k * 5)
            rr = P["r"] * (0.4 + 0.6 * grow) * (1 + 0.3 * k)
            x = P["x"] + P["vx"] * (1 - math.exp(-k * 2)) * 0.8
            y = P["y"] + P["vy"] * k * 0.4
            a = 0.6 * clamp01(k / 0.1) * (1 - clear) ** 1.5
            if a <= 0.01:
                continue
            size = max(4, int(rr * 2 * z))
            im = self.puff.resize((size, size), Image.BILINEAR)
            arr = np.array(im)
            arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
            sx, sy = to_screen((x, y), cam)
            place(frame, Image.fromarray(arr, "RGBA"), sx - size / 2, sy - size / 2)

    def hand_point(self, st):
        key, foot, _, _ = rumina_at(st)
        p = self.R[key]
        return p.world(p.pts["hand"], foot)

    def _circ_sprite(self, layer, D):
        key = (layer, D)
        if key not in self._circ_cache:
            if len(self._circ_cache) > 60:
                self._circ_cache.clear()
            self._circ_cache[key] = Image.fromarray(self.circ[layer]).resize((D, D), Image.BILINEAR)
        return self._circ_cache[key]

    def _one_circle(self, lay, c, D, sx, sy, roll, spins, opens, k):
        """1 枚の陣：輪ごとに回して（spins）、横（sx）・縦（sy）に潰して奥行きを出し、少し傾ける（roll）"""
        for li in range(3):
            o = opens[li]
            if o <= 0.01:
                continue
            d = max(8, int(D * (0.55 + 0.45 * o) / 8) * 8)
            im = self._circ_sprite(li, d).rotate(spins[li], resample=Image.BILINEAR)
            im = im.resize((max(2, int(d * sx)), max(2, int(d * sy))), Image.BILINEAR)
            if roll:
                im = im.rotate(roll, resample=Image.BILINEAR, expand=True)
            a = np.array(im).astype(np.float32) * (k * min(1.0, o * 1.4))
            x0, y0 = int(c[0] - im.width / 2), int(c[1] - im.height / 2)
            xa, ya = max(0, x0), max(0, y0)
            xb, yb = min(W, x0 + im.width), min(H, y0 + im.height)
            if xb > xa and yb > ya:
                lay[ya:yb, xa:xb] += a[ya - y0:yb - y0, xa - x0:xb - x0]

    def rise_burst(self, frame, st, cam):
        """立ち上がりの瞬間、体から黄緑の光が弾ける（しゃがみ → 構え の切り替えを光で包む）"""
        k = st - (T_CIRC - 0.08)
        if not 0 <= k < 0.45:
            return frame
        a = math.sin(math.pi * min(1, k / 0.16)) if k < 0.16 else math.exp(-(k - 0.16) * 9)
        c = to_screen((R_X - 95 + R_BODY, GROUND_Y - 360), cam)
        z = cam[2]
        return add(frame, glow_layer((W, H), [(c[0], c[1], 230 * z, 1.5 * a), (c[0], c[1], 90 * z, 1.4 * a)],
                                     (170, 245, 80)))

    def draw_circles(self, frame, st, cam):
        """足もとの陣 1 枚＋まわりの陣 5 枚。輪ごとに違う速さで回り、向きがゆっくり揺れて奥行きが出る"""
        if st < T_CIRC or st >= ST_CUT:
            return frame
        z = cam[2]
        lay = np.zeros((H, W, 3), np.float32)
        boost = 1 + 2.5 * clamp01((st - T_TAME) / (T_FIRE[0] - T_TAME)) if st >= T_TAME else 1.0   # タメで回転が速まる
        fire_k = 0.0
        if st >= T_FIRE[0]:
            fire_k = math.exp(-(st - T_FIRE[0]) * 6)
        # 足もとの陣（寝かせて大きく）
        u = clamp01((st - T_CIRC) / 0.45)
        ang = (st - T_CIRC) * 18 * boost
        c = to_screen((R_X - 95 + R_BODY, GROUND_Y), cam)
        opens = [ease_out(clamp01(u * 1.6 - i * 0.25)) for i in range(3)]
        self._one_circle(lay, c, int(620 * z), 1.0, 0.24, 0, [ang, -ang * 1.7, ang * 3], opens,
                         (0.75 + 0.5 * fire_k) * min(1, u * 2))
        for i in range(len(CIRCLES)):
            st0 = T_CIRC + 0.12 + 0.16 * i
            if st < st0:
                continue
            u = clamp01((st - st0) / 0.4)
            pos, sc = circle_pos(i, st)
            c = to_screen(pos, cam)
            yaw = CIRC_YAW[i] + 7 * math.sin((st - st0) * 0.9 + i * 1.7)
            sx = math.cos(math.radians(yaw))
            roll = 9 * math.sin((st - st0) * 0.6 + i)
            a = (st - st0) * (24 + 6 * i) * boost
            opens = [ease_out(clamp01(u * 1.5 - li * 0.22)) for li in range(3)]
            pulse = 1 + 0.15 * math.sin(st * 7 + i)
            k = CIRC_DEPTH[i] * (0.8 * pulse + 0.9 * boost * 0.3 + 1.6 * fire_k)
            self._one_circle(lay, c, int(330 * sc * z), sx, 1.0, roll, [a, -a * 1.9, a * 3.4], opens, k)
            if st >= T_FIRE[i]:                                                 # 発射の衝撃の輪
                kk = st - T_FIRE[i]
                if kk < 0.35:
                    e = ease_out(kk / 0.35)
                    self._one_circle(lay, c, int(330 * sc * z * (1 + 0.9 * e)), sx, 1.0, roll, [a, 0, 0],
                                     [1, 0, 0], 1.6 * (1 - e))
        return add(frame, lay)

    def eye_points(self, st):
        """ルミナの目（前の目・奥の目）の世界座標"""
        key, foot, _, _ = rumina_at(st)
        p = self.R[key]
        return [p.world(e, foot) for e in p.pts["eyes"]]

    def draw_eyes(self, frame, st, cam):
        if st < T_EYES:
            return frame
        k = st - T_EYES
        z = cam[2]
        flare = math.exp(-k * 4) if k < 1.2 else 0
        pts = []
        for j, (ex, ey) in enumerate(self.eye_points(st)):
            sx, sy = to_screen((ex, ey), cam)
            s = (1.0 if j == 0 else 0.6) * (0.75 + 0.25 * math.sin(st * 9 + j))
            pts += [(sx, sy, 2.2 * z, 1.3 * s), (sx, sy, 6 * z, 0.45 * s), (sx, sy, 16 * z, 0.12 * s + 0.6 * flare)]
        frame = add(frame, glow_layer((W, H), pts, (175, 245, 70)))
        if flare > 0.03:                                              # 一瞬のきらめき（横に長い光芒）
            d = ImageDraw.Draw(frame)
            sx, sy = to_screen(self.eye_points(st)[0], cam)
            L = 110 * z * flare
            d.line((sx - L, sy, sx + L, sy), fill=(235, 255, 200, int(255 * flare)), width=max(1, int(3 * z)))
            d.line((sx, sy - L * 0.35, sx, sy + L * 0.35), fill=(235, 255, 200, int(200 * flare)), width=max(1, int(2 * z)))
        return frame

    def charge_glow(self, frame, st, cam):
        """魔法陣の中心に光が集まる → 発射で弾ける"""
        if not T_CHARGE <= st < ST_CUT:
            return frame
        z = cam[2]
        pts = []
        for i, tf in enumerate(T_FIRE):
            c, sc = circle_pos(i, st)
            sx, sy = to_screen(c, cam)
            u = clamp01((st - T_CHARGE) / (tf - T_CHARGE))
            if st < tf:
                pts.append((sx, sy, (14 + 30 * u) * z * sc, 0.5 + 1.4 * u * u))
            else:
                pts.append((sx, sy, 26 * z * sc, 1.1))
        return add(frame, glow_layer((W, H), pts, (160, 240, 60)))

    def beams(self, frame, st, cam):
        """光線：魔法陣から紺星へ。頭が進み、尾は陣につながったまま"""
        if st < T_FIRE[0]:
            return frame
        z = cam[2]
        lay = Image.new("RGBA", (W, H))
        core = Image.new("RGBA", (W, H))
        dg, dc = ImageDraw.Draw(lay), ImageDraw.Draw(core)
        heads = []
        for i, tf in enumerate(T_FIRE):
            if st < tf:
                continue
            o, sc = circle_pos(i, st)
            tgt = self.beam_target(i)
            dist = math.hypot(tgt[0] - o[0], tgt[1] - o[1])
            u = clamp01((st - tf) / (ST_CUT - tf))
            e = 1 - (1 - u) ** 1.35                                      # 出だしが速い
            hx, hy = o[0] + (tgt[0] - o[0]) * e, o[1] + (tgt[1] - o[1]) * e
            so, sh = to_screen(o, cam), to_screen((hx, hy), cam)
            wob = 1 + 0.12 * math.sin(st * 60 + i * 2)
            wd = (10 + 5 * sc) * z * wob
            dg.line((so, sh), fill=(120, 220, 40, 200), width=int(wd * 2.6))
            dg.line((so, sh), fill=(196, 244, 60, 255), width=int(wd))
            dc.line((so, sh), fill=(250, 255, 230, 255), width=max(2, int(wd * 0.38)))
            heads.append((sh[0], sh[1], wd * 1.4, 2.0))
            heads.append((so[0], so[1], wd * 2.2, 1.2))
        frame.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10 * z)))
        frame.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))
        frame.alpha_composite(core.filter(ImageFilter.GaussianBlur(1.2)))
        return add(frame, glow_layer((W, H), heads, (170, 245, 80)))

    def beam_target(self, i):
        """光線の行き先：暗転の瞬間の紺星の少し手前。高さは半分だけ寄せて、ゆるく束になって迫る"""
        key, foot, sq, v = konsei_at(ST_CUT)
        o = circle_pos(i, ST_CUT)[0]
        y = o[1] * 0.45 + (GROUND_Y - 420) * 0.55
        return (foot[0] - 120 - 25 * i, y)

    def _blade_mid(self, fs):
        key, foot, sq, v = konsei_at(fs / FPS)
        p = self.P[key]
        if "hilt" not in p.pts:
            return foot
        h = p.world(p.pts["hilt"], foot)
        tp = p.world(p.pts["tip"], foot)
        return ((h[0] + tp[0]) / 2, (h[1] + tp[1]) / 2)

    # ---------------------------------------------------------- 背景
    def draw_bg(self, frame, cam, st):
        cx, cy, z = cam
        par = {1: 0.15, 2: 0.45, 3: 0.75, 4: 1.0, 5: 1.25}
        for i in (1, 2, 3, "fog", 4, 5):
            if i == "fog":
                self._fog(frame, cam)
                continue
            if i == 5:
                continue                                                     # 手前の枝はキャラの後で
            self._layer(frame, i, par[i], cam, st)

    def _layer(self, frame, i, p, cam, st):
        cx, cy, z = cam
        zp = 1 + (z - 1) * p
        cxp = WORLD_W / 2 + (cx - WORLD_W / 2) * p
        cyp = 540 + (cy - 540) * p
        im = self.BG[i]
        if i == 4 and st >= T_IMP:                                             # 地面のひび（命中で広がる）
            im = self._cracked(st)
        x0 = (0 - cxp) * zp + 960
        y0 = (self.OFF[i] - cyp) * zp + 540
        # 画面に入る範囲だけ切り出して拡大
        sx0 = max(0, int((0 - x0) / zp) - 2)
        sx1 = min(im.width, int((W - x0) / zp) + 3)
        sy0 = max(0, int((0 - y0) / zp) - 2)
        sy1 = min(im.height, int((H - y0) / zp) + 3)
        if sx1 <= sx0 or sy1 <= sy0:
            return
        crop = im.crop((sx0, sy0, sx1, sy1))
        crop = crop.resize((max(1, round(crop.width * zp)), max(1, round(crop.height * zp))), Image.BICUBIC)
        place(frame, crop, x0 + sx0 * zp, y0 + sy0 * zp)

    def _cracked(self, st):
        u = clamp01((st - T_IMP) / 0.22)
        if not hasattr(self, "_crk") or self._crk[0] != round(u, 2):
            m = np.clip((u * 1.25 - self.crater) / 0.25, 0, 1)
            a = np.array(self.BG[4]).astype(np.float32)
            b = np.array(self.BG[6]).astype(np.float32)
            mix = a * (1 - m[..., None]) + b * m[..., None]
            self._crk = (round(u, 2), Image.fromarray(mix.astype(np.uint8), "RGBA"))
        return self._crk[1]

    def _fog(self, frame, cam):
        cx, cy, z = cam
        y = (713 - cy) * z + 540
        lay = np.zeros((H, 1, 4), np.float32)
        yy = np.arange(H)
        g = np.exp(-((yy - y + 10) / (60 * z)) ** 2) * 0.42
        lay[:, 0, :3] = (125, 155, 215)
        lay[:, 0, 3] = g * 255
        band = Image.fromarray(np.repeat(lay, W, 1).astype(np.uint8), "RGBA")
        frame.alpha_composite(band)

    # ---------------------------------------------------------- キャラ
    def _konsei_img(self, key, foot, sq, st, cam):
        """原画 1 枚を、髪とコートを揺らして画面の大きさにする → (画像, 画面の左上)"""
        p = self.P[key]
        z = cam[2]
        img = p.master
        # 髪：待機はゆったり、溜めは少し、踏み込みは速くはためき、斬った後は大きく揺れて収まる
        if key == "A":
            img = p.hair_sway(img, 4.0 * MASTER, st, 0.55)
        elif key == "K1":
            img = p.hair_sway(img, (5 + 4 * clamp01((st - 0.8) / 0.3)) * MASTER, st, 0.9)
        elif key == "K2":
            img = p.hair_sway(img, 9.0 * MASTER, st, 3.2)
        else:
            k = max(0.0, st - T_IMP)
            img = p.hair_sway(img, (3 + 13 * math.exp(-k * 2.6)) * MASTER, st, 1.6)
        if key in ("K3", "K4"):                                             # 障壁に弾かれた反動：髪とコートが後ろ（右）へ流れて揺れ戻る
            k = max(0.0, st - T_IMP)
            push = 22 * math.exp(-k * 3.0) * MASTER
            img = p.hair_sway(img, 0.0, st, 1.0, bias=push * 0.8) if push > 0.5 else img
            img = p.coat_sway(img, 22 * math.exp(-k * 3.2) * MASTER, k * 14, bias=push)
        elif key == "K2":
            img = p.coat_sway(img, 6 * MASTER, st * 20, bias=8 * MASTER)
        else:
            img = p.coat_sway(img, 3.0 * MASTER, st * 3.4)
        sq = 1 + max(-0.004, min(0.004, sq - 1))                           # 体の形は変えない（呼吸だけ）
        if sq != 1:
            img = img.resize((img.width, round(img.height * sq)), Image.BICUBIC)
        ax = (p.anchor[0] - p.ox) * p.scale
        ay = (p.anchor[1] - p.oy) * p.scale * sq
        tl = (foot[0] - ax, foot[1] - ay)
        s = z / MASTER
        im = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
        sx, sy = to_screen(tl, cam)
        return im, (int(round(sx)), int(round(sy))), tl

    # 原画の切り替えを短く重ねる（切り替わる時刻, 重ねる長さ）
    BLENDS = [(0.80, 0.16), (1.30, 0.03), (T_K4, 0.22), (T_GUARD, 0.24), (T_DASH2, 0.05)]

    def draw_konsei(self, frame, st, cam, t, flat=None):
        key, foot, sq, v = konsei_at(st)
        z = cam[2]
        im, (x, y), tl = self._konsei_img(key, foot, sq, st, cam)
        for t0, d in self.BLENDS:
            if t0 <= st < t0 + d:
                pk, pf, psq, _ = konsei_at(t0 - 1e-4)
                pim, (px, py), _ = self._konsei_img(pk, pf, psq, st, cam)
                w = 1 - ease_io((st - t0) / d)
                x0, y0 = min(x, px), min(y, py)
                cw = max(x + im.width, px + pim.width) - x0
                ch = max(y + im.height, py + pim.height) - y0
                a = Image.new("RGBA", (cw, ch)); a.paste(im, (x - x0, y - y0))
                b = Image.new("RGBA", (cw, ch)); b.paste(pim, (px - x0, py - y0))
                A_, B_ = np.array(a).astype(np.float32), np.array(b).astype(np.float32)
                al = A_[..., 3:] * (1 - w) + B_[..., 3:] * w                      # 色はアルファで重みづけ（縁が黒ずまない）
                rgb = (A_[..., :3] * A_[..., 3:] * (1 - w) + B_[..., :3] * B_[..., 3:] * w) / np.maximum(al, 1e-3)
                im = Image.fromarray(np.clip(np.dstack([rgb, al]), 0, 255).astype(np.uint8), "RGBA")
                x, y = x0, y0
                break
        if flat is not None:
            return im, (x, y)
        # 足もとの影と濡れた床の映り込み
        fx_, fy_ = to_screen(foot, cam)
        self._shadow(frame, (x + im.width * 0.5, fy_), im.width * 0.55)
        place(frame, reflection(im), x, fy_ + 2)
        # 残像（踏み込み）
        if key == "K2":
            for j, (gx, gim) in enumerate(reversed(self.trail[-5:])):
                gx_s, _ = to_screen((gx, 0), cam)
                k = (j + 1) / 6
                gh = tint(gim, (80, 150, 255), 0.75)
                a = np.array(gh)
                a[..., 3] = (a[..., 3] * 0.45 * (1 - k)).astype(np.uint8)
                place(frame, Image.fromarray(a, "RGBA"), gx_s - (gim.width - im.width) * 0, y)
            blur = min(50, v / FPS * 0.6 * z)
            imb = motion_blur(im, blur)
            # 世界の x で覚えておく
            self.trail.append((tl[0], im))
            place(frame, imb, x, y)
        else:
            self.trail.clear()
            place(frame, im, x, y)
        return im, (x, y)

    def _rumina_img(self, key, foot, st, cam):
        p = self.R[key]
        img = p.master
        amp, freq, bias = 4.0, 0.7, 0.0
        if st >= T_CIRC:                                                     # 魔力の風で髪が舞う
            amp, freq = 4.0 + 6.0 * clamp01((st - T_CIRC) / 0.6), 1.3
        if T_IMP <= st < T_IMP + 1.2:                                        # 衝撃は右から：髪とコートが左へ流れる
            k = st - T_IMP
            bias = -24 * math.exp(-k * 3.0)
            amp = 4.0 + 8.0 * math.exp(-k * 4)
        if T_TAME <= st < ST_CUT:
            bias = -6.0 * clamp01((st - T_TAME) / 0.2)
        img = p.hair_sway(img, amp * MASTER, st, freq, dirx=-1.0, bias=bias * MASTER)
        img = p.coat_sway(img, amp * 0.8 * MASTER, st * freq * 6, bias=bias * 0.8 * MASTER)
        s = cam[2] / MASTER
        im = img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)
        ax = (p.anchor[0] - p.ox) * p.scale * cam[2]
        ay = (p.anchor[1] - p.oy) * p.scale * cam[2]
        fx_, fy_ = to_screen(foot, cam)
        return im, (int(round(fx_ - ax)), int(round(fy_ - ay)))

    R_BLENDS = [(T_IMP, 0.06), (T_LAND, 0.14), (T_CIRC, 0.10)]

    def draw_rumina(self, frame, st, cam, flat=None):
        key, foot, rot, flash = rumina_at(st)
        im, (x, y) = self._rumina_img(key, foot, st, cam)
        for t0, d in self.R_BLENDS:
            if not t0 <= st < t0 + d:
                continue
            pk, pf, _, _ = rumina_at(t0 - 1e-4)
            pf = (foot[0], pf[1])
            pim, (px, py) = self._rumina_img(pk, pf, st, cam)
            w = 1 - ease_io((st - t0) / d)
            x0, y0 = min(x, px), min(y, py)
            cw = max(x + im.width, px + pim.width) - x0
            ch = max(y + im.height, py + pim.height) - y0
            a = Image.new("RGBA", (cw, ch)); a.paste(im, (x - x0, y - y0))
            b = Image.new("RGBA", (cw, ch)); b.paste(pim, (px - x0, py - y0))
            A_, B_ = np.array(a).astype(np.float32), np.array(b).astype(np.float32)
            al = A_[..., 3:] * (1 - w) + B_[..., 3:] * w
            rgb = (A_[..., :3] * A_[..., 3:] * (1 - w) + B_[..., :3] * B_[..., 3:] * w) / np.maximum(al, 1e-3)
            im = Image.fromarray(np.clip(np.dstack([rgb, al]), 0, 255).astype(np.uint8), "RGBA")
            x, y = x0, y0
            break
        if flat is not None:
            return im, (x, y)
        air = GROUND_Y - foot[1]
        z = cam[2]
        fx_ = to_screen((foot[0] + R_BODY, foot[1]), cam)[0]
        gy = to_screen((0, GROUND_Y), cam)[1]
        self._shadow(frame, (fx_, gy), im.width * 0.5 * (1 - min(0.5, air / 300)))
        place(frame, reflection(im, alpha=0.18 * (1 - min(1, air / 200))), x, gy + 2 + air * z)
        place(frame, im, x, y)
        return im, (x, y)

    def _shadow(self, frame, c, w):
        lay = Image.new("RGBA", (int(w * 1.4) + 4, int(w * 0.22) + 4))
        d = ImageDraw.Draw(lay)
        d.ellipse((2, 2, lay.width - 2, lay.height - 2), fill=(2, 4, 14, 120))
        lay = lay.filter(ImageFilter.GaussianBlur(w * 0.04 + 2))
        place(frame, lay, c[0] - lay.width / 2, c[1] - lay.height / 2)

    # ---------------------------------------------------------- 演出
    def speed_lines(self, frame, t):
        u = (t - 1.50) / 0.20
        if t > 11.9:
            u = (t - 11.95) / 0.5
        if not 0 <= u <= 1.2:
            return
        lay = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(lay)
        r = np.random.default_rng(int(t * FPS))
        a = math.sin(math.pi * clamp01(u)) * 0.9
        for _ in range(46):
            y = r.uniform(80, 1000)
            x = r.uniform(-200, W)
            ln = r.uniform(250, 900)
            w = r.choice([1, 2, 2, 3])
            c = (210, 230, 255, int(150 * a * r.uniform(0.4, 1)))
            d.line((x, y, x + ln, y), fill=c, width=int(w))
        frame.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))

    def blade_glint(self, frame, st, cam):
        """溜めの終わりに、刀身を光が根元から先へ走る"""
        for t0 in (1.10, T_GUARD + 0.45):
            u = (st - t0) / 0.18
            if 0 <= u <= 1:
                break
        else:
            return frame
        key, foot, sq, v = konsei_at(st)
        p = self.P[key]
        h = to_screen(p.world(p.pts["hilt"], foot), cam)
        tp = to_screen(p.world(p.pts["tip"], foot), cam)
        e = ease_io(u)
        x, y = h[0] + (tp[0] - h[0]) * e, h[1] + (tp[1] - h[1]) * e
        s = math.sin(math.pi * u)
        lay = glow_layer((W, H), [(x, y, 26 * cam[2], 1.6 * s), (x, y, 7 * cam[2], 2.5 * s)], (200, 225, 255))
        frame = add(frame, lay)
        # 十字のきらめき
        d = ImageDraw.Draw(frame)
        L = 70 * s * cam[2]
        d.line((x - L, y, x + L, y), fill=(240, 248, 255, int(230 * s)), width=3)
        d.line((x, y - L * 0.6, x, y + L * 0.6), fill=(240, 248, 255, int(230 * s)), width=3)
        return frame

    def aura(self, frame, st, cam):
        """溜め：足もとから青い光の粒が立ちのぼり、体へ集まる"""
        if 0.85 <= st < T_IMP:
            u = clamp01((st - 0.85) / 0.4)
        elif T_GUARD <= st < ST_CUT:
            u = clamp01((st - T_GUARD) / 0.5)
        else:
            return frame
        key, foot, sq, v = konsei_at(st)
        r = np.random.default_rng(11)
        pts = []
        for i in range(40):
            ph = (st * r.uniform(0.6, 1.4) + r.random()) % 1
            x = foot[0] + r.uniform(-60, 420) + math.sin(ph * 6 + i) * 20
            y = GROUND_Y - ph * r.uniform(250, 700)
            sx, sy = to_screen((x, y), cam)
            pts.append((sx, sy, r.uniform(2.5, 6) * cam[2], 1.2 * u * math.sin(math.pi * ph)))
        return add(frame, glow_layer((W, H), pts, (90, 150, 255)))

    def embers(self, frame, t, cam):
        k = t - OUT_IMP - HITSTOP
        if k <= 0:
            return frame
        P = self.parts
        imp = self.impact_point()
        pts = []
        for i in range(len(P["vx"])):
            if k > P["life"][i]:
                continue
            drag = (1 - math.exp(-k * 3.0)) / 3.0
            x = imp[0] + P["vx"][i] * drag
            y = imp[1] + P["vy"][i] * drag + 60 * k * k
            fade = 1 - k / P["life"][i]
            sx, sy = to_screen((x, y), cam)
            pts.append((sx, sy, P["r"][i] * cam[2], 1.3 * fade))
        return add(frame, glow_layer((W, H), pts, (120, 175, 255)))

    # ---------------------------------------------------------- 1 フレーム
    def frame(self, n):
        t = n / FPS
        if t >= T_CUT:                                                        # 暗転
            return self.black(t).convert("RGB")
        st = st_of(t)
        fs = round(st * FPS)
        cam = camera(t)
        frame = Image.new("RGBA", (W, H), (8, 12, 30, 255))
        self.draw_bg(frame, cam, st)
        frame = self.aura(frame, st, cam)
        frame = self.draw_circles(frame, st, cam)
        frame = self.charge_glow(frame, st, cam)
        frame = self.beams(frame, st, cam)                                   # 光線は陣（ルミナの後ろ）から出る
        self.draw_rumina(frame, st, cam)
        frame = self.rise_burst(frame, st, cam)
        frame = self.draw_eyes(frame, st, cam)
        frame = self.draw_barrier(frame, st, cam)
        self.draw_smoke(frame, st, cam)
        self.fx_sim.draw(frame, fs, lambda p: to_screen(p, cam), 6.0 * cam[2])
        self.draw_konsei(frame, st, cam, t)
        frame = self.blade_glint(frame, st, cam)
        self.fx_out.draw(frame, n, lambda p: to_screen(p, cam), 6.0 * cam[2])
        frame = self.embers(frame, t, cam)
        self._layer(frame, 5, 1.25, cam, st)                                 # 手前の枝
        self.speed_lines(frame, t)
        frame = self.post(frame, t, st, cam)
        self.subtitle(frame, t)
        return frame.convert("RGB")

    def subtitle(self, frame, t):
        """ルミナのセリフ（字幕）：1 文字ずつ出て、最後に消える"""
        t0, t1 = 7.0, 9.1
        if not t0 <= t < t1:
            return
        text = "……今度はこちらの番よ。"
        n = min(len(text), int((t - t0) / 0.075) + 1)
        a = clamp01((t1 - t) / 0.3)
        f = self.font_line
        full_w = f.getlength(text)
        x0, y0 = (W - full_w) / 2, H - 170
        lay = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(lay)
        d.text((x0, y0), text[:n], font=f, fill=(255, 255, 255, int(255 * a)),
               stroke_width=5, stroke_fill=(10, 24, 6, int(230 * a)))
        glow = Image.new("RGBA", (W, H))
        ImageDraw.Draw(glow).text((x0, y0), text[:n], font=f, fill=(160, 240, 60, int(200 * a)), stroke_width=9,
                                  stroke_fill=(160, 240, 60, int(160 * a)))
        frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
        frame.alpha_composite(lay)

    def black(self, t):
        """暗転 → TO BE CONTINUED"""
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        k = t - 13.0
        if k < 0:
            return fr
        a = clamp01(k / 0.6)
        text = "TO BE CONTINUED"
        f = self.font_tbc
        sp = 14 + 10 * (1 - ease_out(clamp01(k / 1.6)))                        # 字間がゆっくり詰まる
        widths = [f.getlength(c) for c in text]
        tw = sum(widths) + sp * (len(text) - 1)
        x, y = (W - tw) / 2, H / 2 - 60
        lay = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(lay)
        for c, w_ in zip(text, widths):
            d.text((x, y), c, font=f, fill=(235, 240, 255, int(255 * a)))
            x += w_ + sp
        lw = int(tw * 0.55 * ease_out(clamp01((k - 0.3) / 0.9)))
        d.line((W / 2 - lw / 2, y + 128, W / 2 + lw / 2, y + 128), fill=(160, 240, 60, int(220 * a)), width=2)
        d.line((W / 2 - lw / 2, y - 26, W / 2 + lw / 2, y - 26), fill=(110, 150, 255, int(220 * a)), width=2)
        glow = lay.filter(ImageFilter.GaussianBlur(12))
        fr.alpha_composite(glow)
        fr.alpha_composite(lay)
        return fr

    def post(self, frame, t, st, cam):
        k = t - OUT_IMP
        if 0 <= k < 2 / FPS:                                                  # インパクトフレーム（2 枚）
            return self.impact_frame(frame, st, cam, invert=k >= 1 / FPS)
        if 0 <= k < 0.12:                                                     # 白い閃光
            a = np.array(frame).astype(np.float32)
            w = 0.55 * (1 - k / 0.12)
            a[..., :3] = a[..., :3] * (1 - w) + np.array([235, 242, 255]) * w
            frame = Image.fromarray(a.astype(np.uint8), "RGBA")
        tf = out_of_st(T_FIRE[0])
        kf = t - tf
        if 0 <= kf < 0.2:                                                     # 必殺の発射：黄緑がかった強い閃光
            a = np.array(frame).astype(np.float32)
            w = (0.85 if kf < 1 / FPS else 0.6) * (1 - kf / 0.2) ** 1.5
            a[..., :3] = a[..., :3] * (1 - w) + np.array([240, 255, 215]) * w
            frame = Image.fromarray(a.astype(np.uint8), "RGBA")
        # 周辺減光（ずっと少し）＋溜めのスロー中・必殺のタメ・光線が迫る所は強める
        tame = clamp01((t - out_of_st(T_TAME)) / 0.25) if out_of_st(T_TAME) <= t < tf else 0
        vig = (0.32 + (0.25 if 1.05 <= t < 1.50 else 0) + 0.4 * tame
               + (0.3 * clamp01((t - 11.2) / 0.3) if t >= 11.2 else 0))
        frame = self._vignette(frame, vig)
        return frame

    def _vignette(self, frame, s):
        if not hasattr(self, "_vg"):
            yy, xx = np.mgrid[0:H, 0:W]
            self._vg = np.clip(np.hypot((xx - 960) / 1100, (yy - 540) / 720) - 0.45, 0, 1) ** 1.5
        a = np.array(frame).astype(np.float32)
        a[..., :3] *= (1 - self._vg * s)[..., None]
        return Image.fromarray(a.astype(np.uint8), "RGBA")

    def impact_frame(self, frame, st, cam, invert):
        """白黒反転の決めの 1 枚：キャラは塗りつぶし、斬撃の光は線で残す"""
        bg = (236, 242, 255) if not invert else (6, 8, 20)
        ink = (8, 10, 28) if not invert else (236, 242, 255)
        out = Image.new("RGBA", (W, H), bg + (255,))
        lay = Image.new("RGBA", (W, H))
        im, (x, y) = self.draw_rumina(lay, st, cam, flat=True)
        place(lay, im, x, y)
        im, (x, y) = self.draw_konsei(lay, st, cam, 0, flat=True)
        place(lay, im, x, y)
        fx = Image.new("RGBA", (W, H))
        self.fx_sim.draw(fx, round(st * FPS), lambda p: to_screen(p, cam), 6.0 * cam[2])
        a = np.maximum(np.array(lay)[..., 3], (np.array(fx)[..., 3] > 60) * 255)
        sil = Image.new("RGBA", (W, H), ink + (255,))
        sil.putalpha(Image.fromarray(a.astype(np.uint8)))
        out.alpha_composite(sil)
        # 集中線
        d = ImageDraw.Draw(out)
        imp = to_screen(self.impact_point(), cam)
        r = np.random.default_rng(3 + invert)
        for _ in range(70):
            ang = r.uniform(0, 2 * math.pi)
            r0 = r.uniform(260, 520)
            x0, y0 = imp[0] + math.cos(ang) * r0, imp[1] + math.sin(ang) * r0
            x1, y1 = imp[0] + math.cos(ang) * 2200, imp[1] + math.sin(ang) * 2200
            d.line((x0, y0, x1, y1), fill=ink + (255,), width=int(r.integers(2, 7)))
        return out


# ------------------------------------------------------------------ 音
def make_audio(wav):
    import importlib.util
    sys.path.insert(0, os.path.join(V2, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(V2, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    out_of = out_of_st
    pan = lambda x: max(-1, min(1, (x - 1800) / 900))
    mix = engine.Mixer()
    # この幕だけの音：風（対峙）と衣擦れ
    mix.P["x.wind"] = dict(layers=[dict(src="night_wind", bus="move", gain=-6, sustain=True, release=0.8,
                                        fade_in=0.4, hp=150, pitch_var=0)])
    mix.P["x.cloth"] = dict(layers=[dict(src="cloth", bus="move", gain=-10, len=0.6, which=(2, 3))])
    mix.play("x.wind", 0.0, 0.2, 1.0, 1.6)
    mix.play("x.cloth", 0.25, pan(K_START), 0.8)
    mix.play("x.cloth", 0.6, pan(R_X), 0.6)
    # 踏み込み → 斬撃（障壁で受ける）
    mix.play("c.step", out_of(0.82), pan(K_START), 0.8)
    mix.play("k.circle.appear", out_of(0.95), pan(K_START), 0.6)
    mix.play("k.beam.charge", out_of(1.00), pan(K_START), 0.5, 0.45)
    mix.play("k.dash", out_of(1.30), pan(K_START), 1.2)
    mix.play("k.slash.heavy", out_of(1.40), pan(1800), 1.2)
    mix.play("k.slash.hit", OUT_IMP, pan(BX), 1.3)
    mix.play("k.guard", OUT_IMP, pan(BX), 1.4)                            # 重い金属音
    mix.play("r.guard", OUT_IMP + 0.01, pan(BX), 1.2)
    mix.play("k.wave.hit", OUT_IMP + 0.02, pan(BX), 1.0)
    mix.play("c.backstep", out_of(T_IMP + 0.1), pan(K3_FOOT), 0.8)        # 弾かれて滑る
    mix.play("c.backstep", out_of(T_IMP + 0.05), pan(R_X), 0.7)           # ルミナも押し下げられる
    mix.play("c.land", out_of(T_LAND), pan(R_X), 0.8)                     # しゃがんで踏みとどまる
    # 残心：余韻のある衝撃音
    mix.play("c.step", out_of(T_K4 + 0.02), pan(konsei_x_after()), 0.6)
    mix.play("x.wind", 2.7, 0.0, 0.8, 1.5)
    mix.play("r.laser.block", 2.62, pan(BX), 0.55)
    # 相手の反応：煙が晴れ、障壁が砕け、瞳が光る
    mix.play("r.appear", out_of(T_SMOKE + 0.2), pan(R_X), 0.7)
    mix.play("k.barrier.break", out_of(T_BREAK), pan(BX), 1.0)
    mix.play("r.laser.charge", out_of(T_EYES), pan(R_X), 1.0, 1.0)        # 魔力の充填
    mix.play("r.ult.charge", out_of(T_EYES + 0.1), pan(R_X), 0.8, 0.9)
    # 反撃の予兆：魔法陣
    mix.play("r.circle.appear", out_of(T_CIRC), pan(R_X), 1.3)
    for i in range(len(CIRCLES)):
        mix.play("r.circle.appear", out_of(T_CIRC + 0.12 + 0.16 * i), pan(circle_pos(i, T_CIRC)[0][0]), 0.6)
    mix.play("r.circle.spin", out_of(T_CIRC + 0.3), pan(R_X), 1.4, T_CUT - out_of(T_CIRC + 0.3))
    mix.play("r.circle.complete", out_of(T_CIRC + 1.0), pan(R_X), 1.0)
    # 魔法攻撃：紺星は迎撃の構え
    mix.play("c.step", out_of(T_GUARD + 0.02), pan(konsei_x_after()), 0.7)
    mix.play("k.beam.charge", out_of(T_GUARD + 0.1), pan(konsei_x_after()), 0.6, 0.8)
    mix.play("r.ult.riser", out_of(T_CHARGE), pan(R_X), 1.0)
    mix.play("r.ult.charge", out_of(T_TAME), pan(R_X), 1.2, out_of(T_FIRE[0]) - out_of(T_TAME))   # タメ
    mix.play("r.ult.fire", out_of(T_FIRE[0]), pan(R_X), 1.3)                                     # 発射の衝撃
    for i, tf in enumerate(T_FIRE):
        x = pan(circle_pos(i, tf)[0][0])
        mix.play("r.circle.fire", out_of(tf), x, 0.9)
        mix.play("r.laser.fire", out_of(tf) + 0.01, x, 1.0 + 0.1 * (i == 0))
    mix.play("r.laser.travel", out_of(T_FIRE[0]) + 0.05, 0.2, 1.2, T_CUT - out_of(T_FIRE[0]) - 0.05)
    # 次の衝突へ：踏み込み → ぶつかる直前で暗転、大きな衝突音
    mix.play("k.dash", out_of(T_DASH2) - 0.05, pan(konsei_x_after()), 1.3)
    mix.play("x.clash.beat", T_CUT + 0.03, 0.0, 1.5)
    mix.play("k.ult.fire", T_CUT + 0.03, 0.0, 1.2)
    mix.play("k.slash.hit", T_CUT + 0.04, 0.0, 1.2)
    mix.play("r.laser.impact", T_CUT + 0.05, 0.0, 1.2)
    return mix.render(wav, DUR)


# ------------------------------------------------------------------ 書き出し
def main():
    os.makedirs(OUT, exist_ok=True)
    sc = Scene()
    n_all = round(DUR * FPS)
    if "--frames" in sys.argv:
        want = [int(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]
        for n in range(max(want) + 1):          # 残像・エフェクトの状態をそろえるため先頭から進める
            if n in want:
                sc.frame(n).save(os.path.join(OUT, f"a_{n:04d}.png"))
            else:
                t = n / FPS
                st = st_of(t)
                cam = camera(t)
                tmp = Image.new("RGBA", (W, H))
                sc.fx_sim.draw(tmp, round(st * FPS), lambda p: to_screen(p, cam), 6.0)
                sc.fx_out.draw(tmp, n, lambda p: to_screen(p, cam), 6.0)
                if konsei_at(st)[0] == "K2":
                    sc.draw_konsei(tmp, st, cam, t)
        return
    silent = os.path.join(OUT, "act1_silent.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                           "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    sheet = []
    for n in range(n_all):
        fr = sc.frame(n)
        ff.stdin.write(fr.tobytes())
        if n % 30 == 0:
            sheet.append((n, fr.resize((384, 216), Image.LANCZOS)))
        if n % 30 == 0:
            print(f"{n}/{n_all}", flush=True)
    ff.stdin.close()
    ff.wait()
    wav = os.path.join(OUT, "act1.wav")
    make_audio(wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", os.path.join(OUT, "act1.mp4")], check=True)
    cols = 6
    rows = math.ceil(len(sheet) / cols)
    sh = Image.new("RGB", (cols * 384, rows * 236), (20, 20, 28))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(sheet):
        x, y = (i % cols) * 384, (i // cols) * 236
        sh.paste(im, (x, y))
        d.text((x + 4, y + 218), f"{n / FPS:.2f}s", fill=(220, 220, 220))
    sh.save(os.path.join(OUT, "act1_sheet.png"))
    print("done")


if __name__ == "__main__":
    main()
