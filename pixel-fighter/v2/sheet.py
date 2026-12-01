# -*- coding: utf-8 -*-
"""白緋 v2 のキャラクター設定シート（確認用）。"""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, ".")
from preview import parse, to_img
from compose import compose, tail_img
import shirahi as c

P = c.PAL
F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
BG = (40, 38, 48)
PANEL = (124, 120, 134)
FLOOR = (160, 156, 168)
TXT = (240, 236, 244)
SUB = (180, 174, 196)


def views():
    front = compose([(tail_img(c.SIDE_TAIL, P), (11, 12)), (to_img(parse(c.FRONT), P), (0, 0))])
    side = compose([(tail_img(c.SIDE_TAIL, P), c.SIDE_TAIL_AT), (to_img(parse(c.SIDE), P), (0, 0))])
    back = compose([(to_img(parse(c.BACK), P), (0, 0)), (tail_img(c.BACK_TAIL, P), c.BACK_TAIL_AT)])
    return front, side, back


def font(sz):
    return ImageFont.truetype(F, sz)


def build(path):
    front, side, back = views()
    S = 8
    W, H = 1600, 1180
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.text((48, 32), "白緋（シラヒ）  キャラクター設定  v2", font=font(48), fill=TXT)
    d.text((50, 92), "白狐の巫女 ／ 主人公（毎回登場）／ 身長46ドット・約4.5頭身 ／ 輪郭線なし・各色2トーン", font=font(24), fill=SUB)

    # 三面図
    px0, py0, pw, ph = 48, 150, 1000, 520
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=PANEL)
    d.rectangle([px0, py0 + ph - 48, px0 + pw, py0 + ph], fill=FLOOR)
    labels = ["正面", "横（左向き）", "背面"]
    xs = [110, 410, 760]
    for im, x, lab in zip((front, side, back), xs, labels):
        big = im.resize((im.width * S, im.height * S), Image.NEAREST)
        out.paste(big, (px0 + x, py0 + ph - 48 - big.height + 8), big)
        d.text((px0 + x, py0 + 14), lab, font=font(28), fill=TXT)

    # 顔アップ
    fx0, fy0 = 1080, 150
    d.rectangle([fx0, fy0, fx0 + 472, fy0 + 330], fill=PANEL)
    d.text((fx0 + 16, fy0 + 12), "顔（正面・横）", font=font(28), fill=TXT)
    fhead = front.crop((2, 0, 20, 19))
    shead = side.crop((3, 0, 22, 19))
    for i, hd in enumerate((fhead, shead)):
        b = hd.resize((hd.width * 12, hd.height * 12), Image.NEAREST)
        out.paste(b, (fx0 + 16 + i * 230, fy0 + 60), b)

    # パレット
    py = 500
    d.rectangle([fx0, py, fx0 + 472, py + 170], fill=PANEL)
    d.text((fx0 + 16, py + 10), "パレット（光／影）", font=font(28), fill=TXT)
    groups = [("髪・耳・尻尾", "Hh"), ("肌", "Ss"), ("白衣", "Ww"), ("緋（袴・隈取り）", "Rr"),
              ("青緑（襟・帯）", "Tt"), ("目・炎", "AO")]
    for i, (name, keys) in enumerate(groups):
        x = fx0 + 16 + (i % 3) * 152
        y = py + 52 + (i // 3) * 56
        for j, k in enumerate(keys):
            d.rectangle([x + j * 26, y, x + j * 26 + 24, y + 24], fill=P[k])
        d.text((x, y + 28), name, font=font(16), fill=TXT)

    # 画面の中の大きさ
    sx0, sy0 = 48, 700
    d.text((sx0, sy0), "TikTok画面の中の大きさ（135×240ドット → 8倍で1080×1920）", font=font(26), fill=TXT)
    k = 1.6
    sw, sh = int(135 * k), int(240 * k)
    scr = Image.new("RGB", (135, 240), PANEL)
    sd = ImageDraw.Draw(scr)
    sd.rectangle([0, 160, 135, 240], fill=FLOOR)
    scr.paste(side, (82, 160 - side.height + 2), side)
    scr = scr.resize((sw, sh), Image.NEAREST)
    out.paste(scr, (sx0, sy0 + 44))
    ImageDraw.Draw(out).rectangle([sx0, sy0 + 44, sx0 + sw, sy0 + 44 + sh], outline=SUB, width=2)

    # 設定メモ
    notes = [
        "■ シルエットの決め手（遠目でも分かる4点）",
        "  ① 三角の狐耳（内側が緋）  ② 腰まである白い髪",
        "  ③ 大きな尻尾・先が狐火の炎  ④ 緋袴（下半身が赤い塊）",
        "■ 色の役割",
        "  白＝本体／緋＝技・感情・アクセント／青緑＝差し色（襟と帯だけ）",
        "  髪は青みの白、白衣は暖かい白にして、同じ白でも塊が分かれるようにした",
        "■ 顔",
        "  目は琥珀の2ドット＋まつげ。目尻と額に緋の隈取り（額は狐火のしずく形）",
        "  口は基本描かない。叫ぶ・笑うときだけ1〜2ドット足す",
        "■ 向き",
        "  画面右に立ち、左の相手へ技を出す（参考シリーズと同じ配置）",
        "  尻尾は体の後ろで常に揺らし、技の前は逆立てて炎を大きくする",
        "■ 未決定（確認したい点）",
        "  武器を持たせるか（薙刀・扇・素手の狐火 のどれか）",
    ]
    for i, t in enumerate(notes):
        d.text((sx0 + sw + 48, sy0 + 44 + i * 30), t, font=font(22),
               fill=TXT if t.startswith("■") else SUB)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "shirahi_sheet.png")
