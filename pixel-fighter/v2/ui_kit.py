# -*- coding: utf-8 -*-
"""対戦動画の UI 一式（文字・技名プレート・VS・FIGHT・決着）。見た目のルールをここに集める。

■ 方針（ドット絵 × 対戦格闘ゲームの公式映像）
  ・板や飾り線は「ゲームの 1 ドット＝6px」の格子で描いて拡大する（ピクセルの段々が見える）
  ・文字は読みやすさ優先でなめらかな書体。縁は硬い 2 重（黒 → 色）、影はぼかさず斜め下にずらすだけ
  ・金属の塗りはグラデーションではなく 4〜5 段の帯（ドット絵の陰影の付け方）
  ・ネオンの光（ぼかした発光）は使わない
  ・書体：極太ゴシック（VS・FIGHT・数字）／太い明朝（名前）／筆文字（結の技）／ドット文字（小さな見出し）

■ キャラの配色
  結：黒・青緑・銀　　紫苑：黒・紫・金　　VS：金
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "fonts")
HEAVY = os.path.join(FD, "DelaGothicOne-Regular.ttf")
MINCHO = os.path.join(FD, "ShipporiMinchoB1-ExtraBold.ttf")
BRUSH = os.path.join(FD, "YujiSyuku-Regular.ttf")
DOT = os.path.join(FD, "DotGothic16-Regular.ttf")
P = 6                                    # 1 ドットの大きさ（出力 1920×1080 での px）
INK = (12, 12, 16)

# 金属の帯（上→下）。真ん中より少し下に暗い線を入れると金属らしく見える
GOLD = [(255, 248, 214), (255, 222, 120), (240, 176, 52), (150, 86, 18), (214, 138, 36), (246, 190, 76)]
SILVER = [(255, 255, 255), (226, 234, 238), (184, 196, 204), (88, 98, 110), (150, 164, 174), (206, 218, 224)]
# 名前用：読みやすさ優先で、暗い帯を入れない明るい段々
SILVER_SOFT = [(255, 255, 255), (238, 243, 246), (212, 222, 228), (186, 200, 208)]
GOLD_SOFT = [(255, 253, 236), (255, 236, 176), (248, 210, 118), (230, 176, 76)]
STEEL = [(250, 252, 255), (214, 226, 236), (160, 178, 194), (70, 80, 96), (130, 146, 162), (190, 204, 216)]

STYLE = {
    "yui": dict(col=(64, 200, 172), metal=SILVER_SOFT, accent=(206, 218, 224), dark=(8, 22, 22), plate="ink",
                font=BRUSH, attr="墨", title="墨ノ太刀使い"),
    "shion": dict(col=(168, 88, 240), metal=GOLD_SOFT, accent=(232, 182, 72), dark=(22, 8, 30), plate="blade",
                  font=MINCHO, attr="毒", title="毒蓮ノ舞姫"),
    "nagi": dict(col=(80, 160, 250), metal=SILVER_SOFT, accent=(214, 232, 250), dark=(6, 16, 34), plate="blade",
                 font=MINCHO, attr="水", title="蒼渦ノ狐"),
    "yuto": dict(col=(84, 140, 255), metal=GOLD_SOFT, accent=(232, 190, 90), dark=(6, 10, 30), plate="blade",
                 font=MINCHO, attr="雷", title="雷刃ノ剣士"),
    "shizuku": dict(col=(150, 196, 250), metal=SILVER_SOFT, accent=(246, 150, 168), dark=(18, 20, 34), plate="blade",
                    font=MINCHO, attr="音", title="音紋ノ旅人"),
    "rumina": dict(col=(196, 244, 60), metal=SILVER_SOFT, accent=(242, 255, 184), dark=(10, 14, 8), plate="blade",
                   font=MINCHO, attr="幻", title="影環ノ魔導士"),
    "noa": dict(col=(240, 190, 60), metal=GOLD_SOFT, accent=(255, 240, 170), dark=(14, 12, 26), plate="blade",
                font=MINCHO, attr="雷", title="雷鳴ノ切リ札"),
    "revana": dict(col=(230, 46, 60), metal=SILVER_SOFT, accent=(196, 110, 250), dark=(20, 6, 16), plate="blade",
                   font=MINCHO, attr="炎・蝕", title="焔蝶ノ魔女"),
    "mia": dict(col=(240, 196, 60), metal=SILVER_SOFT, accent=(176, 120, 250), dark=(14, 12, 22), plate="blade",
                font=MINCHO, attr="氣", title="精霊召喚士"),
    "belial": dict(col=(150, 90, 230), metal=SILVER_SOFT, accent=(255, 160, 60), dark=(14, 8, 24), plate="blade",
                   font=MINCHO, attr="闇", title="上級悪魔"),
}


def ease_out(u, p=3):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** p


def font(path, size):
    return ImageFont.truetype(path, int(size))


def up(im, k=P):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


# ------------------------------------------------------------------ 文字
def _mask(txt, f, org, size, stroke=0, spacing=0):
    m = Image.new("L", size)
    d = ImageDraw.Draw(m)
    if spacing:
        x = org[0]
        for ch in txt:
            d.text((x, org[1]), ch, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
            x += f.getlength(ch) + spacing
    else:
        d.text(org, txt, font=f, fill=255, stroke_width=stroke, stroke_fill=255)
    return m


def text(txt, path, size, bands=None, fill=(255, 255, 255), edge=INK, rim=None, shadow=(0, 0, 0), shear=0.0,
         spacing=0, edge_w=None, rim_w=None, shadow_off=None):
    """縁は 黒（edge）→ 色（rim）の硬い 2 重。影はずらすだけ。bands を渡すと帯状の金属塗り"""
    size = int(size)
    f = font(path, size)
    ew = edge_w if edge_w is not None else max(3, size // 20)
    rw = ew + (rim_w if rim_w is not None else max(3, size // 34)) if rim else ew
    so = shadow_off if shadow_off is not None else max(P, size // 16)
    l, t, r, b = f.getbbox(txt)
    pad = rw + so + 8
    w = int(r - l + 2 * pad + spacing * max(0, len(txt) - 1))
    h = int(b - t + 2 * pad)
    org = (pad - l, pad - t)
    body = _mask(txt, f, org, (w, h), 0, spacing)
    m_e = _mask(txt, f, org, (w, h), ew, spacing)
    m_r = _mask(txt, f, org, (w, h), rw, spacing) if rim else m_e
    out = Image.new("RGBA", (w, h))
    if shadow:
        s = Image.new("RGBA", (w, h), shadow + (0,))
        s.putalpha(m_r.point(lambda v: int(v * 0.75)))
        out.alpha_composite(s, (so, so))
    if rim:
        s = Image.new("RGBA", (w, h), rim + (255,))
        s.putalpha(m_r)
        out.alpha_composite(s)
    s = Image.new("RGBA", (w, h), edge + (255,))
    s.putalpha(m_e)
    out.alpha_composite(s)
    if bands:
        bb = body.getbbox() or (0, 0, w, h)
        rows = np.zeros((h, 3), np.float32) + np.array(bands[0], np.float32)
        hh = bb[3] - bb[1]
        for k, c in enumerate(bands):                   # 段々（帯の境目は 1 ドットの倍数にそろえる）
            y0 = bb[1] + int(round(hh * k / len(bands) / (P / 2))) * (P // 2)
            rows[y0:] = c
        face = np.repeat(rows[:, None, :], w, 1)
    else:
        face = np.zeros((h, w, 3), np.float32) + np.array(fill, np.float32)
    a = np.asarray(body)
    out.alpha_composite(Image.fromarray(np.dstack([face, a]).astype(np.uint8), "RGBA"))
    if shear:
        out = out.transform((w + int(h * shear), h), Image.AFFINE, (1, -shear, h * shear * 0.5, 0, 1, 0), Image.BICUBIC)
    return out.crop(out.getbbox())


def dot_label(txt, size, col, bg=None, pad=(14, 6)):
    """ドット文字の小さな見出し（必要なら帯つき）"""
    f = font(DOT, size)
    l, t, r, b = f.getbbox(txt)
    w, h = r - l + 2 * pad[0], b - t + 2 * pad[1]
    im = Image.new("RGBA", (w + 4, h + 4))
    d = ImageDraw.Draw(im)
    if bg:
        d.rectangle([0, 0, w + 3, h + 3], fill=INK + (255,))
        d.rectangle([2, 2, w + 1, h + 1], fill=bg + (255,))
    d.text((pad[0] - l + 2, pad[1] - t + 2), txt, font=f, fill=col + (255,),
           stroke_width=0 if bg else 3, stroke_fill=INK + (255,))
    return im


# ------------------------------------------------------------------ 飾り（ドット格子で描いて拡大）
def emblem(kind, k=P):
    """属性の紋章（ドット絵）：墨の雫／毒の蓮"""
    if kind in ("yui", "nagi"):
        g = [".....#.....", "....#c#....", "....#c#....", "...#ccc#...", "..#ccccc#..", ".#cccsccc#.",
             ".#ccssccc#.", "#ccssccccc#", "#ccscccccc#", "#ccccccccc#", ".#ccccccc#.", "..#ccccc#..",
             "...#####..."]
        pal = {"#": (214, 224, 230), "c": INK, "s": (64, 200, 172)}
        if kind == "nagi":
            pal = {"#": (214, 232, 250), "c": (30, 90, 190), "s": (190, 230, 255)}
    elif kind == "shizuku":                  # 音の紋（金の四芒星と波紋）
        g = ["....c.c.c....", "...c.....c...", "..c...#...c..", ".c...#y#...c.", "c...#yyy#...c",
             "c.##yyyyy##.c", "c...#yyy#...c", ".c...#y#...c.", "..c...#...c..", "...c.....c...", "....c.c.c...."]
        pal = {"#": (230, 160, 50), "y": (255, 214, 110), "c": (150, 196, 250)}
    elif kind == "rumina":                   # 幻の紋（ライムの魔法陣と六芒星）
        g = ["....ccccc....", "..cc.....cc..", ".c....w....c.", ".c...lll...c.", "c..lllllll..c",
             "c...l.w.l...c", "c..lllllll..c", ".c...lll...c.", ".c....w....c.", "..cc.....cc..", "....ccccc...."]
        pal = {"c": (196, 244, 60), "l": (127, 210, 26), "w": (255, 255, 255)}
    elif kind == "yuto":                     # 雷の紋（稲妻）
        g = ["....#####", "...#wbb#.", "...#bb#..", "..#bb#...", "..#bbb###", ".#wbbbbb#",
             ".####bb#.", "....#b#..", "...#b#...", "...#b#...", "..##....."]
        pal = {"#": (232, 190, 90), "b": (84, 140, 255), "w": (255, 255, 255)}
    elif kind == "noa":                      # 特務戦闘部隊「雷鳴」の紋（金の翼と稲妻）
        g = ["g.............g", "gg....###....gg", "ggg..#yyw#..ggg", ".ggg#yyw#..ggg.", "..gg#yw#..ggg..",
             "...#yyyyyyy#...", "....##yywy#....", "......#yw#.....", ".....#yw#......", ".....#w#.......",
             "....##........."]
        pal = {"#": (232, 182, 60), "y": (255, 214, 80), "w": (255, 252, 220), "g": (200, 140, 30)}
    elif kind == "revana":                   # アビスコードの紋（赤い八芒星）
        g = ["......r......", "......R......", "..r...R...r..", "...R..R..R...", "....R#R#R....", ".....###.....",
             "rRRRR#w#RRRRr", ".....###.....", "....R#R#R....", "...R..R..R...", "..r...R...r..", "......R......",
             "......r......"]
        pal = {"r": (120, 14, 26), "R": (230, 46, 60), "#": (255, 120, 110), "w": (255, 230, 220)}
    elif kind == "mia":                      # 金の翼と剣（設定資料の紋）
        g = ["......#......", ".....#w#.....", "g...#yyy#...g", "gg..#yyy#..gg", "ggg.#yyy#.ggg", ".gggg#y#gggg.",
             "..ggg#y#ggg..", "...gg#y#gg...", ".....#y#.....", "....#yyy#....", ".....###....."]
        pal = {"#": (200, 140, 30), "y": (255, 214, 80), "w": (255, 252, 220), "g": (240, 190, 60)}
    elif kind == "belial":                   # 悪魔の角と骸骨
        g = ["w...........w", "ww.........ww", ".ww.......ww.", "..ww#####ww..", "...#zzzzz#...", "...#oz#oz#...",
             "...#zzzzz#...", "....#z#z#....", "....#####....", "..pppppppp...", ".pp.pp.pp.pp."]
        pal = {"w": (246, 244, 240), "#": (40, 30, 56), "z": (232, 228, 220), "o": (255, 150, 40), "p": (120, 70, 190)}
    else:
        g = ["......#......", ".....#p#.....", "..#..#p#..#..", ".#p#.#q#.#p#.", ".#pp#pqp#pp#.",
             "#ppp#pqp#ppp#", "#pppppqppppp#", ".#ppppqpppp#.", "..#########..", ".#ggggggggg#.",
             "..#########.."]
        pal = {"#": (232, 182, 72), "p": (150, 70, 220), "q": (214, 160, 255), "g": (90, 30, 130)}
    w = max(len(r) for r in g)
    im = Image.new("RGBA", (w + 2, len(g) + 2))
    px = im.load()
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                px[i + 1, j + 1] = pal[ch] + (255,)
    # 1 ドットの黒い外縁
    a = np.asarray(im)[..., 3] > 0
    edge = np.zeros_like(a)
    edge[1:] |= a[:-1]; edge[:-1] |= a[1:]; edge[:, 1:] |= a[:, :-1]; edge[:, :-1] |= a[:, 1:]
    arr = np.asarray(im).copy()
    arr[edge & ~a] = INK + (255,)
    return up(Image.fromarray(arr, "RGBA"), k)


def plate(style, w, h, seed=1):
    """技名の板。ink＝筆で払った墨（かすれ）、blade＝刃のように尖った黒い板。w,h は出力 px"""
    st = STYLE[style]
    gw, gh = max(8, w // P), max(4, h // P)
    im = Image.new("RGBA", (gw, gh))
    a = np.zeros((gh, gw), np.uint8)
    col = np.zeros((gh, gw, 3), np.uint8)
    rng = np.random.default_rng(seed)
    if st["plate"] == "ink":
        top = gh * 0.12 + np.cumsum(rng.normal(0, 0.35, gw)).clip(-2, 2)
        bot = gh * 0.88 + np.cumsum(rng.normal(0, 0.35, gw)).clip(-2, 2)
        for x in range(gw):
            u = x / gw
            taper = min(1.0, u / 0.06) * min(1.0, (1 - u) / 0.22)        # 入りは太く、払いは細く
            mid = (top[x] + bot[x]) / 2
            half = (bot[x] - top[x]) / 2 * (0.35 + 0.65 * taper)
            y0, y1 = int(round(mid - half)), int(round(mid + half))
            a[max(0, y0):min(gh, y1 + 1), x] = 255
            col[:, x] = INK
        streak = rng.random(gh) < 0.28                                   # かすれ：払いの側に横の抜け
        for y in np.nonzero(streak)[0]:
            x0 = int(gw * rng.uniform(0.55, 0.85))
            a[y, x0:] = 0
        for y in range(gh):                                              # 墨の濃淡（ところどころ灰）
            for x in range(gw):
                if a[y, x] and rng.random() < 0.05:
                    col[y, x] = (52, 56, 60)
        im = Image.fromarray(np.dstack([col, a]), "RGBA")
        d = ImageDraw.Draw(im)
        yb = int(gh * 0.9)
        d.line([(2, yb), (int(gw * 0.78), yb)], fill=st["col"] + (255,))           # 青緑の細線
        d.line([(int(gw * 0.05), yb + 1), (int(gw * 0.5), yb + 1)], fill=st["accent"] + (255,))
    else:
        d = ImageDraw.Draw(im)
        sk = gh // 2
        body = [(sk, 0), (gw - 1, 0), (gw - 1 - sk, gh - 1), (0, gh - 1)]
        d.polygon(body, fill=INK + (240,))
        d.line([(sk, 0), (gw - 1, 0)], fill=st["col"] + (255,))
        d.line([(0, gh - 1), (gw - 1 - sk, gh - 1)], fill=st["col"] + (255,))
        d.line([(sk + 2, 2), (gw - 4, 2)], fill=st["accent"] + (255,))
        for k in range(3):                                               # 後ろ側の刃のとげ
            x = gw - 1 - sk - 3 - k * 4
            d.polygon([(x, gh - 1), (x + 4, gh - 1), (x + 9 + k * 2, gh + 3 - 1)], fill=st["col"] + (255,))
        im2 = Image.new("RGBA", (gw, gh + 3))
        im2.alpha_composite(im)
        im = im2
    return up(im)


# ------------------------------------------------------------------ 技名プレート
def skill_image(style, name, attr, size=96):
    """板＋紋章＋見出し（ドット文字）＋技名。左向きの人（side=-1）用の並び"""
    st = STYLE[style]
    if st["plate"] == "ink":
        t = text(name, BRUSH, size * 1.12, fill=(255, 255, 255), edge=INK, rim=st["col"], shear=0.0,
                 spacing=int(size * 0.04))
    else:
        t = text(name, MINCHO, size, fill=(255, 255, 255), edge=INK, rim=st["col"], shear=0.12,
                 spacing=int(size * 0.05))
    em = emblem(style, max(5, size // 12))
    lab = dot_label(attr, max(26, size // 3), (255, 255, 255), bg=st["col"])
    pw = em.width + t.width + 120
    ph = int(t.height * 1.25)
    pl = plate(style, pw, ph, seed=len(name))
    W_, H_ = pl.width + 40, pl.height + lab.height
    im = Image.new("RGBA", (W_, H_))
    im.alpha_composite(pl, (0, lab.height - 6))
    cy = lab.height - 6 + pl.height // 2
    im.alpha_composite(em, (30, cy - em.height // 2))
    im.alpha_composite(t, (30 + em.width + 24, cy - t.height // 2 - 4))
    im.alpha_composite(lab, (30 + em.width + 30, 0))
    return im


class SkillCallout:
    """技名プレートの出し入れ。0–5f 板が払われて開く → 3–9f 文字が滑り込み止まる → 保持 → 6f で板が縦に潰れて消える"""
    IN, OUT = 9, 7

    def __init__(self, style, name, attr, side, size=96):
        self.im = skill_image(style, name, attr, size)
        self.side, self.style = side, style
        self.col = STYLE[style]["col"]

    def draw(self, frame, i, hold, y=176, margin=36):
        """i：出始めてからのフレーム。hold：保持するフレーム数"""
        if i < 0 or i >= self.IN + hold + self.OUT:
            return
        im = self.im
        W = frame.width
        # 開く：払う方向（技を出した側から）にマスクを広げる。1 ドット単位で
        reveal = ease_out(i / 5, 2)
        if i >= self.IN + hold:                                  # 消える：縦に潰れる
            v = (i - self.IN - hold) / self.OUT
            hh = max(P, int(im.height * (1 - v) ** 2 // P * P))
            im = im.resize((im.width, hh), Image.NEAREST)
            im.putalpha(im.getchannel("A").point(lambda x: int(x * (1 - v * 0.6))))
        cw = int(im.width * reveal) // P * P
        if cw <= 0:
            return
        if self.side < 0:
            piece = im.crop((0, 0, cw, im.height))
            x = margin
        else:
            im = im.transpose(Image.FLIP_LEFT_RIGHT) if False else im
            piece = im.crop((im.width - cw, 0, im.width, im.height))
            x = W - margin - cw
        slide = int((1 - ease_out((i - 2) / 7, 3)) * 50) if i < self.IN else 0
        x += -slide if self.side < 0 else slide
        yy = y + (self.im.height - im.height) // 2
        frame.alpha_composite(piece, (int(x), int(yy)))
        if i <= 2:                                               # 入りの 1 瞬：板の上を白い線が走る
            d = ImageDraw.Draw(frame)
            yl = int(yy + im.height * 0.55)
            x0, x1 = (x, x + cw) if self.side < 0 else (x, x + cw)
            d.rectangle([x0, yl, x1, yl + P], fill=(255, 255, 255, 255))


# ------------------------------------------------------------------ VS
def vs_text(size=300):
    return text("VS", HEAVY, size, bands=GOLD, edge=(40, 18, 4), rim=(255, 240, 190), shadow=(0, 0, 0), shear=0.14,
                edge_w=size // 16, rim_w=size // 40, shadow_off=size // 18)


def name_plate(style, name, side, size=170):
    """VS 画面の名前：二つ名（ドット文字）＋名前（金属の明朝）＋属性の札＋紋章。side=-1 は左（左下に置く）"""
    st = STYLE[style]
    nm = text(name, MINCHO, size, bands=st["metal"], edge=INK, rim=st["col"], shear=0.10,
              spacing=int(size * 0.04) if len(name) > 1 else 0)
    sub = dot_label(st["title"], 40, (255, 255, 255))
    badge = dot_label("属性 " + st["attr"], 36, (255, 255, 255), bg=st["col"])
    em = emblem(style, 12)
    w = max(nm.width, sub.width + badge.width + 30) + em.width + 60
    h = nm.height + sub.height + 40
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)
    # 下に敷く帯（ドット格子の黒い板・端は段々に）
    band = Image.new("RGBA", (w // P + 1, (h - sub.height) // P))
    bd = ImageDraw.Draw(band)
    bw, bh = band.size
    for k in range(bh):
        cut = (bh - k) // 2
        if side < 0:
            bd.line([(0, k), (bw - 1 - cut, k)], fill=INK + (200,))
        else:
            bd.line([(cut, k), (bw - 1, k)], fill=INK + (200,))
    bd.line([(0, 0), (bw - 1, 0)], fill=st["col"] + (255,))
    bd.line([(0, bh - 1), (bw - 1, bh - 1)], fill=st["accent"] + (255,))
    im.alpha_composite(up(band), (0, sub.height + 10))
    if side < 0:
        im.alpha_composite(em, (20, sub.height + 10 + (h - sub.height - 10 - em.height) // 2))
        im.alpha_composite(nm, (em.width + 40, sub.height + 10 + (bh * P - nm.height) // 2))
        im.alpha_composite(sub, (em.width + 40, 0))
        im.alpha_composite(badge, (em.width + 40 + sub.width + 20, 2))
    else:
        x_nm = w - nm.width - em.width - 40
        im.alpha_composite(em, (w - em.width - 20, sub.height + 10 + (h - sub.height - 10 - em.height) // 2))
        im.alpha_composite(nm, (x_nm, sub.height + 10 + (bh * P - nm.height) // 2))
        im.alpha_composite(badge, (x_nm, 2))
        im.alpha_composite(sub, (x_nm + badge.width + 20, 0))
    return im


# ------------------------------------------------------------------ FIGHT
def fight_card(frame, u):
    """FIGHT：画面を横切る黒帯（金の細線）が開き、鋼の文字が叩きつけられて、帯ごと閉じる。u は秒"""
    W, H = frame.size
    if u < 0 or u > 0.5:
        return
    cy = H // 2 - 40
    op = ease_out(u / 0.07, 2) if u < 0.36 else max(0.0, 1 - (u - 0.36) / 0.1)
    hh = int(110 * op) // P * P
    if hh <= 0:
        return
    lay = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(lay)
    d.rectangle([0, cy - hh, W, cy + hh], fill=INK + (215,))
    d.rectangle([0, cy - hh - P, W, cy - hh], fill=(232, 182, 72, 255))
    d.rectangle([0, cy + hh, W, cy + hh + P], fill=(232, 182, 72, 255))
    frame.alpha_composite(lay)
    if not hasattr(fight_card, "img"):
        fight_card.img = text("FIGHT", HEAVY, 210, bands=STEEL, edge=INK, rim=(232, 182, 72), shear=0.14)
    t = fight_card.img
    sc = 1 + 0.7 * max(0.0, 1 - u / 0.07) ** 2
    t2 = t.resize((int(t.width * sc), int(t.height * sc)), Image.BILINEAR) if sc > 1.001 else t
    if op < 1:
        t2 = t2.crop((0, int(t2.height * (1 - op) / 2), t2.width, int(t2.height * (1 + op) / 2)))
    frame.alpha_composite(t2, (int(W / 2 - t2.width / 2), int(cy - t2.height / 2)))


# ------------------------------------------------------------------ 決着
class Finish:
    """決着：白い閃光 → 画面が沈む＋上下の黒帯 → 墨の太い払いの上に「決着」を押印 → 勝者の名前が入る。最後まで残す"""

    def __init__(self, winner_style, winner_name):
        st = STYLE[winner_style]
        self.st = st
        self.big = text("決着", BRUSH, 250, fill=(255, 255, 255), edge=INK, rim=st["col"], edge_w=16, rim_w=8,
                        shadow_off=14, spacing=20)
        self.band = plate("yui", 1500, 250, seed=9)        # 墨の払い（決着は墨で締める）
        self.win = dot_label("WINNER", 60, st["accent"])
        self.name = text(winner_name, MINCHO, 150, bands=st["metal"], edge=INK, rim=st["col"], shear=0.10)
        self.em = emblem(winner_style, 11)

    def draw(self, frame, u):
        if u < 0:
            return
        W, H = frame.size
        if u < 0.1:                                          # 閃光
            frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - u / 0.1)))))
        dim = ease_out(u / 0.5, 2)
        frame.alpha_composite(Image.new("RGBA", (W, H), (6, 6, 10, int(120 * dim))))
        bar = int(84 * ease_out(u / 0.35, 3)) // P * P      # 上下の黒帯（映画の終わりのように）
        if bar > 0:
            d = ImageDraw.Draw(frame)
            d.rectangle([0, 0, W, bar], fill=(0, 0, 0, 255))
            d.rectangle([0, H - bar, W, H], fill=(0, 0, 0, 255))
        cy = 430
        # 墨の払いを左から右へ
        rv = ease_out((u - 0.04) / 0.16, 2)
        if rv > 0:
            cw = int(self.band.width * rv) // P * P
            if cw > 0:
                frame.alpha_composite(self.band.crop((0, 0, cw, self.band.height)),
                                      (W // 2 - self.band.width // 2, cy - self.band.height // 2))
        # 押印：大きく → 2 フレームで定位置（少し揺れる）
        v = (u - 0.12) / 0.07
        if v >= 0:
            sc = 1 + 0.45 * max(0.0, 1 - v) ** 2
            b = self.big.resize((int(self.big.width * sc), int(self.big.height * sc)), Image.BILINEAR) if sc > 1.001 else self.big
            jx = int(math.sin(u * 90) * 10 * max(0.0, 1 - (u - 0.19) / 0.15)) if u > 0.19 else 0
            frame.alpha_composite(b, (W // 2 - b.width // 2 + jx, cy - b.height // 2 - 10))
        # 勝者
        w = (u - 0.6) / 0.2
        if w >= 0:
            k = ease_out(w, 3)
            row_y = cy + 190
            total = self.em.width + 24 + self.name.width
            x0 = W // 2 - total // 2 - int((1 - k) * 160)
            lay = Image.new("RGBA", (W, H))
            ld = ImageDraw.Draw(lay)
            ln = int(600 * k) // P * P                       # 名前の左右に伸びる細線（色→銀）
            ld.rectangle([W // 2 - ln, row_y + self.name.height // 2 + 70, W // 2 + ln, row_y + self.name.height // 2 + 70 + P],
                         fill=self.st["col"] + (255,))
            lay.alpha_composite(self.win, (W // 2 - self.win.width // 2, row_y - self.win.height - 4))
            lay.alpha_composite(self.em, (x0, row_y + (self.name.height - self.em.height) // 2))
            lay.alpha_composite(self.name, (x0 + self.em.width + 24, row_y))
            lay.putalpha(lay.getchannel("A").point(lambda a: int(a * min(1.0, w * 3))))
            frame.alpha_composite(lay)


if __name__ == "__main__":
    bg = Image.new("RGBA", (1920, 1080), (196, 192, 184, 255))
    for y in range(0, 1080, 60):
        ImageDraw.Draw(bg).rectangle([0, y, 1920, y + 30], fill=(176, 172, 166, 255))
    SkillCallout("yui", "墨化・潜行", "墨の操作", -1).draw(bg, 20, 40, y=60)
    SkillCallout("shion", "毒蝕の印", "毒術", 1).draw(bg, 20, 40, y=60)
    bg.alpha_composite(vs_text(), (700, 300))
    bg.alpha_composite(name_plate("yui", "墨崎 結", -1), (40, 620))
    bg.alpha_composite(name_plate("shion", "紫苑", 1), (1100, 260))
    bg.alpha_composite(skill_image("yui", "墨華繚乱", "必殺", 150), (20, 850))
    bg.alpha_composite(skill_image("shion", "百花毒ノ舞", "必殺", 130), (1000, 850))
    bg.convert("RGB").save(os.path.join(HERE, "out", "ui_kit_check.png"))
    fr = Image.new("RGBA", (1920, 1080), (196, 192, 184, 255))
    Finish("yui", "墨崎 結").draw(fr, 1.0)
    fight = Image.new("RGBA", (1920, 1080), (196, 192, 184, 255))
    fight_card(fight, 0.2)
    sheet = Image.new("RGB", (1920, 540))
    sheet.paste(fr.convert("RGB").resize((960, 540)), (0, 0))
    sheet.paste(fight.convert("RGB").resize((960, 540)), (960, 0))
    sheet.save(os.path.join(HERE, "out", "ui_kit_check2.png"))
