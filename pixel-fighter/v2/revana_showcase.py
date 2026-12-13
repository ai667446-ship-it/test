# -*- coding: utf-8 -*-
"""焔蝶の魔女 レヴァナ 技紹介 — TikTok 用の縦専用版（1080×1920・60fps・効果音つき）。相手は練習用の bot君。

TIKTOK_RULES.md に沿って作る：
  ・縦専用のカメラ（映像 1080×1350 を画面いっぱい。キャラに寄せる）。上の帯に一言、下の帯は暗く
  ・最初の 1 秒に一番の見せ場（必殺 終焔の蝶の着弾）→ 本編。黒からのフェードインはしない
  ・短く（14 秒ほど）

  python3 revana_showcase.py           → out/revana_showcase.mp4
  python3 revana_showcase.py --sheet   → out/revana_showcase_sheet.png（確認用のコマ一覧）

  0.0–1.1    登場：炎の蝶が渦を巻いて集まり、くわえ煙草のレヴァナが姿をなす（煙を吐く）
  1.4        ① 焔蝶乱舞：手をかざすと炎の蝶の群れが次々と当たって爆ぜる → 押し飛ばす
  3.1        ② 幻夢ノ檻：紫の光の格子に閉じ込め、指を鳴らすと檻ごと弾ける
  4.8        ③ 蝕の花園：足もとに花が咲き広がり、紫の稲妻が這う → 蝕んで吹き飛ばす
  6.3        幻惑：bot君の光弾が貫いたのは幻（蝶に散る）。本物は笑っている
  7.55       ④ 必殺 終焔の蝶：カットイン → 背後に巨大な炎の蝶 → 放って着弾、舞台の端まで吹き飛ばす（土煙）
  9.9–       決め：煙草をくわえ直して煙を吐き、笑う。蝶が舞う
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot
import fx5
import revana
import stage
import ui_kit
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, Spring, bloom, compose_stage, silhouette, SHAKE
from fight3 import G, STANCE, CHARGE_UP, PALM, CROUCH, W
from fight5 import ksample, draw_char, LEGS, CX, fr
from fxconf import FX
from knockfx import KnockFX
from legs import LegSolver
from noa_fx import city_stage, Bolt
from revana_fx import Butterfly, Garden, Cage, GiantButterfly, arc_path, RED, VIO, EMBER
from revana_title import RevanaTitle
from shizuku_showcase import knock_path
from cutin import CutIn, N as CUT_N

HERE = os.path.dirname(os.path.abspath(__file__))
END = 11.6
X0 = -46                                     # レヴァナの位置（舞台の中央から）
XB = 22                                      # bot君の最初の位置
VCOL = [VIO[3], VIO[2], VIO[1], VIO[0]]

# ---- 縦の画面
OW, OH = 1080, 1920
VW_, VH_ = 1080, 1350                        # 映像（4:5）
VTOP = 300                                   # 映像の上端（上の帯）
HOOK = ("ドット絵オリジナルキャラ", "敵幹部・焔蝶の魔女の全技")
COLD = (8.52, 9.30)                          # 冒頭に見せる場面（必殺の着弾）

# ---- 時刻
APPEAR = 0.85                                # 蝶が集まって姿をなす
BF_CAST = 1.55
BF_HITS = [1.85, 1.95, 2.05, 2.15]
BF_FIN = 2.30
CAGE = (3.30, 4.22)
SNAP = 4.22                                  # 指を鳴らす → 檻ごと弾ける
GARDEN = 4.95
GARDEN_HIT = 5.75
SHOT = (6.30, 6.48)                          # bot君の光弾 → 幻を貫く
REAL = 6.80                                  # 本物が現れる
CUT_S = 7.55                                 # 必殺のカットイン（この間は時間が止まる）
GB_FORM = 7.65
GB_GO = 8.52
ULT_LAND = 8.86
KIME = 9.90
X_REAL = X0 + 12

# ---- ポーズ
R_REST = W(STANCE, lean=-4, hip=(0, -28.0), f_foot=(-3, G), b_foot=(4, G), f_up=96, f_low=104, b_up=86, b_low=96)
R_SMOKE = W(R_REST, f_up=160, f_low=262)
R_SMILE = W(R_SMOKE, face="smile")
R_RAISE = W(CHARGE_UP, face="glow")
R_PALM = W(PALM, face="glow")
R_POINT = W(R_REST, f_up=150, f_low=160, face="glow")
R_SNAP = W(R_REST, f_up=200, f_low=250, face="smile")
R_LAUGH = W(R_REST, lean=-12, face="laugh", f_up=110, f_low=150)
R_LOW = W(CROUCH, lean=6, hip=(0, -24.0), face="closed")

HITS = [(t, "bfly", 1, 2) for t in BF_HITS] + [(BF_FIN, "bfly2", 2, 5), (SNAP, "cage", 1, 4), (GARDEN_HIT, "garden", 2, 5),
                                                (SHOT[1], "illusion", 1, 3), (ULT_LAND, "ult", 3, 10)]
TITLES = [(1.40, "焔蝶乱舞", 52), (3.10, "幻夢ノ檻", 52), (4.80, "蝕の花園", 54)]


def r_keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, R_SMOKE, (X0, 0))
    add(1.10, R_SMOKE, (X0, 0))
    add(1.30, R_SMILE, (X0, 0), ease="out")
    add(1.45, R_RAISE, (X0, 0), ease="out")                    # ① 焔蝶乱舞
    add(BF_CAST, R_PALM, (X0 + 2, 0), ease="in")
    add(2.55, R_PALM, (X0 + 2, 0))
    add(2.80, R_SMOKE, (X0, 0), ease="out")
    add(3.15, R_POINT, (X0, 0), ease="out")                    # ② 幻夢ノ檻
    add(SNAP - 0.12, R_POINT, (X0, 0))
    add(SNAP, R_SNAP, (X0, 0), ease="out")
    add(4.55, R_SMILE, (X0, 0), ease="out")
    add(4.85, R_RAISE, (X0, 0), ease="out")                    # ③ 蝕の花園
    add(GARDEN, R_POINT, (X0, 0), ease="in")
    add(GARDEN_HIT + 0.2, R_POINT, (X0, 0))
    add(6.05, R_SMOKE, (X0, 0), ease="out")
    add(SHOT[1], R_SMILE, (X0, 0))                             # 幻惑：貫かれたのは幻
    add(SHOT[1] + 0.001, R_LAUGH, (X_REAL, 0))
    add(7.30, R_LAUGH, (X_REAL, 0))
    add(7.50, R_SMILE, (X_REAL, 0), ease="out")
    add(GB_FORM, R_RAISE, (X_REAL, 0), ease="out")             # ④ 必殺 終焔の蝶
    add(GB_GO - 0.04, R_RAISE, (X_REAL, 0))
    add(GB_GO + 0.08, R_PALM, (X_REAL + 4, 0), ease="in")
    add(9.45, R_PALM, (X_REAL + 4, 0))
    add(9.75, R_SMILE, (X_REAL, 0), ease="out")
    add(KIME, R_SMOKE, (X_REAL, 0), ease="out")                # 決め
    add(10.55, R_SMOKE, (X_REAL, 0))
    add(10.80, R_LAUGH, (X_REAL, 0), ease="out")
    add(END + 1, R_LAUGH, (X_REAL, 0))
    return k


def visible(t):
    return t >= APPEAR and not (SHOT[1] <= t < REAL)


def smoking(face, t):
    return face in ("normal", "smile", "closed") and visible(t)


# ------------------------------------------------------------------ bot君
BX = [(0, XB), (BF_FIN, XB), (BF_FIN + 0.30, XB + 8), (GARDEN_HIT, XB + 8), (GARDEN_HIT + 0.42, XB + 20), (99, XB + 20)]
X_ULT = XB + 20
KNOCK_D = 80
HOPS = [(BF_FIN, 0.30, 10), (GARDEN_HIT, 0.42, 16)]


def _interp(pts, t):
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return v0 + (v1 - v0) * (1 - (1 - u) ** 2)
    return pts[-1][1]


def bot_state(t):
    x = _interp(BX, t)
    y = 0.0
    rot = 0
    P = bot.pose("idle", t)
    if 0.95 <= t < 1.40:
        P = bot.pose("taunt", t)
    for th in BF_HITS:
        if th <= t < th + 0.1:
            P = bot.pose("hit" if BF_HITS.index(th) % 2 == 0 else "hit2", t)
            P["flip"] = True
            P["flash"] = t - th < 3 / FPS
    for th, dur, h in HOPS:
        if th <= t < th + dur:
            u = (t - th) / dur
            y = -h * 4 * u * (1 - u)
            P = bot.pose("launch" if u < 0.45 else "hit", t)
            P["flip"] = True
            P["flash"] = u < 0.06
            if h >= 16:
                P = bot.pose("tumble" if 0.2 < u < 0.8 else "launch", t)
                rot = int(360 * min(1.0, max(0.0, (u - 0.2) / 0.6))) if 0.2 < u < 0.8 else 0
    if BF_FIN + 0.30 <= t < 3.2 or GARDEN_HIT + 0.42 <= t < 6.15:
        P = bot.pose("idle", t)
        P["face"] = "dizzy"
    if CAGE[0] <= t < SNAP:                                       # 檻の中でもがく
        k = int(t * FPS) // 3
        P = bot.pose("hit" if k % 2 else "hit2", t)
        P["face"] = "dizzy"
        x += (k % 2) * 1.0 - 0.5
    if SNAP <= t < SNAP + 0.3:
        P = bot.pose("hit2", t)
        P["flip"] = True
        P["flash"] = t - SNAP < 3 / FPS
    if GARDEN <= t < GARDEN_HIT:                                  # 足もとの花に震える
        P = bot.pose("guard", t)
        P["face"] = "ouch"
        x += 0.6 * math.sin(t * 90)
    if 6.15 <= t < REAL + 0.1:                                     # 光弾を撃って得意顔
        P = bot.pose("getup", t)
        P["face"] = "smug"
    if REAL + 0.1 <= t < ULT_LAND:                                 # 本物に気づいて震える
        P = bot.pose("guard", t)
        P["face"] = "ouch"
        x += 0.7 * math.sin(t * 90)
    if t >= ULT_LAND:
        u = t - ULT_LAND
        dx, y, state = knock_path(u, KNOCK_D)
        x = X_ULT + dx
        if state == "fly":
            P = bot.pose("launch", t)
            P["flip"] = True
            P["flash"] = u < 0.06
            y -= 6 * (1 - u / 0.29)
        elif state == "bounce":
            P = bot.pose("tumble", t)
            rot = int(360 * (u - 0.29) / 0.23)
        else:
            P = bot.pose("down", t)
            if t >= 10.6:
                P = bot.pose("reboot", t) if t < 11.2 else bot.pose("off", t)
    P["rot"] = P.get("rot", 0) + rot
    return P, x, y, rot


class Shot(fx5.Effect):
    """bot君の光弾"""

    def __init__(self, p0, p1, life):
        self.p0, self.p1, self.life = p0, p1, life

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        u = self.t / self.life
        x = self.p0[0] + (self.p1[0] - self.p0[0]) * u
        y = self.p0[1] + (self.p1[1] - self.p0[1]) * u
        for k, (r, c) in enumerate(((4, (90, 240, 214)), (2.2, (220, 255, 250)))):
            L.front.ellipse([x - r, y - r, x + r, y + r], fill=fx5.rgba(c, 255))
        L.front.line([(x, y), (x + 10, y)], fill=fx5.rgba((90, 240, 214), 160))
        L.glows.append((x, y, 10, 0.3))


# ------------------------------------------------------------------ カメラ（縦の切り出し：中心 x・幅。足もとは揃える）
def cam_target(t, rx, bx):
    mid = (rx + bx) / 2
    if t < 1.35:
        return rx + 8, 118
    if t < 6.2:
        return mid, 136
    if t < GB_FORM:
        return mid, 130
    if t < GB_GO:
        return rx + 30, 170
    if t < ULT_LAND + 1.1:
        return mid + 26, 210
    if t < KIME:
        return mid + 10, 170
    return rx + 8, 112


def tiktok_bands():
    im = Image.new("RGBA", (OW, OH), (10, 6, 16, 255))
    a = ui_kit.dot_label(HOOK[0], 36, (255, 200, 200), bg=(70, 16, 30))
    b = ui_kit.text(HOOK[1], ui_kit.MINCHO, 88, bands=ui_kit.STYLE["revana"]["metal"], edge=ui_kit.INK, rim=(200, 40, 60))
    if b.width > OW - 40:
        b = b.resize((OW - 40, int(b.height * (OW - 40) / b.width)), Image.LANCZOS)
    y = (VTOP - a.height - b.height - 14) // 2 + 4
    im.alpha_composite(a, ((OW - a.width) // 2, y))
    im.alpha_composite(b, ((OW - b.width) // 2, y + a.height + 14))
    d = ImageDraw.Draw(im)
    d.rectangle([0, VTOP - 6, OW, VTOP - 1], fill=(200, 40, 60, 255))
    d.rectangle([0, VTOP + VH_, OW, VTOP + VH_ + 5], fill=(196, 110, 250, 255))
    return im


# ------------------------------------------------------------------ 組み立て
def build(write, only=None):
    rk = r_keys()
    hits = {fr(t): (kind, fl, stop) for t, kind, fl, stop in HITS}
    bg = city_stage(stage.background_ruins(TOP).size)
    SW, SH = bg.size
    rng = np.random.default_rng(17)
    fx = fx5.FXSet()
    kfx = KnockFX(fx, rng)
    vb.reset()
    solver = LegSolver(LEGS, True)
    camx, camw = float(CX + X0 + 8), 118.0
    prev_b = None
    hshake = None
    shake_left = shake_amp = sh_i = 0
    zpunch = 0.0
    shocks = []
    live = {}
    gb = None
    track, events = [], []
    titles = [(t0, RevanaTitle(nm), hold) for t0, nm, hold in TITLES]
    cut = CutIn("revana", "必殺", "終焔の蝶", (230, 46, 60), side=-1, art="ref/revana_vs_art.png", face_y=0.20)
    cut_left, cut_done = 0, False
    plate = ui_kit.name_plate("revana", "レヴァナ", 1, size=110)
    plate = plate.resize((int(plate.width * 0.9), int(plate.height * 0.9)), Image.LANCZOS)
    bands = tiktok_bands()
    f_src, stop_left, n_out = 0, 0, 0
    flash = 0
    while f_src <= fr(END):
        t = f_src / FPS
        new_hit = None
        invert = False
        if not cut_done and f_src == fr(CUT_S) and stop_left == 0:
            cut_left, cut_done = CUT_N, True
            events.append(("cut", n_out))
        if f_src in hits and stop_left == 0 and cut_left == 0:
            new_hit = hits.pop(f_src)
            stop_left = new_hit[2] if FX["hitstop"] else 0
            if new_hit[1] >= 2:
                zpunch = max(zpunch, 0.05 * new_hit[1])
            A_ = 1.0 + 1.0 * new_hit[1]
            hshake = [A_, 0.4 * A_, 0, int(6 + 4 * new_hit[1])]
            invert = new_hit[1] >= 3
        stopped = stop_left > 0 or cut_left > 0

        # ---- レヴァナ（右向き）
        p, pos, rot, sq = ksample(rk, t)
        p = dict(p)
        p = solver.step(p, pos, rot, stopped)
        for ev in solver.events:
            if visible(t):
                events.append((n_out, "r", ev, 0))
        solver.events.clear()
        p["hair"] = 1.0 + 0.8 * math.sin(n_out * 0.06) + (2.0 if GB_FORM <= t < ULT_LAND else 0.0)
        im, xy, hip, hand, chest = draw_char(revana, p, pos, rot, 1 + sq * 0.6, 1 - sq, True, flash > 0)
        mouth = (chest[0] + 5, chest[1] - 11)
        live["hip"], live["hand"] = hip, hand

        # ---- bot君
        bP, bxr, by, brot = bot_state(t)
        bx = CX + bxr
        bhip = (bx, GROUND + by - 12)
        bvx = bvy = 0.0
        if prev_b is not None and not stopped:
            bvx, bvy = bhip[0] - prev_b[0], bhip[1] - prev_b[1]
        prev_b = bhip
        live["bot"] = (bx, GROUND + by - 22)
        live["botv"] = (bvx, bvy)
        bc = live["bot"]

        # ---- 当たり
        if new_hit:
            kind, fl, stop = new_hit
            if kind == "illusion":                                     # 幻が蝶に散る
                for j in range(18):
                    a_ = rng.uniform(0, math.tau)
                    p0_ = (hip[0] + rng.uniform(-6, 6), hip[1] - 14 + rng.uniform(-18, 16))
                    p1_ = (CX + X_REAL + rng.uniform(-8, 8), GROUND - 30 + rng.uniform(-20, 14)) if j < 10 else \
                          (p0_[0] + math.cos(a_) * 70, p0_[1] + math.sin(a_) * 50)
                    fx.add(Butterfly(arc_path(p0_, p1_, rng.uniform(-30, 30), rng), fr(REAL - SHOT[1]) + (0 if j < 10 else 18),
                                     rng, pal=VIO if j % 2 else RED))
                fx.add(fx5.Ring(hip[0], hip[1] - 14, 18, VIO[1], 10, sq=1.0))
                shake_left, shake_amp = 6, 1.0
            else:
                hp_ = (bc[0] - 3, bc[1])
                big = fl >= 2
                fx.add(fx5.Particles(fx5.burst(rng, *hp_, 40 if big else 18, 4.0 if big else 2.8, EMBER, (10, 24),
                                               spread=math.pi), grav=0.08, drag=0.95))
                fx.add(fx5.Ring(hp_[0], hp_[1], 12 + 8 * fl, RED[1] if kind != "cage" else VIO[1], 10, sq=1.0))
                if big:
                    shocks.append([hp_[0], hp_[1], 0, 0.6, RED[2]])
                    shake_left, shake_amp = 12, 2.0
                if kind == "ult":
                    shake_left, shake_amp = 30, 3.6
                    for r_, l_, c_ in ((60, 20, (255, 236, 220)), (100, 26, RED[1]), (140, 30, VIO[1])):
                        fx.add(fx5.Ring(bc[0], GROUND - 10, r_, c_, l_, sq=0.4))
                    fx.add(fx5.Particles(fx5.burst(rng, bc[0], GROUND - 10, 140, 5.6, EMBER, (16, 44), dir=-math.pi / 2,
                                                   spread=1.8), grav=0.06, drag=0.96))
                    fx.add(vb.GroundCrack(bc[0], rng, grow=18, n=10, reach=130))
                    fx.add(vb.Levitate(bc[0], rng, n=12, spread=50, life=70))
                    for j in range(16):
                        a_ = rng.uniform(-math.pi, 0)
                        fx.add(Butterfly(arc_path((bc[0], GROUND - 14), (bc[0] + math.cos(a_) * 150, GROUND - 14 + math.sin(a_) * 110),
                                                  rng.uniform(-30, 30), rng), int(rng.uniform(24, 46)), rng))
                    shocks.append([bc[0], GROUND - 12, 0, 1.2, (255, 200, 160)])
                    if gb is not None:
                        gb.dead = True
                if kind in ("ult", "garden"):
                    kfx.launch("b", lambda: (live["bot"][0], live["bot"][1] + 4, *live["botv"]))

        if not stopped:
            for kind, k in kfx.step("b", bhip, (bxr, by), bvx, bvy, ULT_LAND + 0.52 <= t < ULT_LAND + 1.0, False):
                events.append(("kfx", n_out, "b", kind, k))
                if kind == "crash":
                    shake_left, shake_amp = max(shake_left, int(10 + 6 * k)), max(shake_amp, 1.2 + 1.0 * k)
                    zpunch = max(zpunch, 0.04 * k)
                elif kind == "settle":
                    shake_left, shake_amp = max(shake_left, 8), max(shake_amp, 1.0 * k)
            xr = CX + X0
            # ==== 舞う蝶（ずっと）
            if f_src % 10 == 0:
                y0_ = rng.uniform(GROUND - 150, GROUND - 30)
                x0_ = camx + (90 if rng.random() < 0.5 else -90)
                fx.add(Butterfly(arc_path((x0_, y0_), (camx + rng.uniform(-80, 80), y0_ + rng.uniform(-40, 30)),
                                          rng.uniform(-30, 30), rng, wob=2.0), int(rng.uniform(70, 110)), rng, glow=0.12))
            # ==== 登場：蝶が渦を巻いて集まる
            if f_src == 0:
                for j in range(22):
                    a_ = rng.uniform(0, math.tau)
                    dl_ = int(j * 1.6)
                    p0_ = (xr + math.cos(a_) * 90, GROUND - 34 + math.sin(a_) * 60)
                    fx.add(Butterfly(arc_path(p0_, (xr + rng.uniform(-6, 6), GROUND - 34 + rng.uniform(-16, 16)),
                                              rng.uniform(-50, 50), rng), fr(APPEAR) - dl_, rng, delay=dl_, glow=0.3))
            if f_src == fr(APPEAR):
                fx.add(fx5.Ring(xr, GROUND, 34, RED[1], 18, sq=0.25))
                fx.add(fx5.Ring(xr, GROUND - 30, 22, VIO[1], 12, sq=1.0))
                fx.add(fx5.Particles(fx5.burst(rng, xr, GROUND - 30, 60, 3.0, EMBER, (14, 30), spread=math.pi),
                                     grav=-0.02, drag=0.95))
                shake_left, shake_amp = 10, 1.6
            if APPEAR + 0.3 <= t < APPEAR + 0.8 and f_src % 3 == 0:          # ふうっと煙を吐く
                fx.add(fx5.Particles([(mouth[0] + 2, mouth[1] + 1, rng.uniform(0.3, 0.7), -rng.uniform(0.1, 0.4), 60,
                                       (170, 160, 170), 2)], drag=0.98, front=True))
            if smoking(p.get("face", "normal"), t) and f_src % 7 == 0:        # 煙草の煙
                fx.add(fx5.Particles([(mouth[0] + rng.uniform(-1, 1), mouth[1], rng.uniform(-0.05, 0.25),
                                       -rng.uniform(0.25, 0.5), 46, (150, 140, 150), 1.5)], drag=0.99, front=False))
            # ==== ① 焔蝶乱舞
            if f_src == fr(BF_CAST - 0.1):
                fx.add(fx5.Ring(hand[0], hand[1], 16, RED[1], 10, sq=1.0))
            if f_src == fr(BF_CAST):
                for th in BF_HITS + [BF_FIN]:
                    nb = 6 if th == BF_FIN else 3
                    for j in range(nb):
                        life_ = fr(th) - fr(BF_CAST) - j
                        fx.add(Butterfly(arc_path((hand[0], hand[1]), (bc[0] + rng.uniform(-4, 4), bc[1] + rng.uniform(-10, 8)),
                                                  rng.uniform(-40, 40), rng, wob=1.5), life_, rng, delay=j,
                                         scale=2 if th == BF_FIN and j < 2 else 1, glow=0.3))
            # ==== ② 幻夢ノ檻
            if f_src == fr(CAGE[0]):
                fx.add(Cage(lambda: (live["bot"][0], 0), 15, fr(CAGE[1] - CAGE[0]) + 2))
                fx.add(fx5.Ring(bc[0], GROUND, 24, VIO[1], 12, sq=0.25))
            if CAGE[0] <= t < SNAP and f_src % 6 == 0:
                fx.add(Bolt((bc[0] + rng.uniform(-14, 14), GROUND), (bc[0] + rng.uniform(-14, 14), GROUND - rng.uniform(20, 46)),
                            life=4, w=1, seed=f_src, branches=0, jit=2, col=VCOL))
            if f_src == fr(SNAP):
                fx.add(fx5.Particles(fx5.burst(rng, bc[0], bc[1], 50, 3.4, [VIO[0], VIO[1], VIO[2], RED[1]], (12, 26),
                                               spread=math.pi), grav=0.06, drag=0.95))
                fx.add(fx5.Particles([(hand[0], hand[1], rng.uniform(-1, 1), -rng.uniform(0.5, 1.5), 12, EMBER[k_ % 4], 1)
                                      for k_ in range(8)], drag=0.92))
            # ==== ③ 蝕の花園
            if f_src == fr(GARDEN):
                fx.add(Garden(bc[0], 54, fr(0.45), fr(GARDEN_HIT + 1.0 - GARDEN), rng))
                fx.add(fx5.Ring(bc[0], GROUND, 50, VIO[1], 16, sq=0.25))
            if GARDEN <= t < GARDEN_HIT and f_src % 4 == 0:
                xx = bc[0] + rng.uniform(-40, 40)
                fx.add(Bolt((xx, GROUND), (bc[0] + rng.uniform(-6, 6), bc[1] + rng.uniform(-8, 14)), life=4, w=1, seed=f_src,
                            branches=1, jit=3, col=VCOL))
            if f_src == fr(GARDEN_HIT):
                fx.add(fx5.Particles(fx5.burst(rng, bc[0], GROUND - 6, 70, 4.0, [VIO[0], VIO[1], RED[1], VIO[2]], (14, 30),
                                               dir=-math.pi / 2, spread=1.5), grav=0.08, drag=0.95))
            # ==== 幻惑：光弾が幻を貫く
            if f_src == fr(SHOT[0]):
                fx.add(Shot((bc[0] - 8, bc[1] - 2), (hip[0] + 2, hip[1] - 14), fr(SHOT[1] - SHOT[0])))
            if f_src == fr(REAL):
                fx.add(fx5.Ring(CX + X_REAL, GROUND, 26, RED[1], 14, sq=0.25))
                fx.add(fx5.Particles(fx5.burst(rng, CX + X_REAL, GROUND - 30, 30, 2.2, EMBER, (10, 22), spread=math.pi),
                                     drag=0.95))
            # ==== ④ 必殺 終焔の蝶
            if f_src == fr(GB_FORM):
                gb = GiantButterfly(hip[0] + 6, GROUND - 98, 36, fr(0.6), fr(ULT_LAND - GB_FORM) + 2, rng)
                fx.add(gb)
                fx.add(fx5.Particles(fx5.burst(rng, hip[0] + 6, GROUND - 98, 60, 2.6, EMBER, (16, 30), spread=math.pi),
                                     grav=-0.01, drag=0.96))
            if GB_FORM <= t < GB_GO and f_src % 3 == 0:                   # 蝶が吸い寄せられて巨大な蝶になる
                a_ = rng.uniform(0, math.tau)
                p0_ = (hip[0] + 6 + math.cos(a_) * 90, GROUND - 98 + math.sin(a_) * 60)
                fx.add(Butterfly(arc_path(p0_, (hip[0] + 6, GROUND - 98), rng.uniform(-30, 30), rng), 18, rng, burst=False))
            if gb is not None and not gb.dead:
                if t < GB_GO:
                    gb.move(hip[0] + 6, GROUND - 98 + 3 * math.sin(n_out * 0.1))
                else:
                    u_ = min(1.0, (t - GB_GO) / (ULT_LAND - GB_GO))
                    u_ = u_ * u_
                    gb.move(hip[0] + 6 + (bc[0] - hip[0] - 6) * u_, GROUND - 98 + (bc[1] - GROUND + 98) * u_)
            if fr(ULT_LAND + 0.4) <= f_src < fr(END) and f_src % 4 == 0:     # 着弾の跡から上る火の粉と煙
                xx = CX + X_ULT + rng.uniform(-10, 10)
                fx.add(fx5.Particles([(xx, GROUND - 4, rng.uniform(-0.2, 0.2), -rng.uniform(0.4, 0.9), 44,
                                       [RED[2], (90, 80, 110), (90, 80, 110)][int(rng.integers(3))], 1.5)], drag=0.99))
            # ==== 決め：蝶が舞い上がる
            if f_src == fr(10.80):
                for j in range(20):
                    p0_ = (hip[0] + rng.uniform(-30, 30), GROUND - rng.uniform(0, 10))
                    fx.add(Butterfly(arc_path(p0_, (p0_[0] + rng.uniform(-40, 40), p0_[1] - rng.uniform(60, 140)),
                                              rng.uniform(-30, 30), rng, wob=2), int(rng.uniform(50, 80)), rng,
                                     delay=int(rng.uniform(0, 10))))
            fx.update()
            vb.step_warps()

        # ---- カメラ（縦）
        tx_, tw_ = cam_target(t, hip[0], bx)
        camx += (tx_ - camx) * (0.25 if t < 0.3 else 0.10)
        camw += (tw_ - camw) * 0.10
        w_ = camw / (1 + zpunch + (0.04 if stopped else 0.0))
        if not stopped:
            zpunch *= 0.86
        cx_ = camx
        cy_off = 0.0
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
            for tb, s_ in [(APPEAR, 0.4), (ULT_LAND, 1.0), (GARDEN_HIT, 0.3)]:
                if tb <= t < tb + 0.2:
                    fl_ = max(fl_, s_ * (1 - (t - tb) / 0.2))
            dark = 0.0
            if GB_FORM <= t < ULT_LAND + 0.5:
                dark = min(1.0, (t - GB_FORM) / 0.3) * (1 - max(0.0, (t - ULT_LAND) / 0.5))
            a = np.asarray(bg).astype(np.float32)
            a[..., :3] = a[..., :3] * 0.7 + np.array([70, 10, 34]) * 0.3            # 魔女の夜：赤紫に寄せる
            a[..., :3] *= (1 - 0.5 * dark)
            if fl_ > 0:
                a[..., :3] += (np.array([255, 170, 140]) - a[..., :3]) * (0.45 * fl_)
            bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
            L = fx5.Layer(bg.size)
            fx.draw(L)
            st = Image.new("RGBA", bg.size)
            st.alpha_composite(L.back_im)
            bim, (bax, bay) = bot.sprite(bP)
            if brot:
                bim = bim.rotate(-brot, resample=Image.NEAREST, center=(bax, bay - 12))
            st.alpha_composite(bim, (int(round(bx - bax)), int(round(GROUND + by - bay - 2 + bot.lying_offset(bP)))))
            if visible(t):
                body = im
                if t < APPEAR + 0.25:                                        # 炎の中から姿をなす
                    body = Image.blend(im, silhouette(im, (255, 120, 90, 255)), 1 - (t - APPEAR) / 0.25)
                elif REAL <= t < REAL + 0.2:
                    body = Image.blend(im, silhouette(im, (255, 120, 90, 255)), 1 - (t - REAL) / 0.2)
                elif GB_FORM <= t < GB_GO and (n_out // 3) % 4 == 0:
                    body = Image.blend(im, silhouette(im, (255, 150, 130, 255)), 0.22)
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
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (255, 220, 210, 255)), 0.5)
            if invert:
                a = np.array(frame)
                a[..., :3] = 255 - a[..., :3]
                frame = Image.fromarray(a, "RGBA")
            if 0.95 <= t < 2.0:                                              # 名前の板（右下）
                u = min(1.0, (t - 0.95) / 0.2)
                ox = int(VW_ - (plate.width + 24) * (1 - (1 - u) ** 3))
                pl = plate
                if t >= 1.8:
                    pl = plate.copy()
                    pl.putalpha(Image.fromarray((np.asarray(plate.getchannel("A")) * (1 - (t - 1.8) / 0.2)).astype(np.uint8)))
                frame.alpha_composite(pl, (ox, VH_ - plate.height - 30))
            cur = [x_ for x_ in titles if x_[0] <= t]
            if cur:
                t0, tt, hold = cur[-1]
                tt.draw(frame, int(round((t - t0) * FPS)), hold, side=-1, y=40, margin=24)
            if cut_left > 0:                                                 # カットイン（横の絵を幅に合わせて中ほどへ）
                cf = cut.frame(CUT_N - cut_left)
                dim = cf.getpixel((2, 2))[3]
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, dim)))
                cf = cf.resize((VW_, int(1080 * VW_ / 1920)), Image.BICUBIC)
                frame.alpha_composite(cf, (0, (VH_ - cf.height) // 2))
            fade = max(0.0, min(1.0, (t - (END - 0.5)) / 0.5))
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1.0, fade)))))
            full = bands.copy()
            full.alpha_composite(frame, (0, VTOP))
            if only is None:
                write(full.convert("RGB").tobytes())
            else:
                write((f_src + (CUT_N - cut_left) / 100 if cut_left > 0 else f_src + (0.5 if stop_left > 0 else 0), full))
        for sk_ in shocks:
            sk_[2] += 1
        shocks = [s_ for s_ in shocks if s_[2] < 14]
        track.append((f_src, {"r": hip[0], "b": bx}, cx_, w_))
        flash = max(0, flash - 1)
        n_out += 1
        if cut_left > 0:
            cut_left -= 1
        elif stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track, events


# ================================================================== 音
def cues():
    C = []
    add = lambda t, name, who="c", s=1.0, end=None: C.append((t, name, who, s, end))
    add(0.0, "s.mukyo.in", "r", 0.6)
    add(0.05, "r.clone", "r", 0.7)
    add(APPEAR - 0.05, "r.appear", "r", 1.0)
    add(APPEAR + 0.3, "s.tail", "r", 0.4)
    add(0.95, "ui.name", "c", 0.8)
    add(0.95, "c.swing", "b", 0.3)
    add(1.45, "s.cast", "r", 0.9)
    add(BF_CAST, "r.clone", "r", 0.8)
    add(CAGE[0], "r.circle.appear", "b", 0.9)
    add(CAGE[0] + 0.05, "s.col.rumble", "b", 0.5, SNAP)
    add(SNAP - 0.02, "s.ping", "r", 0.8)
    add(GARDEN - 0.1, "s.cast", "r", 0.8)
    add(GARDEN, "s.col.rise", "b", 0.7, GARDEN_HIT)
    add(SHOT[0], "r.laser.fire", "b", 0.6)
    add(REAL, "r.appear", "r", 0.8)
    add(REAL + 0.05, "s.mukyo.in", "r", 0.4)
    add(GB_FORM, "r.ult.riser", "r", 0.9)
    add(GB_FORM + 0.05, "r.ult.charge", "r", 0.9, GB_GO)
    add(GB_GO, "r.ult.fire", "r", 1.0)
    add(GB_GO + 0.05, "r.laser.travel", "r", 0.7)
    add(ULT_LAND + 0.3, "r.rain", "c", 0.25, END - 0.4)
    add(10.6, "hit.light", "b", 0.4)
    add(10.80, "r.clone", "r", 0.6)
    add(11.2, "r.laser.fade", "b", 0.6)
    return C


HIT_SOUNDS = {
    "bfly": [("k.shard.hit", 0.9), ("hit.crystal", 0.4)],
    "bfly2": [("k.shard.hit", 1.1), ("r.laser.impact", 0.9)],
    "cage": [("k.barrier.break", 1.0), ("s.col.crack", 0.7)],
    "garden": [("s.col.crack", 1.0), ("k.barrier.break", 0.8), ("r.laser.impact", 0.7)],
    "illusion": [("illusion.pierce", 1.2)],
    "ult": [("r.final", 1.3), ("k.star.shatter", 1.0), ("r.laser.impact", 1.3)],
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
                    mix.play("c.step", i / FPS, pan_at(i, who), 0.3)
                    last[who] = i
            else:
                mix.play("c.land", i / FPS, pan_at(i, who), 0.5)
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
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.3, 0.7, 1.0, 1.6, 1.96, 2.3, 3.5, 4.23, 5.2, 5.76, 6.4, 6.9,
                                                      7.9, 8.3, 8.7, 8.87, 9.3, 10.2, 10.9, 11.3]
        sheet(ts, os.path.join(out, "revana_showcase_sheet.png"))
        return
    silent = os.path.join(out, "_revana_showcase_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                           "-crf", "17", silent], stdin=subprocess.PIPE)
    n, track, events = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    wav = os.path.join(out, "revana_showcase_sfx.wav")
    print("音：", make_audio(track, n, events, wav))
    # 冒頭に必殺の着弾を見せてから本編へ（映像と音を同じ所で切ってつなぐ）
    first = {}
    for i, rec in enumerate(track):
        first.setdefault(rec[0], i)
    a, b = first[fr(COLD[0])], first[fr(COLD[1])]
    fc = (f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v1];"
          f"[0:v]trim=start_frame=0,setpts=PTS-STARTPTS[v2];"
          f"[1:a]atrim=start={a / FPS}:end={b / FPS},asetpts=PTS-STARTPTS[a1];"
          f"[1:a]atrim=start=0,asetpts=PTS-STARTPTS[a2];"
          f"[v1][a1][v2][a2]concat=n=2:v=1:a=1[v][a]")
    dst = os.path.join(out, "revana_showcase.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-filter_complex", fc,
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", dst], check=True)
    os.remove(silent)
    print(f"{n + b - a}フレーム = {(n + b - a) / FPS:.2f}秒 → {dst}")


if __name__ == "__main__":
    main()
