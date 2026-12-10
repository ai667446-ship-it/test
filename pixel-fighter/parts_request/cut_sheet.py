# -*- coding: utf-8 -*-
"""緑一色（または透明）の背景のパーツ表から、パーツを 1 つずつ透過 PNG に切り出す。

  python3 cut_sheet.py 表.png 出力フォルダ [--key 00FF00|FF00FF] [--min 400]
  （紺星は緑 00FF00、黄緑を使うルミナはマゼンタ FF00FF）
→ 出力フォルダ/part_01.png …（左上から順。切り出した範囲の元の座標をファイル名の横の index.txt に書く）と、
  番号を振った確認用の contact.png。番号を見て、仕様書の名前（head, hair_front …）に付け替える。

緑の背景は、緑みの強さで透明度を決めて縁をなめらかに抜き、縁に残る緑のにじみ（スピル）を消す。
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd

FONT = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"


def key_alpha(rgb, key):
    """背景色からの離れ具合で透明度（0〜1）。緑背景のときは「緑だけが強い」度合いで判定する"""
    r, g, b = [rgb[..., i].astype(float) for i in range(3)]
    if key == (0, 255, 0):
        greenness = g - np.maximum(r, b)                 # 0（緑でない）〜 255（純粋な緑）
        a = 1.0 - np.clip((greenness - 40) / 120, 0, 1)
        # にじみ消し：緑が他より強い所は、緑を他の 2 色の大きい方まで下げる
        spill = (g > np.maximum(r, b)) & (a < 0.98)      # 縁（半透明の所）だけ。中の色は変えない
        rgb = rgb.copy()
        rgb[..., 1] = np.where(spill, np.maximum(r, b), g).astype(np.uint8)
        return a, rgb
    if key == (255, 0, 255):                             # マゼンタ背景（黄緑を使うルミナ用）
        mag = np.minimum(r, b) - g                       # 赤と青が強く、緑が弱いほどマゼンタ
        a = 1.0 - np.clip((mag - 40) / 120, 0, 1)
        spill = (np.minimum(r, b) > g) & (a < 0.98)
        rgb = rgb.copy()
        rgb[..., 0] = np.where(spill, np.minimum(r, g + (r - g) * a), r).astype(np.uint8)
        rgb[..., 2] = np.where(spill, np.minimum(b, g + (b - g) * a), b).astype(np.uint8)
        return a, rgb
    d = np.sqrt(((rgb.astype(float) - np.array(key)) ** 2).sum(-1))
    return np.clip((d - 20) / 60, 0, 1), rgb


def main(argv):
    src, out = argv[1], argv[2]
    key = tuple(int((argv[argv.index("--key") + 1] if "--key" in argv else "00FF00")[i:i + 2], 16) for i in (0, 2, 4))
    min_px = int(argv[argv.index("--min") + 1]) if "--min" in argv else 400
    im = Image.open(src)
    os.makedirs(out, exist_ok=True)
    if im.mode == "RGBA" and np.asarray(im.getchannel("A")).min() < 250:
        rgba = np.asarray(im).copy()
        a = rgba[..., 3] / 255.0
        rgb = rgba[..., :3]
    else:
        a, rgb = key_alpha(np.asarray(im.convert("RGB")), key)
    solid = a > 0.5
    solid = nd.binary_closing(solid, iterations=2)
    lab, n = nd.label(solid)
    boxes = nd.find_objects(lab)
    items = []
    for i, sl in enumerate(boxes, 1):
        if sl is None:
            continue
        mask = lab[sl] == i
        if mask.sum() < min_px:
            continue
        items.append((sl[0].start, sl[1].start, sl, i))
    # 左上から：行（高さの 1/3 で丸める）→ 列
    items.sort(key=lambda it: (round(it[0] / max(1, im.height / 12)), it[1]))
    lines, thumbs = [], []
    for k, (_, _, sl, i) in enumerate(items, 1):
        y0, y1 = max(0, sl[0].start - 4), min(im.height, sl[0].stop + 4)
        x0, x1 = max(0, sl[1].start - 4), min(im.width, sl[1].stop + 4)
        own = nd.binary_dilation(lab[y0:y1, x0:x1] == i, iterations=4)       # なめらかな縁も含める
        alpha = (a[y0:y1, x0:x1] * own * 255).astype(np.uint8)
        part = np.dstack([rgb[y0:y1, x0:x1], alpha])
        name = f"part_{k:02d}.png"
        Image.fromarray(part, "RGBA").save(os.path.join(out, name))
        lines.append(f"{name}\t{x0},{y0},{x1},{y1}\t{x1 - x0}x{y1 - y0}")
        thumbs.append((name, Image.fromarray(part, "RGBA")))
    with open(os.path.join(out, "index.txt"), "w", encoding="utf-8") as f:
        f.write("ファイル\t元の範囲(x0,y0,x1,y1)\t大きさ\n" + "\n".join(lines) + "\n")
    # 確認用：番号付きの一覧
    cell = 260
    cols = 6
    sheet = Image.new("RGB", (cell * cols, (cell + 24) * max(1, (len(thumbs) + cols - 1) // cols)), (60, 60, 70))
    try:
        f = ImageFont.truetype(FONT, 18)
    except OSError:
        f = ImageFont.load_default()
    for j, (name, p) in enumerate(thumbs):
        k = min(1.0, (cell - 10) / max(p.size))
        t = p.resize((max(1, int(p.width * k)), max(1, int(p.height * k))), Image.LANCZOS)
        x, y = (j % cols) * cell, (j // cols) * (cell + 24)
        bg = Image.new("RGBA", (cell, cell), (120, 120, 130, 255))
        bg.alpha_composite(t, ((cell - t.width) // 2, (cell - t.height) // 2))
        sheet.paste(bg.convert("RGB"), (x, y + 24))
        ImageDraw.Draw(sheet).text((x + 4, y + 2), f"{name}  {p.width}x{p.height}", font=f, fill=(255, 255, 255))
    sheet.save(os.path.join(out, "contact.png"))
    print(f"{len(items)} 個 → {out}（index.txt・contact.png）")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
    else:
        main(sys.argv)
