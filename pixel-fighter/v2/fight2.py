# -*- coding: utf-8 -*-
"""第2戦：白緋 vs 宵蓮（よいはす）— 約10秒・60fps・横 1920×1080・効果音つき。

  python3 fight2.py   → out/fight2.mp4（＋コマ送りシート）

宵蓮は魔術師：地面から少し浮いたまま距離を取り、近づかずに魔法だけで戦う。
■ 流れ（動きの時計。ヒットストップの分だけ実際の動画は少し長くなる）
  0.0–1.2  にらみ合い＋対戦表示（VS）。宵蓮は浮いている
  1.2–2.0  花弁の刃：宵蓮が花びらの刃を3連射 → 白緋は扇で弾きながら前へ進む
  1.9–2.7  花環の罠：白緋の足もとに蓮の輪 → 花びらの柱が噴き上がり、白緋を打ち上げる
  2.6–3.5  天華の開花：宵蓮が浮いたまま詠唱し、背後に巨大な蓮がひらいていく
  3.2–     白緋：縮地の一閃で飛び込み、蓮ごと斬り散らす → 二閃・三閃 → 舞 → 決め → 九尾焔の爆撃 → とどめ
  〜9.6    宵蓮はダウン。決着の表示

白緋の反撃パートは anim.py のタイムラインを SHIFT 秒・XC ドットずらして使う。宵蓮のやられ方は人形（anim.mkeys）の
動きを宵蓮の背丈（脚 13・13）に合わせて写したもの。全フレームで二人とも関節の可動域を検査する。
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
import speedfx
import vfx_layer
from anim import (FPS, GROUND, ORIGIN_X, TOP, Key, MKey, Spring, STAND, ease, lerp, sample, draw_cel, fan_points,
                  draw_trail, silhouette, bloom, compose_stage, shift, GHOST, SHAKE, TRAIL_LEN, TRAIL_FAST, BODY_FAST,
                  OUT_W, OUT_H, BASE_ZOOM)
from poses import resolve, check

HERE = os.path.dirname(os.path.abspath(__file__))
SHIFT = 2.60                 # 白緋の反撃（anim.py のタイムライン）をずらす秒数
XC = 12                      # 同じく横にずらすドット数（宵蓮と距離を取るため、全体を右へ）
DURATION = 9.6
G = poses.ANKLE_Y
LEGS = (hana.THIGH, hana.SHIN)
NAME_L, NAME_R = "宵蓮", "白緋"   # 表示名
FINAL_T = anim.FINAL_T + SHIFT

# ------------------------------------------------------------------ 白緋
XS = XC + 12      # 白緋の最初の立ち位置（宵蓮から遠い）


def S(pose, dx):
    return shift(pose, dx)


def AIR(pose):
    """足の位置指定を外して空中のポーズにする"""
    p = dict(pose)
    p.pop("f_foot", None)
    p.pop("b_foot", None)
    return p


# 扇を開いて構える／上で弾く／下で弾く
SP_READY = dict(STAND, lean=2, hip=(0, -23.5), f_foot=(-4, G), b_foot=(5, G), f_up=130, f_low=200,
                b_up=100, b_low=140, fan="open", fan_ang=200, face="normal")
SP_HIGH = dict(STAND, lean=-6, hip=(0.5, -23), f_foot=(-5, G), b_foot=(5, G), f_up=215, f_low=235,
               b_up=120, b_low=170, fan="open", fan_ang=230, face="normal")
SP_LOW = dict(STAND, lean=10, hip=(-0.5, -22), f_foot=(-6, G), b_foot=(5, G), f_up=150, f_low=165,
              b_up=70, b_low=100, fan="open", fan_ang=160, face="shout")
S_AIR_HIT = AIR(dict(STAND, lean=-15, hip=(0, -36), f_thigh=100, f_shin=82, b_thigh=82, b_shin=70,
                     f_up=150, f_low=172, b_up=128, b_low=150, fan="open", fan_ang=172, face="closed"))
S_CROUCH = dict(STAND, lean=16, hip=(0, -17), f_foot=(-8, G), b_foot=(7, G), f_up=105, f_low=120,
                b_up=60, b_low=90, fan="open", fan_ang=130, face="normal")


def shirahi_keys():
    k = []
    add = lambda *a, **kw: k.append(Key(*a, **kw))
    add(0.00, "q", dict(fan="closed"), hip=(XS, 0), label="構え")
    add(1.22, "s", S(SP_READY, XS), label="弾き")
    # 花弁の刃を3つ弾きながら、1歩ずつ前へ
    for t_hit, pose, dx in ((1.50, SP_HIGH, -3), (1.68, SP_LOW, -6), (1.86, SP_HIGH, -9)):
        add(t_hit - 0.06, "s", S(SP_READY, XS + dx + 2))
        add(t_hit, "s", S(pose, XS + dx), ease="in")
        add(t_hit + 0.08, "s", S(SP_READY, XS + dx), ease="out")
    add(2.10, "s", S(dict(SP_READY, lean=8, hip=(0, -22)), XS - 9), label="罠")       # 足もとの輪に気づく
    add(2.22, "s", S(dict(SP_READY, lean=8, hip=(0, -22)), XS - 9), label="被弾")
    add(2.36, "s", S(S_AIR_HIT, XS - 5), ease="out2")                                # 花びらの柱に打ち上げられる
    add(2.52, "s", S(dict(S_AIR_HIT, hip=(0, -30), lean=-6), XS - 2), ease="in2")
    add(2.62, "s", S(S_CROUCH, XS - 1), ease="out")
    add(2.95, "s", S(dict(S_CROUCH, hip=(0, -17.5), lean=13), XS - 1))
    add(3.08, "s", S(dict(STAND, fan="closed"), XC + 0.5), ease="io")
    for key in anim.keys():
        if key.t >= 0.60 - 1e-9:
            key.t += SHIFT
            key.pose = shift(key.pose, XC) if key.view in ("s", "s_flip") else key.pose
            if key.hip is not None:
                key.hip = (key.hip[0] + XC, key.hip[1])
            k.append(key)
    k[-1].t = DURATION
    return k


# ------------------------------------------------------------------ 宵蓮（魔術師：浮いたまま戦う）
# 浮いているときの脚：つま先を下に軽く膝を曲げて垂らす（足は地面に着かない）
HV = dict(hana.STAND, lean=-2, hip=(0, -28.5), f_thigh=100, f_shin=96, b_thigh=88, b_shin=86,
          f_up=100, f_low=120, b_up=92, b_low=110, face="normal")
HX = anim.MX + XC       # 宵蓮の位置（白緋の反撃の一閃がちょうど届く距離）


def Hv(**over):
    p = dict(HV)
    p.update(over)
    return p


def from_mannequin(mk):
    """人形のやられ方を宵蓮の背丈に写す：腰の高さを 26/22 倍、空中のときは世界での腰の高さを保つ"""
    p = dict(hana.STAND)
    p.update({k: v for k, v in mk.pose.items() if k not in ("head_tilt",)})
    sc = (hana.THIGH + hana.SHIN) / (poses.THIGH + poses.SHIN)
    hx, hy = p["hip"]
    p["hip"] = (hx, hy * sc)
    grounded = "f_foot" in p or "b_foot" in p
    pos = mk.pos if grounded else (mk.pos[0], mk.pos[1] + hy - hy * sc)
    p["face"] = "closed" if mk.rot > 200 else "shout"
    return MKey(mk.t + SHIFT, p, (pos[0] + XC, pos[1]), mk.rot, mk.squash, mk.ease)


def hana_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Hv(), (HX - 6, -8))
    add(0.60, Hv(hip=(0, -28.2)), (HX - 5, -10))                                   # ふわりと浮いて揺れる
    add(1.10, Hv(), (HX - 2, -8))
    add(1.22, Hv(lean=-6, f_up=140, f_low=200, b_up=60, b_low=80), (HX, -9))     # 手を引いて溜める
    # 花弁の刃 ×3（手前の手 → 奥の手 → 両手）
    add(1.30, Hv(lean=8, f_up=178, f_low=182, b_up=60, b_low=90, face="shout"), (HX, -9), ease="in")
    add(1.40, Hv(lean=2, f_up=150, f_low=200, b_up=120, b_low=180), (HX, -9))
    add(1.48, Hv(lean=8, b_up=178, b_low=182, f_up=120, f_low=200, face="shout"), (HX, -9), ease="in")
    add(1.58, Hv(lean=2, f_up=140, f_low=170, b_up=130, b_low=175), (HX, -9))
    add(1.66, Hv(lean=10, f_up=182, f_low=186, b_up=170, b_low=176, face="shout"), (HX, -9), ease="in")
    add(1.80, Hv(), (HX, -9))
    # 花環の罠：手のひらを白緋の足もとへ向け、振り上げて柱を噴かせる
    add(1.92, Hv(lean=6, f_up=150, f_low=162, b_up=140, b_low=150, face="closed"), (HX, -10))
    add(2.14, Hv(lean=6, f_up=145, f_low=158, b_up=136, b_low=146, face="closed"), (HX, -10))
    add(2.22, Hv(lean=-4, f_up=215, f_low=240, b_up=200, b_low=225, face="shout"), (HX, -11), ease="in")
    add(2.42, Hv(), (HX, -11))
    # 天華の開花：浮き上がりながら詠唱
    add(2.62, Hv(lean=-6, f_up=212, f_low=240, b_up=226, b_low=252, face="closed"), (HX, -12))
    add(3.10, Hv(lean=-7, f_up=214, f_low=242, b_up=228, b_low=254, face="closed"), (HX, -14))
    add(3.52, Hv(lean=-8, f_up=215, f_low=243, b_up=229, b_low=255, face="closed"), (HX, -15))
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
# 宵蓮の魔法が白緋に当たる：(時刻, 種類, 白緋が光る F, ヒットストップ F, 揺れ)。guard＝扇で弾く
HANA_HITS = [(1.50, "guard", 0, 3, 1), (1.68, "guard", 0, 3, 1), (1.86, "guard", 0, 3, 1), (2.22, "petal", 2, 7, 2)]
# 花弁の刃：(撃つ時刻, 着く時刻, 白緋の腰からの高さ)
SHOTS = [(1.30, 1.50, -12), (1.48, 1.68, -5), (1.66, 1.86, -12)]
TRAP_AT, PILLAR_AT = 1.94, 2.22          # 足もとの輪、花びらの柱
# 床の土煙：(時刻, 誰, 足, 向き, 大きさ)
DUST = ([(t + SHIFT, "s", side, d, size) for t, side, d, size in anim.DUST_EVENTS] +
        [(2.62, "s", "f", 0, 1.0)])
SFX = ([(t + SHIFT, kind, size, "s") for t, kind, size in anim.SFX_AT] +
       [(t0, "cast", 1.0, "h") for t0, _, _ in SHOTS] +
       [(TRAP_AT, "ring", 1.0, "s"), (2.62, "ring", 1.0, "h"), (2.95, "bloom", 1.0, "h")])
RING_AT, LOTUS_AT, CUT_AT = 2.62, 2.66, 0.93 + SHIFT      # 宵蓮の輪・蓮を出す時刻、一閃で斬り散らす時刻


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
        text_c(frame, "第2戦", OUT_W / 2, 130, 64, (240, 236, 244), a, 6)
        text_c(frame, NAME_L, OUT_W / 2 - 430 - sl, 300, 150, (255, 178, 196), a)
        text_c(frame, NAME_R, OUT_W / 2 + 430 + sl, 300, 150, (255, 110, 96), a)
        if t > 0.18:
            s = 1 + 0.6 * max(0, (0.3 - t) / 0.12)
            text_c(frame, "VS", OUT_W / 2, 300, int(170 * s), (255, 226, 140), a)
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
    slashes = anim.make_slashes(ks, ORIGIN_X, GROUND, shift_t=SHIFT)
    bursts = vfx_layer.Bursts()
    sp_s = speedfx.Speed((255, 120, 110), seed=3)            # 白緋
    sp_h = speedfx.Speed((255, 190, 214), seed=9)            # 宵蓮（残像は花びら色に寄せる）
    prev_mh = None
    impact_now = None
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
    tails = ring = lotus = trap = None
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
            at = (s_hip[0] - 8, s_hip[1] - 9)
            if kind == "petal":
                impact_now = ("h", (s_hip[0], s_hip[1] - 6), 0.0)
                bursts.add(f_src, (s_hip[0], s_hip[1] - 6), 0.0, 1.2)
            if kind == "petal":
                at = (s_hip[0], s_hip[1] - 6)
            if kind == "guard":
                fx.add(effects.Sparks(*at, math.pi, 12, 4.0, 70, rng))
                fx.add(effects.Petals(*at, math.pi, 10, 3.0, 70, rng))
                fx.add(effects.Shockwave(*at, 0.0, 0.5, rng))
                glow = (at[0], at[1], 4, 4, 22)
                log.append((f, "guard", at[0], 1.0))
                zoom.v += 0.02
            else:
                s_flash = fl + 1
                fx.add(effects.Petals(at[0], at[1] + 6, -math.pi / 2, 30, 5.0, 40, rng))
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
            bursts.add(f_src, hit_at, d, 1.6 if stop >= 8 else 1.0)
            impact_now = ("s", hit_at, d)
            log.append((f, "big" if big else "hit", hit_at[0], 1.0))
            if big:
                fx.add(effects.Shockwave(*hit_at, d, 1.7, rng))
            if big:
                fx.add(effects.Kyubi(*hit_at, [q[1] for q in trail]))
                tails = fx.add(effects.KyubiTails(18, life=104))
                screen = (16, 16, (240, 64, 56))
                log.append((f + 6, "kyubi", hit_at[0] + 20, 1.0))
            # 一閃：咲きかけの蓮と花環を斬り散らす
            if lotus is not None and abs(t - CUT_AT) < 0.05:
                lotus.shatter()
                ring.end()
                fx.add(effects.Petals(*hit_at, d, 30, 5.0, 50, rng))
                log.append((f, "shatter", hit_at[0], 1.0))

        # ---- 花の魔法
        # 花弁の刃：撃つ瞬間に、着く時刻の白緋の位置を狙って飛ばす
        for t0, t1, dy in SHOTS:
            if not stopped and f_src == round(t0 * FPS):
                _, tp_, _ = sample(ks, t1)
                th = resolve(tp_)["hip"]
                tgt = (ORIGIN_X + th[0] - 6, GROUND + th[1] + dy)
                fx.add(effects.PetalBlade(m_hip[0] + 9, m_hip[1] - 10, *tgt, frames=round((t1 - t0) * FPS),
                                          arc=rng.uniform(6, 14), rng=rng))
        # 花環の罠：白緋の足もとに輪 → 花びらの柱
        if not stopped and f_src == round(TRAP_AT * FPS):
            trap = fx.add(effects.LotusRing(s_hip[0], GROUND, 14, rng=rng))
        if not stopped and f_src == round(PILLAR_AT * FPS):
            fx.add(effects.PetalPillar(s_hip[0], GROUND, 80, 34, rng))
            trap.end()
        if not stopped and f_src == round(RING_AT * FPS):
            ring = fx.add(effects.LotusRing(m_hip[0], GROUND, 20, rng=rng))
        if not stopped and f_src == round(LOTUS_AT * FPS):
            lotus = fx.add(effects.Lotus(m_hip[0] - 4, GROUND - 46, 1.8, 50, rng))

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
        # ---- 高速表現（speedfx）：宵蓮 → 白緋の順に、残像・ブラー・スメア
        mh = (m_hip[0], m_hip[1])
        mv = (0.0, 0.0) if (prev_mh is None or stopped) else (mh[0] - prev_mh[0], mh[1] - prev_mh[1])
        prev_mh = mh
        sp_h.feed(m_im, m_xy, mv, 0.0, stopped)
        hb, hbody = sp_h.layers(st.size)
        for L_ in hb:
            st.alpha_composite(L_)
        st.alpha_composite(hbody)
        sp_s.feed(im, (x, y), (0.0, 0.0) if stopped else (vx, vy), 0.0 if stopped else tip_speed, stopped)
        subs = None
        if view == "s" and sp_s.wants_smear():
            subs = []
            for j in (3, 2, 1):
                _, sp_, sh_ = sample(ks, max(0.0, t - j / (4 * FPS)))
                sp_ = dict(sp_)
                sp_["hair"], sp_["tail"] = pose["hair"], pose["tail"]
                if "hip" in sp_:
                    sim, (sox, soy), _ = draw_cel("s", sp_, sh_)
                    subs.append((sim, (ORIGIN_X - sox, GROUND - soy)))
        sb, sbody = sp_s.layers(st.size, subs)
        for L_ in sb:
            st.alpha_composite(L_)
        st.alpha_composite(sbody)
        st.alpha_composite(fx_front)
        st = compose_stage(bg, st)
        if impact_now is not None:
            who_, at_, d_ = impact_now
            att, tgt = ((im, (x, y)), (m_im, m_xy)) if who_ == "s" else ((m_im, m_xy), (im, (x, y)))
            st = speedfx.impact_frame(st.size, att, tgt, at_, d_)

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
        sc_ = OUT_W / vw
        sh_now = anim.shoulder_of(pose) if view == "s" else None
        to_scr = lambda q: ((q[0] - box[0]) * sc_, (q[1] - box[1]) * sc_)
        bursts.draw(frame, f_src, to_scr, sc_)
        if impact_now is None:
            slashes.draw(frame, f_src, to_scr, sc_, (ORIGIN_X + sh_now[0], GROUND + sh_now[1]) if sh_now else None)
        impact_now = None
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
