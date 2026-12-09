# -*- coding: utf-8 -*-
"""白緋の技アニメ（5.5秒・60fps・横 1920×1080・効果音つき）を組み立てて書き出す。

  python3 anim.py   → out/ に MP4（60fps）・確認用 GIF・コマ送りシート

■ 動きの作り方
・キーポーズ（poses.py）を「時刻」に置き、その間を毎フレーム補間する（60fps で全フレーム絵が動く）。
・区間ごとに緩急（イージング）を付ける：溜めはゆっくり減速して止まり、斬撃は数フレームで加速して振り抜く。
・脚は 1 本ずつ扱う。地面に着いている足は位置で補間して IK で膝を解く（足が滑らない・膝が逆に曲がらない）。
  空中の脚は「太ももの角度＋膝の曲げ角」で補間する。前腕・扇も肘・手首の曲げ角で補間する。
・全フレームに関節の可動域チェックをかけ、外れたら止める。
・髪と尻尾は腰の動きに引っぱられるバネで動かす（遅れて流れ、行き過ぎて戻る）。
・扇が速く動いたフレームには、扇が通った面を緋色の帯で塗る（参考動画の「武器の軌跡」）。
・縮地・跳躍・回転など体ごと速く動いたフレームには、数フレーム前の絵を緋色のシルエットで重ねる（体の残像）。
・当たった瞬間は白い発光と光のにじみ、ヒットストップ（時間を止める）、画面の揺れ。
・カメラはキャラの少し前を見て追い、跳べば上へ、当たるたびに少し寄る。
・的はデッサン人形（mannequin.py）。同じ骨格・可動域で、のけぞり→くの字→打ち上げ→空中で回転→叩きつけ（柔らかくつぶれて跳ねる）。
・エフェクト（effects.py）：白い煙の衝撃波・火花・火の粉・小さな爆炎・床の土煙・舞の狐火の渦・決めの九尾焔。
  九尾焔の尾の先から火球を撃って倒れた人形のまわりを爆撃し、扇を閉じた瞬間にとどめの大爆発。床にはキャラとエフェクトが薄く映る。
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poses
import rig
import rig_fb
import rig_q
import stage
import vfx_layer
import speedfx
import effects
import mannequin
import sound
from poses import K, STAND, STAND_END, END_X, resolve, check, norm

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60
TOP = 60                    # カメラが上へ追う分の空の余白
GROUND = stage.GROUND + TOP  # 舞台（余白込み）での地面の y
ORIGIN_X = 214              # 構えの立ち位置（足元中央）の x。相手は左側に立つ
DURATION = 5.50


# ------------------------------------------------------------------ イージング
def ease(kind, u):
    if kind == "lin":
        return u
    if kind == "in":        # 加速して当たる（振り抜き）
        return u ** 3
    if kind == "in2":
        return u * u
    if kind == "out":       # 減速して止まる（溜め・余韻）
        return 1 - (1 - u) ** 3
    if kind == "out2":
        return 1 - (1 - u) ** 2
    return u * u * (3 - 2 * u)   # io


# ------------------------------------------------------------------ 補間
def lerp(a, b, t, legs=(poses.THIGH, poses.SHIN)):
    """横向きポーズの中割り。脚は1本ずつ：両方で足が地面なら足の位置を補間、そうでなければ角度で補間。
    legs：(太もも, すね) の長さ（キャラごとに違う）"""
    ra, rb = resolve(a, *legs), resolve(b, *legs)
    out = dict(b if t >= 0.5 else a)
    for k in ("fan", "face"):
        out[k] = (b if t >= 0.5 else a).get(k, out.get(k))
    out["hip"] = tuple(x + (y - x) * t for x, y in zip(a["hip"], b["hip"]))
    for side in "fb":
        fk = side + "_foot"
        out.pop(fk, None)
        out.pop(side + "_thigh", None)
        out.pop(side + "_shin", None)
        if fk in a and fk in b:
            out[fk] = tuple(x + (y - x) * t for x, y in zip(a[fk], b[fk]))
        else:
            th_a, th_b = ra[side + "_thigh"], rb[side + "_thigh"]
            th = th_a + norm(th_b - th_a) * t
            kn_a, kn_b = norm(th_a - ra[side + "_shin"]), norm(th_b - rb[side + "_shin"])
            out[side + "_thigh"], out[side + "_shin"] = th, th - (kn_a + (kn_b - kn_a) * t)
        # 腕：上腕は角度、前腕は肘の曲げ角で補間
        up_a, up_b = a[side + "_up"], b[side + "_up"]
        up = up_a + norm(up_b - up_a) * t
        el_a, el_b = norm(a[side + "_low"] - up_a), norm(b[side + "_low"] - up_b)
        out[side + "_up"], out[side + "_low"] = up, up + el_a + (el_b - el_a) * t
    wr_a = norm(a.get("fan_ang", 90) - a["f_low"])
    wr_b = norm(b.get("fan_ang", 90) - b["f_low"])
    out["fan_ang"] = out["f_low"] + wr_a + (wr_b - wr_a) * t
    for k in ("lean", "tail", "hair", "fan_spread", "cape", "head_tilt"):
        d = 130 if k == "fan_spread" else 0
        va, vb = a.get(k, d), b.get(k, d)
        out[k] = va + (vb - va) * t
    out.pop("air", None)
    return out


def P(name, **over):
    p = dict(K[name][1])
    p.update(over)
    return p


# ------------------------------------------------------------------ タイムライン
class Key:
    """時刻 t のキー。view: s / s_flip / q / back / front。ease は「この前のキーからここまで」の緩急。
    hit: 当たり（発光フレーム数, ヒットストップのフレーム数, 揺れの強さ）"""

    def __init__(self, t, view, pose=None, ease="io", hit=None, label="", hip=None):
        self.t, self.view, self.pose, self.ease = t, view, pose or {}, ease
        self.hit, self.label = hit, label
        self.hip = hip      # q/back/front の置き場所（世界座標の腰。None なら原点）


def keys():
    k = []
    add = lambda *a, **kw: k.append(Key(*a, **kw))
    # 1 構え：呼吸
    add(0.00, "q", dict(fan="closed"), label="構え")
    # 2 踏み込み：横を向き、減速しながら沈んで担ぐ → 一瞬止める
    add(0.60, "s", lerp(STAND, P("踏み込み"), 0.35), label="踏み込み")
    add(0.78, "s", P("踏み込み", hip=(3.5, -20.5), lean=-9), ease="out")   # 行き過ぎ（深く沈む）
    add(0.86, "s", P("踏み込み"), ease="io")
    # 3 一閃：4フレームで振り抜く
    add(0.93, "s", P("一閃"), ease="in", hit=(2, 3, 1), label="一閃")
    add(1.08, "s", P("一閃・抜け"), ease="out")
    # 4 二閃
    add(1.20, "s", P("二閃・振り上げ"), ease="io", label="二閃")
    add(1.27, "s", P("二閃"), ease="in", hit=(2, 3, 1))
    add(1.40, "s", P("二閃", hip=(-6, -18.5), lean=22), ease="out")
    # 5 三閃：沈んだ所から伸び上がって斬り上げ
    add(1.50, "s", P("三閃"), ease="in", hit=(2, 3, 1), label="三閃")
    add(1.68, "s", P("三閃", lean=-11, f_up=232, f_low=246, fan_ang=250), ease="out")
    # 6 舞：深く沈む → 前の膝から跳ぶ → 空中で1回転 → 扇を全開
    add(1.86, "s", P("舞・溜め"), ease="out2", label="舞")
    add(1.94, "s", P("舞・溜め", hip=(-8, -16)), ease="io")
    add(2.00, "s", P("離陸1"), ease="in2")
    add(2.08, "s", P("離陸2"), ease="out2")
    add(2.16, "back", hip=(-13.5, -40))
    add(2.23, "s_flip", P("舞・回転"))
    add(2.30, "front", hip=(-14, -48))
    add(2.37, "s", P("舞", hip=(-14, -49)), ease="out")
    add(2.70, "s", P("舞", hip=(-14.5, -51), tail=6, hair=6), ease="io")    # 浮遊（超能力で少し滞空）
    # 7 決め：体ごと振り下ろす。大きいヒットストップ
    add(2.80, "s", P("決め"), ease="in", hit=(3, 10, 2), label="決め")
    add(2.96, "s", P("決め", hip=(-16.5, -38), lean=27), ease="out2")
    # 8 着地：前足から着き、後ろ足が遅れて着いて沈む
    add(3.10, "s", P("接地"), ease="in2", hit=(0, 2, 2), label="着地")
    add(3.18, "s", P("着地"), ease="out")
    add(3.26, "s", P("着地", hip=(-16, -14.8)), ease="out")
    add(3.55, "s", lerp(P("着地"), STAND_END, 0.3), ease="io")
    # 9 残心：立ち上がって斜め前へ、扇をパチンと閉じる
    add(3.80, "s", lerp(P("着地"), STAND_END, 0.85), ease="io", label="残心")
    add(3.88, "q", dict(fan="closed", face="closed"), hip=(END_X, 0))
    add(DURATION, "q", dict(fan="closed", face="closed"), hip=(END_X, 0))
    # 縮地：踏み込みの溜めから一閃までの 4 フレームで、体ごと DASH ドット相手へ詰める（超能力の踏み込み）
    for key in k:
        if key.t >= 0.93 - 1e-9:
            key.pose = shift(key.pose, DASH)
            if key.hip is not None:
                key.hip = (key.hip[0] + DASH, key.hip[1])
    return k


DASH = -18


def shift(p, dx):
    p = dict(p)
    for k in ("hip", "f_foot", "b_foot"):
        if k in p:
            p[k] = (p[k][0] + dx, p[k][1])
    return p


def sample(ks, t):
    """時刻 t の (view, pose, 置き場所)"""
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    b = ks[i + 1] if i + 1 < len(ks) else None
    if a.view == "s" and b is not None and b.view == "s":
        u = (t - a.t) / (b.t - a.t)
        return "s", lerp(a.pose, b.pose, ease(b.ease, u)), None
    if a.view == "q":
        # 呼吸：0.6秒周期で上半身が1ドット上下
        p = dict(a.pose)
        p["bob"] = 1 if math.sin((t - a.t) / 0.6 * 2 * math.pi) > 0.3 else 0
        return "q", p, a.hip or (0, 0)
    return a.view, a.pose, a.hip or (0, 0)


# ------------------------------------------------------------------ 描画
def fan_points(p):
    """前の手首と扇の先（世界座標）。扇の軌跡の帯と、速さの判定に使う"""
    lean = p.get("lean", 0)
    hx, hy = p["hip"]
    up = math.radians(-90 - lean)
    sx = hx + math.cos(up) * 11.5 - math.cos(up + math.pi / 2) * 0.5
    sy = hy + math.sin(up) * 11.5 - math.sin(up + math.pi / 2) * 0.5
    ex, ey = sx + math.cos(math.radians(p["f_up"])) * 6.5, sy + math.sin(math.radians(p["f_up"])) * 6.5
    wx, wy = ex + math.cos(math.radians(p["f_low"])) * 7.6, ey + math.sin(math.radians(p["f_low"])) * 7.6
    a = math.radians(p.get("fan_ang", 90))
    r = 10.5 if p.get("fan") == "open" else 7
    return (wx + math.cos(a) * 2.5, wy + math.sin(a) * 2.5), (wx + math.cos(a) * r, wy + math.sin(a) * r)


def shoulder_of(p):
    """前の肩（世界座標）"""
    lean = p.get("lean", 0)
    hx, hy = p["hip"]
    up = math.radians(-90 - lean)
    return (hx + math.cos(up) * 11.5 - math.cos(up + math.pi / 2) * 0.5,
            hy + math.sin(up) * 11.5 - math.sin(up + math.pi / 2) * 0.5)


# 斬撃エフェクト（vfx/slash.html）を重ねる当たり：(打点の秒, 斬り上げか, 大きさ)
SLASH_HITS = [(0.93, False, 1.0), (1.27, False, 1.0), (1.50, True, 1.0), (2.80, False, 1.35)]


def make_slashes(ks, ox, oy, shift_t=0.0, hits=SLASH_HITS):
    """タイムライン ks の当たりの時刻から、斬撃を登録する。ox, oy：世界の原点の舞台座標"""
    sl = vfx_layer.Slashes()
    for t, up, size in hits:
        t += shift_t
        _, p, _ = sample(ks, t)
        r = resolve(p)
        sh = shoulder_of(r)
        _, tip = fan_points(r)
        sl.add(round(t * FPS), -1, up, (ox + sh[0], oy + sh[1]), (ox + tip[0], oy + tip[1]), size)
    return sl


def draw_cel(view, pose, hip):
    """(画像, 世界原点が画像内のどこか, 解いたポーズ)"""
    if view in ("s", "s_flip"):
        r = resolve(pose)
        bad = check(r)
        if bad:
            raise ValueError(f"関節の可動域外 {bad}")
        # 描くときは腰が画像の中央に来るよう、x を腰基準に直す（大きく移動しても絵が切れない）
        dx = round(r["hip"][0])
        im = rig.draw(shift(r, -dx))
        if view == "s":
            return im, (rig.OX - dx, rig.OY), r
        hx = r["hip"][0] - dx   # 腰を軸に左右反転（回転の途中で背中を相手に向けたコマ）
        return im.transpose(Image.FLIP_LEFT_RIGHT), (rig.W - 1 - rig.OX - 2 * hx - dx, rig.OY), None
    hx, hy = hip
    if view == "q":
        return rig_q.draw(pose), (rig.OX - hx, rig.OY - hy), None
    # 正面・背面は腰が y=-24.5 の立ち姿なので、腰の位置に合わせてずらす
    im = rig_fb.front() if view == "front" else rig_fb.back()
    return im, (rig.OX - hx, rig.OY - (hy + 24.5)), None


class Spring:
    def __init__(self, k, c, x=0.0):
        self.k, self.c, self.x, self.v = k, c, x, 0.0

    def step(self, target):
        self.v += (target - self.x) * self.k
        self.v *= 1 - self.c
        self.x += self.v
        return self.x


GHOST = [(255, 150, 130, 170), (250, 96, 96, 115), (230, 52, 72, 70)]   # 体の残像：新しい → 古い
SHAKE = [(2, -1), (-2, 1), (1, 1), (-1, -1), (1, 0), (-1, 0)]
TRAIL_LEN = 7      # 扇の軌跡：何フレーム前まで帯にするか
TRAIL_FAST = 1.6   # 扇の先がこれ以上（ドット/フレーム）動いているときだけ帯を出す
BODY_FAST = 2.0    # 腰がこれ以上（ドット/フレーム）動いたら（縮地・跳躍）体の残像
OUT_W, OUT_H = 1920, 1080
BASE_ZOOM = 1.45   # 参考動画と同じくらい（キャラが画面の高さの4割強）まで寄せる


def silhouette(im, rgba):
    a = np.array(im)
    m = a[..., 3] > 0
    out = np.zeros_like(a)
    out[m] = rgba
    return Image.fromarray(out, "RGBA")


def draw_trail(layer, pts, vis=1.0):
    """扇の軌跡：手首側と先端側の道筋の間を塗る（扇が通った面＝三日月形の帯）。古いほど細く薄い"""
    d = ImageDraw.Draw(layer)
    n = len(pts)
    for i in range(n - 1):
        (w0, t0), (w1, t1) = pts[i], pts[i + 1]
        age = (n - 2 - i) / max(1, n - 2)          # 0=最新, 1=最古
        # 根元側を少し先端へ寄せて、古いほど細い帯にする
        k = 0.05 + 0.55 * age
        iw0 = (w0[0] + (t0[0] - w0[0]) * k, w0[1] + (t0[1] - w0[1]) * k)
        iw1 = (w1[0] + (t1[0] - w1[0]) * min(1, k + 0.1), w1[1] + (t1[1] - w1[1]) * min(1, k + 0.1))
        a = int((225 * (1 - age) + 50) * vis)
        d.polygon([iw0, t0, t1, iw1], fill=(150, 26, 58, a))
        # 先端側の明るい芯
        c0 = (t0[0] + (iw0[0] - t0[0]) * 0.35, t0[1] + (iw0[1] - t0[1]) * 0.35)
        c1 = (t1[0] + (iw1[0] - t1[0]) * 0.35, t1[1] + (iw1[1] - t1[1]) * 0.35)
        d.polygon([c0, t0, t1, c1], fill=(236, 60, 84, a))
        if age < 0.35:
            d.line([t0, t1], fill=(255, 196, 200, a), width=1)


def bloom(size, cx, cy, r, strength):
    """当たりの光：白〜ピンクのぼんやりした円（ドットではなくなめらかに）"""
    W, H = size
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy) / r
    a = np.clip(1 - d, 0, 1) ** 1.6 * strength
    core = np.clip(1 - d * 2.2, 0, 1)
    rgb = np.stack([np.full_like(a, 255), 236 + 19 * core, 244 + 11 * core], -1)
    out = np.dstack([rgb, a * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ------------------------------------------------------------------ 的（デッサン人形）
class MKey:
    """人形のキー。pose は人形自身の向き（前 = -x）で書き、置くときに左右反転して右向きにする。
    pos：世界での原点（足元）の位置。y をマイナスにすると浮く。rot：腰を軸にした回転（度・反時計回り＝後ろへ倒れる）
    squash：柔らかい体のつぶれ（+ で上下につぶれる）"""

    def __init__(self, t, pose, pos=(0, 0), rot=0.0, squash=0.0, ease="io"):
        self.t, self.pose, self.pos, self.rot, self.squash, self.ease = t, pose, pos, rot, squash, ease


MX = -57          # 人形の立ち位置（白緋の一閃の扇の先が胸に届く距離）
GY = poses.ANKLE_Y
M_STAND = dict(lean=4, hip=(0.5, -23.6), f_foot=(-4, GY), b_foot=(4, GY),
               f_up=125, f_low=172, b_up=112, b_low=160, head_tilt=0)


def M(**over):
    p = dict(M_STAND)
    p.update(over)
    return p


def mkeys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, M(), (MX, 0))
    add(0.50, M(lean=6, hip=(0.5, -23.3)), (MX, 0))
    add(0.93, M(), (MX, 0))                                                   # 一閃が胸に当たる
    # のけぞって後ろへ滑る。腕は慣性で前に残り、頭は後ろへ振られる
    add(1.02, M(lean=-20, hip=(2.5, -23), f_up=150, f_low=196, b_up=140, b_low=182, head_tilt=-18),
        (MX - 5, 0), ease="out")
    add(1.12, M(lean=8, hip=(0, -23), f_up=80, f_low=96, b_up=75, b_low=90, head_tilt=4), (MX - 5, 0))
    # 前へよろける（二閃を背中に受ける）
    add(1.22, M(lean=22, hip=(-1.5, -22), f_foot=(-7, GY), f_up=96, f_low=110, b_up=90, b_low=104, head_tilt=10),
        (MX - 5, 0))
    add(1.27, M(lean=24, hip=(-1.5, -21.8), f_foot=(-7, GY), f_up=96, f_low=110, b_up=90, b_low=104, head_tilt=12),
        (MX - 5, 0))
    # くの字に折れて膝が落ちる。腕はだらりと下がる
    add(1.36, M(lean=55, hip=(1, -17.5), f_foot=(-5.5, GY), f_up=92, f_low=100, b_up=88, b_low=96, head_tilt=30),
        (MX - 5, 0), squash=0.06, ease="out")
    add(1.46, M(lean=57, hip=(1.2, -17.3), f_foot=(-5.5, GY), f_up=92, f_low=98, b_up=86, b_low=94, head_tilt=40),
        (MX - 5, 0))
    add(1.50, M(lean=57, hip=(1.2, -17.3), f_foot=(-5.5, GY), f_up=92, f_low=98, b_up=86, b_low=94, head_tilt=34),
        (MX - 5, 0))                                                          # 三閃があごを斬り上げる
    # 打ち上げ：反り返って浮き、後ろへ回り始める
    air = dict(lean=-28, hip=(0, -24.5), f_thigh=100, f_shin=86, b_thigh=88, b_shin=76,
               f_up=248, f_low=262, b_up=228, b_low=246, head_tilt=-26)
    add(1.60, air, (MX - 3, -16), rot=25, ease="out2")
    add(1.92, dict(air, lean=-8, f_thigh=140, f_shin=100, b_thigh=72, b_shin=44,
                   f_up=200, f_low=232, b_up=130, b_low=160, head_tilt=-10), (MX - 4, -44), rot=130, ease="out")
    # 超能力で吊られたまま、ゆっくり回る
    float_ = dict(air, lean=10, f_thigh=112, f_shin=74, b_thigh=72, b_shin=52,
                  f_up=160, f_low=190, b_up=60, b_low=82, head_tilt=8)
    add(2.40, float_, (MX - 2, -40), rot=205)
    add(2.78, dict(float_, lean=20), (MX, -6), rot=262, ease="in2")         # 白緋の真下へ落ちてくる
    add(2.80, dict(float_, lean=20), (MX, -5), rot=264)                      # 決め
    # 地面に叩きつけられて柔らかくつぶれ、一度跳ねて横たわる
    lie = dict(air, lean=2, f_thigh=96, f_shin=92, b_thigh=86, b_shin=84,
               f_up=200, f_low=214, b_up=150, b_low=170, head_tilt=0)
    add(2.87, lie, (MX - 4, 21), rot=270, squash=0.32, ease="in2")
    add(2.96, dict(lie, f_thigh=130, f_shin=100, f_up=230, f_low=250, b_up=120, b_low=150),
        (MX - 8, 12), rot=284, squash=-0.12, ease="out2")
    add(3.04, lie, (MX - 11, 21), rot=271, squash=0.14, ease="in2")
    add(3.16, dict(lie, f_up=185, f_low=200, b_up=165, b_low=180), (MX - 12.5, 21), rot=270, ease="out")
    rest = dict(lie, f_up=185, f_low=200, b_up=165, b_low=180)
    add(FINAL_T, rest, (MX - 12.5, 21), rot=270)
    # とどめの大爆発で吹き飛ばされ、宙で返って反対向きに落ちる
    add(FINAL_T + 0.22, dict(lie, f_thigh=140, f_shin=96, b_thigh=70, b_shin=50, f_up=240, f_low=262, b_up=120, b_low=150),
        (MX - 17, -16), rot=350, squash=-0.1, ease="out2")
    add(FINAL_T + 0.44, rest, (MX - 20, 21), rot=450, squash=0.3, ease="in2")
    add(FINAL_T + 0.54, dict(rest, f_up=210, f_low=230), (MX - 21, 16), rot=455, squash=-0.08, ease="out2")
    add(FINAL_T + 0.64, rest, (MX - 21.5, 21), rot=450, squash=0.12, ease="in2")
    add(FINAL_T + 0.80, rest, (MX - 21.5, 21), rot=450, ease="out")
    add(DURATION, rest, (MX - 21.5, 21), rot=450)
    return k


FINAL_T = 3.88    # とどめの大爆発（白緋が扇をパチンと閉じる瞬間）
M_SLAMS = [(2.87, 1.4), (3.04, 0.7), (FINAL_T + 0.44, 1.0), (FINAL_T + 0.64, 0.5)]   # 人形が地面に当たる時刻と強さ
# 九尾焔の爆撃：(撃つ時刻, 尾の番号, 人形の腰からの横のずれ)。外側の尾から内側へ交互に撃つ
BOMBS = [(3.06 + 0.07 * n, i, off) for n, (i, off) in
         enumerate([(0, -16), (8, 12), (1, -7), (7, 18), (2, -20), (6, 5), (3, -11), (5, 14), (4, -1)])]


def msample(ks, t):
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    if i + 1 >= len(ks):
        return a.pose, a.pos, a.rot, a.squash
    b = ks[i + 1]
    u = ease(b.ease, (t - a.t) / (b.t - a.t))
    mix = lambda x, y: x + (y - x) * u
    return (lerp(a.pose, b.pose, u), (mix(a.pos[0], b.pos[0]), mix(a.pos[1], b.pos[1])),
            mix(a.rot, b.rot), mix(a.squash, b.squash))


def draw_mannequin(pose, pos, rot, sq_x, sq_y, flash=False):
    """(画像, 左上の舞台座標, 腰の舞台座標)"""
    r = resolve(pose)
    bad = check(r, lean_max=mannequin.LEAN_MAX, lean_min=-35)
    if bad:
        raise ValueError(f"人形の関節の可動域外 {bad}")
    im = mannequin.draw(r).transpose(Image.FLIP_LEFT_RIGHT)
    W, OXm, OYm = mannequin.W, mannequin.OX, mannequin.OY
    hx, hy = r["hip"]
    piv = (W - 1 - (OXm + hx), OYm + hy)                  # 反転後の腰の位置（画像内）
    if rot:
        im = im.rotate(rot, resample=Image.NEAREST, center=piv)
    if sq_x != 1 or sq_y != 1:
        nw, nh = max(1, round(im.width * sq_x)), max(1, round(im.height * sq_y))
        im = im.resize((nw, nh), Image.NEAREST)
        piv = (piv[0] * sq_x, piv[1] * sq_y)
    if flash:
        im = silhouette(im, (255, 252, 244, 255))
    # 世界での腰の位置：原点 pos から、反転した腰（-hx, hy）
    wx, wy = pos[0] - hx, pos[1] + hy
    sx, sy = ORIGIN_X + wx, GROUND + wy
    return im, (sx - piv[0], sy - piv[1]), (sx, sy)


# 床のエフェクトを出す時刻（動きの時計）：(秒, どちらの足, 煙の向き, 大きさ)
DUST_EVENTS = [
    (0.87, "b", +1, 1.1),    # 縮地の蹴り出し：後ろへ蹴り上げる
    (0.93, "f", -1, 0.8),    # 縮地の着き：前へ滑る
    (2.00, "b", 0, 1.0),     # 踏み切り
    (3.10, "f", 0, 1.5),     # 着地（前足）
    (3.18, "b", +1, 0.9),    # 後ろ足が遅れて着く
]
SWIRL_AT = (2.00, 0.82)
# 時刻（動きの時計）で鳴らす効果音：(秒, 種類, 大きさ)
SFX_AT = [(0.86, "dash", 1.0), (2.14, "spin", 1.0), (3.875, "snap", 1.0)]      # 舞の狐火：出す時刻と続ける長さ（秒）


def foot_pos(ks, t, side):
    view, pose, hip = sample(ks, t)
    r = resolve(pose)
    hx, hy = r["hip"]
    th, sh = r[side + "_thigh"], r[side + "_shin"]
    jx = hx + (poses.HIP_F if side == "f" else poses.HIP_B)[0]
    kx = jx + math.cos(math.radians(th)) * poses.THIGH
    return kx + math.cos(math.radians(sh)) * poses.SHIN


def build_frames():
    ks = keys()
    slashes = make_slashes(ks, ORIGIN_X, GROUND)
    bursts = vfx_layer.Bursts()
    sp_s = speedfx.Speed((255, 120, 110), seed=3)          # 白緋（残像は緋に寄せる）
    sp_m = speedfx.Speed((232, 214, 194), seed=7, smear_speed=3.5)   # 人形
    prev_mh = None
    impact_now = None
    fx = None
    dust_at = {round(t * FPS): (side, d, size, t) for t, side, d, size in DUST_EVENTS}
    hits = {round(k.t * FPS): k.hit for k in ks if k.hit}
    hair, tail = Spring(0.10, 0.18), Spring(0.06, 0.12)
    zoom = Spring(0.12, 0.30, BASE_ZOOM)
    bg = stage.background(TOP)
    SW, SH = bg.size
    fx = effects.FX(SW, SH, GROUND)
    mks = mkeys()
    slam_at = {round(t * FPS): a for t, a in M_SLAMS}
    m_pulse = 0.0             # 当たったときの柔らかいつぶれ（横から押されて縮む）
    m_jolt = 0.0              # 爆風で跳ね上がる量
    log = []                  # 効果音を置く出来事：(出力フレーム, 種類, 舞台の x, 大きさ)
    last_swing = -99
    sfx_at = {round(t * FPS): (kind, size) for t, kind, size in SFX_AT}
    tails = None
    bombs = {round(t * FPS): (i, off) for t, i, off in BOMBS}
    final_done = False
    m_flash = 0
    rng = np.random.default_rng(11)
    screen = None             # 画面全体の色（決め・とどめ）：(残り, 全体, 色)
    frames, info = [], []
    hist = []                 # 過去のフレーム（キャラ画像, 位置, 腰の速さ, 向き）
    trail = []                # 扇の (手首, 先端) の舞台座標
    trail_vis = 0.0
    prev_hip = None
    shake_left = flash_left = shake_amp = sh_i = 0
    glow = None               # (x, y, 残りフレーム, 全フレーム, 大きさ)
    camx, camy = float(ORIGIN_X - 34), float(GROUND - 52)
    f_src = 0                 # 動きの時計（ヒットストップ中は進めない）
    stop_left = 0
    for f in range(int(round(DURATION * FPS))):
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            fl, stop, amp = new_hit
            flash_left, stop_left, shake_left, shake_amp = fl, stop, max(stop + 4, 8), amp
        stopped = stop_left > 0
        t = f_src / FPS
        view, pose, hip = sample(ks, t)
        pose = dict(pose)
        # 腰の位置（世界座標）。正面・背面は hip がそのまま腰、斜め前（構え・残心）は足元なので腰は 24.5 上
        cur_hip = pose["hip"] if view in ("s", "s_flip") else (hip if view in ("back", "front") else (hip[0], hip[1] - 24.5))
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = cur_hip[0] - prev_hip[0], cur_hip[1] - prev_hip[1]
        prev_hip = cur_hip
        # 髪と尻尾：腰の速さに引っぱられるバネ（左へ速く動く → 後ろへ流れる）。停止中は止める
        if not stopped:
            hair.step(max(-4, min(8, -vx * 3.0 + abs(vy) * 1.2)))
            tail.step(max(-5, min(8, -vx * 3.5 + vy * 1.5)))
        pose["hair"] = pose.get("hair", 0) * 0.5 + hair.x
        pose["tail"] = pose.get("tail", 0) * 0.5 + tail.x
        im, (ox, oy), r = draw_cel(view, pose, hip)
        x, y = ORIGIN_X - ox, GROUND - oy
        mp, mpos, mrot, msq = msample(mks, t)
        sx_, sy_ = (1 - m_pulse) * (1 + msq * 0.6), (1 + m_pulse * 0.5) * (1 - msq)
        m_im, m_xy, m_hip = draw_mannequin(mp, (mpos[0], mpos[1] - m_jolt), mrot, sx_, sy_, m_flash > 0)
        if not stopped:
            m_pulse *= 0.72
            m_jolt *= 0.7
        m_flash = max(0, m_flash - 1)
        body_speed = math.hypot(vx, vy)
        if hist and hist[-1][3] != view:
            # 空中の回転は速い扱い。構え↔横向きの振り向きは残像を出さない
            body_speed = 0.0 if "q" in (view, hist[-1][3]) else max(body_speed, 3)
        if stopped and hist:
            body_speed = hist[-1][2]
        hist.append((im, (x, y), body_speed, view))

        # 扇の軌跡
        if r is not None:
            w, tp = fan_points(r)
            pt = ((ORIGIN_X + w[0], GROUND + w[1]), (ORIGIN_X + tp[0], GROUND + tp[1]))
            if not trail or trail[-1] != pt:
                trail.append(pt)
        elif r is None:
            trail.clear()
        trail = trail[-TRAIL_LEN:]
        tip_speed = 0.0
        if len(trail) >= 2:
            (_, a1), (_, a0) = trail[-1], trail[-2]
            tip_speed = math.hypot(a1[0] - a0[0], a1[1] - a0[1])

        if new_hit and new_hit[0] > 0:
            m_flash, m_pulse = new_hit[0] + 1, (0.30 if new_hit[1] >= 8 else 0.2)
        if new_hit and trail and new_hit[0] > 0:
            tx, ty = trail[-1][1]
            big = new_hit[1] >= 8
            glow = (tx, ty, 9 if big else 6, 9 if big else 6, 46 if big else 30)
            zoom.v += 0.05 if big else 0.03
            # 打った向き：扇の先が最後に動いた向き
            (_, p1), (_, p0) = trail[-1], trail[-2] if len(trail) >= 2 else trail[-1]
            d = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) if p1 != p0 else math.pi
            hit_at = (tx + math.cos(d) * 4, ty + math.sin(d) * 4)
            log.append((f, "big" if big else "hit", hit_at[0], 1.0))
            bursts.add(f_src, hit_at, d, 1.6 if big else 1.0)
            impact_now = (hit_at, d)
            if big:
                fx.add(effects.Shockwave(*hit_at, d, 1.7, rng))
            for k in range(10 if big else 4):
                a = d + rng.uniform(-1.2, 1.2)
                fx.add(effects.Ember(*hit_at, math.cos(a) * rng.uniform(0.5, 2), math.sin(a) * rng.uniform(0.5, 1.5) - 0.6,
                                     int(rng.uniform(18, 34)), rng.uniform(0.8, 1.3), k))
            if big:
                fx.add(effects.Kyubi(*hit_at, [q[1] for q in trail]))
                tails = fx.add(effects.KyubiTails(18, life=104))
                log.append((f + 6, "kyubi", hit_at[0] + 20, 1.0))
                screen = (16, 16, (240, 64, 56))     # 最初の 2F は白、残り 14F で緋色が引く
        # 床の土煙（動きの時計がその時刻を通ったとき）
        if not stopped and f_src in dust_at:
            side, ddir, size, te = dust_at.pop(f_src)
            fx.add(effects.Dust(ORIGIN_X + foot_pos(ks, te, side), GROUND - 1, ddir, size, rng))
            log.append((f, "step", ORIGIN_X + foot_pos(ks, te, side), size))
        # 九尾焔の爆撃：尾の先から火球を撃ち、倒れた人形のまわりに降らせる
        if not stopped and tails is not None and f_src in bombs:
            i, off = bombs.pop(f_src)
            tip = tails.fire(i)
            if tip:
                nf = int(rng.uniform(9, 13))
                fx.add(effects.Meteor(*tip, m_hip[0] + off, GROUND - 3, frames=nf,
                                      arc=rng.uniform(14, 26), size=rng.uniform(0.75, 1.05), ground=GROUND, rng=rng))
                log.append((f, "launch", tip[0], nf / FPS))
        # とどめ：扇を閉じた瞬間に大爆発
        if not stopped and not final_done and t >= FINAL_T - 1e-9:
            final_done = True
            fx.add(effects.Explosion(m_hip[0], GROUND - 16, 2.8, rng, GROUND))
            fx.add(effects.Explosion(m_hip[0] - 18, GROUND - 8, 1.3, rng, GROUND))
            fx.add(effects.Explosion(m_hip[0] + 15, GROUND - 9, 1.5, rng, GROUND))
            screen = (22, 22, (255, 160, 70))
            log.append((f, "final", m_hip[0], 1.0))
            shake_left, shake_amp = 22, 3
            glow = (m_hip[0], GROUND - 12, 12, 12, 80)
        # 爆発の出来事：揺れ・人形が跳ねる
        for kind, size, (ex, ey) in fx.events:
            if kind == "boom":
                log.append((f, "boom", ex, size))
                shake_left, shake_amp = max(shake_left, int(5 + 4 * size)), max(shake_amp if shake_left else 0, 1)
                if abs(ex - m_hip[0]) < 26:
                    m_pulse = max(m_pulse, 0.12 * size)
                    m_jolt = max(m_jolt, 3.5 * size)
        fx.events.clear()
        # 人形が地面に当たる：土煙と揺れ
        if not stopped and f_src in slam_at:
            amp = slam_at.pop(f_src)
            log.append((f, "slam", m_hip[0], amp))
            fx.add(effects.Dust(m_hip[0], GROUND - 1, 0, amp * 1.3, rng))
            shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
        if not stopped and f_src in sfx_at:
            kind, size = sfx_at.pop(f_src)
            log.append((f, kind, ORIGIN_X + cur_hip[0], size))
        # 舞の狐火の渦
        if not stopped and abs(t - SWIRL_AT[0]) < 0.5 / FPS:
            fx.add(effects.FoxSwirl(5, int(SWIRL_AT[1] * FPS)))
            log.append((f, "swirl", fx.center[0], 1.0))
        fx.center = (ORIGIN_X + cur_hip[0], GROUND + cur_hip[1] - 6)
        # 速く振っている間は扇の先から火の粉
        if not stopped and trail_vis >= 1.0 and trail and f % 2 == 0:
            ex, ey = trail[-1][1]
            fx.add(effects.Ember(ex, ey, rng.uniform(-0.4, 0.4), rng.uniform(-0.8, -0.2), int(rng.uniform(14, 24)),
                                 rng.uniform(0.6, 1.0), f))
        fx.update()
        fx_back, fx_front = fx.render()

        st = Image.new("RGBA", bg.size)       # キャラとエフェクトの層（あとで床に映す）
        st.alpha_composite(fx_back)
        # ---- 高速表現（speedfx）：残像・ブラー・スメア。人形 → 白緋の順に重ねる
        mh = (m_hip[0], m_hip[1])
        mv = (0.0, 0.0) if (prev_mh is None or stopped) else (mh[0] - prev_mh[0], mh[1] - prev_mh[1])
        prev_mh = mh
        sp_m.feed(m_im, m_xy, mv, 0.0, stopped)
        mb, mbody = sp_m.layers(st.size)
        for L_ in mb:
            st.alpha_composite(L_)
        st.alpha_composite(mbody)
        sp_s.feed(im, (x, y), (vx, vy), 0.0 if stopped else tip_speed, stopped)
        subs = None
        if view == "s" and sp_s.wants_smear():
            subs = []
            for j in (3, 2, 1):                      # 直前のフレームから今までの途中の姿（多重の手足）
                _, sp_, sh_ = sample(ks, max(0.0, t - j / (4 * FPS)))
                sp_ = dict(sp_)
                sp_["hair"], sp_["tail"] = pose["hair"], pose["tail"]
                if view == "s" and "hip" in sp_:
                    sim, (sox, soy), _ = draw_cel("s", sp_, sh_)
                    subs.append((sim, (ORIGIN_X - sox, GROUND - soy)))
        sb, sbody = sp_s.layers(st.size, subs)
        for L_ in sb:
            st.alpha_composite(L_)
        # 扇の軌跡の帯（キャラの後ろ）
        # 速いあいだは濃く、遅くなったら数フレームで消える。ヒットストップ中は止めたまま残す
        if stopped:
            pass
        elif tip_speed > TRAIL_FAST:
            if trail_vis < 1.0 and f - last_swing > 12 and trail:
                log.append((f, "swing", trail[-1][1][0], 1.0))      # 扇の風切り
                last_swing = f
            trail_vis = 1.0
        else:
            trail_vis *= 0.6
        recent_fast = trail_vis > 0.08
        # 扇の軌跡は SVG の斬撃（vfx_layer）が描く
        st.alpha_composite(sbody)
        st.alpha_composite(fx_front)
        st = compose_stage(bg, st)
        if impact_now is not None:
            # インパクトフレーム（当たった最初の 1 フレームだけ）：暗い一色の背景、受けた側は白く大きく変形
            st = speedfx.impact_frame(st.size, (im, (x, y)), (m_im, m_xy), impact_now[0], impact_now[1])

        # カメラ：キャラの少し前（相手側）を見る。跳べば上へ追う。当たるたびに寄る
        hip_sx, hip_sy = ORIGIN_X + cur_hip[0], GROUND + cur_hip[1]
        lift = max(0.0, GROUND - 24.5 - hip_sy)
        # 二人の間（白緋寄り）を見る。高さは白緋の跳躍を追う
        tx_, ty_ = hip_sx * 0.6 + m_hip[0] * 0.4 - 8, GROUND - 52 - lift * 0.6
        camx += (tx_ - camx) * 0.08
        camy += (ty_ - camy) * 0.18
        # 跳ぶと少し引き（全身を入れる）、当たると寄る
        bomb_phase = max(0.0, min(1.0, (t - 3.0) / 0.3, (FINAL_T + 0.9 - t) / 0.4))
        z = zoom.step(BASE_ZOOM - lift * 0.008 + (0.08 if stopped else 0.0) - 0.22 * bomb_phase)
        z = max(1.0, z)
        vw, vh = stage.SW / z, stage.SH / z
        cx = min(max(camx, vw / 2), SW - vw / 2)
        cy = min(max(camy, vh / 2), SH - vh / 2)
        if shake_left > 0:
            dx, dy = SHAKE[sh_i % len(SHAKE)]
            sh_i += 1
            k = shake_left / 10
            cx += dx * shake_amp * min(1, k)
            cy += dy * shake_amp * min(1, k)
            shake_left -= 1
        cx = min(max(cx, vw / 2), SW - vw / 2)
        cy = min(max(cy, vh / 2), SH - vh / 2)
        x0, y0 = max(0.0, cx - vw / 2), max(0.0, cy - vh / 2)
        box = (x0, y0, min(SW, x0 + vw), min(SH, y0 + vh))
        frame = st.resize((OUT_W, OUT_H), Image.NEAREST, box=box)
        sc_ = OUT_W / vw
        sh_now = shoulder_of(pose) if view == "s" else None
        to_scr = lambda q: ((q[0] - box[0]) * sc_, (q[1] - box[1]) * sc_)
        if impact_now is None:
            slashes.draw(frame, f_src, to_scr, sc_, (ORIGIN_X + sh_now[0], GROUND + sh_now[1]) if sh_now else None)
        bursts.draw(frame, f_src, to_scr, sc_)
        impact_now = None
        if glow:
            gx, gy, left, total, rad = glow
            s = OUT_W / vw
            strength = 0.95 * (left / total) ** 0.7
            frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * s, (gy - box[1]) * s, rad * s, strength))
            glow = (gx, gy, left - 1, total, rad) if left > 1 else None
        if screen:
            # 決め：1〜2F 白く飛ばし、そのあと緋色がにじんで引いていく
            k, total, col = screen
            ov = Image.new("RGBA", frame.size, (255, 250, 244, 60) if k >= total - 1 else
                           col + (int(90 * (k / total) ** 1.5),))
            frame.alpha_composite(ov)
            screen = (k - 1, total, col) if k > 1 else None
        frames.append(frame.convert("RGB"))
        info.append((t, view, flash_left > 0, stopped, recent_fast))
        flash_left = max(0, flash_left - 1)
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    return frames, info, ks, log


def compose_stage(bg, fg):
    """背景＋床への映り込み＋キャラとエフェクト。地面より下に、地面より上を上下反転して薄く映す"""
    out = bg.copy()
    a = np.array(fg)
    rows = out.height - GROUND - 1
    src = a[GROUND - rows:GROUND][::-1].copy()
    src[..., 3] = (src[..., 3] * 0.26).astype(np.uint8)
    # 奥へいくほど（下へ）薄く
    fade = np.linspace(1.0, 0.2, rows)[:, None]
    src[..., 3] = (src[..., 3] * fade).astype(np.uint8)
    refl = np.zeros_like(a)
    refl[GROUND + 1:GROUND + 1 + rows] = src
    out.alpha_composite(Image.fromarray(refl, "RGBA"))
    out.alpha_composite(fg)
    return out


# ------------------------------------------------------------------ 書き出し
def strip_sheet(frames, info, path, start, end, step, cols=10, title=""):
    """コマ送り：start〜end 秒のフレームを step 枚おきに並べる"""
    F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
    idx = [i for i in range(len(frames)) if start * FPS <= i < end * FPS][::step]
    crop = (560, 60, 1520, 1080)        # カメラはキャラを画面の中央やや右に置くので、そこを切り出す
    cw, ch = 288, 306
    rows = math.ceil(len(idx) / cols)
    out = Image.new("RGB", (cols * (cw + 6) + 6, rows * (ch + 30) + 50), (40, 38, 48))
    d = ImageDraw.Draw(out)
    d.text((10, 10), title, font=ImageFont.truetype(F, 22), fill=(240, 236, 244))
    for k, i in enumerate(idx):
        X, Y = 6 + (k % cols) * (cw + 6), 46 + (k // cols) * (ch + 30)
        out.paste(frames[i].crop(crop).resize((cw, ch), Image.BILINEAR), (X, Y + 24))
        tag = f"{i}F {i / FPS:.2f}s" + (" 停止" if info[i][3] else "")
        d.text((X + 2, Y + 2), tag, font=ImageFont.truetype(F, 16), fill=(180, 174, 196))
    out.save(path)


def segments():
    """ラベル付きキーごとの (ラベル, 開始秒, 終了秒, 発光F合計, 停止F合計)。ヒットストップ分を足した実際の時刻"""
    ks = keys()
    labeled = [k for k in ks if k.label]
    stops_before = lambda t: sum(k.hit[1] for k in ks if k.hit and k.t < t - 1e-9) / FPS
    out = []
    for i, k in enumerate(labeled):
        t1 = labeled[i + 1].t if i + 1 < len(labeled) else DURATION
        inside = [x for x in ks if x.hit and k.t <= x.t < t1]
        s0 = k.t + stops_before(k.t)
        s1 = min(DURATION, t1 + stops_before(t1)) if i + 1 < len(labeled) else DURATION
        out.append((k.label, s0, s1, sum(x.hit[0] for x in inside), sum(x.hit[1] for x in inside)))
    return out


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    frames, info, _, log = build_frames()
    print(f"{len(frames)}フレーム = {len(frames) / FPS:.2f}秒（{FPS}fps）")

    tmp = os.path.join(out, "_frames")
    os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(os.path.join(tmp, f"{i:04d}.png"))
    # 効果音（タイムラインの出来事から合成）
    wav = os.path.join(out, "shirahi_sfx.wav")
    sound.render(log, len(frames), FPS, wav, stage.SW)
    print(f"効果音 {len(log)} 個")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-shortest",
                    os.path.join(out, "shirahi_move_v2.mp4")], check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)

    # 確認用 GIF（GIF は 50fps が上限なので 1 フレームおき＝30fps 相当）
    g = [f.resize((640, 360), Image.BILINEAR) for f in frames]
    half = g[::2]
    half[0].save(os.path.join(out, "shirahi_move_v2.gif"), save_all=True, append_images=half[1:],
                 duration=[33 if i % 3 else 34 for i in range(len(half))], loop=0)
    strip_sheet(frames, info, os.path.join(out, "shirahi_jump_v2.png"), 1.84, 3.40, 3,
                title="跳躍〜着地のコマ送り（60fps を 3 フレームおき）：前の膝が先に上がり、着地は前足から")
    strip_sheet(frames, info, os.path.join(out, "shirahi_slash_v2.png"), 0.58, 1.75, 3,
                title="踏み込み〜三閃のコマ送り（60fps を 3 フレームおき）")


if __name__ == "__main__":
    main()
