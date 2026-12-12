# -*- coding: utf-8 -*-
"""天ヶ瀬 夕斗：HD スプライトの品質改善サンプル（登場 → 待機の構え → 技 → 勝利ポーズ）。約 9.8 秒・60fps・1920×1080。

  python3 yuto_hd_sample.py            → out/yuto_hd_sample.mp4 と out/yuto_hd_compare.png（旧と新の比較）
  python3 yuto_hd_sample.py --sheet    → out/yuto_hd_sample_sheet.png（確認用のコマ）

キャラクターだけ 1 ドットを 2×2 に細かく描く（舞台・エフェクトは今までと同じドット）。
  0.5  登場：空から雷が落ち、雷の中から片膝の着地姿勢で現れる → 立ち上がりながら血振り → 構えへ
  2.3  待機の構え：半身で刀を前下段、左手は鞘の鯉口に添える（息づかいで肩と膝が上下、羽織が揺れる）
  4.6  技（雷閃）：沈んで刀を引く → 稲妻になって踏み込み一閃 → 振り抜いた余韻
  6.3  勝利：立ち上がって血振り → 刀を鞘口へ → ゆっくり納める → 「カチン」で背後に雷、羽織がはためく → 決めの静止
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx5
import rig7
import speedfx
import yuto
from anim import FPS, GROUND, MKey, OUT_W, OUT_H
from fight3 import STANCE, CROUCH, W
from fight5 import LEGS, CX, ksample, fr
from legs import resolve
from rig import P
from yuto_showcase import thunder_stage, Bolt, Crackle, sparks, BLUE, CORE, GOLD
from yuto_showcase import Y_PRE, Y_RUN, Y_SLASH

HERE = os.path.dirname(os.path.abspath(__file__))
G = 0.0
SW, SH = 320, 240
HD = 2
END = 9.8

# ---- 時刻
BOLT_IN = 0.50
LAND_END = 1.30
RISE = 1.55
FLICK = 1.86
IDLE0, IDLE1 = 2.30, 4.55
DASH = (4.86, 4.94)
V0 = 6.30
V_FLICK = 6.78
SLIDE0, CLICK = 7.08, 7.78
FREEZE = 8.55

X0 = -60                                   # 夕斗の立ち位置（舞台の中央から）
X1 = 6                                     # 雷閃のあと

# ---- 夕斗のポーズ（左向きで書く。sw：刃の向き 0＝後ろ 90＝下 180＝前 270＝上）
Y_LAND = W(CROUCH, lean=30, hip=(1, -15.5), f_foot=(-9, G), b_foot=(9, G), f_up=55, f_low=40, sw=8,
           b_up=95, b_low=100, face="closed", cape=4.0, hair=3.0)
Y_LAND2 = W(Y_LAND, hip=(1, -14.5), lean=34, cape=1.0, hair=1.0)
Y_RISEUP = W(STANCE, lean=-4, hip=(0, -27.5), f_foot=(-6, G), b_foot=(7, G), f_up=215, f_low=240, sw=262,
             b_up=100, b_low=120, face="normal", cape=1.5, hair=1.0)
Y_FLICKD = W(STANCE, lean=10, hip=(0, -25.0), f_foot=(-9, G), b_foot=(9, G), f_up=128, f_low=152, sw=128,
             b_up=100, b_low=120, face="normal", cape=-1.0)
# 待機の構え：半身・前下段・左手は鞘
Y_IDLE = W(STANCE, lean=9, hip=(1, -24.8), f_foot=(-10, G), b_foot=(10, G), f_up=122, f_low=160, sw=164,
           face="normal", ik_b="saya")
Y_PRE2 = W(Y_PRE, lean=16, hip=(0, -22.5), f_foot=(-10, G), b_foot=(10, G), sw=12, face="normal", ik_b="saya")
Y_RUN2 = W(Y_RUN, cape=3.0, hair=2.0)
Y_SLASH2 = W(Y_SLASH, lean=16, cape=3.5, hair=2.5)
Y_SLASH3 = W(Y_SLASH, lean=19, cape=1.0, hair=1.0, face="normal")
# 勝利
Y_VSTAND = W(STANCE, lean=3, hip=(0, -27.0), f_foot=(-6, G), b_foot=(7, G), f_up=112, f_low=128, sw=100,
             face="closed", ik_b="saya")
Y_VRAISE = W(Y_VSTAND, f_up=200, f_low=225, sw=240, face="closed")
Y_VFLICK = W(Y_VSTAND, lean=6, f_up=118, f_low=140, sw=118, face="closed")
Y_SHEATH = W(Y_VSTAND, ik_f="sheath", blen=11.0, face="closed")
Y_SHEATHED = W(Y_SHEATH, blen=0.0, face="normal", sheathed=True)
Y_WIN = W(STANCE, lean=-2, hip=(0, -27.4), f_foot=(-6, G), b_foot=(7, G), f_up=104, f_low=112, face="normal",
          ik_b="saya", blen=0.0, sw=40, sheathed=True)


def keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Y_LAND, (X0, 0))
    add(BOLT_IN + 0.10, Y_LAND, (X0, 0))
    add(LAND_END, Y_LAND2, (X0, 0), ease="out")                 # 着地の沈み込み（羽織は落ち着く）
    add(RISE, W(Y_LAND2, hip=(1, -14.0)), (X0, 0), ease="io")   # 予備動作：さらに一瞬沈む
    add(FLICK - 0.08, Y_RISEUP, (X0, 0), ease="out")            # 立ち上がりつつ刀を振りかぶる
    add(FLICK, Y_FLICKD, (X0, 0), ease="in")                    # 血振り
    add(FLICK + 0.16, W(Y_FLICKD, sw=134, lean=11), (X0, 0), ease="out")
    add(IDLE0, Y_IDLE, (X0, 0), ease="io")
    add(IDLE1, Y_IDLE, (X0, 0))
    add(DASH[0] - 0.02, Y_PRE2, (X0 - 2, 0), ease="out")         # 雷閃：沈んで刀を引く
    add(DASH[0], Y_RUN2, (X0 + 2, 0), ease="in")
    add(DASH[1] - 0.01, Y_RUN2, (X1 - 2, 0), ease="lin")
    add(DASH[1], Y_SLASH2, (X1, 0), ease="out2")
    add(DASH[1] + 0.30, Y_SLASH3, (X1 + 1, 0), ease="out")       # 振り抜いた余韻
    add(5.75, Y_IDLE, (X1, 0), ease="io")
    add(V0, Y_IDLE, (X1, 0))
    add(V0 + 0.28, Y_VSTAND, (X1, 0), ease="io")                 # 勝利：立ち上がる
    add(V_FLICK - 0.12, Y_VRAISE, (X1, 0), ease="out")
    add(V_FLICK, Y_VFLICK, (X1, 0), ease="in")                   # 血振り
    add(V_FLICK + 0.12, W(Y_VFLICK, sw=112), (X1, 0), ease="out")
    add(SLIDE0, Y_SHEATH, (X1, 0), ease="io")                    # 鞘口へ
    add(CLICK - 0.10, W(Y_SHEATH, blen=1.2), (X1, 0), ease="in")  # ゆっくり納める
    add(CLICK, Y_SHEATHED, (X1, 0), ease="out")
    add(CLICK + 0.22, Y_SHEATHED, (X1, 0))
    add(FREEZE - 0.05, Y_WIN, (X1, 0), ease="out")              # 柄から手を離し、胸を張って決め
    add(END + 1, Y_WIN, (X1, 0))
    return k


EXTRA = {"blen": 19.0, "cape": 0.0, "hair": 0.0}


def sample(ks, t):
    pose, pos, rot, sq = ksample(ks, t)
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    b = ks[min(i + 1, len(ks) - 1)]
    u = 0.0 if b is a else max(0.0, min(1.0, (t - a.t) / (b.t - a.t)))
    from anim import ease
    u = ease(b.ease, u) if b is not a else 0.0
    for kk, dv in EXTRA.items():
        va, vb = a.pose.get(kk, dv), b.pose.get(kk, dv)
        pose[kk] = va + (vb - va) * u
    for kk in ("ik_f", "ik_b"):
        pose[kk] = (b.pose if u >= 0.5 else a.pose).get(kk)
        if a.pose.get(kk) and b.pose.get(kk):
            pose[kk] = a.pose[kk]
    if a.pose.get("ik_f") == "sheath" and not b.pose.get("ik_f"):   # 手を離す：鞘口から腕を下ろす間も刀は納まったまま
        pose["ik_f"] = None
    return pose, pos


# ---------------------------------------------------------------- 腕の IK（手を目標へ）
L1, L2 = 7.2, 6.6 + 1.9


def ik(sh, q, bend):
    dx, dy = q[0] - sh[0], q[1] - sh[1]
    d = max(abs(L1 - L2) + 0.2, min(L1 + L2 - 0.05, math.hypot(dx, dy)))
    base = math.degrees(math.atan2(dy, dx))
    ca = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d)
    al = math.degrees(math.acos(max(-1.0, min(1.0, ca))))
    up = base + bend * al
    el = P(sh, L1, up)
    low = math.degrees(math.atan2(q[1] - el[1], q[0] - el[0]))
    return up, low


def body_frame(r):
    hx, hy = r["hip"]
    lean = r["lean"]
    upd = -90 - lean

    def T(d, side=0.0):
        return (hx + math.cos(math.radians(upd)) * d + math.cos(math.radians(upd + 90)) * side,
                hy + math.sin(math.radians(upd)) * d + math.sin(math.radians(upd + 90)) * side)
    return T


def apply_ik(r):
    T = body_frame(r)
    a0 = T(5.2, -3.6)                                  # 鞘口
    ang = -r["lean"] + 22
    dvec = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    if r.get("ik_b") == "saya":                        # 左手は鯉口に添える
        q = (a0[0] + dvec[0] * 0.8, a0[1] + dvec[1] * 0.8 - 0.6)
        r["b_up"], r["b_low"] = ik(T(13.2, 1.2), q, -1)
    if r.get("ik_f") == "sheath":                      # 右手：刀を鞘の向きに合わせ、鞘口から blen だけ出す
        dist = r.get("blen", 19.0)
        q = (a0[0] - dvec[0] * (dist + 1.5), a0[1] - dvec[1] * (dist + 1.5))
        r["f_up"], r["f_low"] = ik(T(13.2, -0.6), q, 1)
        r["sw"] = ang
    return r


def hand_tip(r):
    T = body_frame(r)
    hand = P(P(T(13.2, -0.6), L1, r["f_up"]), L2, r["f_low"])
    sw = r.get("sw", r["f_low"] + 80)
    return hand, P(hand, 1.5 + r.get("blen", 19.0), sw)


def draw_hd(pose, pos, flipped):
    """(HD 画像, HD 座標の左上, 舞台座標の 手・切っ先・鞘口)"""
    r = apply_ik(resolve(pose, *LEGS))
    im = yuto.draw_hd(r)
    ox, oy = rig7.OX * HD, rig7.OY * HD
    fx_, fy_ = (CX + pos[0]) * HD, (GROUND + pos[1]) * HD
    sgn = -1 if flipped else 1
    if flipped:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        xy = (fx_ - (im.width - 1 - ox), fy_ - oy)
    else:
        xy = (fx_ - ox, fy_ - oy)
    hand, tip = hand_tip(r)
    T = body_frame(r)
    mouth = T(5.2, -3.6)
    w = lambda q: (CX + pos[0] + sgn * q[0], GROUND + pos[1] + q[1])
    return im, (int(round(xy[0])), int(round(xy[1]))), w(hand), w(tip), w(mouth)


# ---------------------------------------------------------------- カメラ（HD の画素で 1・1.5・2 倍）
ZK = [(0.0, 1.0), (BOLT_IN, 1.0), (BOLT_IN + 0.5, 2.0), (IDLE1, 2.0), (DASH[0] - 0.18, 1.0), (5.9, 1.0),
      (V0 + 0.3, 2.0), (END + 1, 2.0)]


def zoom_at(t):
    for (ta, za), (tb, zb) in zip(ZK, ZK[1:]):
        if ta <= t < tb:
            u = (t - ta) / (tb - ta)
            u = u * u * (3 - 2 * u)
            return za + (zb - za) * u
    return ZK[-1][1]


def compose_hd(bg, fg):
    """anim.compose_stage と同じ床の映り込み（HD の画素で）"""
    g = GROUND * HD
    out = bg.copy()
    a = np.array(fg)
    rows = out.height - g - 1
    src = a[g - rows:g][::-1].copy()
    src[..., 3] = (src[..., 3] * 0.26 * np.linspace(1.0, 0.2, rows)[:, None]).astype(np.uint8)
    refl = np.zeros_like(a)
    refl[g + 1:g + 1 + rows] = src
    out.alpha_composite(Image.fromarray(refl, "RGBA"))
    out.alpha_composite(fg)
    return out


def label(frame, text, a):
    if a <= 0:
        return
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "DotGothic16-Regular.ttf"), 40)
    lay = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(lay)
    d.text((44, 1000), text, font=f, fill=(230, 236, 255, int(220 * a)), stroke_width=3, stroke_fill=(10, 12, 30, int(200 * a)))
    frame.alpha_composite(lay)


SECTIONS = [(0.3, 2.2, "登場"), (2.3, 4.5, "待機の構え"), (4.6, 6.2, "技：雷閃"), (6.3, END, "勝利ポーズ")]


def build(sink, only=None):
    ks = keys()
    rng = np.random.default_rng(3)
    bg = thunder_stage((SW, SH))
    fx = fx5.FXSet()
    n_total = int(END * FPS)
    hist = []
    camx = CX + X0
    track = []
    frozen = None
    for f in range(n_total):
        t = f / FPS
        if t >= FREEZE and frozen is not None:          # 決めの静止：最後の絵をそのまま
            sink(frozen, f)
            track.append((f, camx))
            continue
        pose, pos = sample(ks, t)
        if IDLE0 <= t < DASH[0] - 0.3 or (5.75 <= t < V0):   # 息づかい（肩と膝）と羽織の揺れ
            ph = (t - IDLE0) * 2 * math.pi / 1.4
            pose["hip"] = (pose["hip"][0], pose["hip"][1] + 0.45 * (0.5 - 0.5 * math.cos(ph)))
            pose["cape"] += 0.8 * math.sin(ph * 0.7)
            pose["hair"] += 0.5 * math.sin(ph * 0.7 + 0.6)
            pose["sw"] = pose["sw"] + 1.5 * math.sin(ph)
        if CLICK <= t:                                   # 納刀の「カチン」：背後の風で羽織がはためいて落ち着く
            u = (t - CLICK)
            pose["cape"] += 5.0 * math.exp(-u * 3.2) * math.cos(u * 9)
            pose["hair"] += 3.0 * math.exp(-u * 3.2) * math.cos(u * 9 - 0.5)
        visible = t >= BOLT_IN + 0.02
        im, xy, hand, tip, mouth = draw_hd(pose, pos, True)

        # ---- 出来事
        if f == fr(BOLT_IN):
            x = CX + X0
            fx.add(Bolt((x + 6, -6), (x, GROUND), life=16, w=2, seed=1, branches=3))
            fx.add(Bolt((x - 30, -6), (x - 4, GROUND - 30), life=10, w=1, seed=2, branches=1))
            fx.add(fx5.Ring(x, GROUND - 1, 34, BLUE[2], 18, sq=0.25))
            fx.add(sparks(rng, x, GROUND - 2, 26, 2.6, dir=-math.pi / 2, spread=math.pi * 0.9))
            fx.add(Crackle(lambda: (CX + X0, GROUND - 14), 60, r=14, n=2, seed=4, h=22))
        if f == fr(FLICK):                               # 血振りの軌跡と飛ぶ雫（雷の粒）
            fx.add(fx5.Arc(hand[0], hand[1], 17, -60, 130, 3, [BLUE[1], BLUE[2], BLUE[3], CORE], life=10, grow=3))
            fx.add(sparks(rng, tip[0], tip[1], 8, 1.8, dir=math.pi * 0.25, spread=0.6))
        if IDLE0 <= t < DASH[0] - 0.3 and (f - fr(IDLE0)) % 70 == 20:   # 構えの刃に走る小さな雷
            fx.add(Crackle(lambda tp=tip: tp, 12, r=5, n=1, seed=f, h=4))
        if f == fr(DASH[0]):
            fx.add(sparks(rng, CX + X0, GROUND - 2, 12, 1.6, dir=math.pi, spread=0.8))
            fx.add(Bolt((CX + X0, GROUND - 16), (CX + X1, GROUND - 16), life=10, w=2, seed=7, branches=1, jit=2.0))
        if f == fr(DASH[1]):
            fx.add(fx5.Arc(CX + X1 + 6, GROUND - 22, 20, -110, 170, 4, [BLUE[0], BLUE[1], BLUE[2], CORE], life=14, grow=3))
            fx.add(sparks(rng, CX + X1 + 22, GROUND - 20, 18, 2.4, dir=0.0, spread=1.0))
        if f == fr(V_FLICK):
            fx.add(fx5.Arc(hand[0], hand[1], 15, -50, 110, 2, [BLUE[1], BLUE[2], CORE], life=9, grow=3))
            fx.add(sparks(rng, tip[0], tip[1], 6, 1.5, dir=math.pi * 0.3, spread=0.5))
        if f == fr(CLICK):                               # カチン：鞘口の火花と背後の雷
            fx.add(sparks(rng, mouth[0], mouth[1], 10, 1.4, up=0.6))
            fx.add(fx5.Ring(mouth[0], mouth[1], 8, CORE, 8, sq=1.0))
            bx = CX + X1 + 34
            fx.add(Bolt((bx + 10, -6), (bx, GROUND - 2), life=18, w=2, seed=11, branches=3, front=False))
        fx.update()

        # ---- カメラ
        tx = CX + pos[0] + (14 if t >= V0 else 10)
        camx += (tx - camx) * (0.25 if t < DASH[0] else 0.08)
        z = zoom_at(t)
        if only is not None and f not in only:
            track.append((f, camx))
            hist.append((im, xy))
            continue
        # 空の光
        flash = 0.0
        for tb, s_ in ((BOLT_IN, 1.0), (CLICK, 0.6)):
            if tb <= t < tb + 0.25:
                flash = max(flash, s_ * (1 - (t - tb) / 0.25))
        bgf = bg
        if flash > 0:
            a = np.asarray(bg).astype(np.float32)
            a[..., :3] += (np.array([170, 190, 255]) - a[..., :3]) * (0.45 * flash)
            bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
        L = fx5.Layer((SW, SH))
        fx.draw(L)
        big = Image.new("RGBA", (SW * HD, SH * HD))
        big.alpha_composite(L.back_im.resize((SW * HD, SH * HD), Image.NEAREST))
        if visible:
            if DASH[0] <= t < DASH[1] + 0.12:              # 残像
                for j, a_ in ((3, 0.18), (2, 0.28), (1, 0.4)):
                    if len(hist) > j:
                        gim, gxy = hist[-j]
                        big.alpha_composite(speedfx.tint(gim, BLUE[2], 0.6, a_), gxy)
            if BOLT_IN <= t < BOLT_IN + 0.12:              # 雷から現れる：白い影 → 色
                k_ = (t - BOLT_IN) / 0.12
                sil = Image.new("RGBA", im.size, (220, 235, 255, 255))
                sil.putalpha(im.getchannel("A"))
                big.alpha_composite(Image.blend(sil, im, k_), xy)
            else:
                big.alpha_composite(im, xy)
        big.alpha_composite(L.front_im.resize((SW * HD, SH * HD), Image.NEAREST))
        big = compose_hd(bgf.convert("RGBA").resize((SW * HD, SH * HD), Image.NEAREST), big)
        vw, vh = SW * HD / z, 180 * HD / z
        cx_ = min(max(camx * HD, vw / 2), SW * HD - vw / 2)
        cy_ = min(max((GROUND - 34) * HD, vh / 2), SH * HD - vh / 2)
        x0 = max(0.0, min(float(round(cx_ - vw / 2)), SW * HD - vw))
        y0 = max(0.0, min(float(round(cy_ - vh / 2)), SH * HD - vh))
        frame = big.resize((OUT_W, OUT_H), Image.NEAREST, box=(x0, y0, x0 + vw, y0 + vh))
        for gx, gy, rad, strength in L.glows:
            pass
        for t0, t1, txt in SECTIONS:
            if t0 <= t < t1:
                label(frame, txt, min(1, (t - t0) / 0.2, (t1 - t) / 0.2))
        if t >= FREEZE - 1 / FPS and frozen is None and only is None:
            frozen = frame
        sink(frame, f)
        track.append((f, camx))
        hist.append((im, xy))
        hist = hist[-5:]
    return track


def cues():
    C = []
    add = lambda t, name, s=1.0, end=None: C.append((t, name, s, end))
    add(0.05, "r.ult.charge", 0.2, BOLT_IN)
    add(BOLT_IN, "r.laser.impact", 1.1)
    add(BOLT_IN, "k.barrier.break", 0.4)
    add(BOLT_IN + 0.02, "c.land", 0.8)
    add(FLICK - 0.05, "k.slash.swing", 0.8)
    add(DASH[0] - 0.25, "r.laser.charge", 0.35, DASH[0])
    add(DASH[0], "r.windstep", 1.1)
    add(DASH[0], "k.dash", 0.8)
    add(DASH[1] - 0.03, "k.slash.swing", 1.0)
    add(DASH[1], "r.laser.impact", 0.6)
    add(V_FLICK - 0.05, "k.slash.swing", 0.6)
    add(CLICK, "hit.light", 0.8)
    add(CLICK + 0.02, "r.laser.impact", 0.9)
    return C


def make_audio(wav, n):
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(HERE, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    mix = engine.Mixer()
    for t, name, s, end in cues():
        mix.play(name, t, -0.3, s, (end - t) if end else None)
    return mix.render(wav, n / FPS)


def compare(path):
    """旧（1 ドット）と新（HD）を同じ大きさで並べた比較（構え・踏み込み・斬り・勝利）"""
    from yuto_showcase import Y_KAMAE
    bg = thunder_stage((SW, SH)).convert("RGBA")
    poses = [("構え", Y_KAMAE, Y_IDLE), ("雷閃", Y_SLASH, Y_SLASH2), ("勝利", Y_VSTAND, W(Y_SHEATH, blen=6.0))]
    cell_w, cell_h = 92, 84
    out = Image.new("RGBA", (cell_w * 2 * len(poses) * 6, cell_h * 6 + 70), (14, 16, 30, 255))
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "DotGothic16-Regular.ttf"), 38)
    d = ImageDraw.Draw(out)
    for i, (name, old, new) in enumerate(poses):
        for j, (p, hd) in enumerate(((old, False), (new, True))):
            tile = bg.crop((60, GROUND - cell_h + 12, 60 + cell_w, GROUND + 12)).resize((cell_w * HD, cell_h * HD), Image.NEAREST)
            r = apply_ik(resolve(p, *LEGS))
            if hd:
                im = yuto.draw_hd(r).transpose(Image.FLIP_LEFT_RIGHT)
                ox = im.width - 1 - rig7.OX * HD
                tile.alpha_composite(im, (cell_w * HD // 2 - 10 - ox, (cell_h - 12) * HD - rig7.OY * HD))
            else:
                im = yuto.draw(r).transpose(Image.FLIP_LEFT_RIGHT).resize((rig7.W * HD, rig7.H * HD), Image.NEAREST)
                ox = im.width - HD - rig7.OX * HD
                tile.alpha_composite(im, (cell_w * HD // 2 - 10 - ox, (cell_h - 12) * HD - rig7.OY * HD))
            k = i * 2 + j
            out.alpha_composite(tile.resize((cell_w * 6, cell_h * 6), Image.NEAREST), (k * cell_w * 6, 70))
            d.text((k * cell_w * 6 + 20, 14), f"{name}：{'新（HD）' if hd else '旧'}", font=f, fill=(230, 236, 255))
    out.convert("RGB").save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.52, 0.62, 1.2, 1.62, 1.86, 2.6, 4.80, 4.95, 5.3, 6.6, 6.78,
                                                     7.2, 7.6, 7.82, 8.2, 9.0]
        got = {}
        build(lambda f_, k: got.setdefault(k, f_.copy()), only={fr(t) for t in ts})
        keys_ = sorted(got)
        cols = 4
        sheet = Image.new("RGB", (480 * cols, 290 * ((len(keys_) + cols - 1) // cols)))
        d = ImageDraw.Draw(sheet)
        for j, k in enumerate(keys_):
            sheet.paste(got[k].resize((480, 270)).convert("RGB"), ((j % cols) * 480, (j // cols) * 290 + 20))
            d.text(((j % cols) * 480 + 4, (j // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        sheet.save(os.path.join(out, "yuto_hd_sample_sheet.png"))
        return
    compare(os.path.join(out, "yuto_hd_compare.png"))
    if "--compare" in sys.argv:
        return
    tmp = os.path.join(out, "_yhd.mp4")
    wav = os.path.join(out, "_yhd.wav")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                           "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    n = [0]

    def sink(frame, f):
        ff.stdin.write(frame.convert("RGB").tobytes())
        n[0] += 1
    build(sink)
    ff.stdin.close()
    ff.wait()
    info = make_audio(wav, n[0])
    print("音：", info)
    final = os.path.join(out, "yuto_hd_sample.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", final], check=True)
    print(final, n[0], "frames")


if __name__ == "__main__":
    main()
