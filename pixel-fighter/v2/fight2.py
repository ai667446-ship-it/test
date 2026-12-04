# -*- coding: utf-8 -*-
"""第2戦：白緋 vs 花（仮名）— 約10秒・60fps・横 1920×1080・効果音つき。

  python3 fight2.py   → out/fight2.mp4（＋コマ送りシート）

■ 流れ（動きの時計。ヒットストップの分だけ実際の動画は少し長くなる）
  0.0–1.2  にらみ合い＋対戦表示（VS）
  1.2–2.3  花の攻め：踏み込み → 掌打2発（白緋は扇で受ける）→ 上段蹴りでガードを崩す → 花弁の衝撃で白緋を吹き飛ばす
  2.3–3.5  花：跳び下がって花環の展開 → 天華の開花（背後で大きな蓮がひらき始める）
  3.2–     白緋：縮地の一閃で割り込み、蓮ごと斬り散らす → 二閃・三閃 → 舞 → 決め → 九尾焔の爆撃 → とどめ（第1話と同じ動き）
  〜9.6    花はダウン。決着の表示

白緋の反撃パートは anim.py のタイムラインを SHIFT 秒ずらして使う。花のやられ方は人形（anim.mkeys）の動きを
花の背丈（脚 13・13）に合わせて写したもの。全フレームで二人とも関節の可動域を検査する。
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
import hana
import poses
import sound
import stage
from anim import (FPS, GROUND, ORIGIN_X, TOP, Key, MKey, Spring, STAND, ease, lerp, sample, draw_cel, fan_points,
                  draw_trail, silhouette, bloom, compose_stage, shift, GHOST, SHAKE, TRAIL_LEN, TRAIL_FAST, BODY_FAST,
                  OUT_W, OUT_H, BASE_ZOOM)
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
SHIFT = 2.60                 # 白緋の反撃（anim.py のタイムライン）をずらす秒数
DURATION = 9.6
G = poses.ANKLE_Y
LEGS = (hana.THIGH, hana.SHIN)
NAME_L, NAME_R = "花", "白緋"   # 表示名（花は仮名）
FINAL_T = anim.FINAL_T + SHIFT

# ------------------------------------------------------------------ 白緋
XS = -16          # 白緋の最初の立ち位置


def S(pose, dx):
    return shift(pose, dx)


SG = dict(STAND, lean=-4, hip=(0.5, -23.5), f_foot=(-4, G), b_foot=(5, G), f_up=205, f_low=275,
          b_up=150, b_low=230, fan="closed", fan_ang=275, face="normal")
SG_PUSH = dict(SG, lean=-9, hip=(1.5, -23.2))
S_BROKEN = dict(STAND, lean=-15, hip=(1.5, -23.5), f_foot=(-4, G), b_foot=(5, G), f_up=235, f_low=250,
                b_up=165, b_low=205, fan="closed", fan_ang=250, face="shout")
S_RECOIL = dict(STAND, lean=-18, hip=(2, -23), f_foot=(-3, G), b_foot=(6, G), f_up=150, f_low=175,
                b_up=130, b_low=160, fan="closed", fan_ang=170, face="closed")
S_CROUCH = dict(STAND, lean=16, hip=(0, -17), f_foot=(-8, G), b_foot=(7, G), f_up=105, f_low=120,
                b_up=60, b_low=90, fan="closed", fan_ang=120, face="normal")


def shirahi_keys():
    k = []
    add = lambda *a, **kw: k.append(Key(*a, **kw))
    add(0.00, "q", dict(fan="closed"), hip=(XS, 0), label="構え")
    add(1.38, "s", S(SG, XS), label="受け")
    add(1.45, "s", S(SG, XS))
    add(1.52, "s", S(SG_PUSH, XS + 3), ease="out")
    add(1.60, "s", S(SG, XS + 3))
    add(1.62, "s", S(SG, XS + 3))
    add(1.69, "s", S(SG_PUSH, XS + 6), ease="out")
    add(1.78, "s", S(SG, XS + 6))
    add(1.82, "s", S(SG, XS + 6))
    add(1.92, "s", S(S_BROKEN, XS + 11), ease="out")
    add(2.04, "s", S(dict(SG, lean=-6), XS + 11))
    add(2.10, "s", S(dict(SG, lean=-6), XS + 11), label="被弾")
    add(2.20, "s", S(S_RECOIL, XS + 19), ease="out")
    add(2.36, "s", S(S_CROUCH, XS + 20), ease="out")
    add(2.85, "s", S(dict(S_CROUCH, hip=(0, -17.5), lean=13), XS + 20))
    add(3.08, "s", S(dict(STAND, fan="closed"), 0.5), ease="io")
    for key in anim.keys():
        if key.t >= 0.60 - 1e-9:
            key.t += SHIFT
            k.append(key)
    k[-1].t = DURATION
    return k


# ------------------------------------------------------------------ 花
HS = dict(hana.STAND, lean=6, hip=(0, -26), f_foot=(-7, G), b_foot=(7, G), f_up=150, f_low=250, b_up=128, b_low=232)


def H(**over):
    p = dict(HS)
    p.update(over)
    return p


def Hair(**over):
    """空中（足を角度で指定）"""
    p = dict(hana.STAND)
    p.update(over)
    return p


def from_mannequin(mk):
    """人形のやられ方を花の背丈に写す：腰の高さを 26/22 倍、空中のときは世界での腰の高さを保つ"""
    p = dict(hana.STAND)
    p.update({k: v for k, v in mk.pose.items() if k not in ("head_tilt",)})
    sc = (hana.THIGH + hana.SHIN) / (poses.THIGH + poses.SHIN)
    hx, hy = p["hip"]
    p["hip"] = (hx, hy * sc)
    grounded = "f_foot" in p or "b_foot" in p
    pos = mk.pos if grounded else (mk.pos[0], mk.pos[1] + hy - hy * sc)
    p["face"] = "closed" if mk.rot > 200 else "shout"
    return MKey(mk.t + SHIFT, p, pos, mk.rot, mk.squash, mk.ease)


def hana_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    X0 = -62
    add(0.00, H(), (X0, 0))
    add(0.70, H(lean=7, hip=(0, -25.6)), (X0, 0))
    add(1.20, H(), (X0, 0))
    add(1.30, H(lean=26, hip=(-5, -23), f_foot=(-13, G), b_foot=(9, G), f_up=70, f_low=95, b_up=60, b_low=85),
        (-52, 0), ease="in2")                                                   # 踏み込み（滑るように詰める）
    add(1.40, H(lean=10, hip=(-2, -25), f_foot=(-10, G), b_foot=(7, G)), (-43, 0), ease="out")
    add(1.45, H(lean=14, hip=(-3, -25), f_foot=(-12, G), b_foot=(7, G), f_up=182, f_low=186, face="shout"),
        (-43, 0), ease="in")                                                    # 掌打 1
    add(1.54, H(lean=10, hip=(-2, -25), f_foot=(-12, G), b_foot=(7, G), f_up=140, f_low=240, b_up=150, b_low=200),
        (-43, 0))
    add(1.62, H(lean=16, hip=(-4, -25), f_foot=(-12, G), b_foot=(7, G), b_up=180, b_low=186, f_up=140, f_low=240,
                face="shout"), (-43, 0), ease="in")                             # 掌打 2（奥の手）
    add(1.70, H(lean=4, f_foot=(-10, G)), (-43, 0))
    add(1.76, Hair(lean=-10, hip=(1, -28), b_foot=(5, G), f_thigh=175, f_shin=100, f_up=150, f_low=240,
                   b_up=120, b_low=220), (-43, 0))                              # 蹴りの溜め（膝を抱える）
    add(1.82, Hair(lean=-20, hip=(1.5, -28.5), b_foot=(5, G), f_thigh=216, f_shin=212, f_up=165, f_low=185,
                   b_up=58, b_low=80, face="shout"), (-43, 0), ease="in")       # 上段蹴り
    add(1.92, H(f_foot=(-6, G), b_foot=(5, G)), (-43, 0), ease="out")
    add(2.00, H(lean=-6, hip=(2, -26), f_foot=(-8, G), b_foot=(7, G), f_up=70, f_low=150, b_up=140, b_low=200),
        (-43, 0))                                                               # 花弁の衝撃：掌を腰へ引く
    add(2.10, H(lean=14, hip=(-4, -25), f_foot=(-14, G), b_foot=(7, G), f_up=182, f_low=186, b_up=60, b_low=118,
                face="shout"), (-43, 0), ease="in")                             # 掌を突き出す
    add(2.25, H(lean=10, hip=(-2, -21), f_foot=(-12, G), b_foot=(7, G), f_up=150, f_low=230), (-43, 0))
    add(2.45, Hair(lean=-6, hip=(0, -28.5), f_thigh=150, f_shin=90, b_thigh=120, b_shin=70, f_up=140, f_low=200,
                   b_up=100, b_low=150), (-52, -14), ease="out2")               # 跳び下がる
    add(2.62, H(lean=12, hip=(0, -22), f_foot=(-8, G), b_foot=(8, G)), (-57, 0), ease="in2")
    add(2.78, H(lean=2, hip=(0, -25.5), f_foot=(-8, G), b_foot=(8, G), f_up=150, f_low=165, b_up=50, b_low=62,
                face="closed"), (-57, 0))                                       # 花環の展開
    add(3.10, H(lean=-6, hip=(0, -27.5), f_foot=(-8, G), b_foot=(8, G), f_up=212, f_low=240, b_up=226, b_low=252,
                face="closed"), (-57, 0))                                       # 天華の開花（詠唱）
    add(3.52, H(lean=-8, hip=(0, -27.8), f_foot=(-8, G), b_foot=(8, G), f_up=215, f_low=243, b_up=229, b_low=255,
                face="closed"), (-57, 0))
    for mk in anim.mkeys():
        if mk.t >= 1.0:
            k.append(from_mannequin(mk))
    k[-1].t = DURATION
    return k


def hsample(ks, t):
    i = max(j for j in range(len(ks)) if ks[j].t <= t + 1e-9)
    a = ks[i]
    if i + 1 >= len(ks):
        return a.pose, a.pos, a.rot, a.squash
    b = ks[i + 1]
    u = ease(b.ease, (t - a.t) / (b.t - a.t))
    mix = lambda x, y: x + (y - x) * u
    return (lerp(a.pose, b.pose, u, LEGS), (mix(a.pos[0], b.pos[0]), mix(a.pos[1], b.pos[1])),
            mix(a.rot, b.rot), mix(a.squash, b.squash))


def draw_hana(pose, pos, rot, sq_x, sq_y, flash=False):
    """(画像, 左上の舞台座標, 腰の舞台座標)。右向きに反転して置く"""
    r = resolve(pose, *LEGS)
    bad = check(r, lean_max=70, lean_min=-35)
    if bad:
        raise ValueError(f"花の関節の可動域外 {bad}")
    dx = round(r["hip"][0])
    im = hana.draw(shift(r, -dx)).transpose(Image.FLIP_LEFT_RIGHT)
    hx, hy = r["hip"][0] - dx, r["hip"][1]
    piv = (hana.W - 1 - (hana.OX + hx), hana.OY + hy)
    if rot:
        im = im.rotate(rot, resample=Image.NEAREST, center=piv)
    if sq_x != 1 or sq_y != 1:
        im = im.resize((max(1, round(im.width * sq_x)), max(1, round(im.height * sq_y))), Image.NEAREST)
        piv = (piv[0] * sq_x, piv[1] * sq_y)
    if flash:
        im = silhouette(im, (255, 252, 244, 255))
    wx, wy = pos[0] - r["hip"][0], pos[1] + hy
    sx, sy = ORIGIN_X + wx, GROUND + wy
    return im, (sx - piv[0], sy - piv[1]), (sx, sy)


# ------------------------------------------------------------------ 出来事
# 花の攻撃が白緋に当たる：(時刻, 種類, 白緋が光る F, ヒットストップ F, 揺れ)
HANA_HITS = [(1.45, "guard", 0, 3, 1), (1.62, "guard", 0, 3, 1), (1.82, "guard", 0, 5, 2), (2.10, "petal", 2, 7, 2)]
# 床の土煙：(時刻, 誰, 足, 向き, 大きさ)
DUST = ([(t + SHIFT, "s", side, d, size) for t, side, d, size in anim.DUST_EVENTS] +
        [(1.22, "h", "b", -1, 0.9), (1.40, "h", "f", +1, 0.7), (2.20, "s", "b", +1, 1.0), (2.36, "s", "f", 0, 0.8),
         (2.62, "h", "f", 0, 1.0)])
SFX = ([(t + SHIFT, kind, size, "s") for t, kind, size in anim.SFX_AT] +
       [(1.20, "dash", 1.0, "h"), (1.42, "punch", 1.0, "h"), (1.59, "punch", 1.0, "h"), (1.77, "swing", 1.3, "h"),
        (2.78, "ring", 1.0, "h"), (3.02, "bloom", 1.0, "h")])
RING_AT, LOTUS_AT, CUT_AT = 2.78, 3.10, 0.93 + SHIFT      # 花環・蓮を出す時刻、一閃で斬り散らす時刻


def foot_world_s(ks, t, side):
    return anim.foot_pos(ks, t, side)


def foot_world_h(ks, t, side):
    p, pos, _, _ = hsample(ks, t)
    r = resolve(p, *LEGS)
    hx = r["hip"][0]
    th, sh = r[side + "_thigh"], r[side + "_shin"]
    jx = hx + (poses.HIP_F if side == "f" else poses.HIP_B)[0]
    kx = jx + math.cos(math.radians(th)) * hana.THIGH
    lx = kx + math.cos(math.radians(sh)) * hana.SHIN
    return pos[0] - lx


# ------------------------------------------------------------------ 文字
FONT = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"


def text_c(frame, txt, cx, cy, size, fill, alpha=255, stroke=8):
    lay = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(lay)
    f = ImageFont.truetype(FONT, size)
    w = d.textlength(txt, font=f)
    d.text((cx - w / 2, cy - size / 2), txt, font=f, fill=fill + (alpha,), stroke_width=stroke,
           stroke_fill=(20, 16, 30, alpha))
    frame.alpha_composite(lay)


def overlay(frame, t):
    """対戦表示（最初）と決着の表示（最後）。t は動画の実時間"""
    if t < 1.3:
        u = min(1, t / 0.25)
        a = 255 if t < 1.0 else int(255 * max(0, (1.3 - t) / 0.3))
        sl = (1 - u) ** 3 * 600
        text_c(frame, "第2戦", OUT_W / 2, 250, 64, (240, 236, 244), a, 6)
        text_c(frame, NAME_L, OUT_W / 2 - 430 - sl, 540, 150, (255, 178, 196), a)
        text_c(frame, NAME_R, OUT_W / 2 + 430 + sl, 540, 150, (255, 110, 96), a)
        if t > 0.18:
            s = 1 + 0.6 * max(0, (0.3 - t) / 0.12)
            text_c(frame, "VS", OUT_W / 2, 540, int(170 * s), (255, 226, 140), a)
    t_ko = FINAL_T + 0.75 + 0.55            # とどめの後、ヒットストップ分を見込んだ実時間
    if t >= t_ko:
        u = min(1, (t - t_ko) / 0.12)
        s = 1 + (1 - u) * 1.2
        text_c(frame, "決着", OUT_W / 2, 230, int(190 * s), (255, 226, 140), int(255 * u), 10)
        if t >= t_ko + 0.6:
            v = min(1, (t - t_ko - 0.6) / 0.25)
            text_c(frame, f"勝者　{NAME_R}", OUT_W / 2, 400, 96, (255, 110, 96), int(255 * v), 7)


# ------------------------------------------------------------------ 組み立て
def build_frames():
    ks, hks = shirahi_keys(), hana_keys()
    hits = {}
    for k in ks:
        if k.hit:
            hits[round(k.t * FPS)] = ("s",) + tuple(k.hit)
    for t, kind, fl, stop, amp in HANA_HITS:
        hits[round(t * FPS)] = ("h", kind, fl, stop, amp)
    dust_at = {round(t * FPS): (who, side, d, size, t) for t, who, side, d, size in DUST}
    sfx_at = {}
    for t, kind, size, who in SFX:
        sfx_at.setdefault(round(t * FPS), []).append((kind, size, who))
    slam_at = {round((t + SHIFT) * FPS): a for t, a in anim.M_SLAMS}
    bombs = {round((t + SHIFT) * FPS): (i, off) for t, i, off in anim.BOMBS}

    hair, tail = Spring(0.10, 0.18), Spring(0.06, 0.12)
    h_cape, h_hair = Spring(0.09, 0.16), Spring(0.11, 0.18)
    zoom = Spring(0.12, 0.30, BASE_ZOOM)
    bg = stage.background(TOP)
    SW, SH = bg.size
    fx = effects.FX(SW, SH, GROUND)
    rng = np.random.default_rng(31)
    frames, info, log = [], [], []
    hist, hhist = [], []
    trail, trail_vis = [], 0.0
    prev_hip = prev_hhip = None
    shake_left = shake_amp = sh_i = 0
    glow = None
    screen = None
    s_flash = m_flash = 0
    m_pulse = m_jolt = 0.0
    tails = ring = lotus = None
    final_done = False
    last_swing = -99
    camx, camy = float(ORIGIN_X - 40), float(GROUND - 52)
    f_src, stop_left = 0, 0
    n_out = 0
    while f_src <= int(DURATION * FPS):
        f = n_out
        new_hit = None
        if f_src in hits and stop_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[3] if new_hit[0] == "h" else new_hit[2]
            shake_left = max(stop_left + 4, 8)
            shake_amp = new_hit[4] if new_hit[0] == "h" else new_hit[3]
        stopped = stop_left > 0
        t = f_src / FPS

        # ---- 白緋
        view, pose, hip = sample(ks, t)
        pose = dict(pose)
        cur_hip = pose["hip"] if view in ("s", "s_flip") else (hip if view in ("back", "front") else (hip[0], hip[1] - 24.5))
        vx = vy = 0.0
        if prev_hip is not None and not stopped:
            vx, vy = cur_hip[0] - prev_hip[0], cur_hip[1] - prev_hip[1]
        prev_hip = cur_hip
        if not stopped:
            hair.step(max(-4, min(8, -vx * 3.0 + abs(vy) * 1.2)))
            tail.step(max(-5, min(8, -vx * 3.5 + vy * 1.5)))
        pose["hair"] = pose.get("hair", 0) * 0.5 + hair.x
        pose["tail"] = pose.get("tail", 0) * 0.5 + tail.x
        im, (ox, oy), r = draw_cel(view, pose, hip)
        x, y = ORIGIN_X - ox, GROUND - oy
        if s_flash > 0:
            im = silhouette(im, (255, 252, 244, 255))
        bs = math.hypot(vx, vy)
        if hist and hist[-1][3] != view:
            bs = 0.0 if "q" in (view, hist[-1][3]) else max(bs, 3)
        if stopped and hist:
            bs = hist[-1][2]
        hist.append((im, (x, y), bs, view))
        s_hip = (ORIGIN_X + cur_hip[0], GROUND + cur_hip[1])

        # ---- 花
        hp, hpos, hrot, hsq = hsample(hks, t)
        hp = dict(hp)
        hhip_w = (hpos[0] - hp["hip"][0], hpos[1] + hp["hip"][1])
        hvx = hvy = 0.0
        if prev_hhip is not None and not stopped:
            hvx, hvy = hhip_w[0] - prev_hhip[0], hhip_w[1] - prev_hhip[1]
        prev_hhip = hhip_w
        if not stopped:
            h_cape.step(max(-3, min(8, hvx * 3.2 + abs(hvy) * 1.5)))
            h_hair.step(max(-4, min(6, hvx * 2.5)))
        hp["cape"] = hp.get("cape", 0) * 0.3 + h_cape.x
        hp["hair"] = h_hair.x
        sx_, sy_ = (1 - m_pulse) * (1 + hsq * 0.6), (1 + m_pulse * 0.5) * (1 - hsq)
        m_im, m_xy, m_hip = draw_hana(hp, (hpos[0], hpos[1] - m_jolt), hrot, sx_, sy_, m_flash > 0)
        hbs = math.hypot(hvx, hvy)
        if stopped and hhist:
            hbs = hhist[-1][2]
        hhist.append((m_im, m_xy, hbs))
        if not stopped:
            m_pulse *= 0.72
            m_jolt *= 0.7

        # ---- 扇の軌跡
        if r is not None:
            w, tp = fan_points(r)
            pt = ((ORIGIN_X + w[0], GROUND + w[1]), (ORIGIN_X + tp[0], GROUND + tp[1]))
            if not trail or trail[-1] != pt:
                trail.append(pt)
        else:
            trail.clear()
        trail = trail[-TRAIL_LEN:]
        tip_speed = 0.0
        if len(trail) >= 2:
            (_, a1), (_, a0) = trail[-1], trail[-2]
            tip_speed = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
        if not stopped:
            if tip_speed > TRAIL_FAST and t > 3.0:
                if trail_vis < 1.0 and f - last_swing > 12 and trail:
                    log.append((f, "swing", trail[-1][1][0], 1.0))
                    last_swing = f
                trail_vis = 1.0
            else:
                trail_vis *= 0.6

        # ---- 当たり
        if new_hit and new_hit[0] == "h":
            _, kind, fl, stop, amp = new_hit
            at = (s_hip[0] - 5, s_hip[1] - 9)
            if kind == "guard":
                fx.add(effects.Sparks(*at, 0.0, 12, 4.0, 70, rng))
                fx.add(effects.Petals(*at, 0.0, 6, 2.5, 60, rng))
                fx.add(effects.Shockwave(*at, 0.0, 0.5, rng))
                glow = (at[0], at[1], 4, 4, 22)
                log.append((f, "guard", at[0], 1.0))
                zoom.v += 0.02
            else:
                s_flash = fl + 1
                fx.add(effects.Petals(at[0] - 10, at[1], 0.0, 46, 5.5, 32, rng))
                fx.add(effects.Shockwave(*at, 0.0, 1.1, rng))
                fx.add(effects.Sparks(*at, 0.0, 16, 4.5, 60, rng))
                glow = (at[0], at[1], 8, 8, 40)
                log.append((f, "petal", at[0], 1.0))
                zoom.v += 0.04
        if new_hit and new_hit[0] == "s" and new_hit[1] > 0 and trail:
            _, fl, stop, amp = new_hit
            m_flash, m_pulse = fl + 1, (0.30 if stop >= 8 else 0.2)
            tx, ty = trail[-1][1]
            big = stop >= 8
            glow = (tx, ty, 9 if big else 6, 9 if big else 6, 46 if big else 30)
            zoom.v += 0.05 if big else 0.03
            (_, p1), (_, p0) = trail[-1], trail[-2] if len(trail) >= 2 else trail[-1]
            d = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) if p1 != p0 else math.pi
            hit_at = (tx + math.cos(d) * 4, ty + math.sin(d) * 4)
            log.append((f, "big" if big else "hit", hit_at[0], 1.0))
            fx.add(effects.Shockwave(*hit_at, d, 1.7 if big else 0.8, rng))
            fx.add(effects.Sparks(*hit_at, d, 30 if big else 14, 6 if big else 4.5, 70 if big else 55, rng))
            if big:
                fx.add(effects.Kyubi(*hit_at, [q[1] for q in trail]))
                tails = fx.add(effects.KyubiTails(18, life=104))
                screen = (16, 16, (240, 64, 56))
                log.append((f + 6, "kyubi", hit_at[0] + 20, 1.0))
            else:
                fx.add(effects.Explosion(*hit_at, 0.45, rng))
            # 一閃：咲きかけの蓮と花環を斬り散らす
            if lotus is not None and abs(t - CUT_AT) < 0.05:
                lotus.shatter()
                ring.end()
                fx.add(effects.Petals(*hit_at, d, 30, 5.0, 50, rng))
                log.append((f, "shatter", hit_at[0], 1.0))

        # ---- 花の魔法
        if not stopped and f_src == round(RING_AT * FPS):
            ring = fx.add(effects.LotusRing(m_hip[0], GROUND, 20, rng=rng))
        if not stopped and f_src == round(LOTUS_AT * FPS):
            lotus = fx.add(effects.Lotus(m_hip[0] - 4, GROUND - 40, 1.7, 40, rng))

        # ---- 床の土煙・時刻で鳴る音
        if not stopped and f_src in dust_at:
            who, side, ddir, size, te = dust_at.pop(f_src)
            fxw = ORIGIN_X + (foot_world_s(ks, te, side) if who == "s" else foot_world_h(hks, te, side))
            fx.add(effects.Dust(fxw, GROUND - 1, ddir, size, rng))
            if size >= 0.95:
                log.append((f, "step", fxw, size))
        if not stopped and f_src in sfx_at:
            for kind, size, who in sfx_at.pop(f_src):
                log.append((f, kind, s_hip[0] if who == "s" else m_hip[0], size))
        if not stopped and abs(t - (anim.SWIRL_AT[0] + SHIFT)) < 0.5 / FPS:
            fx.add(effects.FoxSwirl(5, int(anim.SWIRL_AT[1] * FPS)))
            log.append((f, "swirl", s_hip[0], 1.0))
        fx.center = (s_hip[0], s_hip[1] - 6)
        if not stopped and trail_vis >= 1.0 and trail and f % 2 == 0:
            ex, ey = trail[-1][1]
            fx.add(effects.Ember(ex, ey, rng.uniform(-0.4, 0.4), rng.uniform(-0.8, -0.2), int(rng.uniform(14, 24)),
                                 rng.uniform(0.6, 1.0), f))
        # 九尾焔の爆撃・とどめ
        if not stopped and tails is not None and f_src in bombs:
            i, off = bombs.pop(f_src)
            tip = tails.fire(i)
            if tip:
                nf = int(rng.uniform(9, 13))
                fx.add(effects.Meteor(*tip, m_hip[0] + off, GROUND - 3, frames=nf, arc=rng.uniform(14, 26),
                                      size=rng.uniform(0.75, 1.05), ground=GROUND, rng=rng))
                log.append((f, "launch", tip[0], nf / FPS))
        if not stopped and not final_done and t >= FINAL_T - 1e-9:
            final_done = True
            fx.add(effects.Explosion(m_hip[0], GROUND - 16, 2.8, rng, GROUND))
            fx.add(effects.Explosion(m_hip[0] - 18, GROUND - 8, 1.3, rng, GROUND))
            fx.add(effects.Explosion(m_hip[0] + 15, GROUND - 9, 1.5, rng, GROUND))
            screen = (22, 22, (255, 160, 70))
            shake_left, shake_amp = 22, 3
            glow = (m_hip[0], GROUND - 12, 12, 12, 80)
            log.append((f, "final", m_hip[0], 1.0))
        for kind, size, (ex, ey) in fx.events:
            if kind == "boom":
                log.append((f, "boom", ex, size))
                shake_left, shake_amp = max(shake_left, int(5 + 4 * size)), max(shake_amp if shake_left else 0, 1)
                if abs(ex - m_hip[0]) < 26:
                    m_pulse = max(m_pulse, 0.12 * size)
                    m_jolt = max(m_jolt, 3.5 * size)
        fx.events.clear()
        if not stopped and f_src in slam_at:
            amp = slam_at.pop(f_src)
            fx.add(effects.Dust(m_hip[0], GROUND - 1, 0, amp * 1.3, rng))
            log.append((f, "slam", m_hip[0], amp))
            shake_left, shake_amp = max(shake_left, int(8 * amp)), max(1, round(amp))
        fx.update()
        fx_back, fx_front = fx.render()

        # ---- 重ねる
        st = Image.new("RGBA", bg.size)
        st.alpha_composite(fx_back)
        if max(h[2] for h in hhist[-6:]) > BODY_FAST:          # 花の体の残像（花びら色）
            for g, back in ((2, 12), (1, 8), (0, 4)):
                if len(hhist) > back:
                    gim, gpos, _ = hhist[-1 - back]
                    col = [(255, 200, 220, 150), (240, 150, 190, 105), (210, 100, 160, 65)][g]
                    st.alpha_composite(silhouette(gim, col), (int(round(gpos[0])), int(round(gpos[1]))))
        st.alpha_composite(m_im, (int(round(m_xy[0])), int(round(m_xy[1]))))
        if max(h[2] for h in hist[-6:]) > BODY_FAST:
            for g, back in ((2, 12), (1, 8), (0, 4)):
                if len(hist) > back:
                    gim, gpos, _, _ = hist[-1 - back]
                    if gpos != (x, y):
                        st.alpha_composite(silhouette(gim, GHOST[g]), (int(round(gpos[0])), int(round(gpos[1]))))
        if trail_vis > 0.08 and len(trail) >= 2:
            lay = Image.new("RGBA", st.size)
            draw_trail(lay, trail, trail_vis)
            st.alpha_composite(lay)
        st.alpha_composite(im, (int(round(x)), int(round(y))))
        st.alpha_composite(fx_front)
        st = compose_stage(bg, st)

        # ---- カメラ
        lift = max(0.0, GROUND - 24.5 - s_hip[1])
        tx_ = s_hip[0] * 0.55 + m_hip[0] * 0.45 - 4
        ty_ = GROUND - 52 - lift * 0.6
        camx += (tx_ - camx) * 0.08
        camy += (ty_ - camy) * 0.18
        bomb_phase = max(0.0, min(1.0, (t - 3.0 - SHIFT) / 0.3, (FINAL_T + 0.9 - t) / 0.4))
        intro = max(0.0, 1 - t / 1.2)
        z = zoom.step(BASE_ZOOM - 0.12 * intro - lift * 0.008 + (0.08 if stopped else 0.0) - 0.22 * bomb_phase)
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
        sc = OUT_W / vw
        for gx, gy, rad, strength in fx.glows:      # 蓮の金の光
            frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc, strength))
        if glow:
            gx, gy, left, total, rad = glow
            strength = 0.95 * (left / total) ** 0.7
            frame.alpha_composite(bloom((OUT_W, OUT_H), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc, strength))
            glow = (gx, gy, left - 1, total, rad) if left > 1 else None
        if screen:
            k, total, col = screen
            ov = Image.new("RGBA", frame.size, (255, 250, 244, 60) if k >= total - 1 else
                           col + (int(90 * (k / total) ** 1.5),))
            frame.alpha_composite(ov)
            screen = (k - 1, total, col) if k > 1 else None
        overlay(frame, n_out / FPS)
        frames.append(frame.convert("RGB"))
        info.append((t, view, False, stopped, trail_vis > 0.08))
        s_flash = max(0, s_flash - 1)
        m_flash = max(0, m_flash - 1)
        n_out += 1
        if stopped:
            stop_left -= 1
        else:
            f_src += 1
    log.append((0, "intro", stage.SW / 2, 1.0))
    t_ko = FINAL_T + 0.75 + 0.55
    log.append((round(t_ko * FPS), "ko", stage.SW / 2, 1.0))
    return frames, info, log


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    frames, info, log = build_frames()
    print(f"{len(frames)}フレーム = {len(frames) / FPS:.2f}秒（{FPS}fps）")
    tmp = os.path.join(out, "_frames2")
    os.makedirs(tmp, exist_ok=True)
    for i, fr in enumerate(frames):
        fr.save(os.path.join(tmp, f"{i:04d}.png"))
    wav = os.path.join(out, "fight2_sfx.wav")
    sound.render(log, len(frames), FPS, wav, stage.SW)
    print(f"効果音 {len(log)} 個")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(out, "fight2.mp4")], check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    anim.strip_sheet(frames, info, os.path.join(out, "fight2_strip.png"), 1.1, 3.9, 6,
                     title="第2戦：花の攻め〜白緋の割り込み（60fps を 6 フレームおき）")


if __name__ == "__main__":
    main()
