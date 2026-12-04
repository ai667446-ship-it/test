# -*- coding: utf-8 -*-
"""宵蓮（よいはす）の確認シート：白緋との背丈比べ・キーポーズ・パレット。

  python3 hana_sheet.py hana_sheet_v1.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hana
import poses
import rig

F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
BG, PANEL, FLOOR = (40, 38, 48), (124, 120, 134), (160, 156, 168)
TXT, SUB, ACC = (240, 236, 244), (180, 174, 196), (255, 178, 196)
G = poses.ANKLE_Y

# キーポーズ（足首指定の脚は IK で解き、可動域を検査する）
KEYS = [
    ("立ち", dict()),
    ("構え（体術）", dict(lean=6, hip=(0, -26), f_foot=(-7, G), b_foot=(7, G),
                       f_up=150, f_low=250, b_up=128, b_low=232, cape=1.0)),
    ("上段蹴り", dict(lean=-20, hip=(1.5, -28.5), b_foot=(3, G), f_thigh=216, f_shin=212,
                    f_up=165, f_low=185, b_up=58, b_low=80, cape=3.0, hair=3, face="shout")),
    ("掌打＋花弁の衝撃", dict(lean=14, hip=(-4, -25), f_foot=(-14, G), b_foot=(8, G),
                         f_up=182, f_low=186, b_up=60, b_low=118, cape=4.0, hair=4, face="shout")),
    ("詠唱（天華の開花）", dict(lean=-6, hip=(0, -28), f_foot=(-4, G), b_foot=(4, G),
                         f_up=212, f_low=240, b_up=226, b_low=252, cape=2.0, face="closed")),
]


def font(sz):
    return ImageFont.truetype(F, sz)


def build(path):
    S = 5
    W_, H_ = 1700, 980
    out = Image.new("RGB", (W_, H_), BG)
    d = ImageDraw.Draw(out)
    d.text((40, 24), "宵蓮（よいはす）  ドット絵 v1", font=font(44), fill=TXT)
    d.text((42, 80), "設定資料 5754.png をもとに作成。白緋と同じ骨格・関節の可動域・IK で動かす（太もも・すね 13、白緋は 11）",
           font=font(20), fill=SUB)

    # 背丈比べ
    px, py, pw, ph = 40, 120, 380, 520
    d.rectangle([px, py, px + pw, py + ph], fill=PANEL)
    d.rectangle([px, py + ph - 30, px + pw, py + ph], fill=FLOOR)
    d.text((px + 12, py + 8), "背丈比べ", font=font(22), fill=TXT)
    lay = Image.new("RGBA", (pw // S, (ph - 30) // S))
    gy = lay.height
    sh = rig.draw()
    lay.alpha_composite(sh, (24 - rig.OX, gy - rig.OY))
    lay.alpha_composite(hana.draw(), (54 - hana.OX, gy - hana.OY))
    big = lay.resize((lay.width * S, lay.height * S), Image.NEAREST)
    out.paste(big, (px, py), big)
    d.text((px + 60, py + ph - 26), "白緋 約56", font=font(18), fill=(70, 66, 80))
    d.text((px + 210, py + ph - 26), "宵蓮 約62（7頭身）", font=font(18), fill=(70, 66, 80))

    # キーポーズ
    x0 = px + pw + 16
    cw = 236
    for i, (name, pz) in enumerate(KEYS):
        r = poses.resolve(dict(hana.STAND, **pz), hana.THIGH, hana.SHIN)
        bad = poses.check(r)
        x = x0 + i * (cw + 10)
        d.rectangle([x, py, x + cw, py + ph], fill=PANEL)
        d.rectangle([x, py + ph - 30, x + cw, py + ph], fill=FLOOR)
        d.text((x + 10, py + 8), name, font=font(20), fill=TXT)
        d.text((x + 10, py + 36), "可動域 OK" if not bad else "NG " + ",".join(bad), font=font(16),
               fill=SUB if not bad else (255, 120, 120))
        im = hana.draw(r)
        lay = Image.new("RGBA", (cw // S, (ph - 30) // S))
        hx = r.get("hip", (0, 0))[0]
        lay.alpha_composite(im, (int(lay.width / 2 + 4 - hana.OX - hx), lay.height - hana.OY))
        big = lay.resize((lay.width * S, lay.height * S), Image.NEAREST)
        out.paste(big, (x, py), big)

    # パレット
    yy = py + ph + 24
    d.text((40, yy), "パレット", font=font(22), fill=TXT)
    names = [("H", "髪"), ("h", "髪 影"), ("I", "髪 つや"), ("S", "肌"), ("a", "目 琥珀"), ("W", "ケープ"),
             ("w", "ケープ 影"), ("F", "フリル"), ("K", "タイツ"), ("Q", "タイツ つや"), ("B", "リボン"),
             ("E", "ヒール"), ("G", "金の飾り"), ("O", "魔力（花弁）")]
    for k, (key, nm) in enumerate(names):
        x = 40 + (k % 7) * 230
        y = yy + 40 + (k // 7) * 50
        d.rectangle([x, y, x + 36, y + 36], fill=hana.PAL[key])
        d.text((x + 46, y + 8), nm, font=font(18), fill=SUB)
    notes = [
        "魔術師：浮いたまま距離を取り、近づかない。花弁の刃（花びらの飛び道具）を連射する",
        "花環の罠（相手の足もとに蓮の輪→花びらの柱）／天華の開花（必殺：背後に巨大な蓮が咲く）",
        "ケープ・リボン・ボブの毛先は動きに合わせてなびく（白緋の髪・尻尾と同じバネ）",
    ]
    for k, n in enumerate(notes):
        d.text((40, yy + 150 + k * 28), n, font=font(18), fill=SUB)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "hana_sheet_v1.png")
