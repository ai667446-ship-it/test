# -*- coding: utf-8 -*-
"""縦長（TikTok 9:16）版を作る：横長の動画（16:9）を中央に置き、上下の余白にキャラクターのイラストを入れる。

  python3 vertical.py 入力.mp4 出力.mp4 --top rumina --bottom shizuku

・上の帯 = 動画で左に立つキャラ、下の帯 = 右に立つキャラ（対戦動画の並びと合わせる）
・紹介動画（1 人）は --top と --bottom に同じキャラを渡すと、下の帯は別の絵（カットイン用の絵があればそれ）を使う
・TikTok の画面では、上端に検索欄、右側にいいね等のボタン、下側に説明文が重なる。
  顔は上の帯の中ほど、名前は動画に近い側に置き、説明文が重なる下端には大事なものを置かない
・新しいキャラは ART に（イラストのパス、顔の中心、切り出す幅、裏返すか）を足す。名前・色は ui_kit.STYLE と NAMES
"""
import argparse
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps

import ui_kit

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
VH = 608                       # 動画の高さ（1080 幅で 16:9）
VY = (H - VH) // 2             # 動画の上端
BAND = VY                      # 上下の帯の高さ

NAMES = {"rumina": "影環ルミナ", "shizuku": "鳴海 しずく", "yuto": "天ヶ瀬 夕斗", "yui": "墨崎 結", "shion": "紫苑", "noa": "雷神ノア", "revana": "レヴァナ"}
# キー → (イラスト, 顔の中心 (x, y), 切り出す幅（元画像の px）, 左右反転)。flip は「上の帯で右（動画の中央）を向かせる」ため
ART = {
    "rumina": ("ref/rumina_vs.png", (600, 430), 1086, True),
    "shizuku": ("ref/shizuku_vs_art.png", (535, 320), 1100, False),
    "yuto": ("ref/yuto_vs_art.png", (390, 280), 1000, True),
    "yui": ("ref/yui_vs_art.png", None, None, False),
    "shion": ("ref/shion_vs_art.png", None, None, False),
    "noa": ("ref/noa_vs_art.png", (300, 330), 1150, True),
    "revana": ("ref/revana_vs_art.png", (600, 200), 720, False),
}
ALT = {"shizuku": "ref/cutin/cutin_shizuku_bg.png", "yuto": "ref/cutin/cutin_yuto_bg.png",
       "yui": "ref/cutin/cutin_yui_bg.png", "shion": "ref/cutin/cutin_shion_bg.png", "nagi": "ref/cutin/cutin_nagi_bg.png",
       "noa": "ref/cutin/cutin_noa_bg.png"}


def crop_band(key, alt=False):
    """帯（1080×BAND）を覆うように、顔を中ほどに置いて切り出す"""
    path, face, cw, flip = ART[key]
    if alt and key in ALT:
        path, face, cw, flip = ALT[key], None, None, False
    im = Image.open(os.path.join(HERE, path)).convert("RGB")
    if face is None:
        face = (im.width * 0.5, im.height * 0.35)
    cw = min(cw or im.width, im.width)
    ch = cw * BAND / W
    if ch > im.height:
        ch = im.height
        cw = ch * W / BAND
    x0 = min(max(0, face[0] - cw / 2), im.width - cw)
    y0 = min(max(0, face[1] - ch * 0.45), im.height - ch)
    im = im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, BAND), Image.LANCZOS)
    return ImageOps.mirror(im) if flip else im


def band(key, top, alt=False):
    st = ui_kit.STYLE.get(key, dict(col=(200, 200, 220), accent=(255, 255, 255), dark=(10, 10, 20)))
    art = crop_band(key, alt).convert("RGBA")
    tint = Image.new("RGBA", art.size, st["col"] + (34,))
    art.alpha_composite(tint)
    # 動画に接する側を暗く（動画との境目をなじませる）、外側も少し落とす
    g = Image.new("L", (1, BAND))
    for y in range(BAND):
        v = y / (BAND - 1) if top else 1 - y / (BAND - 1)       # 動画側ほど 1
        g.putpixel((0, y), int(255 * (max(0.0, v - 0.55) / 0.45) ** 1.6 * 0.85))
    shade = Image.new("RGBA", art.size, (4, 4, 10, 255))
    shade.putalpha(g.resize(art.size))
    art.alpha_composite(shade)
    d = ImageDraw.Draw(art)
    # 動画との境目：キャラの色の線＋ドットの点線（ピクセルの世界観）
    P = ui_kit.P
    ye = BAND - P if top else 0
    d.rectangle([0, ye, W, ye + P - 1], fill=st["col"] + (255,))
    yd = ye - 2 * P if top else ye + 2 * P
    for x in range(0, W, 4 * P):
        d.rectangle([x, yd, x + P - 1, yd + P - 1], fill=st["accent"] + (220,))
    # 名前（動画に近い側。上の帯は左下、下の帯は右上）
    if key in NAMES:
        pl = ui_kit.name_plate(key, NAMES[key], -1 if top else 1, size=120)
        k = min(1.0, 760 / pl.width)
        if k < 1:
            pl = pl.resize((int(pl.width * k), int(pl.height * k)), Image.LANCZOS)
        if top:
            art.alpha_composite(pl, (24, BAND - pl.height - 5 * P))
        else:
            art.alpha_composite(pl, (W - pl.width - 24, 5 * P))
    return art


def background(top_key, bottom_key):
    bg = Image.new("RGBA", (W, H), (4, 4, 10, 255))
    bg.alpha_composite(band(top_key, True), (0, 0))
    bg.alpha_composite(band(bottom_key, False, alt=(bottom_key == top_key)), (0, VY + VH))
    return bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--top", required=True)
    ap.add_argument("--bottom", required=True)
    ap.add_argument("--still", help="背景だけを PNG に書き出す（確認用）")
    a = ap.parse_args()
    bg = background(a.top, a.bottom)
    png = a.still or os.path.splitext(a.dst)[0] + "_bg.png"
    bg.convert("RGB").save(png)
    if a.still:
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", a.src,
           "-filter_complex", f"[1:v]scale={W}:{VH}:flags=lanczos[v];[0:v][v]overlay=0:{VY}:shortest=1,format=yuv420p[o]",
           "-map", "[o]", "-map", "1:a?", "-c:v", "libx264", "-crf", "17", "-r", "60", "-c:a", "copy", "-movflags", "+faststart",
           a.dst]
    subprocess.run(cmd, check=True)
    os.remove(png)
    print("縦長版：", a.dst)


if __name__ == "__main__":
    main()
