# -*- coding: utf-8 -*-
"""紺星（横向きの高解像度リグ）に技を撃たせる試作。エフェクトは試合と同じ SVG＋CSS の連番（vfx/）を使う。

  0.0 待機 → 0.5 溜め（手を腰へ引き、光が手に集まる）→ 1.10 掌打で「蒼耀の奔流」（結晶の光線）
  → 2.4 光線が消えて腕を戻す → 3.0 腕を掲げて魔法陣 → 3.5 振り下ろすと結晶の棘が地面から噴き出す → 待機

  python3 cast_konsei_side.py → out/konsei3_cast.mp4
"""
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import sound                       # noqa: E402
import vfx_layer                   # noqa: E402
from rig_konsei_side import CH, CW, GROUND, Model, POSES, fwd, pose   # noqa: E402

FPS = 60
DUR = 5.2
OUT = os.path.join(HERE, "out")
OX, OY, S = 30, 1020 - GROUND * 3, 3            # リグのキャンバス → 画面（3 倍）
B_ = vfx_layer.BEAM_PHASE
T_REL = 1.10                                     # 光線が出る（掌打が伸びきる）
T_SPK = 3.50                                     # 棘が噴き出す
SPIKE_X = 470                                    # 棘の場所（リグのキャンバスの x）

CHARGE = dict(lean=-5, head=-2, near_th=24, near_kn=20, far_th=-22, far_kn=8, near_sh=14, near_el=84,
              far_sh=46, far_el=34, hair=2, coat=1)
PALM = dict(POSES[2][1], near_sh=86, near_el=0)
RAISE = dict(POSES[3][1], near_th=10, near_kn=8, far_th=-14, far_kn=6)
POINT = dict(lean=6, head=4, near_th=20, near_kn=14, far_th=-18, far_kn=6, near_sh=58, near_el=0, far_sh=-20,
             far_el=30, hair=6, coat=4)
KEYS = [(0.0, {}), (0.5, {}), (0.82, CHARGE), (1.02, CHARGE), (T_REL, PALM), (2.40, PALM), (2.90, {}),
        (3.0, {}), (3.30, RAISE), (3.40, RAISE), (T_SPK - 0.02, POINT), (4.30, POINT), (4.90, {}), (DUR, {})]
EASE = {T_REL: "out", T_SPK - 0.02: "out"}       # 撃つ瞬間は速く入って止まる


def at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            u = 1 - (1 - u) ** 3 if EASE.get(t1) == "out" else u * u * (3 - 2 * u)
            A, B = pose(a), pose(b)
            q = {k: A.get(k, 0) + (B.get(k, 0) - A.get(k, 0)) * u for k in set(A) | set(B)}
            break
    else:
        q = pose({})
    q["hair"] = q.get("hair", 0) + 1.5 * math.sin(t * 3.0) + (6 if T_REL <= t < 2.5 else 0)   # 光線の風で髪が後ろへ
    q["coat"] = q.get("coat", 0) + 1.0 * math.sin(t * 2.4 + 1) + (4 if T_REL <= t < 2.5 else 0)
    q["lean"] = q.get("lean", 0) + 0.6 * math.sin(t * 2.0)
    return q


def palm(J, q):
    """手のひら（手首から前腕の向きに 9 ドット先）"""
    return fwd(J["near_wrist"], q["near_sh"] + q["near_el"], 9)


def tint(im, rgb, alpha):
    a = np.array(im).astype(np.float32)
    a[..., :3] = a[..., :3] * 0.35 + np.array(rgb) * 0.65
    a[..., 3] *= alpha
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def backdrop():
    bg = Image.new("RGBA", (1920, 1080))
    a = np.zeros((1080, 1920, 4), np.uint8)
    y = np.linspace(0, 1, 1080)[:, None]
    a[..., 0] = (10 + 12 * y).astype(np.uint8)
    a[..., 1] = (9 + 10 * y).astype(np.uint8)
    a[..., 2] = (26 + 30 * y).astype(np.uint8)
    a[..., 3] = 255
    bg = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 1020, 1920, 1080], fill=(22, 24, 56, 255))
    d.line([(0, 1020), (1920, 1020)], fill=(70, 76, 140, 255), width=2)
    return bg


