# -*- coding: utf-8 -*-
"""動きの設定シート v2：キーポーズ9枚＋扇＋タイミング表（anim.py の実際のコマ割りから計算）。

  python3 motion_sheet.py shirahi_motion_v2.png
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim
import poses
import rig
import rig_q
from fan import draw_fan
from flat import Flat

F = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
BG = (40, 38, 48)
PANEL = (124, 120, 134)
FLOOR = (160, 156, 168)
TXT = (240, 236, 244)
SUB = (180, 174, 196)
ACC = (255, 140, 120)

# (キー, 見出し, 区間の最初のコマの名前, 空中の高さ, 内容)
SEGS = [
    ("構え", "構え", "構え", 0, "立ち。呼吸で上半身が1ドット上下、尻尾と髪が遅れて揺れる"),
    ("踏み込み", "踏み込み（予備動作）", "踏み込み・中", 0, "横を向きながら腰を落とし、扇を頭の後ろへ担ぐ。一瞬止める"),
    ("一閃", "一閃（横薙ぎ）", "一閃・中", 0, "縮地（4Fで18ドット）から横薙ぎ。人形が光ってのけぞり、後ろへ滑る"),
    ("二閃", "二閃（返し）", "二閃・振り上げ", 0, "よろけた人形の背へ斬り下ろす。人形はくの字に折れる"),
    ("三閃", "三閃（打ち上げ）", "三閃・中", 0, "伸び上がって斬り上げ、人形を打ち上げる（空中で回りながら浮く）"),
    ("舞", "舞（空中で回る）", "舞・溜め", 0, "前の膝から跳ぶ（後ろ脚は遅れて畳む）。狐火が体のまわりを回る中で1回転→扇を全開"),
    ("決め", "決め：緋扇・九尾焔", "決め・中", 0, "人形を地面へ叩きつける（柔らかくつぶれて跳ねる）。炎の三日月＋九本の炎の尾"),
    ("着地", "着地", "着地", 0, "前足から着地。九本の尾の先から火球を撃ち、倒れた人形のまわりを爆撃"),
    ("残心", "残心（扇を閉じる）", "残心・中", 0, "扇をパチンと閉じた瞬間に大爆発、人形が吹き飛ぶ→黒煙の中で静止"),
]


def font(sz):
    return ImageFont.truetype(F, sz)


def seg_times():
    segs = {lab: (s0, s1, fl, st) for lab, s0, s1, fl, st in anim.segments()}
    times, counts = [], []
    for key, *_ in SEGS:
        s0, s1, fl, st = segs[key]
        times.append((s0, s1))
        n = round((s1 - s0) * anim.FPS)
        extra = (f"＋発光{fl}F" if fl else "") + (f"＋停止{st}F" if st else "")
        counts.append(f"{n}F" + extra)
    return times, counts


def key_image(key):
    v, p = poses.K[key]
    return rig_q.draw(p) if v == "q" else rig.draw(poses.resolve(p))


def fan_samples():
    out = []
    for state, ang in (("closed", -60), ("open", -90)):
        c = Flat(30, 24, 15, 20, rig.PAL)
        draw_fan(c, (0, 0), ang, state, 140)
        im = c.image()
        out.append(im.crop(im.getbbox()))
    return out


def build(path):
    W, H = 1720, 1310
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    d.text((48, 26), "白緋（シラヒ）  動きの設定  v3", font=font(48), fill=TXT)
    d.text((50, 86), "武器：緋扇（ひおうぎ）／ 1話 5.5秒・60fps・最後に静止してループ ／ 横長 16:9（320×180ドット→1920×1080）",
           font=font(24), fill=SUB)

    times, counts = seg_times()
    S = 3
    px0, py0 = 48, 136
    cw, ch = 316, 372
    floor_h = 26
    for i, (key, title, _, lift, _) in enumerate(SEGS):
        row, col = divmod(i, 5)
        x = px0 + col * (cw + 12)
        y = py0 + row * (ch + 16)
        d.rectangle([x, y, x + cw, y + ch], fill=PANEL)
        d.rectangle([x, y + ch - floor_h, x + cw, y + ch], fill=FLOOR)
        # 見出しは帯の中に収める（隣のパネルにはみ出さない）
        d.rectangle([x, y, x + cw, y + 62], fill=(84, 80, 96))
        d.text((x + 10, y + 4), f"{i + 1}", font=font(28), fill=ACC)
        d.text((x + 38, y + 8), title, font=font(20), fill=TXT)
        t0, t1 = times[i]
        d.text((x + 10, y + 38), f"{t0:.2f}〜{t1:.2f}秒  {counts[i]}", font=font(16), fill=SUB)
        im = key_image(key)
        big = im.resize((im.width * S, im.height * S), Image.NEAREST)
        # 腰（横向き）／足元（斜め前）がパネル中央に来るように置く。空中のポーズは高さを付ける
        hx = poses.K[key][1]["hip"][0] if poses.K[key][0] == "s" else 0
        layer = Image.new("RGBA", (cw, ch - 62))
        lx = cw // 2 + 20 - int((rig.OX + hx) * S)
        ly = (ch - 62 - floor_h) - (rig.OY + lift) * S
        layer.alpha_composite(big, (lx, ly)) if lx >= 0 and ly >= 0 else layer.paste(big, (lx, ly), big)
        out.paste(layer, (x, y + 62), layer)
        hy = poses.K[key][1].get("hip", (0, -24.5))[1] if poses.K[key][0] == "s" else -24.5
        if -hy - 24.5 > 3:
            lift = round(-hy - 24.5)
            d.text((x + cw - 130, y + ch - floor_h + 4), f"高さ {lift}ドット", font=font(16), fill=(90, 86, 100))

    # 扇
    fx, fy = px0 + 4 * (cw + 12), py0 + ch + 16
    d.rectangle([fx, fy, fx + cw, fy + ch], fill=PANEL)
    d.rectangle([fx, fy, fx + cw, fy + 62], fill=(84, 80, 96))
    d.text((fx + 10, fy + 16), "緋扇（ひおうぎ）", font=font(24), fill=TXT)
    for k, im in enumerate(fan_samples()):
        big = im.resize((im.width * 7, im.height * 7), Image.NEAREST)
        out.paste(big, (fx + 20 + k * 110, fy + 90), big)
    d.text((fx + 12, fy + 270), "閉じ：黒漆の骨＋緋の房", font=font(18), fill=SUB)
    d.text((fx + 12, fy + 298), "開き：白い扇面・緋の縁・狐火の紋", font=font(18), fill=SUB)
    d.text((fx + 12, fy + 326), "振ると軌跡が緋の三日月になる", font=font(18), fill=SUB)

    # タイミング表
    ty = py0 + 2 * (ch + 16) + 8
    d.text((48, ty), "タイミング表（60fps・全フレームで絵が動く。ヒットストップ込みの実際の時刻。anim.py から自動で計算）",
           font=font(22), fill=TXT)
    for i, (key, title, _, _, txt) in enumerate(SEGS):
        yy = ty + 36 + i * 28
        t0, t1 = times[i]
        d.text((60, yy), f"{i + 1}", font=font(20), fill=ACC)
        d.text((90, yy), f"{t0:.2f}〜{t1:.2f}秒", font=font(20), fill=SUB)
        d.text((270, yy), counts[i], font=font(20), fill=SUB)
        d.text((520, yy), txt, font=font(20), fill=TXT)

    ny = ty + 36 + len(SEGS) * 28 + 14
    notes = [
        "関節：膝・肘は曲がる向きと角度を制限（膝0〜150°／肘0〜150°／肩は真上まで・後ろ60°／股関節 前125°・後ろ35°）。全コマを自動で検査",
        "脚：地面に着いた足は位置で指定し、膝は逆運動学で解く（足が滑らない・膝が逆に曲がらない）。中割りは関節の曲げ角で補間",
        "残像：扇が通った面を緋色の帯で塗る（参考動画を解析）。縮地・跳躍・回転は体の残像も。当たり：白い煙の衝撃波・火花・光・カメラの寄り。決め：九本の炎の尾",
    ]
    for k, n in enumerate(notes):
        d.text((50, ny + k * 26), n, font=font(17), fill=SUB)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "shirahi_motion_v3.png")
