# -*- coding: utf-8 -*-
"""動きの設定シート：扇のデザイン＋技の流れ（キーポーズ9枚）＋タイミング表。"""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, ".")
import rig, rig_q, poses
from flat import Flat
from fan import draw_fan

F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
BG = (40, 38, 48)
PANEL = (124, 120, 134)
FLOOR = (160, 156, 168)
TXT = (240, 236, 244)
SUB = (180, 174, 196)
ACC = (255, 140, 120)

TIMING = [  # (開始秒, 終了秒, コマ数, 内容)
    (0.0, 0.7, "4コマ ループ", "立ち。呼吸で上半身が1ドット上下、尻尾と髪が揺れる"),
    (0.7, 0.9, "2コマ", "沈み込んで扇を振りかぶる（ここで一瞬止める）"),
    (0.9, 1.3, "3コマ＋発光1", "一閃：横薙ぎ。当たった瞬間に白い発光、緋の三日月、煙の波"),
    (1.3, 1.7, "3コマ＋発光1", "二閃：返しの斬り下ろし。カメラ1.1倍に寄る"),
    (1.7, 2.1, "3コマ＋発光1", "三閃：斬り上げで相手を打ち上げる"),
    (2.1, 3.0, "6コマ", "舞：跳んで空中で回転。扇を全開、狐火が渦を巻く。カメラが上へ追う"),
    (3.0, 3.6, "4コマ＋停止4", "決め「緋扇・九尾焔」：叩きつけ。巨大な炎の三日月＋九本の炎の尾。"),
    (3.6, 4.0, "3コマ", "着地：低い姿勢、土埃。画面の揺れが収まる"),
    (4.0, 5.5, "2コマ＋静止", "残心：斜め前に戻り扇をパチンと閉じる→1.3秒静止→ループ"),
]


def font(sz):
    return ImageFont.truetype(F, sz)


def fan_samples():
    out = []
    for state, ang in (("closed", -60), ("open", -90)):
        c = Flat(30, 24, 15, 20, rig.PAL)
        draw_fan(c, (0, 0), ang, state, 140)
        im = c.image()
        out.append(im.crop(im.getbbox()))
    return out


def build(path):
    W, H = 1700, 1240
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.text((48, 28), "白緋（シラヒ）  動きの設定  v1", font=font(48), fill=TXT)
    d.text((50, 88), "武器：緋扇（ひおうぎ）／ 1話 約5.5秒・最後に静止してループ ／ 参考シリーズの時間配分をもとに設定",
           font=font(24), fill=SUB)

    # キーポーズ
    S = 5
    px0, py0 = 48, 140
    cw, ch = 176, 380
    for i, (name, v, p) in enumerate(poses.KEY):
        row, col = divmod(i, 5) if i < 5 else (1, i - 5)
        x = px0 + col * (cw + 12) if i < 5 else px0 + col * (cw + 12)
        y = py0 + row * (ch + 16)
        d.rectangle([x, y, x + cw, y + ch], fill=PANEL)
        d.rectangle([x, y + ch - 30, x + cw, y + ch], fill=FLOOR)
        im = rig_q.draw(p) if v == "q" else rig.draw(p)
        im = im.crop((6, 0, 70, 70))
        big = im.resize((im.width * S // 2 * 1, im.height * S // 2 * 1), Image.NEAREST)
        big = im.resize((int(im.width * 2.6), int(im.height * 2.6)), Image.NEAREST)
        out.paste(big, (x + (cw - big.width) // 2, y + ch - 30 - big.height + 14), big)
        d.text((x + 8, y + 6), f"{i + 1}", font=font(28), fill=ACC)
        d.text((x + 36, y + 10), name, font=font(18), fill=TXT)
        t0, t1, n, _ = TIMING[i]
        d.text((x + 8, y + 40), f"{t0:.1f}〜{t1:.1f}秒  {n}", font=font(16), fill=SUB)

    # 扇
    fx, fy = 48 + 4 * (cw + 12), py0 + ch + 16
    d.rectangle([fx, fy, fx + cw + 200, fy + ch], fill=PANEL)
    d.text((fx + 10, fy + 8), "緋扇（ひおうぎ）", font=font(24), fill=TXT)
    for k, im in enumerate(fan_samples()):
        big = im.resize((im.width * 8, im.height * 8), Image.NEAREST)
        out.paste(big, (fx + 16 + k * 120, fy + 60), big)
    d.text((fx + 12, fy + 260), "閉じ：黒漆の骨＋緋の房", font=font(18), fill=SUB)
    d.text((fx + 12, fy + 288), "開き：白い扇面・緋の縁・狐火の紋", font=font(18), fill=SUB)
    d.text((fx + 12, fy + 316), "振ると軌跡が緋の三日月になる", font=font(18), fill=SUB)

    # タイミング表
    ty = py0 + 2 * (ch + 16) + 10
    d.text((48, ty), "タイミング表（30fpsで書き出し。ドット絵は1コマを2〜3フレーム表示＝約12〜15コマ/秒）",
           font=font(24), fill=TXT)
    for i, (t0, t1, n, txt) in enumerate(TIMING):
        yy = ty + 40 + i * 30
        d.text((60, yy), f"{i + 1}", font=font(20), fill=ACC)
        d.text((90, yy), f"{t0:.1f}〜{t1:.1f}秒", font=font(20), fill=SUB)
        d.text((240, yy), n, font=font(20), fill=SUB)
        d.text((420, yy), txt, font=font(20), fill=TXT)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1])
