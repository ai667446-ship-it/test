# -*- coding: utf-8 -*-
"""改善前後の比較シート：改善前の動画（out/before_vol2）と、--range で書き出した改善後の部分動画を同じ時刻で並べる。

  python3 compare.py 6.5 7.12 after.mp4 out.png [--step 2] [--cols 8] [--title 文字] [--crop w,h,x,y（1920×1080 の座標）]
上の行が改善前、下の行が改善後（動きの時計で同じ範囲。ヒットストップのフレームも含む）。
"""
import os
import pickle
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60
BASE = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "before_vol2"   # 改善前の動画のフォルダ（out/ の下）


def frames_of(path, idx, w=480, h=270, crop=None):
    out = []
    pre = f"crop={crop}," if crop else ""
    for i in idx:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{i}),{pre}scale={w}:{h}",
                              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        out.append(Image.frombytes("RGB", (w, h), raw) if len(raw) == w * h * 3 else Image.new("RGB", (w, h)))
    return out


def main():
    a, b, after, dst = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    step = int(sys.argv[sys.argv.index("--step") + 1]) if "--step" in sys.argv else 2
    cols = int(sys.argv[sys.argv.index("--cols") + 1]) if "--cols" in sys.argv else 8
    title = sys.argv[sys.argv.index("--title") + 1] if "--title" in sys.argv else ""
    _, tr, _ = pickle.load(open(os.path.join(HERE, "out", BASE, "track_before.pkl"), "rb"))
    f0, f1 = round(a * FPS), round(b * FPS)
    bi = [i for i, x in enumerate(tr) if f0 <= x[0] <= f1][::step][:cols]
    n_after = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                                  "stream=nb_read_frames", "-of", "csv=p=0", after], capture_output=True, text=True).stdout)
    if os.path.exists(after + ".json"):                     # 改善後も同じ動きの時計の範囲から
        import json
        fa = json.load(open(after + ".json"))
        ai = [i for i, x in enumerate(fa) if f0 <= x <= f1][::step][:cols]
    else:
        ai = list(range(0, n_after, step))[:cols]
    crop = sys.argv[sys.argv.index("--crop") + 1].replace(",", ":") if "--crop" in sys.argv else None
    W, H = (400, round(400 * int(crop.split(":")[1]) / int(crop.split(":")[0]))) if crop else (480, 270)
    top = frames_of(os.path.join(HERE, "out", BASE, "fight4_before.mp4"), bi, W, H, crop)
    bot = frames_of(after, ai, W, H, crop)
    pad = 34
    sheet = Image.new("RGB", (cols * W, 2 * H + pad * 2), (14, 12, 30))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/fonts-japanese-gothic.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    d.text((8, 4), f"改善前  {title}", fill=(230, 230, 230), font=font)
    d.text((8, H + pad + 4), "改善後", fill=(200, 250, 110), font=font)
    for k, im in enumerate(top):
        sheet.paste(im, (k * W, pad))
    for k, im in enumerate(bot):
        sheet.paste(im, (k * W, H + 2 * pad))
    sheet.save(dst)
    print(dst, len(bi), len(ai))


if __name__ == "__main__":
    main()
