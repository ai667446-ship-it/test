# -*- coding: utf-8 -*-
"""鳴海 しずく：HD スプライトの品質改善サンプル（登場 → 待機の構え → 技 → 勝利ポーズ）。約 8.8 秒・60fps・1920×1080。

  python3 shizuku_hd_sample.py           → out/shizuku_hd_sample.mp4 と out/shizuku_hd_compare.png
  python3 shizuku_hd_sample.py --sheet   → out/shizuku_hd_sample_sheet.png

  0.3  登場：音が消えた舞台に「ぽん」と一つの波紋 → 輪が一点へ縮み、白い光の中から宙に浮いた姿で現れる
       （髪がふわりと持ち上がる）→ ゆっくり降りて爪先から着地、足もとに波紋 → 目を開く
  2.3  待機の構え：足をそろえて軽く立ち、前の手は胸の前で手のひらを開き、後ろの手は耳もと（音を聴く仕草）。
       体がゆっくり左右に揺れ、前の手がふわりと上下する
  4.5  技（響刃）：手を胸へ引く → 手のひらを突き出し、音の刃が波になって飛ぶ
  5.9  勝利：くるりと一回転（髪が大きく流れる）→ 耳飾りに指を添えて目を閉じ、大きな波紋が一つ広がる
       → 星の輪がきらめいて、決めの静止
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
import shizuku
import stage
import vibe_fx as vb
from anim import FPS, GROUND, TOP, MKey, OUT_W, OUT_H
from fight3 import STANCE, CROUCH, PALM, W
from fight5 import LEGS, CX, fr
from legs import resolve
from rig import P
from yuto_hd_sample import sample, compose_hd, label, ik, body_frame, HD, SW, SH, L1, L2

HERE = os.path.dirname(os.path.abspath(__file__))
G = 0.0
END = 8.8
GOLD = (255, 214, 96)
SKY = (150, 196, 250)
CORAL = (248, 160, 180)

PING = 0.30
CONV = (0.45, 0.90)
APPEAR = 0.90
LAND = 1.62
OPEN = 1.80
IDLE0, IDLE1 = 2.30, 4.40
CAST = 4.72
V0 = 5.90
SPIN = (6.25, 6.62)
LISTEN = 7.05
FREEZE = 7.65

X0 = -40

# ---- しずくのポーズ（左向きで書く。腕の角度 90＝下 180＝前 270＝上）
Z_FLOAT = W(STANCE, lean=-4, hip=(0, -27.6), f_foot=(-2, 2.5), b_foot=(3, 1.5), f_up=125, f_low=140, b_up=55, b_low=45,
            face="closed", hair=-2.5, cape=-1.5)
Z_LAND = W(CROUCH, lean=8, hip=(0, -24.5), f_foot=(-4, G), b_foot=(4, G), f_up=110, f_low=120, b_up=70, b_low=60,
           face="closed", hair=1.0)
Z_IDLE = W(STANCE, lean=-2, hip=(0, -27.0), f_foot=(-4, G), b_foot=(5, G), f_up=150, f_low=192, face="normal",
           ik_b="ear")
Z_PRE = W(Z_IDLE, lean=-6, f_up=120, f_low=330, face="normal", hair=0.5)
Z_CAST = W(PALM, lean=10, hip=(-2, -25.8), f_foot=(-10, G), b_foot=(6, G), f_up=182, f_low=184, face="shout",
           ik_b=None, b_up=60, b_low=40, hair=2.5, cape=2.0)
Z_CAST2 = W(Z_CAST, lean=8, face="normal", hair=1.0, cape=0.5)
Z_DIP = W(Z_IDLE, lean=4, hip=(0, -25.6), face="closed", ik_b=None, b_up=70, b_low=60, f_up=120, f_low=140)
Z_SPIN = W(STANCE, lean=-3, hip=(0, -27.8), f_foot=(-3, G), b_foot=(3, G), f_up=130, f_low=150, b_up=60, b_low=50,
           face="closed", hair=4.0, cape=3.0)
Z_WIN = W(STANCE, lean=-5, hip=(0, -27.2), f_foot=(-3, G), b_foot=(5, G), face="closed", ik_f="ear",
          b_up=100, b_low=40, hair=0.0)
Z_WIN2 = W(Z_WIN, face="normal")


def keys():
    k = []
    add = lambda *a, **kw: k.append(MKey(*a, **kw))
    add(0.00, Z_FLOAT, (X0, -12))
    add(APPEAR, Z_FLOAT, (X0, -12))
    add(LAND - 0.06, W(Z_FLOAT, hair=-1.0), (X0, -0.5), ease="out")       # ゆっくり降りる
    add(LAND, Z_LAND, (X0, 0), ease="in")                                 # 爪先から着地して沈む
    add(OPEN, W(Z_LAND, face="normal", lean=4, hip=(0, -26.0)), (X0, 0), ease="out")
    add(IDLE0, Z_IDLE, (X0, 0), ease="io")
    add(IDLE1, Z_IDLE, (X0, 0))
    add(CAST - 0.12, Z_PRE, (X0 + 1, 0), ease="out")                      # 響刃：手を胸へ
    add(CAST, Z_CAST, (X0 + 4, 0), ease="out2")
    add(CAST + 0.40, Z_CAST2, (X0 + 4, 0), ease="out")
    add(5.55, Z_IDLE, (X0 + 2, 0), ease="io")
    add(V0, Z_IDLE, (X0 + 2, 0))
    add(SPIN[0], Z_DIP, (X0 + 2, 0), ease="io")                           # 予備動作：小さく沈む
    add((SPIN[0] + SPIN[1]) / 2, Z_SPIN, (X0 + 2, -2.0), ease="out")       # くるり（ふわっと浮く）
    add(SPIN[1], W(Z_SPIN, hair=2.0, cape=1.5), (X0 + 2, 0), ease="in")
    add(LISTEN - 0.05, Z_WIN, (X0 + 2, 0), ease="out")                    # 耳飾りに指を添える
    add(FREEZE - 0.1, Z_WIN2, (X0 + 2, 0), ease="io")
    add(END + 1, Z_WIN2, (X0 + 2, 0))
    return k


def apply_ik_s(r):
    T = body_frame(r)
    ear = T(20.5, -0.6)
    if r.get("ik_b") == "ear":
        r["b_up"], r["b_low"] = ik(T(13.2, 1.2), ear, -1)
    if r.get("ik_f") == "ear":
        r["f_up"], r["f_low"] = ik(T(13.2, -0.6), (ear[0] - 0.6, ear[1] + 0.8), -1)
    return r


def draw_hd(pose, pos, flipped):
    r = apply_ik_s(resolve(pose, *LEGS))
    im = shizuku.draw_hd(r)
    ox, oy = rig7.OX * HD, rig7.OY * HD
    fx_, fy_ = (CX + pos[0]) * HD, (GROUND + pos[1]) * HD
    sgn = -1 if flipped else 1
    if flipped:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        xy = (fx_ - (im.width - 1 - ox), fy_ - oy)
    else:
        xy = (fx_ - ox, fy_ - oy)
    T = body_frame(r)
    hand = P(P(T(13.2, -0.6), L1, r["f_up"]), L2, r["f_low"])
    w = lambda q: (CX + pos[0] + sgn * q[0], GROUND + pos[1] + q[1])
    return im, (int(round(xy[0])), int(round(xy[1]))), w(hand), w(T(31.0, 1.0)), w(T(20.5, -0.6))


ZK = [(0.0, 1.0), (CONV[0], 1.0), (APPEAR + 0.4, 2.0), (IDLE1, 2.0), (CAST - 0.25, 1.0), (5.6, 1.0),
      (V0 + 0.3, 2.0), (END + 1, 2.0)]


def zoom_at(t):
    for (ta, za), (tb, zb) in zip(ZK, ZK[1:]):
        if ta <= t < tb:
            u = (t - ta) / (tb - ta)
            u = u * u * (3 - 2 * u)
            return za + (zb - za) * u
    return ZK[-1][1]


SECTIONS = [(0.2, 2.2, "登場"), (2.3, 4.4, "待機の構え"), (4.5, 5.8, "技：響刃"), (5.9, END, "勝利ポーズ")]


def facing_right(t):
    if SPIN[0] + (SPIN[1] - SPIN[0]) * 0.3 <= t < SPIN[0] + (SPIN[1] - SPIN[0]) * 0.7:
        return False                                   # 一回転の途中は後ろ向き（反対向き）
    return True


def build(sink, only=None):
    ks = keys()
    rng = np.random.default_rng(5)
    vb.reset()
    bg = stage.background_ruins(TOP).convert("RGBA")
    fx = fx5.FXSet()
    n_total = int(END * FPS)
    camx = CX + X0
    frozen = None
    for f in range(n_total):
        t = f / FPS
        if t >= FREEZE and frozen is not None:
            sink(frozen, f)
            continue
        pose, pos = sample(ks, t)
        if IDLE0 <= t < CAST - 0.3 or (5.55 <= t < SPIN[0] - 0.1):        # ゆっくり左右に揺れる・前の手がふわりと上下
            ph = (t - IDLE0) * 2 * math.pi / 1.8
            pose["hip"] = (pose["hip"][0] + 0.45 * math.sin(ph), pose["hip"][1] + 0.25 * (0.5 - 0.5 * math.cos(ph * 2)))
            pose["f_up"] += 3.0 * math.sin(ph + 0.8)
            pose["f_low"] += 4.0 * math.sin(ph + 1.2)
            pose["hair"] += 0.8 * math.sin(ph * 0.8)
            pose["cape"] += 0.6 * math.sin(ph * 0.8 + 0.5)
        if APPEAR <= t < LAND:                                            # 浮いている間：髪がふわりと持ち上がって揺れる
            pose["hair"] += 0.8 * math.sin(t * 7)
        flipped = facing_right(t)
        im, xy, hand, halo, ear = draw_hd(pose, pos, flipped)
        visible = t >= APPEAR

        # ---- 出来事
        x_ = CX + X0
        if f == fr(PING):
            fx.add(vb.Ripple(x_, GROUND - 26, 16, life=26, rings=1, warp=0.0))
        if f == fr(CONV[0]):
            fx.add(vb.Hush(x_, GROUND - 26, 40, int((CONV[1] - CONV[0]) * FPS)))
        if f == fr(APPEAR):
            fx.add(vb.Ripple(x_, GROUND - 26, 30, life=24, rings=3, warp=0.0, bold=True))
            fx.add(fx5.Particles(fx5.burst(rng, x_, GROUND - 26, 22, 1.6, [(255, 255, 255), vb.PALE, SKY, CORAL],
                                           (16, 30), size=(1, 2)), drag=0.93))
        if f == fr(LAND):
            fx.add(vb.Ripple(x_, GROUND - 1, 26, life=24, sq=0.25, rings=2, warp=0.0))
        if IDLE0 <= t < CAST - 0.3 and (f - fr(IDLE0)) % 66 == 30:      # 構えの手のひらに小さな波紋
            fx.add(vb.Ripple(hand[0] + 3, hand[1], 6, life=18, rings=1, warp=0.0))
        if f == fr(CAST):
            fx.add(vb.Ripple(hand[0] + 2, hand[1], 12, life=16, rings=2, warp=0.0, bold=True))
            fx.add(vb.SonicWave(hand[0] + 4, hand[0] + 120, hand[1], 22, 1.2, rng))
        if f == fr(SPIN[1]):
            fx.add(vb.Ripple(CX + pos[0], GROUND - 1, 22, life=20, sq=0.25, rings=1, warp=0.0))
        if f == fr(LISTEN):                                              # 大きな波紋と星の輪のきらめき
            fx.add(vb.Ripple(ear[0], ear[1], 60, life=34, rings=3, warp=0.0, bold=True))
            fx.add(fx5.Particles(fx5.burst(rng, halo[0], halo[1], 14, 0.9, [GOLD, (255, 246, 200), (255, 255, 255)],
                                           (18, 34), size=(1, 1)), drag=0.94))
        fx.update()
        vb.step_warps()

        # ---- カメラ
        tx = CX + pos[0] + 12
        camx += (tx - camx) * (0.25 if t < CAST else 0.08)
        z = zoom_at(t)
        if only is not None and f not in only:
            continue
        L = fx5.Layer((SW, SH))
        fx.draw(L)
        big = Image.new("RGBA", (SW * HD, SH * HD))
        big.alpha_composite(L.back_im.resize((SW * HD, SH * HD), Image.NEAREST))
        if visible:
            if APPEAR <= t < APPEAR + 0.25:                               # 白い光から色へ
                k_ = (t - APPEAR) / 0.25
                sil = Image.new("RGBA", im.size, (240, 248, 255, 255))
                sil.putalpha(im.getchannel("A"))
                big.alpha_composite(Image.blend(sil, im, k_), xy)
            else:
                big.alpha_composite(im, xy)
        big.alpha_composite(L.front_im.resize((SW * HD, SH * HD), Image.NEAREST))
        bgf = bg
        if t < APPEAR + 0.3:                                             # 登場前：音が消えた灰色の舞台 → 色が戻る
            k = 1.0 if t < CONV[0] else max(0.0, 1 - (t - CONV[0]) / (APPEAR + 0.3 - CONV[0]))
            a = np.asarray(bg).astype(np.float32)
            g_ = a[..., :3].mean(axis=2, keepdims=True)
            a[..., :3] = a[..., :3] * (1 - 0.7 * k) + g_ * 0.7 * k
            bgf = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
        big = compose_hd(bgf.resize((SW * HD, SH * HD), Image.NEAREST), big)
        vw, vh = SW * HD / z, 180 * HD / z
        cx_ = min(max(camx * HD, vw / 2), SW * HD - vw / 2)
        cy_ = min(max((GROUND - 36) * HD, vh / 2), SH * HD - vh / 2)
        x0 = max(0.0, min(float(round(cx_ - vw / 2)), SW * HD - vw))
        y0 = max(0.0, min(float(round(cy_ - vh / 2)), SH * HD - vh))
        frame = big.resize((OUT_W, OUT_H), Image.NEAREST, box=(x0, y0, x0 + vw, y0 + vh))
        for t0, t1, txt in SECTIONS:
            if t0 <= t < t1:
                label(frame, txt, min(1, (t - t0) / 0.2, (t1 - t) / 0.2))
        if t >= FREEZE - 1 / FPS and frozen is None and only is None:
            frozen = frame
        sink(frame, f)


def cues():
    C = []
    add = lambda t, name, s=1.0, end=None: C.append((t, name, s, end))
    add(PING, "s.ping", 0.9)
    add(APPEAR, "s.mukyo.in", 0.8)
    add(APPEAR, "s.wall.up", 0.9)
    add(APPEAR + 0.02, "s.tail", 0.9)
    add(LAND, "s.ping", 0.6)
    add(CAST - 0.10, "s.cast", 1.0)
    add(CAST + 0.20, "s.hit", 0.8)
    add(CAST + 0.25, "s.tail", 0.8)
    add(SPIN[0] + 0.1, "s.cast2", 0.5)
    add(LISTEN, "s.ping", 1.0)
    add(LISTEN + 0.03, "s.tail", 1.0)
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
    """旧（1 ドット）と新（HD）を同じ大きさで並べた比較（構え・響刃・勝利）"""
    bg = stage.background_ruins(TOP).convert("RGBA")
    poses = [("構え", W(STANCE), Z_IDLE), ("響刃", W(PALM), Z_CAST), ("勝利", W(STANCE, face="closed"), Z_WIN)]
    cell_w, cell_h = 80, 92
    out = Image.new("RGBA", (cell_w * 2 * len(poses) * 6, cell_h * 6 + 70), (14, 16, 30, 255))
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "DotGothic16-Regular.ttf"), 38)
    d = ImageDraw.Draw(out)
    for i, (name, old, new) in enumerate(poses):
        for j, (p, hd) in enumerate(((old, False), (new, True))):
            tile = bg.crop((120, GROUND - cell_h + 12, 120 + cell_w, GROUND + 12)).resize((cell_w * HD, cell_h * HD),
                                                                                         Image.NEAREST)
            r = apply_ik_s(resolve(p, *LEGS))
            if hd:
                im = shizuku.draw_hd(r).transpose(Image.FLIP_LEFT_RIGHT)
                ox = im.width - 1 - rig7.OX * HD
            else:
                im = shizuku.draw(r).transpose(Image.FLIP_LEFT_RIGHT).resize((rig7.W * HD, rig7.H * HD), Image.NEAREST)
                ox = im.width - HD - rig7.OX * HD
            tile.alpha_composite(im, (cell_w * HD // 2 - ox, (cell_h - 12) * HD - rig7.OY * HD))
            k = i * 2 + j
            out.alpha_composite(tile.resize((cell_w * 6, cell_h * 6), Image.NEAREST), (k * cell_w * 6, 70))
            d.text((k * cell_w * 6 + 20, 14), f"{name}：{'新（HD）' if hd else '旧'}", font=f, fill=(230, 236, 255))
    out.convert("RGB").save(path)


def main():
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    if "--sheet" in sys.argv:
        i = sys.argv.index("--sheet")
        ts = [float(x) for x in sys.argv[i + 1:]] or [0.35, 0.7, 0.95, 1.3, 1.7, 2.8, 4.62, 4.85, 6.3, 6.45, 7.1, 8.2]
        got = {}
        build(lambda f_, k: got.setdefault(k, f_.copy()), only={fr(t) for t in ts})
        keys_ = sorted(got)
        cols = 4
        sheet = Image.new("RGB", (480 * cols, 290 * ((len(keys_) + cols - 1) // cols)))
        d = ImageDraw.Draw(sheet)
        for j, k in enumerate(keys_):
            sheet.paste(got[k].resize((480, 270)).convert("RGB"), ((j % cols) * 480, (j // cols) * 290 + 20))
            d.text(((j % cols) * 480 + 4, (j // cols) * 290 + 4), f"t={k / FPS:.2f}", fill=(255, 255, 255))
        sheet.save(os.path.join(out, "shizuku_hd_sample_sheet.png"))
        return
    compare(os.path.join(out, "shizuku_hd_compare.png"))
    if "--compare" in sys.argv:
        return
    tmp = os.path.join(out, "_shd.mp4")
    wav = os.path.join(out, "_shd.wav")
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
    print("音：", make_audio(wav, n[0]))
    final = os.path.join(out, "shizuku_hd_sample.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", final], check=True)
    print(final, n[0], "frames")


if __name__ == "__main__":
    main()
