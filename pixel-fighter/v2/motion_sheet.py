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
    ("一閃", "一閃（横薙ぎ）", "一閃・中", 0, "大きく踏み出して横薙ぎ。当たる瞬間に白い発光＋残像"),
    ("二閃", "二閃（返し）", "二閃・振り上げ", 0, "肘から扇を振り上げ、腰を沈めて斬り下ろす"),
    ("三閃", "三閃（打ち上げ）", "三閃・中", 0, "前脚で地面を押して伸び上がり、斬り上げる"),
    ("舞", "舞（空中で回る）", "舞・溜め", 24, "沈んで跳び、腕を引き寄せて1回転→扇を頭上で全開"),
    ("決め", "決め：緋扇・九尾焔", "決め・中", 18, "空中から体ごと振り下ろす。発光＋ヒットストップ4F"),
    ("着地", "着地", "着地", 0, "膝と股関節で衝撃を吸収して低い姿勢。画面の揺れ"),
    ("残心", "残心（扇を閉じる）", "残心・中", 0, "立ち上がり斜め前へ。扇をパチンと閉じて静止→ループ"),
]


def font(sz):
    return ImageFont.truetype(F, sz)


def seg_times():
    cels = anim.timeline()
    starts, t = {}, 0
    for c in cels:
        starts.setdefault(c.label, t)
        t += c.hold
    out = []
    for i, s in enumerate(SEGS):
        t0 = starts[s[2]]
        t1 = starts[SEGS[i + 1][2]] if i + 1 < len(SEGS) else t
        out.append((t0 / anim.FPS, t1 / anim.FPS))
    # 区間ごとの絵の枚数
    counts = []
    acc = 0
    for c in cels:
        c.t0 = acc
        acc += c.hold
    for t0, t1 in out:
        cs = [c for c in cels if t0 * anim.FPS <= c.t0 < t1 * anim.FPS]
        n = len({(c.view, repr(c.pose), c.lift) for c in cs if not c.flash})
        extra = []
        if any(c.flash for c in cs):
            extra.append("発光1")
        if any(c.shake and "停止" in c.label for c in cs):
            extra.append("停止4")
        if any(c.ghost for c in cs):
            extra.append("残像")
        counts.append(f"{n}枚" + ("＋" + "＋".join(extra) if extra else ""))
    return out, counts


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
    d.text((48, 26), "白緋（シラヒ）  動きの設定  v2", font=font(48), fill=TXT)
    d.text((50, 86), "武器：緋扇（ひおうぎ）／ 1話 5.5秒・最後に静止してループ ／ 横長 16:9（320×180ドット→1920×1080）",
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
        if lift:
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
    d.text((48, ty), "タイミング表（30fps。1枚を2〜4フレーム表示＝約8〜15コマ/秒。anim.py のコマ割りから自動で計算）",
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
        "残像：速い動きのコマで直前の1〜2枚を緋色のシルエットで残す（新しい方が明るい）。滞空は超能力として長めに取る",
    ]
    for k, n in enumerate(notes):
        d.text((50, ny + k * 26), n, font=font(17), fill=SUB)
    out.save(path)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "shirahi_motion_v2.png")
