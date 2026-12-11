# -*- coding: utf-8 -*-
"""bot君（ボットくん）— 技紹介動画のやられ役。訓練用の小さなロボット。

  見た目：白い丸みのある箱の頭、顔は紺の画面にドットの表情（青緑）。頭のてっぺんに赤い電球のアンテナ。
          胴はずんぐりした樽型で、胸にオレンジの的のマーク（＝やられ役の印）。筒の腕と丸い手、短い脚に黒い靴。
  背丈は約 50 ドット（剣士たちより頭ひとつ低い）。何度やられても「再起動」して立ち上がる。

  python3 bot.py           → out/bot_sprites.png（ポーズと表情の一覧）
  python3 bot.py --demo    → out/bot_demo.mp4（待機 → 挑発 → 小技 2 発 → 大技で端まで吹っ飛ぶ → 倒れて再起動）

  使い方：
    import bot
    im, (ax, ay) = bot.sprite(bot.pose("idle", t))   # 低解像度の RGBA と、足もと（地面に置く点）
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
CW, CH = 72, 76                 # 1 枚の大きさ（ドット）
AX, AY = 36, 70                 # 足もと（地面に置く点）

OUT = (22, 22, 30)              # 外の縁
PAL = {
    "shell": (236, 238, 242), "shell2": (196, 202, 212), "shell3": (150, 158, 172),   # 白い外装（明→暗）
    "screen": (18, 26, 52), "screen2": (30, 44, 80),
    "face": (90, 240, 214), "face2": (40, 160, 150),                                # 顔のドット（青緑）
    "red": (238, 64, 64), "red2": (150, 26, 36), "bulb": (255, 190, 190),
    "orange": (246, 140, 44), "orange2": (200, 90, 24), "cream": (255, 230, 180),
    "joint": (70, 76, 92), "joint2": (44, 48, 60),
    "boot": (40, 42, 54), "boot2": (24, 24, 32),
}

# 顔（8×5 ドット、画面の中央に置く）。"#"＝明るいドット、"+"＝暗いドット
FACES = {
    "normal": ["........", ".##..##.", ".##..##.", "........", "...##..."],
    "blink":  ["........", "........", ".##..##.", "........", "...##..."],
    "smug":   ["........", ".#....#.", "#.#..#.#", "........", "..####.."],    # ^ ^ 挑発
    "hit":    [".#....#.", "..#..#..", ".#....#.", "........", "..####.."],    # > <
    "ouch":   ["#......#", ".##..##.", "#......#", "...##...", "..#..#.."],    # 強く当たった
    "dizzy":  [".+#..#+.", "#.#..#.#", ".#+..+#.", "........", "..#.#.#."],    # @ @
    "ko":     ["#.#..#.#", ".#....#.", "#.#..#.#", "........", "..####.."],    # × ×
    "boot0":  ["........", "........", "#.......", "........", "........"],    # 再起動：読み込み中
    "boot1":  ["........", "........", "###.....", "........", "........"],
    "boot2":  ["........", "........", "#####...", "........", "........"],
    "boot3":  ["........", "........", "########", "........", "........"],
    "off":    ["........", "........", "........", "........", "........"],
}


def _rot(p, c, a):
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def pose(name, t=0.0):
    """名前つきのポーズ（t は秒：待機の揺れやまばたき用）。返り値は sprite() に渡す dict"""
    bob = math.sin(t * 2 * math.pi * 0.9)
    blink = (t % 2.6) < 0.08
    P = dict(lean=0, hip=0, la=(200, 250), ra=(-20, 70), ll=(4, 0), rl=(4, 0), face="blink" if blink else "normal",
             ant=0, bulb=(int(t * 2) % 2 == 0), sx=1.0, sy=1.0, rot=0, flash=False, head=0)
    if name == "idle":
        P.update(hip=round(bob * 0.6), la=(205 + bob * 4, 255), ra=(-25 - bob * 4, 70), ant=bob * 6)
    elif name == "taunt":                      # 片手でちょいちょいと手招き
        w = math.sin(t * 2 * math.pi * 3)
        P.update(face="smug", la=(205, 255), ra=(-70 + w * 10, -150 + w * 30), lean=-4, ant=w * 8, head=-1)
    elif name == "guard":
        P.update(face="hit", la=(-60, -110), ra=(-40, -100), lean=6, ll=(6, 1), rl=(6, 1))
    elif name == "hit":                         # 小技を受けてのけぞる
        P.update(face="hit", lean=-16, la=(150, 120), ra=(-150, -200), ant=-20, ll=(5, 2), rl=(3, 0), head=-2)
    elif name == "hit2":                        # 反対向きにくの字
        P.update(face="ouch", lean=18, la=(120, 80), ra=(60, 100), ant=25, ll=(5, 1), rl=(5, 3), hip=1, head=2)
    elif name == "launch":                      # 大技：体が伸びきって吹っ飛ぶ
        P.update(face="ouch", lean=-30, la=(140, 110), ra=(-160, -130), ant=-35, ll=(10, -4), rl=(2, -8),
                 head=-3)
    elif name == "tumble":                      # 空中で丸まって回る（rot は呼び出し側で回す）
        P.update(face="dizzy", lean=10, la=(80, 20), ra=(100, 160), ant=30, ll=(2, 8), rl=(6, 10), hip=-2)
    elif name == "down":                        # 床に倒れて目を回す
        P.update(face="ko", la=(160, 100), ra=(-10, 60), ant=40, ll=(5, 0), rl=(2, 0), rot=90)
    elif name == "reboot":                      # 倒れたまま再起動
        k = int(t * 6) % 4
        P.update(face=f"boot{k}", la=(160, 100), ra=(-10, 60), ant=40, ll=(5, 0), rl=(2, 0), rot=90, bulb=True)
    elif name == "getup":                       # 跳ね起きて胸を張る
        P.update(face="smug", lean=-6, la=(-150, -110), ra=(-30, -70), ant=15, sy=1.06, sx=0.95)
    elif name == "off":
        P.update(face="off", la=(160, 100), ra=(-10, 60), ant=40, ll=(5, 0), rl=(2, 0), rot=90, bulb=False)
    return P


def _limb(d, pts, w, col, dark):
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=dark, width=w + 1)
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=col, width=w)
    for p in pts[1:-1]:                          # 関節の球
        d.point((round(p[0]), round(p[1])), fill=dark)


def sprite(P, scale=1):
    """ポーズ dict → (RGBA 画像, 足もとの点)。外の縁は最後に 1 ドットで付ける"""
    im = Image.new("RGBA", (CW, CH))
    d = ImageDraw.Draw(im)
    hipy = AY - 13 + P["hip"]
    hip = (AX, hipy)
    lean = math.radians(P["lean"])

    def L(x, y):                                 # 体の座標（腰が原点・上がマイナス）を傾けて置く
        return _rot((AX + x, hipy + y), hip, lean)

    # ---- 脚（短く太い）：(開き, 曲げ)
    for side, (spread, bend) in ((-1, P["ll"]), (1, P["rl"])):
        top = L(side * 4, 0)
        knee = (top[0] + side * spread * 0.5 + bend * 0.6, top[1] + 6.5)
        foot = (top[0] + side * spread, min(AY - 1, top[1] + 12.5))
        _limb(d, [top, knee, foot], 4, PAL["shell2"] if side < 0 else PAL["shell"], PAL["shell3"])
        fx, fy = foot
        d.rectangle([fx - 3 + side, fy - 1, fx + 3 + side, fy + 2], fill=PAL["boot"])
        d.line([fx - 3 + side, fy + 2, fx + 3 + side, fy + 2], fill=PAL["boot2"])
    # ---- 奥の腕
    sh_l = L(-9, -13)
    a1, a2 = math.radians(P["la"][0]), math.radians(P["la"][1])
    el = (sh_l[0] + math.cos(a1 + lean) * 6, sh_l[1] + math.sin(a1 + lean) * 6)
    hd = (el[0] + math.cos(a2 + lean) * 6, el[1] + math.sin(a2 + lean) * 6)
    _limb(d, [sh_l, el, hd], 3, PAL["shell2"], PAL["shell3"])
    d.ellipse([hd[0] - 2.5, hd[1] - 2.5, hd[0] + 2.5, hd[1] + 2.5], fill=PAL["shell2"], outline=PAL["shell3"])
    # ---- 胴（樽型）
    body = [L(x, y) for x, y in ((-8, 1), (-10, -4), (-10, -12), (-7, -17), (7, -17), (10, -12), (10, -4), (8, 1))]
    d.polygon(body, fill=PAL["shell"])
    d.polygon([L(x, y) for x, y in ((3, 1), (8, 1), (10, -4), (10, -12), (7, -17), (4, -17))], fill=PAL["shell2"])
    d.line([L(-8, -2), L(8, -2)], fill=PAL["shell3"])                  # 腰の継ぎ目
    # 胸の的
    c = L(-1, -9)
    for r_, col in ((5, PAL["orange2"]), (4.2, PAL["orange"]), (3, PAL["cream"]), (1.8, PAL["orange"]),
                    (0.8, PAL["red"])):
        d.ellipse([c[0] - r_, c[1] - r_, c[0] + r_, c[1] + r_], fill=col)
    # ---- 頭（丸みのある箱・画面の顔）
    hl = lean + math.radians(P["head"] * 4)
    nk = L(0, -18)

    def Hd(x, y):
        return _rot((nk[0] + x, nk[1] + y), nk, hl)

    d.line([L(0, -16), nk], fill=PAL["joint"], width=3)
    head = [Hd(x, y) for x, y in ((-10, -2), (-11, -5), (-11, -15), (-9, -17), (9, -17), (11, -15), (11, -5), (10, -2))]
    d.polygon(head, fill=PAL["shell"])
    d.polygon([Hd(x, y) for x, y in ((6, -2), (10, -2), (11, -5), (11, -15), (9, -17), (7, -17))], fill=PAL["shell2"])
    d.polygon([Hd(x, y) for x, y in ((-8, -4), (-9, -6), (-9, -14), (-7, -15), (7, -15), (9, -14), (9, -6), (8, -4))],
              fill=PAL["screen"])
    d.line([Hd(-7, -14), Hd(6, -14)], fill=PAL["screen2"])               # 画面の照り
    # 耳（左右の丸いボルト）
    for sx_ in (-11.5, 11.5):
        e = Hd(sx_, -9)
        d.ellipse([e[0] - 1.6, e[1] - 2.2, e[0] + 1.6, e[1] + 2.2], fill=PAL["orange"])
    # アンテナ
    base = Hd(1, -17)
    aa = hl + math.radians(-90 + P["ant"])
    tip = (base[0] + math.cos(aa) * 6, base[1] + math.sin(aa) * 6)
    d.line([base, tip], fill=PAL["joint"], width=1)
    bc = PAL["red"] if P["bulb"] else PAL["red2"]
    d.ellipse([tip[0] - 2, tip[1] - 2, tip[0] + 2, tip[1] + 2], fill=bc)
    if P["bulb"]:
        d.point((round(tip[0]) - 1, round(tip[1]) - 1), fill=PAL["bulb"])
    # 顔のドット（画面の中に、頭の傾きに合わせて置く）
    g = FACES[P["face"]]
    px = im.load()
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            col = PAL["face"] if ch == "#" else PAL["face2"]
            for dx in (0, 1):                         # 1 マス＝2×2 ドット（小さい画面でも表情が読める）
                for dy in (0, 1):
                    x, y = Hd(-8 + i * 2 + dx, -14 + j * 2 + dy)
                    xi, yi = int(round(x)), int(round(y))
                    if 0 <= xi < CW and 0 <= yi < CH:
                        px[xi, yi] = col + (255,)
    # ---- 手前の腕
    sh_r = L(9, -13)
    b1, b2 = math.radians(P["ra"][0]), math.radians(P["ra"][1])
    el = (sh_r[0] + math.cos(b1 + lean) * 6, sh_r[1] + math.sin(b1 + lean) * 6)
    hd = (el[0] + math.cos(b2 + lean) * 6, el[1] + math.sin(b2 + lean) * 6)
    _limb(d, [sh_r, el, hd], 3, PAL["shell"], PAL["shell3"])
    d.ellipse([hd[0] - 2.6, hd[1] - 2.6, hd[0] + 2.6, hd[1] + 2.6], fill=PAL["shell"], outline=PAL["shell3"])
    # ---- 外の縁（1 ドット）
    arr = np.asarray(im).copy()
    a = arr[..., 3] > 0
    e = np.zeros_like(a)
    e[1:] |= a[:-1]; e[:-1] |= a[1:]; e[:, 1:] |= a[:, :-1]; e[:, :-1] |= a[:, 1:]
    arr[e & ~a] = OUT + (255,)
    arr[a, 3] = 255
    if P["flash"]:                               # 当たった瞬間は白く光る（縁は残す）
        arr[a, :3] = (arr[a, :3] * 0.35 + np.array([255, 252, 244]) * 0.65).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA")
    ax, ay = AX, AY
    if P.get("flip"):                            # 左右反転（足もとは中央なのでそのまま）
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if P["rot"]:
        cx, cy = AX, AY - 22
        im = im.rotate(P["rot"], resample=Image.NEAREST, center=(cx, cy))
    if P["sx"] != 1 or P["sy"] != 1:
        w2, h2 = round(CW * P["sx"]), round(CH * P["sy"])
        im = im.resize((w2, h2), Image.NEAREST)
        ax, ay = AX * P["sx"], AY * P["sy"]
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        ax, ay = ax * scale, ay * scale
    return im, (ax, ay)


def lying_offset(P):
    """倒れたポーズは腰を軸に回しているので、床に着くよう下へずらす量"""
    if abs(P["rot"]) == 90:
        return 4
    return 0


# ------------------------------------------------------------------ 見本の一覧
def sheet(path):
    names = [("idle", 0.0), ("idle", 0.3), ("taunt", 0.05), ("guard", 0), ("hit", 0), ("hit2", 0),
             ("launch", 0), ("tumble", 0), ("down", 0), ("reboot", 0.4), ("getup", 0)]
    k = 5
    cell = CW * k
    bg = Image.new("RGB", (cell * 6, CH * k * 2 + 260), (214, 210, 202))
    d = ImageDraw.Draw(bg)
    for j, (n, t) in enumerate(names):
        P = pose(n, t)
        if n == "tumble":
            P["rot"] = 40
        im, _ = sprite(P, k)
        x, y = (j % 6) * cell, (j // 6) * CH * k
        d.rectangle([x, y + (AY + 2) * k, x + cell, y + (AY + 2) * k + 3], fill=(170, 164, 154))
        bg.paste(im, (x, y + lying_offset(P) * k), im)
    # 表情の一覧（顔だけ大きく）
    faces = ["normal", "blink", "smug", "hit", "ouch", "dizzy", "ko", "boot2", "off"]
    for j, f in enumerate(faces):
        P = pose("idle", 0.5)
        P["face"] = f
        im, _ = sprite(P, 8)
        head = im.crop((AX * 8 - 100, (AY - 50) * 8 - 50, AX * 8 + 100, (AY - 50) * 8 + 140))
        head = head.resize((150, 142), Image.NEAREST)
        bg.paste(head, (20 + j * 160, CH * k * 2 + 60), head)
    bg.save(path)


# ------------------------------------------------------------------ 見本の動き
def demo(path):
    """待機 → 挑発 → 小技 2 発 → 大技で端まで吹っ飛ぶ → 倒れて再起動して立ち上がる（約 7 秒・音なし）"""
    FPS, SW, SH, G, K = 60, 320, 180, 148, 6
    T = 7.4
    tmp = os.path.join(HERE, "out", "_bot_demo.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{SW * K}x{SH * K}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-pix_fmt", "yuv420p", "-crf", "16", tmp], stdin=subprocess.PIPE)
    base = Image.new("RGBA", (SW, SH), (150, 152, 160, 255))
    bd = ImageDraw.Draw(base)
    bd.rectangle([0, G, SW, SH], fill=(196, 196, 202, 255))
    bd.line([0, G, SW, G], fill=(226, 226, 232, 255))
    rng = np.random.default_rng(3)
    screws = []
    X0 = 120.0
    for f in range(int(T * FPS)):
        t = f / FPS
        x, y, rot, P = X0, 0.0, 0, None
        shake = 0
        if t < 1.2:
            P = pose("idle", t)
        elif t < 2.2:
            P = pose("taunt", t)
        elif t < 2.6:
            u = t - 2.2
            P = pose("hit", t) if u < 0.18 else pose("idle", t)
            P["flash"] = u < 0.05
            x = X0 + 4 * min(1, u / 0.1) - 3 * max(0, (u - 0.18) / 0.22)
            shake = 2 if u < 0.06 else 0
        elif t < 3.0:
            u = t - 2.6
            P = pose("hit2", t) if u < 0.2 else pose("idle", t)
            P["flash"] = u < 0.05
            x = X0 + 1 + 5 * min(1, u / 0.1) - 3 * max(0, (u - 0.2) / 0.2)
            shake = 2 if u < 0.06 else 0
        elif t < 3.15:                            # 大技：ヒットストップ
            P = pose("launch", t)
            P["flash"] = int(t * 60) % 4 < 2
            x = X0 + 3
            shake = 4
        elif t < 4.1:                             # 低く速い放物線で回りながら飛ぶ（130 ドット）
            u = (t - 3.15) / 0.95
            P = pose("launch" if u < 0.12 else "tumble", t)
            x = X0 + 3 + 130 * (1 - (1 - u) ** 1.6)
            arc = 34 * 4 * u * (1 - u)
            b = 0
            if u > 0.75:                          # 床で 1 回はねる
                v = (u - 0.75) / 0.25
                arc = 0
                b = 8 * 4 * v * (1 - v)
            y = -(arc + b)
            rot = -int(u * 720)
            if 0.74 < u < 0.78:
                shake = 3
                for _ in range(3):
                    screws.append([x, G - 6, rng.uniform(-1.2, 1.6), rng.uniform(-2.4, -1.2), f])
        elif t < 4.5:                             # 床を削って滑り止まる
            u = (t - 4.1) / 0.4
            P = pose("down", t)
            x = X0 + 133 + 12 * (1 - (1 - u) ** 2)
            shake = 2 if u < 0.1 else 0
        elif t < 5.4:
            P = pose("down", t)
            P["face"] = "ko"
            x = X0 + 145
        elif t < 6.3:
            P = pose("reboot", t)
            x = X0 + 145
        else:
            u = t - 6.3
            P = pose("getup", t) if u < 0.5 else pose("taunt", t)
            x = X0 + 145
            y = -10 * 4 * min(1, u / 0.3) * (1 - min(1, u / 0.3)) if u < 0.3 else 0
        P["rot"] += rot
        im, (ax, ay) = sprite(P)
        frame = base.copy()
        fd = ImageDraw.Draw(frame)
        if 4.1 <= t < 5.4:                        # 床の削れ跡
            x1 = min(x, X0 + 157)
            fd.line([X0 + 140, G + 1, x1, G + 1], fill=(150, 150, 158, 255))
        oy = lying_offset(P)
        frame.alpha_composite(im, (int(round(x - ax)), int(round(G + y - ay + oy))))
        # 目を回しているあいだ頭の上に星
        if 4.5 <= t < 5.4:
            for k in range(3):
                a = t * 5 + k * 2.1
                sx, sy = x - 6 + math.cos(a) * 8, G - 24 + math.sin(a) * 2
                fd.point((sx, sy), fill=(255, 230, 90, 255))
                fd.point((sx + 1, sy), fill=(255, 250, 200, 255))
        # 飛び散るネジ
        for s in screws:
            k = f - s[4]
            if k < 50:
                sx_ = s[0] + s[2] * k
                sy_ = min(G - 1, s[1] + s[3] * k + 0.08 * k * k)
                fd.rectangle([sx_, sy_, sx_ + 1, sy_], fill=(120, 128, 140, 255))
        if shake:
            dx = int(rng.integers(-shake, shake + 1))
            frame = Image.fromarray(np.roll(np.asarray(frame), dx, 1))
        out = frame.convert("RGB").resize((SW * K, SH * K), Image.NEAREST)
        ff.stdin.write(out.tobytes())
    ff.stdin.close()
    ff.wait()
    os.replace(tmp, path)


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    sheet(os.path.join(HERE, "out", "bot_sprites.png"))
    if "--demo" in sys.argv:
        demo(os.path.join(HERE, "out", "bot_demo.mp4"))
