# -*- coding: utf-8 -*-
"""設定資料（ref/konsei_design.png）の三面図から、紺星の各アングルを透過 PNG として切り出す（約 190px の高解像度モデルの素）。
背景（暗い一色）との色の差で人物を抜き、いちばん大きな塊だけを残して穴を埋める。

  python3 extract.py → parts/konsei_{front,q_front,side,q_back,back}.png
"""
import os
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "ref", "konsei_design.png")
VIEWS = {"front": (246, 46, 356, 252), "q_front": (362, 46, 458, 252), "side": (474, 46, 556, 252),
         "q_back": (556, 46, 646, 252), "back": (656, 46, 742, 252)}


def label(mask):
    """4 近傍の連結成分（簡易・スタック）"""
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    n = 0
    sizes = [0]
    for y in range(H):
        for x in range(W):
            if mask[y, x] and not lab[y, x]:
                n += 1
                st = [(y, x)]
                lab[y, x] = n
                c = 0
                while st:
                    cy, cx = st.pop()
                    c += 1
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        yy, xx = cy + dy, cx + dx
                        if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                            lab[yy, xx] = n
                            st.append((yy, xx))
                sizes.append(c)
    return lab, sizes


def fill_holes(mask):
    inv = ~mask
    lab, sizes = label(inv)
    border = set(lab[0, :]) | set(lab[-1, :]) | set(lab[:, 0]) | set(lab[:, -1])
    out = mask.copy()
    for i in range(1, len(sizes)):
        if i not in border:
            out[lab == i] = True
    return out


def cut(box, step=14, dark=70):
    """縁から「背景らしい」画素を塗りつぶしで広げる（隣との色の差が step 未満、かつ暗い画素だけ）。
    人物は細い明るい輪郭線で囲まれているので、塗りつぶしはそこで止まる。残りを人物とする"""
    im = Image.open(SRC).convert("RGB").crop(box)
    a = np.array(im).astype(np.int32)
    H, W, _ = a.shape
    lum = a.mean(-1)
    bgm = np.zeros((H, W), bool)
    st = [(y, x) for y in range(H) for x in (0, W - 1)] + [(y, x) for x in range(W) for y in (0, H - 1)]
    for y, x in st:
        bgm[y, x] = True
    while st:
        y, x = st.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and not bgm[yy, xx] and lum[yy, xx] < dark \
                    and np.abs(a[yy, xx] - a[y, x]).sum() < step:
                bgm[yy, xx] = True
                st.append((yy, xx))
    m = ~bgm
    m = np.array(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(3))) > 0
    lab, sizes = label(m)
    big = int(np.argmax(sizes[1:])) + 1
    m = fill_holes(lab == big)
    rgba = np.dstack([a.astype(np.uint8), (m * 255).astype(np.uint8)])
    out = Image.fromarray(rgba, "RGBA")
    return out.crop(out.getbbox())


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
    for name, box in VIEWS.items():
        im = cut(box)
        im.save(os.path.join(HERE, "parts", f"konsei_{name}.png"))
        print(name, im.size)
