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