def main():
    m = Model()
    clips = vfx_layer.Clips()
    bursts = vfx_layer.Bursts()
    to_scr = lambda p: (OX + p[0] * S, OY + p[1] * S)
    KB, KP = 0.62, 0.50                            # 画像 1px がリグの何ドットか（光線・魔法陣）
    live = {}
    log = []
    tmp = os.path.join(OUT, "_c")
    os.makedirs(tmp, exist_ok=True)
    bg = backdrop()
    n = int(DUR * FPS)
    hist = []
    prev_palm = None
    shake = 0.0
    rng = np.random.default_rng(5)
    x = 150.0
    for f in range(n):
        t = f / FPS
        q = at(t)
        hip = m.ground_hip(q, x)
        J = m.joints(q, hip)
        pm = palm(J, q)
        live["palm"] = pm
        # ---- 技の登録（エフェクトと音）
        if f == round(T_REL * FPS) - B_["release"]:          # 溜め（光が手に集まる）から見せる
            clips.add("crystal", f, lambda fs: live["palm"], KB, loop=B_["loop"], hold_until=round(2.35 * FPS),
                      outro=B_["outro"], length=lambda fs: CW + 40 - live["palm"][0])
            log.append((f, "cast", pm[0], 1.0))
        if f == round(T_REL * FPS):
            bursts.add(f, pm, 0.0, 2.2)
            log += [(f, "punch", pm[0], 1.2), (f, "beam", pm[0], 0.9), (f, "crystal", pm[0], 1.1)]
            shake = 14
        if f == round(T_SPK * FPS) - 30:                      # 0.5 秒で陣を描き、棘が噴き出す
            clips.add("spikes", f, (SPIKE_X, GROUND), KP)
            log.append((f, "circle", SPIKE_X, 1.0))
        if f == round(T_SPK * FPS):
            bursts.add(f, (SPIKE_X, GROUND - 30), -math.pi / 2, 2.6)
            log += [(f, "crystal", SPIKE_X, 1.4), (f, "punch", SPIKE_X, 1.0)]
            shake = 16
        if round(T_REL * FPS) < f < round(2.35 * FPS):
            shake = max(shake, 2.5)                           # 撃ち続けている間の細かい揺れ
        # ---- 人物と残像（手が速く動いた瞬間だけ、少し前の姿を青く残す）
        fig, _ = m.draw(q, hip)
        sp = 0.0 if prev_palm is None else math.hypot(pm[0] - prev_palm[0], pm[1] - prev_palm[1])
        prev_palm = pm
        hist.append((fig, sp))
        hist = hist[-8:]
        frame = bg.copy()
        layer = Image.new("RGBA", (CW, CH))
        fast = max(s for _, s in hist[-4:])
        if fast > 4.0:
            for back, al in ((6, 0.22), (4, 0.32), (2, 0.45)):
                if len(hist) > back:
                    layer.alpha_composite(tint(hist[-1 - back][0], (90, 120, 255), al * min(1.0, fast / 9)))
        layer.alpha_composite(fig)
        big = layer.resize((CW * S, CH * S), Image.LANCZOS)
        # 床の映り込み
        refl = big.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, big.width, 1080 - 1020 + 10))
        ra = np.array(refl).astype(np.float32)
        ra[..., 3] *= np.linspace(0.28, 0.0, ra.shape[0])[:, None]
        frame.alpha_composite(Image.fromarray(ra.astype(np.uint8), "RGBA"), (OX, 1020))
        frame.alpha_composite(big, (OX, OY))
        clips.draw(frame, f, to_scr, S)
        bursts.draw(frame, f, to_scr, S)
        # ---- 揺れ
        if shake > 0.3:
            dx, dy = rng.uniform(-1, 1, 2) * shake
            frame = Image.fromarray(np.roll(np.array(frame), (int(dy), int(dx)), (0, 1)), "RGBA")
            shake *= 0.82
        frame.convert("RGB").save(os.path.join(tmp, f"{f:04d}.png"))
    wav = os.path.join(OUT, "konsei3_cast.wav")
    sound.render(log, n, FPS, wav, stage_w=CW)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "%04d.png"),
                    "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", os.path.join(OUT, "konsei3_cast.mp4")], check=True)
    shutil.rmtree(tmp)
    os.remove(wav)


if __name__ == "__main__":
    main()
