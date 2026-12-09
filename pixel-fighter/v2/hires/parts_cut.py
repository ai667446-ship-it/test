# -*- coding: utf-8 -*-
"""パーツ分解資料（ref/konsei_parts.png）から、紺星の正面パーツを透過 PNG で切り出す。
背景はほぼ黒なので「明るさ > しきい値」で人物を取り、種の点を含む塊だけを残す。

  python3 parts_cut.py → parts/k2_*.png（と確認用の parts/k2_sheet.png）
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "ref", "konsei_parts.png")
OUT = os.path.join(HERE, "parts")

# 名前: (切り出す範囲（資料の座標）, 種の点（同じ座標）, 残す y の範囲（範囲の中の座標・省略可）)
PARTS = {
    "head":      ((940, 80, 1005, 146), (975, 115), None),            # 頭部（正面・顔つき）
    "hair_back": ((638, 80, 754, 200), (700, 150), None),             # 後ろ髪
    "capelet":   ((328, 140, 478, 222), (420, 180), (4, 82)),         # 肩のケープ（前髪と分ける）
    "torso":     ((495, 138, 590, 240), (540, 190), None),            # 胴（上半身・ベスト）
    "legs":      ((503, 240, 584, 430), (545, 330), None),            # 腰から下（ショートパンツ・ニーハイ・ブーツ）
    "arm_r":     ((321, 208, 400, 315), (360, 250), None),            # 腕（画面左・キャラの右腕）
    "arm_l":     ((666, 206, 752, 312), (710, 250), None),            # 腕（画面右・キャラの左腕）
    "coat_r":    ((330, 264, 496, 424), (470, 330), None),            # コート前（画面左側の 2 枚）
    "coat_l":    ((590, 263, 748, 428), (620, 330), None),            # コート前（画面右側の 2 枚）
}


def cut(box, seed, yr, th=38):
    im = Image.open(SRC).convert("RGB").crop(box)
    a = np.array(im)
    lum = a.astype(int).max(-1)
    m = nd.binary_opening(lum > th)
    m = nd.binary_fill_holes(nd.binary_closing(m, iterations=2))
    if yr:
        m[:yr[0]] = False
        m[yr[1]:] = False
    lab, _ = nd.label(m)
    k = lab[seed[1] - box[1], seed[0] - box[0]]
    if k == 0:                                   # 種が穴に落ちたら、いちばん大きな塊
        sizes = nd.sum(m, lab, range(1, lab.max() + 1))
        k = int(np.argmax(sizes)) + 1
    m = lab == k
    # 縁の 1 ドットは背景の黒がにじむので少し削る（アルファで弱める）
    inner = nd.binary_erosion(m)
    alpha = (m * 150 + inner * 105).astype(np.uint8)
    out = Image.fromarray(np.dstack([a, alpha]), "RGBA")
    bb = out.getbbox()
    return out.crop(bb), (box[0] + bb[0], box[1] + bb[1])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ims = {}
    for name, (box, seed, yr) in PARTS.items():
        im, org = cut(box, seed, yr)
        im.save(os.path.join(OUT, f"k2_{name}.png"))
        ims[name] = im
        print(f"{name:10s} {im.size} at {org}")
    # 確認用シート
    S = 2
    W = sum(i.width for i in ims.values()) * S + 10 * (len(ims) + 1)
    H = max(i.height for i in ims.values()) * S + 20
    sh = Image.new("RGBA", (W, H), (90, 96, 130, 255))
    x = 10
    for im in ims.values():
        sh.alpha_composite(im.resize((im.width * S, im.height * S), Image.NEAREST), (x, 10))
        x += im.width * S + 10
    sh.save(os.path.join(OUT, "k2_sheet.png"))
