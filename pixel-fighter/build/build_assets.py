# -*- coding: utf-8 -*-
"""全スプライト・エフェクト・背景を書き出す。
出力先: ../video/public/{sprites,fx}/... と manifest.json
座標系: 画面 180x320 ドット（Remotion で 6 倍して 1080x1920）
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import character
import opponent
from engine import PAL
from fx import Heat, foxfire, BLUE

OUT = os.path.join(os.path.dirname(__file__), "..", "video", "public")
SW, SH = 180, 320
GROUND = 226
P1X, P2X = 50, 132         # 足元のX
manifest = {"screen": [SW, SH], "ground": GROUND, "p1x": P1X, "p2x": P2X, "anims": {}}

D = math.radians


def save_seq(group, name, frames, origin=None):
    d = os.path.join(OUT, group)
    os.makedirs(d, exist_ok=True)
    for i, im in enumerate(frames):
        im.save(os.path.join(d, f"{name}_{i:02d}.png"))
    manifest["anims"][f"{group}/{name}"] = {"frames": len(frames), "size": list(frames[0].size),
                                           "origin": origin}


# ======================================================= 白緋（シラヒ）
def shirahi():
    O = [character.OX, character.OY]
    S = lambda i, n: math.sin(i / n * math.tau)
    # 待機：呼吸・尻尾と髪の揺れ・耳ぴくっ
    idle = []
    for i in range(8):
        idle.append(character.draw({
            "t": i / 8, "bob": [0, 0, 1, 1, 1, 1, 0, 0][i], "tail": S(i, 8) * 2.0,
            "hair": S(i, 8) * 1.0, "ear": -0.15 if i == 6 else 0.0})[0])
    save_seq("sprites/shirahi", "idle", idle, O)

    # ガード：袖で顔を覆い、後ろに押される
    guard = []
    for i, lean in enumerate([-2, -4, -5, -4]):
        guard.append(character.draw({"t": i / 4, "lean": lean, "fa": D(-80), "ba": D(130),
                                     "face": "closed", "tail": -2, "hair": 2, "ear": 0.3, "stance": 1})[0])
    save_seq("sprites/shirahi", "guard", guard, O)

    # 溜め：両手を前に、目を閉じ、髪と尻尾が逆立つ
    charge = []
    for i in range(8):
        charge.append(character.draw({
            "t": i / 8, "bob": [0, 1][i % 2], "lean": -2, "fa": D(-20), "ba": D(-5),
            "face": "closed", "tail": 3 + S(i, 8) * 1.5, "hair": 3 + S(i, 4), "ear": -0.25, "stance": 2})[0])
    save_seq("sprites/shirahi", "charge", charge, O)

    # 必殺：振りかぶり→突き出し（残像つき）→残心
    cast = []
    keys = [  # fa, ba, lean, stance, face
        (D(150), D(60), -4, 1, "shout"),
        (D(100), D(40), -1, 2, "shout"),
        (D(-10), D(140), 5, 4, "shout"),
        (D(-12), D(140), 5, 4, "shout"),
        (D(-10), D(140), 4, 4, "shout"),
        (D(-8), D(135), 4, 4, "normal"),
    ]
    for i, (fa, ba, lean, st, face) in enumerate(keys):
        im, _ = character.draw({"t": i / 6, "fa": fa, "ba": ba, "lean": lean, "stance": st,
                                "face": face, "tail": 4, "hair": 4, "ear": -0.2})
        if i == 2:  # スミア：前のポーズを薄い白で重ねる
            prev, _ = character.draw({"t": 0, "fa": D(40), "ba": D(90), "lean": 2, "stance": 3,
                                      "face": "shout", "tail": 4, "hair": 4})
            sm = smear(prev, im)
            im = sm
        cast.append(im)
    save_seq("sprites/shirahi", "cast", cast, O)

    # 勝利：笑顔で鈴を掲げ、尻尾ふりふり
    win = []
    for i in range(8):
        win.append(character.draw({"t": i / 8, "fa": D(-70), "ba": D(100), "face": "smile",
                                   "bob": [0, 1, 1, 0][i % 4], "tail": S(i, 4) * 4, "hair": S(i, 8),
                                   "ear": [0, -0.2][i % 2]})[0])
    save_seq("sprites/shirahi", "win", win, O)


def smear(prev, cur):
    """前フレームのシルエットを白っぽい残像として後ろに敷く。"""
    a = np.array(prev)
    b = np.array(cur)
    out = np.zeros_like(b)
    m = a[..., 3] > 0
    out[m] = PAL["white2"] + (150,)
    # 残像を横に伸ばす
    for dx in (2, 4):
        mm = np.zeros_like(m)
        mm[:, :-dx] = m[:, dx:]
        out[mm & (out[..., 3] == 0)] = PAL["white3"] + (90,)
    img = Image.fromarray(out, "RGBA")
    img.alpha_composite(cur)
    return img


# ======================================================= 灯籠鬼
def touro():
    O = [opponent.OX, opponent.OY]
    idle = [opponent.draw({"t": i / 8 * 1.6, "bob": [0, 0, 1, 1, 1, 1, 0, 0][i]})[0] for i in range(8)]
    save_seq("sprites/touro", "idle", idle, O)
    atk = []
    for i in range(8):
        mouth = [0, 0.3, 0.7, 1, 1, 1, 0.6, 0.2][i]
        lean = [0, 1, 2, -3, -3, -2, -1, 0][i]
        atk.append(opponent.draw({"t": i / 8, "mouth": mouth, "eye": "angry", "lean": lean})[0])
    save_seq("sprites/touro", "attack", atk, O)
    hit = []
    for i in range(6):
        hit.append(opponent.draw({"t": i / 6, "crack": 1 if i < 2 else 2, "eye": "hurt",
                                  "lean": [4, 5, 4, 3, 2, 2][i], "tilt": [0.1, 0.2, 0.15, 0.1, 0.05, 0.05][i]})[0])
    save_seq("sprites/touro", "hit", hit, O)
    ko = []
    for i in range(10):
        u = min(1, i / 6)
        ko.append(opponent.draw({"t": i / 10, "crack": 2, "eye": "hurt", "lean": 2 * (1 - u), "ko": u})[0])
    save_seq("sprites/touro", "ko", ko, O)


# ======================================================= エフェクト（画面サイズ）
def fx_layer(heat, ramp=None):
    return heat.render(ramp=ramp)


def blank():
    return Image.new("RGBA", (SW, SH), (0, 0, 0, 0))


def fx_oppattack():
    """灯籠鬼の青い火の玉 → 狐火の障壁で受ける。15fps 想定 18コマ"""
    rng = random.Random(3)
    frames = []
    mx, my = P2X - 9, GROUND - 42
    bx = P1X + 16
    for i in range(18):
        h = Heat(SW, SH)
        if i < 4:  # 火窓に溜まる
            h.blob(mx + 2, my, 2 + i * 1.2, 0.9 + i * 0.1)
        elif i < 11:  # 飛ぶ
            u = (i - 4) / 6
            x = mx + (bx - mx) * u
            y = my + math.sin(u * math.pi) * -6
            h.blob(x, y, 5, 1.3)
            for k in range(1, 6):  # 尾
                h.blob(x + k * 4, y + math.sin(k + i) * 1.5, 4.5 - k * 0.7, 0.9 - k * 0.12)
        else:  # 障壁に当たって散る
            u = (i - 11) / 7
            for k in range(14):
                a = rng.uniform(-1.3, 1.3)
                d = 4 + u * rng.uniform(10, 26)
                h.blob(bx + 2 + math.cos(a) * d, my + math.sin(a) * d, max(0.4, 2.4 - u * 2.2), 0.9)
        blue = fx_layer(h, BLUE)
        # 狐火の障壁（7コマ目から）
        if i >= 8:
            f = Heat(SW, SH)
            strength = 1.0 if i < 15 else max(0, 1 - (i - 14) / 4)
            for k in range(7):
                yy = GROUND - 8 - k * 7
                foxfire(f, bx + math.sin(k * 1.7 + i) * 1.5, yy, i / 15 + k * 0.3, size=0.9 * strength + 0.1, phase=k)
            img = fx_layer(f)
            img.alpha_composite(blue)
            blue = img
        frames.append(blue)
    save_seq("fx", "oppattack", frames)


def tails_at(h, u, t, cx, cy, n=9, spread=1.0, reach=1.0):
    """九本の炎の尾（背後に扇状）。u=0→1 で伸びる。"""
    for k in range(n):
        ang = math.radians(-160 + k * (130 / (n - 1)) * spread)  # 左上〜上〜右上
        L = (18 + 22 * reach) * u
        pts = []
        for s in range(8):
            v = s / 7
            curl = math.sin(v * 3 + t * 6 + k) * 4 * v
            r = L * v
            pts.append((cx + math.cos(ang) * r + curl * -math.sin(ang),
                        cy + math.sin(ang) * r + curl * math.cos(ang)))
        h.stroke(pts, 3.2, 1.2, amt=0.75, step=1.8)
        tip = pts[-1]
        h.blob(tip[0], tip[1], 2.2, 0.9)


def fx_charge():
    """溜め：狐火が周りを回り、九本の尾が背後に伸びる。15fps 24コマ。back と front に分ける"""
    back, front = [], []
    cx, cy = P1X - 2, GROUND - 32
    for i in range(24):
        t = i / 15
        hb = Heat(SW, SH)
        u = min(1, max(0, (i - 6) / 14))
        if u > 0:
            tails_at(hb, u, t, cx - 6, cy + 2)
        back.append(fx_layer(hb))
        hf = Heat(SW, SH)
        n = min(9, 1 + i // 2)
        for k in range(n):
            a = t * 3.2 + k * math.tau / 9
            r = 20 - min(8, i * 0.35)
            x = cx + math.cos(a) * r
            y = cy + math.sin(a) * r * 0.45
            if math.sin(a) < 0 and k % 2:  # 奥側は小さく
                foxfire(hf, x, y, t, 0.55, k)
            else:
                foxfire(hf, x, y, t, 0.8, k)
        # 足元から立ちのぼる火の粉
        rng = random.Random(i)
        for k in range(6):
            hf.blob(cx + rng.uniform(-14, 14), GROUND - rng.uniform(0, 30) - (i % 4) * 2, 0.7, 0.9)
        front.append(fx_layer(hf))
    save_seq("fx", "charge_back", back)
    save_seq("fx", "charge_front", front)


def fx_special():
    """必殺「緋焔・九尾ノ渦」：尾が前へ集まり、渦巻く炎の奔流が相手を飲み込む。15fps 26コマ"""
    rng = random.Random(9)
    frames = []
    hx, hy = P1X + 14, GROUND - 34
    tx, ty = P2X, GROUND - 34
    for i in range(26):
        t = i / 15
        h = Heat(SW, SH)
        if i < 4:   # 尾が前へ倒れ込む
            u = 1 - i / 4
            tails_at(h, 1.0, t, P1X - 8, GROUND - 30, spread=1 + (1 - u) * 0.25, reach=u)
            h.blob(hx, hy, 3 + i * 1.5, 1.2)
        elif i < 12:  # 奔流が伸びる
            u = min(1, (i - 4) / 4)
            end = hx + (tx + 20 - hx) * u
            n = int((end - hx) / 2) + 1
            for k in range(n):
                x = hx + k * 2
                ph = x * 0.25 - t * 30
                w = 6 + 5 * (k / max(1, n)) + math.sin(ph) * 1.5
                h.blob(x, hy + math.sin(ph) * 3, w * 0.55, 0.75)
                # 渦（2本の螺旋）
                h.blob(x, hy + math.sin(ph) * w, 1.6, 0.9)
                h.blob(x, hy - math.sin(ph) * w, 1.6, 0.9)
            h.blob(hx, hy, 6, 1.3)
            if u >= 1:
                h.blob(tx, ty, 14 + (i - 8) * 2, 1.4)
        else:  # 大爆発と残り火
            u = (i - 12) / 13
            r = 18 + u * 18
            h.blob(tx, ty, r * (1 - u * 0.6), 1.5 * (1 - u) + 0.2)
            for k in range(26):
                a = rng.uniform(0, math.tau)
                d = rng.uniform(0.3, 1.0) * r * 1.3
                h.blob(tx + math.cos(a) * d, ty + math.sin(a) * d * 0.8 - u * 12,
                       max(0.4, 3.2 * (1 - u)), 0.9)
            # 狐の頭の形の炎（大技の決め）
            if i < 20:
                fox_head(h, tx, ty - 6 - u * 10, 1.0 - u * 0.4)
        frames.append(fx_layer(h))
    save_seq("fx", "special", frames)


def fox_head(h, x, y, s):
    """炎で描く狐の顔（耳・鼻先）。"""
    h.blob(x, y, 9 * s, 0.9)
    h.stroke([(x - 6 * s, y - 4 * s), (x - 10 * s, y - 18 * s)], 4 * s, 1.0, 0.8)
    h.stroke([(x + 6 * s, y - 4 * s), (x + 10 * s, y - 18 * s)], 4 * s, 1.0, 0.8)
    h.stroke([(x, y + 2 * s), (x - 10 * s, y + 8 * s)], 5 * s, 1.5, 0.7)


def fx_dust():
    """踏み込みの土埃（白〜灰のかたまり）。12コマ"""
    frames = []
    rng = random.Random(5)
    for i in range(12):
        im = blank()
        h = Heat(SW, SH)
        u = i / 11
        for k in range(10):
            side = -1 if k % 2 else 1
            x = P1X + side * (6 + u * rng.uniform(10, 26))
            y = GROUND - 2 - u * rng.uniform(2, 10)
            h.blob(x, y, max(0.3, 3.2 * (1 - u)), 1.0)
        im = h.render(levels=[0.2, 0.5, 0.9, 9, 9, 9], ramp=["white3", "white2", "white1", "white0", "white0", "white0"])
        frames.append(im)
    save_seq("fx", "dust", frames)


def background():
    """夜の境内：鳥居のシルエット・月・霧。床は反射させるので地面より下は暗い水面色。"""
    im = Image.new("RGBA", (SW, SH), PAL["night0"] + (255,))
    px = im.load()
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    cols = ["night0", "night1", "night2", "night3"]
    for y in range(SH):
        for x in range(SW):
            if y < GROUND:
                v = (y / GROUND) ** 1.6 * 2.6 + bay[y % 4, x % 4] * 0.9
            else:
                v = 1.2 - (y - GROUND) / 90 + bay[y % 4, x % 4] * 0.9
            px[x, y] = PAL[cols[int(max(0, min(3, v)))]] + (255,)
    # 月
    for y in range(SH):
        for x in range(SW):
            d = math.hypot(x - 140, y - 70)
            if d < 13:
                px[x, y] = PAL["white1" if d < 11 else "white2"] + (255,)
            elif d < 18 and (x + y) % 2 == 0:
                px[x, y] = PAL["night3"] + (255,)
    # 遠景の鳥居（シルエット）
    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if 0 <= x < SW and 0 <= y < SH:
                    px[x, y] = PAL[c] + (255,)
    rect(60, 150, 64, GROUND, "night1")
    rect(116, 150, 120, GROUND, "night1")
    rect(50, 144, 130, 149, "night1")
    rect(54, 156, 126, 159, "night1")
    rect(46, 141, 134, 144, "night1")
    # 地平の霧
    for x in range(SW):
        for k in range(3):
            y = GROUND - 1 - k - int(2 * math.sin(x * 0.15 + k))
            if (x + k) % (k + 2) == 0:
                px[x, y] = PAL["mist"] + (255,)
    # 地面のライン
    for x in range(SW):
        px[x, GROUND] = PAL["mist"] + (255,)
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, "bg.png"))


if __name__ == "__main__":
    background()
    shirahi()
    touro()
    fx_oppattack()
    fx_charge()
    fx_special()
    fx_dust()
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print("ok", len(manifest["anims"]))
