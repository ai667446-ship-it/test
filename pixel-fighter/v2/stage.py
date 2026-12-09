# -*- coding: utf-8 -*-
"""横長（16:9）の舞台背景：320×180 ドット（6倍で 1920×1080）。
夜の境内：月・遠景の鳥居・地平の霧。地面より下は暗い床（あとで反射を入れる場所）。
build/build_assets.py の縦版 background() と同じ色・同じ描き方で横に組み直したもの。

  python3 stage.py  → out/bg_wide.png
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "build"))
from engine import PAL  # noqa: E402

SW, SH = 320, 180
GROUND = 148


def background(top=0):
    """top: 画面の上に足す余白（カメラが上へ追うときに見える空）。地面は GROUND + top"""
    SH_, G = SH + top, GROUND + top
    im = Image.new("RGBA", (SW, SH_), PAL["night0"] + (255,))
    px = im.load()
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    cols = ["night0", "night1", "night2", "night3"]
    for y in range(SH_):
        for x in range(SW):
            if y < G:
                v = (max(0, y - top) / GROUND) ** 1.6 * 2.6 + bay[y % 4, x % 4] * 0.9
            else:
                v = 1.2 - (y - G) / 40 + bay[y % 4, x % 4] * 0.9
            px[x, y] = PAL[cols[int(max(0, min(3, v)))]] + (255,)
    # 月（右上）
    for y in range(SH_):
        for x in range(SW):
            d = math.hypot(x - 262, y - 34 - top)
            if d < 13:
                px[x, y] = PAL["white1" if d < 11 else "white2"] + (255,)
            elif d < 18 and (x + y) % 2 == 0:
                px[x, y] = PAL["night3"] + (255,)

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if 0 <= x < SW and 0 <= y < SH_:
                    px[x, y] = PAL[c] + (255,)
    # 遠景の鳥居（中央。二人が鳥居の柱の内外で向き合う）
    cx = SW // 2
    rect(cx - 30, 78 + top, cx - 26, G, "night1")
    rect(cx + 26, 78 + top, cx + 30, G, "night1")
    rect(cx - 40, 72 + top, cx + 40, 77 + top, "night1")
    rect(cx - 36, 84 + top, cx + 36, 87 + top, "night1")
    rect(cx - 44, 69 + top, cx + 44, 72 + top, "night1")
    # 地平の霧
    for x in range(SW):
        for k in range(3):
            y = G - 1 - k - int(2 * math.sin(x * 0.15 + k))
            if (x + k) % (k + 2) == 0:
                px[x, y] = PAL["mist"] + (255,)
    for x in range(SW):
        px[x, G] = PAL["mist"] + (255,)
    return im


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    background().save(os.path.join(HERE, "out", "bg_wide.png"))


def background_ruins(top=0, seed=3):
    """月夜の崩れた闘技場（第3戦）：大きな月・雲・アーチの遺跡・崩れた柱・紫の魔力の灯・濡れて光る床。
    ドット絵（4段階の色をディザで混ぜる）。地面は GROUND + top"""
    rng = np.random.default_rng(seed)
    SH_, G = SH + top, GROUND + top
    yy, xx = np.mgrid[0:SH_, 0:SW]
    bay = np.tile(np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0, (SH_ // 4 + 1, SW // 4 + 1))[:SH_, :SW]
    sky = [(12, 10, 34), (22, 20, 62), (36, 34, 96), (56, 52, 132), (84, 74, 168)]
    v = (yy / G) * 3.2 + bay * 0.9
    v = np.clip(v, 0, 4).astype(int)
    img = np.zeros((SH_, SW, 3), np.uint8)
    for k, c in enumerate(sky):
        img[v == k] = c
    # 雲（帯状）
    for k in range(6):
        cy = top + rng.uniform(10, 60)
        cx = rng.uniform(0, SW)
        w, h = rng.uniform(40, 90), rng.uniform(3, 6)
        m = (((xx - cx) / w) ** 2 + ((yy - cy) / h) ** 2 < 1) & (bay < 0.6)
        img[m] = (44, 42, 104)

    # 月（中央上）と、そのまわりのかすかな光
    mx, my = SW // 2, top + 22
    d = np.hypot(xx - mx, (yy - my) * 1.0)
    img[(d < 40) & (bay < (1 - d / 40) * 0.9)] = (70, 66, 150)
    img[d < 17] = (214, 220, 250)
    img[(d < 17) & (d > 15)] = (170, 178, 230)
    for cx_, cy_, r in ((-5, -4, 4), (6, 5, 3), (3, -8, 2)):        # 月の模様
        img[np.hypot(xx - mx - cx_, yy - my - cy_) < r] = (184, 190, 236)
    def rect(x0, y0, x1, y1, c):
        x0, x1 = int(max(0, x0)), int(min(SW, x1))
        y0, y1 = int(max(0, y0)), int(min(SH_, y1))
        if x0 < x1 and y0 < y1:
            img[y0:y1, x0:x1] = c

    far, mid_, near = (30, 26, 70), (24, 20, 54), (16, 13, 38)
    # 遠景：水道橋のようなアーチの列
    by = G - 62
    rect(40, by, SW - 40, by + 6, far)
    for k in range(9):
        x = 40 + k * 30
        rect(x, by + 6, x + 6, G - 6, far)
        arch = ((xx - (x + 18)) ** 2 / 12 ** 2 + (yy - (by + 16)) ** 2 / 10 ** 2 < 1) & (yy > by + 6)
        img[arch & (yy < by + 16)] = sky[2]
    # 中景：両脇の崩れた城壁（アーチの窓と欠けた上端）
    for side in (0, 1):
        x0 = 0 if side == 0 else SW - 70
        hgt = G - 104
        for x in range(x0, x0 + 70):
            jag = int(6 * abs(math.sin(x * 0.37)) + 4 * abs(math.sin(x * 0.11)))
            rect(x, hgt + jag + (0 if (side == 0) == (x < x0 + 35) else 10), x + 1, G, mid_)
        for k in range(2):
            ax = x0 + 12 + k * 30
            for yy0 in (hgt + 24, hgt + 58):
                win = ((xx - ax - 8) ** 2 / 7 ** 2 + (yy - yy0) ** 2 / 9 ** 2 < 1) | \
                      ((xx > ax + 1) & (xx < ax + 15) & (yy > yy0) & (yy < yy0 + 14))
                img[win] = far
        # 紫の魔力の灯（遺跡に燃える）
        for k in range(5):
            fx_, fy_ = x0 + rng.uniform(4, 66), hgt + rng.uniform(4, 70)
            m = (np.hypot(xx - fx_, (yy - fy_) * 1.4) < rng.uniform(3, 6)) & (bay < 0.7)
            img[m] = (150, 80, 220)
            img[np.hypot(xx - fx_, (yy - fy_) * 1.4) < 1.5] = (230, 170, 255)
    # 近景：崩れた柱
    for x, h in ((78, 60), (96, 34), (226, 52), (246, 28)):
        rect(x, G - h, x + 7, G, near)
        rect(x - 2, G - h - 3, x + 9, G - h, near)
    # 床：濡れた石。地平に光の線、ところどころ光る
    for y in range(G, SH_):
        u = (y - G) / max(1, SH_ - G)
        img[y] = (18 + int(10 * (1 - u)), 18 + int(14 * (1 - u)), 52 + int(30 * (1 - u)))
    img[G] = (120, 130, 220)
    for k in range(40):
        x, y = int(rng.uniform(0, SW)), int(rng.uniform(G + 2, SH_))
        img[y, x] = (110, 150, 240) if k % 3 else (200, 220, 255)
    out = Image.fromarray(img, "RGB").convert("RGBA")
    return out
