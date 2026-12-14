# -*- coding: utf-8 -*-
"""128px のミア（ポーズ集をドット絵にしたもの）の動きテスト。縦専用 1080×1920・60fps・効果音つき。

舞台は今までの 2 倍の細かさ（640×480）で組む。ミアは 128px の絵をそのまま、bot君と背景は 2 倍に拡大。
6 枚のポーズを、格闘ゲームのように「決めのコマを切り替える」形で動かす（コマの間は残像・揺れ・煙でつなぐ）。

  0.0   構え → 踏み込み
  0.5   左右の連打 3 発（構え↔パンチ）
  1.05  上段蹴りで押し返す
  1.9   bot君の電撃で被弾 → 後ろへ滑る
  2.6   跳んで間合いを詰め → 3.25 決めの一撃で舞台の端まで

  python3 mia_hd_test.py           → out/mia_hd_test.mp4
  python3 mia_hd_test.py --sheet   → out/mia_hd_test_sheet.png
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
import stage
import ui_kit
from anim import FPS, GROUND, TOP, bloom, SHAKE
from knockfx import Puffs
from mia_fx import KI, DARK, Streak, Arc, BackRing, ImpactSpark, burst
from noa_fx import city_stage, Bolt

HERE = os.path.dirname(os.path.abspath(__file__))
OW, OH = 1080, 1920
VW_, VH_ = 1080, 1350
VTOP = 300
HOOK = ("ドット絵オリジナルキャラ", "設定画から作った新しいミア")
K = 2                                   # 舞台の細かさ（今までの 2 倍）
G2 = GROUND * K
END = 5.2
COLD = (3.12, 3.75)

# ポーズ：ファイル名 → 腰の x（絵の左からのドット数）。足もとは絵の下端
POSES = {"stance": 44, "punch": 56, "kick": 42, "hit": 60, "jump": 37, "finish": 38}
SPR = {k: Image.open(os.path.join(HERE, "ref", "mia_pose_px", k + ".png")).convert("RGBA") for k in POSES}

# ミアの動き：(時刻, ポーズ, x, y)（x は舞台の 2 倍座標、y は足もとの高さ：負で宙）。次のキーまで位置は補間、ポーズは切り替え
MK = [(0.00, "stance", 250, 0), (0.30, "stance", 250, 0), (0.42, "stance", 300, 0),
      (0.50, "punch", 304, 0), (0.58, "stance", 302, 0), (0.66, "punch", 306, 0), (0.74, "stance", 304, 0),
      (0.82, "punch", 310, 0), (0.98, "stance", 308, 0), (1.05, "kick", 318, 0), (1.30, "kick", 318, 0),
      (1.42, "stance", 316, 0), (2.02, "stance", 316, 0),
      (2.05, "hit", 312, 0), (2.40, "hit", 280, 0), (2.55, "stance", 278, 0),
      (2.62, "jump", 292, -40), (2.85, "jump", 340, -74), (3.10, "jump", 378, -10), (3.14, "stance", 382, 0),
      (3.25, "finish", 392, 0), (4.30, "finish", 392, 0), (4.45, "stance", 388, 0), (END + 1, "stance", 388, 0)]
JABS = [0.50, 0.66, 0.82]
KICK = 1.05
ZAP = 1.92
HIT_ME = 2.05
STRIKE = 3.25
HITS = [(t, "jab", 1, 3) for t in JABS] + [(KICK, "kick", 2, 6), (HIT_ME, "me", 2, 5), (STRIKE, "final", 3, 12)]

# bot君：(時刻, x, y, ポーズ, 回転)
BK = [(0.0, 380, 0, "idle", 0), (0.50, 380, 0, "hit", 0), (0.62, 384, 0, "hit", 0), (0.82, 388, 0, "hit", 0),
      (1.05, 392, 0, "launch", 0), (1.30, 452, 0, "hit", 0), (1.55, 456, 0, "idle", 0), (1.80, 456, 0, "taunt", 0),
      (2.10, 456, 0, "taunt", 0), (2.50, 456, 0, "idle", 0), (3.25, 456, 0, "launch", 0), (99, 456, 0, "launch", 0)]


def m_state(t):
    for a, b in zip(MK, MK[1:]):
        if a[0] <= t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = 1 - (1 - u) ** 2
            return a[1], a[2] + (b[2] - a[2]) * u, a[3] + (b[3] - a[3]) * u
    return MK[-1][1], MK[-1][2], MK[-1][3]


def knock(u, d=120, h=40):
    """決めの一撃の吹き飛び：u 秒 → (x のずれ, 高さ, 状態)"""
    P = [(0.0, 0.0, 0.0), (0.12, 0.45, -h * 0.7), (0.26, 0.66, 0.0), (0.40, 0.82, -h * 0.35), (0.52, 0.92, 0.0),
         (0.95, 1.0, 0.0)]
    for a, b in zip(P, P[1:]):
        if a[0] <= u < b[0]:
            v = (u - a[0]) / (b[0] - a[0])
            x = a[1] + (b[1] - a[1]) * v
            y = a[2] + (b[2] - a[2]) * math.sin(math.pi * v) if a[2] == 0 and b[2] == 0 else a[2] + (b[2] - a[2]) * v
            return d * x, y, "fly" if u < 0.52 else "skid"
    return d, 0.0, "down"


def b_state(t):
    if t >= STRIKE:
        dx, y, st = knock(t - STRIKE)
        name = {"fly": "tumble", "skid": "down"}[st] if st != "down" else ("down" if t < 4.6 else "getup" if t < 4.9 else "idle")
        rot = int(-720 * min(1.0, (t - STRIKE) / 0.5)) if st == "fly" else 0
        return 456 + dx, y, name, rot
    for a, b in zip(BK, BK[1:]):
        if a[0] <= t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = 1 - (1 - u) ** 2
            return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, a[3], a[4]
    return BK[-1][1], 0, BK[-1][3], 0


def quake(fx, rng, x, k, d=0):
    fx.add(Gash(x, k))
    pts = []
    for _ in range(int(10 + 6 * k)):
        an = rng.uniform(-0.1, 1.2)
        side = d if (d and rng.random() < 0.7) else (1 if rng.random() < 0.5 else -1)
        v = rng.uniform(1.2, 3.0) * k * K
        pts.append((x + rng.uniform(-8, 8), G2 - rng.uniform(2, 8), side * v * math.cos(an), -v * math.sin(an) * 0.35,
                    rng.uniform(3, 6), rng.uniform(8, 14) * (0.6 + 0.25 * k)))
    fx.add(Puffs(rng, pts, front=True, life=(28, 54)))
    rock = [(54, 48, 66), (92, 84, 108), (132, 124, 148)]
    fx.add(fx5.Particles([(x + rng.uniform(-12, 12), G2 - 2, rng.uniform(-2.2, 2.2) * k * 1.4, -rng.uniform(3, 7) * k,
                           int(rng.uniform(30, 50)), rock[int(rng.integers(3))], int(rng.integers(2, 4)))
                          for _ in range(int(8 + 8 * k))], grav=0.3, drag=0.98))


class Gash(fx5.Effect):
    """床のくぼみとひび（2 倍の舞台用）"""

    def __init__(self, x, k, life=400):
        rng = np.random.default_rng(int(x))
        self.x, self.k, self.life = x, k, life
        self.cr = []
        for j in range(int(4 + 3 * k)):
            sd = 1 if j % 2 else -1
            pts = [(x + sd * rng.uniform(4, 10), G2 + 1)]
            for _ in range(5):
                pts.append((pts[-1][0] + sd * rng.uniform(5, 12) * k, G2 + 1 + rng.uniform(0, 5)))
            self.cr.append(pts)

    def update(self):
        self.t += 1
        self.dead = self.t >= self.life

    def draw(self, L):
        g = min(1.0, self.t / 5)
        w = 16 * self.k * g
        L.back.ellipse([self.x - w, G2 - 2, self.x + w, G2 + 6], fill=fx5.rgba((30, 26, 40), 210))
        L.back.line([(self.x - w * 0.8, G2 - 2), (self.x + w * 0.8, G2 - 2)], fill=fx5.rgba((132, 124, 148), 170), width=2)
        for pts in self.cr:
            L.back.line(pts[:max(2, int(6 * g))], fill=fx5.rgba((20, 16, 30), 240), width=2)


def bands():
    im = Image.new("RGBA", (OW, OH), (10, 8, 16, 255))
    a = ui_kit.dot_label(HOOK[0], 36, (255, 240, 200), bg=(70, 50, 10))
    b = ui_kit.text(HOOK[1], ui_kit.MINCHO, 88, bands=ui_kit.GOLD_SOFT, edge=ui_kit.INK, rim=(120, 70, 200))
    if b.width > OW - 40:
        b = b.resize((OW - 40, int(b.height * (OW - 40) / b.width)), Image.LANCZOS)
    y = (VTOP - a.height - b.height - 14) // 2 + 4
    im.alpha_composite(a, ((OW - a.width) // 2, y))
    im.alpha_composite(b, ((OW - b.width) // 2, y + a.height + 14))
    d = ImageDraw.Draw(im)
    d.rectangle([0, VTOP - 6, OW, VTOP - 1], fill=(240, 196, 60, 255))
    d.rectangle([0, VTOP + VH_, OW, VTOP + VH_ + 5], fill=(150, 90, 230, 255))
    return im


def tint(im, col, a):
    arr = np.asarray(im).astype(np.float32)
    arr[..., :3] = arr[..., :3] * 0.3 + np.array(col) * 0.7
    arr[..., 3] *= a
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")


def fr(t):
    return int(round(t * FPS))


def build(write, only=None):
    bg1 = city_stage(stage.background_ruins(TOP).size).convert("RGBA")
    bg = bg1.resize((bg1.width * K, bg1.height * K), Image.NEAREST)
    SW, SH = bg.size
    rng = np.random.default_rng(5)
    fx = fx5.FXSet()
    hits = {fr(t): (k, fl, st, t) for t, k, fl, st in HITS}
    band = bands()
    f_src, stop_left, n_out = 0, 0, 0
    camx, camw = 330.0, 250.0
    shake_left = shake_amp = 0
    sh_i = 0
    hist = []
    prev_x = None
    track = []
    flash_m = flash_b = 0
    while f_src <= fr(END):
        t = f_src / FPS
        new = None
        if f_src in hits and stop_left == 0:
            new = hits.pop(f_src)
            stop_left = new[2]
        stopped = stop_left > 0
        pose, mx, my = m_state(t)
        spr = SPR[pose]
        ax = POSES[pose]
        bob = 1 if pose == "stance" and (f_src // 20) % 2 else 0
        mxy = (int(round(mx - ax)), int(round(G2 + my - spr.height + 2 + bob)))
        vx = 0.0 if prev_x is None or stopped else mx - prev_x
        prev_x = mx
        if not stopped:
            hist = (hist + [(spr, mxy, abs(vx))])[-5:]
        bx, by, bname, brot = b_state(t)
        bc = (bx, G2 + by - 44)
        hand = (mx - ax + spr.width - 3, mxy[1] + 30)
        if new:
            kind, fl, st, th = new
            if kind == "me":
                flash_m = 4
                fx.add(ImpactSpark(rng, mx + 8, mxy[1] + 40, -1, 2, [(220, 240, 255), (120, 200, 255), (40, 90, 200)]))
                shake_left, shake_amp = 10, 2.0
            else:
                flash_b = 3
                hp = (bc[0] - 10, bc[1] - (10 if kind != "kick" else 30))
                ang = -0.6 if kind == "kick" else (-0.25 if kind == "final" else 0.0)
                fx.add(ImpactSpark(rng, hp[0], hp[1], 1, fl, KI, ang))
                if fl >= 2:
                    fx.add(BackRing(hp[0], hp[1], 20 + 16 * fl, KI[1], 8 + 2 * fl, sq=1.0))
                    fx.add(burst(rng, *hp, 20 + 10 * fl, 5.0, [KI[1], KI[2], (150, 140, 164), (110, 102, 128)], (12, 26),
                                 dir=ang, spread=0.7, grav=0.2, size=(1, 3)))
                    shake_left, shake_amp = 8 + 5 * fl, 1.0 + 0.8 * fl
                else:
                    shake_left, shake_amp = 2, 0.6
                if kind == "final":
                    for r_, l_, c_ in ((90, 20, KI[0]), (160, 28, KI[1])):
                        fx.add(BackRing(hp[0], hp[1], r_, c_, l_, sq=0.7))
                    quake(fx, rng, bc[0] - 10, 2.0, d=1)
                    shake_left, shake_amp = 30, 3.5
        if not stopped:
            if f_src in (fr(0.30), fr(2.55), fr(3.14)):                     # 踏み込み・着地の土埃
                fx.add(Puffs(rng, [(mx - 10 + rng.uniform(-6, 6), G2 - 3, -rng.uniform(1, 3), -rng.uniform(0.2, 1), 3,
                                    rng.uniform(7, 12)) for _ in range(8)], front=False, life=(24, 44)))
            for tj in JABS + [STRIKE]:
                if f_src == fr(tj) - 1:
                    fx.add(Streak(hand[0], hand[1], 1, 40 if tj != STRIKE else 70, 8, 3 if tj != STRIKE else 5, KI))
            if f_src == fr(ZAP):                                              # bot君の反撃：アンテナから電撃
                fx.add(Bolt((bx, G2 - 110), (mx + 10, mxy[1] + 50), life=10, w=2, seed=7, branches=3, jit=6,
                            col=[(0, 0, 0), (230, 245, 255), (130, 210, 255), (40, 110, 220)]))
            if HIT_ME <= t < 2.4 and f_src % 3 == 0:                          # 被弾で後ろへ滑る
                fx.add(Puffs(rng, [(mx + 16, G2 - 3, rng.uniform(0.2, 1.2), -rng.uniform(0.1, 0.6), 2, rng.uniform(5, 9))],
                             front=False, life=(20, 36)))
            if STRIKE + 0.26 <= t < STRIKE + 0.52 and f_src % 2 == 0:          # 舞台を削って滑る
                fx.add(Puffs(rng, [(bx - 10, G2 - 3, -rng.uniform(0.2, 1.0), -rng.uniform(0.2, 1.2), 3, rng.uniform(8, 14))],
                             front=True, life=(26, 50)))
            if f_src == fr(STRIKE + 0.26):
                quake(fx, rng, bx, 1.1, d=1)
            fx.update()
        # カメラ：2 人の中間。決めの一撃では吹き飛ぶ先へ
        left_ = mx - ax - 10
        right_ = bx + 50 if t < STRIKE else min(bx + 50, 640)
        tx = (left_ + right_) / 2
        tw = max(200.0, right_ - left_ + 30)
        camx += (tx - camx) * 0.12
        camw += (tw - camw) * 0.1
        cx_, cy_ = camx, 0.0
        if 2.6 <= t < 3.15:
            cy_ -= 50 * math.sin(math.pi * (t - 2.6) / 0.55)
        if shake_left > 0:
            dx, dy = SHAKE[sh_i % len(SHAKE)]
            sh_i += 1
            cx_ += dx * shake_amp * K * min(1, shake_left / 10)
            cy_ += dy * shake_amp * K * min(1, shake_left / 10)
            shake_left -= 1
        w_ = camw
        h_ = w_ * VH_ / VW_
        x0 = min(max(0.0, cx_ - w_ / 2), SW - w_)
        y1 = min(SH, G2 + 50 + cy_)
        y0 = max(0.0, y1 - h_)
        box = (x0, y0, x0 + w_, y0 + h_)
        if only is None or f_src in only:
            st = bg.copy()
            L2 = fx5.Layer((SW, SH))
            fx.draw(L2)
            st.alpha_composite(L2.back_im)
            P = bot.pose(bname, t)
            if bname in ("hit", "launch", "tumble"):
                P["flip"] = True
            if flash_b > 0:
                P["flash"] = True
            bim, (bax, bay) = bot.sprite(P, scale=K)
            if brot:
                bim = bim.rotate(-brot, resample=Image.NEAREST, center=(bax, bay - 24))
            st.alpha_composite(bim, (int(round(bx - bax)), int(round(G2 + by - bay - 4 + bot.lying_offset(P) * K))))
            if len(hist) > 3 and hist[-1][2] > 3 and not stopped:              # 氣の残像
                for j, a_ in ((3, 0.2), (2, 0.3), (1, 0.45)):
                    g, gxy, _ = hist[-1 - j]
                    st.alpha_composite(tint(g, KI[1], a_), gxy)
            body = spr
            if flash_m > 0:
                body = tint(spr, (255, 255, 255), 1.0)
            st.alpha_composite(body, mxy)
            st.alpha_composite(L2.front_im)
            frame = st.resize((VW_, VH_), Image.NEAREST, box=box)
            sc = VW_ / w_
            for gx, gy, rad, s_ in L2.glows:
                if s_ > 0.04 and rad > 0:
                    frame.alpha_composite(bloom((VW_, VH_), (gx - box[0]) * sc, (gy - box[1]) * sc, rad * sc, min(0.5, s_ * 0.5)))
            if new and new[1] >= 2:
                frame = Image.blend(frame, Image.new("RGBA", frame.size, (255, 244, 214, 255)), 0.14)
            fade = max(0.0, (t - (END - 0.4)) / 0.4)
            if fade > 0:
                frame.alpha_composite(Image.new("RGBA", frame.size, (0, 0, 0, int(255 * min(1, fade)))))
            full = band.copy()
            full.alpha_composite(frame, (0, VTOP))
            write(full.convert("RGB").tobytes() if only is None else (f_src, full))
        track.append(f_src)
        flash_m, flash_b = max(0, flash_m - 1), max(0, flash_b - 1)
        n_out += 1
        if stop_left > 0:
            stop_left -= 1
        else:
            f_src += 1
    return n_out, track


def make_audio(track, n, wav):
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, "sfx"))
    spec = importlib.util.spec_from_file_location("sfx_engine", os.path.join(HERE, "sfx", "engine.py"))
    engine = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    first = {}
    for i, f in enumerate(track):
        first.setdefault(f, i)
    at = lambda t: first.get(fr(t), len(track) - 1) / FPS
    mix = engine.Mixer()
    mix.play("k.dash", at(0.30), -0.3, 0.9)
    for t in JABS:
        mix.play("c.swing", at(t - 0.03), -0.1, 0.5)
        mix.play("k.palm.hit", at(t), 0.1, 0.9)
    mix.play("c.swing", at(KICK - 0.04), 0.0, 0.7)
    mix.play("k.kick.hit", at(KICK), 0.1, 1.2)
    mix.play("k.wave.hit", at(KICK), 0.1, 0.6)
    mix.play("c.skid", at(KICK + 0.05), 0.4, 0.6)
    mix.play("hit.light", at(1.80), 0.3, 0.4)
    mix.play("r.laser.fire", at(ZAP), 0.2, 0.8)
    mix.play("k.palm.hit", at(HIT_ME), -0.1, 1.0)
    mix.play("c.skid", at(HIT_ME + 0.05), -0.2, 0.6)
    mix.play("c.jump", at(2.62), 0.0, 1.0)
    mix.play("c.land", at(3.14), 0.1, 0.9)
    mix.play("c.swing_heavy", at(STRIKE - 0.05), 0.1, 1.0)
    for name, s in (("k.palm.hit", 1.3), ("r.laser.impact", 1.3), ("k.star.shatter", 0.8), ("c.crash", 1.0)):
        mix.play(name, at(STRIKE), 0.2, s)
    mix.play("c.crash", at(STRIKE + 0.26), 0.5, 0.9)
    mix.play("c.skid", at(STRIKE + 0.28), 0.6, 0.8)
    mix.play("c.rubble", at(STRIKE + 0.6), 0.6, 0.6)
    return mix.render(wav, n / FPS)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        ts = [0.2, 0.44, 0.50, 0.66, 0.84, 1.05, 1.2, 1.95, 2.10, 2.35, 2.75, 3.1, 3.25, 3.4, 3.7, 4.5]
        want = {fr(t) for t in ts}
        got = {}
        build(lambda x: got.setdefault(x[0], x[1].resize((270, 480))), only=want)
        keys = sorted(got)
        o = Image.new("RGB", (270 * 8, 500 * ((len(keys) + 7) // 8)))
        d = ImageDraw.Draw(o)
        for i, k in enumerate(keys):
            o.paste(got[k].convert("RGB"), ((i % 8) * 270, (i // 8) * 500 + 20))
            d.text(((i % 8) * 270 + 4, (i // 8) * 500 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        o.save(os.path.join(out, "mia_hd_test_sheet.png"))
        return
    silent = os.path.join(out, "_mia_hd_video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", silent],
                          stdin=subprocess.PIPE)
    n, track = build(ff.stdin.write)
    ff.stdin.close()
    ff.wait()
    wav = os.path.join(out, "mia_hd_test_sfx.wav")
    print("音：", make_audio(track, n, wav))
    first = {}
    for i, f in enumerate(track):
        first.setdefault(f, i)
    a, b = first[fr(COLD[0])], first[fr(COLD[1])]
    fc = (f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v1];[0:v]trim=start_frame=0,setpts=PTS-STARTPTS[v2];"
          f"[1:a]atrim=start={a / FPS}:end={b / FPS},asetpts=PTS-STARTPTS[a1];[1:a]atrim=start=0,asetpts=PTS-STARTPTS[a2];"
          f"[v1][a1][v2][a2]concat=n=2:v=1:a=1[v][a]")
    dst = os.path.join(out, "mia_hd_test.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-filter_complex", fc, "-map", "[v]",
                    "-map", "[a]", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac",
                    "-b:a", "256k", "-movflags", "+faststart", dst], check=True)
    os.remove(silent)
    print(f"{n + b - a}フレーム = {(n + b - a) / FPS:.2f}秒 → {dst}")


if __name__ == "__main__":
    main()
