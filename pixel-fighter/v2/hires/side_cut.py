# -*- coding: utf-8 -*-
"""横向きパーツ資料（ref/konsei_side_parts.png）から、紺星の横向き（右向き）パーツを透過 PNG で切り出す。

  python3 side_cut.py → parts/ks_*.png と、留め点を決めるための目盛り付きシート parts/ks_sheet.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "ref", "konsei_side_parts.png")
OUT = os.path.join(HERE, "parts")

# 名前: (切り出す範囲（資料の座標）, 種の点)
PARTS = {
    "head":      ((639, 112, 750, 220), (700, 160)),     # 頭（髪つき・右向き）
    "hair_back": ((1340, 106, 1449, 197), (1400, 150)),  # 後ろ髪（下）：後ろへなびく
    "torso":     ((731, 277, 784, 367), (757, 320)),     # 胴（ジャケット・横）
    "arm":       ((1086, 282, 1136, 373), (1110, 330)),  # 腕（上腕〜こぶし）
    "thigh":     ((1346, 282, 1384, 377), (1365, 330)),  # 太もも（ニーハイ上）
    "shin":      ((1401, 283, 1434, 377), (1417, 330)),  # すね
    "boot":      ((1446, 282, 1485, 367), (1465, 345)),  # ブーツ
    "cape":      ((332, 434, 473, 530), (400, 480)),     # 肩マント
    "coat_back": ((905, 434, 1012, 558), (960, 500)),    # コート後（下）
    "coat_front": ((608, 435, 706, 558), (660, 500)),    # コート前（下）
}


def cut(box, seed, th=38):
    im = Image.open(SRC).convert("RGB").crop(box)
    a = np.array(im)
    lum = a.astype(int).max(-1)
    m = nd.binary_opening(lum > th)
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=2))
    lab, _ = nd.label(m)
    k = lab[seed[1] - box[1], seed[0] - box[0]]
    if k == 0:
        sizes = nd.sum(m, lab, range(1, lab.max() + 1))
        k = int(np.argmax(sizes)) + 1
    m = lab == k
    inner = nd.binary_erosion(m)
    alpha = (m * 150 + inner * 105).astype(np.uint8)
    out = Image.fromarray(np.dstack([a, alpha]), "RGBA")
    return out.crop(out.getbbox())


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ims = {}
    for name, (box, seed) in PARTS.items():
        im = cut(box, seed)
        im.save(os.path.join(OUT, f"ks_{name}.png"))
        ims[name] = im
        print(f"{name:10s} {im.size}")
    # 目盛り付きシート（4 倍・10 ドットごとに線）
    S = 4
    cells = []
    for n, im in ims.items():
        c = Image.new("RGBA", (im.width * S, im.height * S + 16), (90, 96, 130, 255))
        c.alpha_composite(im.resize((im.width * S, im.height * S), Image.NEAREST), (0, 16))
        d = ImageDraw.Draw(c)
        for x in range(0, im.width, 10):
            d.line([(x * S, 16), (x * S, c.height)], fill=(255, 80, 80, 120))
            d.text((x * S + 1, 2), str(x), fill=(255, 255, 0))
        for y in range(0, im.height, 10):
            d.line([(0, 16 + y * S), (c.width, 16 + y * S)], fill=(255, 80, 80, 120))
            d.text((1, 16 + y * S + 1), str(y), fill=(255, 255, 0))
        d.text((c.width - 70, 2), n, fill=(255, 255, 255))
        cells.append(c)
    W = sum(c.width for c in cells[:5]) + 60
    W = max(W, sum(c.width for c in cells[5:]) + 60)
    H = max(c.height for c in cells[:5]) + max(c.height for c in cells[5:]) + 30
    sh = Image.new("RGBA", (W, H), (40, 40, 60, 255))
    x = 10
    for c in cells[:5]:
        sh.alpha_composite(c, (x, 10))
        x += c.width + 10
    y2 = max(c.height for c in cells[:5]) + 20
    x = 10
    for c in cells[5:]:
        sh.alpha_composite(c, (x, y2))
        x += c.width + 10
    sh.save(os.path.join(OUT, "ks_sheet.png"))
