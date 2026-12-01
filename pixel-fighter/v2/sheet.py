# -*- coding: utf-8 -*-
"""白緋 v2 のキャラクター設定シート（確認用）。"""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, ".")
from preview import parse, to_img
from compose import compose, tail_img
import rig

P = rig.PAL
F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
BG = (40, 38, 48)
PANEL = (124, 120, 134)
FLOOR = (160, 156, 168)
TXT = (240, 236, 244)
SUB = (180, 174, 196)


def views():
    import rig, rig_fb
    def tight(im):
        return im.crop(im.getbbox())
    import rig_q
    return tight(rig_fb.front()), tight(rig_q.draw()), tight(rig.draw()), tight(rig_fb.back())


def font(sz):
    return ImageFont.truetype(F, sz)


def build(path):
    front, quarter, side, back = views()
    S = 8
    W, H = 1600, 1180
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.text((48, 32), "白緋（シラヒ）  キャラクター設定  v5", font=font(48), fill=TXT)
    d.text((50, 92), "白狐の巫女 ／ 主人公（毎回登場）／ 身長54ドット（耳まで）・約5頭身 ／ 輪郭線なし・各色2トーン", font=font(24), fill=SUB)

    # 三面図
    px0, py0, pw, ph = 48, 150, 1000, 520
    d.rectangle([px0, py0, px0 + pw, py0 + ph], fill=PANEL)
    d.rectangle([px0, py0 + ph - 48, px0 + pw, py0 + ph], fill=FLOOR)
    labels = ["正面", "斜め前（基本）", "横（左向き）", "背面"]
    xs = [40, 270, 520, 770]
    for im, x, lab in zip((front, quarter, side, back), xs, labels):
        big = im.resize((im.width * S, im.height * S), Image.NEAREST)
        out.paste(big, (px0 + x, py0 + ph - 48 - big.height + 8), big)
        d.text((px0 + x, py0 + 14), lab, font=font(28), fill=TXT)

    # 顔アップ
    fx0, fy0 = 1080, 150
    d.rectangle([fx0, fy0, fx0 + 472, fy0 + 330], fill=PANEL)
    d.text((fx0 + 16, fy0 + 12), "顔（正面・斜め前）", font=font(28), fill=TXT)
    fhead = front.crop((0, 0, 17, 17))  # 正面の頭（左端から）
    shead = quarter.crop((0, 0, 16, 17))
    for i, hd in enumerate((fhead, shead)):
        b = hd.resize((hd.width * 12, hd.height * 12), Image.NEAREST)
        out.paste(b, (fx0 + 16 + i * 230, fy0 + 60), b)

    # パレット
    py = 500
    d.rectangle([fx0, py, fx0 + 472, py + 170], fill=PANEL)
    d.text((fx0 + 16, py + 10), "パレット（光／影）", font=font(28), fill=TXT)
    groups = [("髪・耳・尻尾", "Hh"), ("肌", "Ss"), ("白衣", "Ww"), ("緋（袴・隈取り）", "Rr"),
              ("青緑（襟・帯）", "Tt"), ("脚絆／草履／目", "LDA")]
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
    scr.paste(quarter, (80, 160 - quarter.height + 2), quarter)
    scr = scr.resize((sw, sh), Image.NEAREST)
    out.paste(scr, (sx0, sy0 + 44))
    ImageDraw.Draw(out).rectangle([sx0, sy0 + 44, sx0 + sw, sy0 + 44 + sh], outline=SUB, width=2)

    # 設定メモ
    notes = [
        "■ v5：正面の頭を肩幅より小さく（頭17→13ドット幅、目の間5→3ドット、目は1ドット幅）",
        "■ v4 で直したところ",
        "  ・「斜め前（3/4）」を追加：開幕の立ち姿＝バトルの基本姿勢",
        "     体は相手（左）へ向けつつ胸と両肩を見せ、顔も斜め。足は肩幅で膝を軽く曲げる",
        "  ・顔の幅を細く：正面は肌11→8ドット、斜め前は6ドット（参考と同じくらい）",
        "■ 向きの使い分け",
        "  斜め前＝立ち・構え・溜め・勝利 ／ 横＝踏み込み・斬撃・突進 ／ 背面＝振り向き演出",
        "■ v3 からの継続",
        "  約5頭身・膝と足首のある脚・右前の襟・帯（後ろに緋の結び目）・巫女の袖",
        "■ シルエットの決め手",
        "  三角の狐耳 ／ 腰までの白髪 ／ 先が狐火の尻尾 ／ 緋袴＋白い脚",
        "■ 確認したい点",
        "  ・見た目（顔の幅・袴の丈・尻尾の大きさ・色）",
        "  ・武器（薙刀／扇／素手の狐火）",
    ]
    for i, t in enumerate(notes):
        d.text((sx0 + sw + 48, sy0 + 44 + i * 30), t, font=font(22),
               fill=TXT if t.startswith("■") else SUB)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "shirahi_sheet.png")
