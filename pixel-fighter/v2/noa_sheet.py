# -*- coding: utf-8 -*-
"""雷神 ノアの確認用シート：ドット絵のポーズ・名前の板・技名の演出（out/noa_sheet.png）"""
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noa
import stage
import ui_kit
from anim import TOP
from fight3 import G, STANCE, PALM, CHARGE_UP, DASH, WINDUP, CROUCH, GUARD, HIT, W
from fight5 import draw_char
from raijin_title import RaijinTitle

HERE = os.path.dirname(os.path.abspath(__file__))
REST = W(STANCE, lean=-3, hip=(0, -28.0), f_foot=(-3, G), b_foot=(3, G), f_up=96, f_low=104, b_up=86, b_low=96)
POSES = [("棒立ち（槍）", W(REST, sw=268)), ("棒立ち（素手）", W(REST, face="closed", no_spear=True)),
         ("突き", W(PALM, sw=180, face="shout")), ("踏み込み", W(DASH, sw=185, f_up=150, f_low=170)),
         ("掲げ", W(CHARGE_UP, sw=275, face="glow")), ("溜め", W(WINDUP, sw=200)),
         ("しゃがみ", W(CROUCH, sw=160)), ("防御", W(GUARD, sw=250)), ("被弾", W(HIT, sw=230))]


def main():
    bg = stage.background_ruins(TOP).convert("RGBA")
    tiles = []
    for name, p in POSES:
        im, xy, *_ = draw_char(noa, p, (0, 0), 0, 1, 1, False)
        cx, cy = xy[0] + im.width // 2, xy[1] + im.height // 2
        t = bg.crop((int(cx) - 40, 150, int(cx) + 40, 214)).copy()
        t.alpha_composite(im, (int(xy[0]) - (int(cx) - 40), int(xy[1]) - 150))
        tiles.append((name, t.resize((t.width * 5, t.height * 5), Image.NEAREST)))
    tw, th = tiles[0][1].size
    cols = 5
    rows = (len(tiles) + cols - 1) // cols
    title = RaijinTitle("雷迅突", "雷術", q=4)
    frames = [title.frame(i, 60) for i in (0, 2, 4, 8, 20, 40)]
    fw = max(f.width for f in frames)
    plate = ui_kit.name_plate("noa", "雷神 ノア", -1, size=120)
    H = rows * (th + 30) + plate.height + 40 + 3 * (frames[0].height + 10) + 40
    sheet = Image.new("RGBA", (max(cols * tw, 2 * fw + 40), H), (20, 18, 32, 255))
    d = ImageDraw.Draw(sheet)
    font = ui_kit.ImageFont.truetype(ui_kit.MINCHO, 24) if hasattr(ui_kit, "ImageFont") else None
    for k, (name, t) in enumerate(tiles):
        x, y = (k % cols) * tw, (k // cols) * (th + 30)
        sheet.alpha_composite(t, (x, y + 30))
        d.text((x + 8, y + 2), name, fill=(255, 230, 150), font=font)
    y = rows * (th + 30) + 20
    sheet.alpha_composite(plate, (20, y))
    y += plate.height + 20
    for k, f in enumerate(frames):
        sheet.alpha_composite(f, (20 + (k % 2) * (fw + 20), y + (k // 2) * (f.height + 10)))
    sheet.convert("RGB").save(os.path.join(HERE, "out", "noa_sheet.png"))


if __name__ == "__main__":
    main()
