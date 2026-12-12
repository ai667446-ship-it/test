# -*- coding: utf-8 -*-
"""対戦画面の表示（出力解像度 1920×1080 に重ねる）：体力ゲージ・顔アイコン・残り時間・技名・FIGHT!

・顔アイコンは各キャラのドット絵の顔（頭部の手描きグリッド）を拡大して六角の枠に入れる
・技名は「〇〇魔法」＋「技名」を大きく、唱えた側から斜めに滑り込ませる（魔法バトルの見せ方）
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_B = "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf"
FONT_P = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"
_FD = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "fonts")
MINCHO = _FD + "/ShipporiMinchoB1-ExtraBold.ttf"
HEAVY = _FD + "/DelaGothicOne-Regular.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def head_icon(mod, scale=9, face="normal"):
    """キャラの顔（頭部グリッド）を拡大した画像"""
    g = mod.HEADS.get(face, mod.HEADS["normal"]).strip("\n").split("\n")
    w = max(len(r) for r in g)
    im = Image.new("RGBA", (w, len(g)))
    px = im.load()
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch != ".":
                px[i, j] = mod.PAL[ch] + (255,)
    return im.resize((w * scale, len(g) * scale), Image.NEAREST)


def hexagon(cx, cy, r):
    return [(cx + math.cos(math.radians(60 * k)) * r, cy + math.sin(math.radians(60 * k)) * r) for k in range(6)]


class HUD:
    def __init__(self, left, right):
        """left/right: dict(name, mod, color(枠と名前の色), flip(顔を反転するか))"""
        self.L, self.R = left, right
        for side in (self.L, self.R):
            if side.get("art") is not None:              # イラストの顔（art：画像、face：(中心x, 中心y, 一辺)）
                fx_, fy_, fs = side["face"]
                ic = side["art"].convert("RGBA").crop((int(fx_ - fs / 2), int(fy_ - fs / 2), int(fx_ + fs / 2),
                                                       int(fy_ + fs / 2))).resize((140, 140), Image.LANCZOS)
            else:
                ic = head_icon(side["mod"], 9)
            if side.get("flip"):
                ic = ic.transpose(Image.FLIP_LEFT_RIGHT)
            side["icon"] = ic

    def draw(self, frame, hp_l, hp_r, lag_l, lag_r, timer, alpha=1.0):
        if alpha <= 0:
            return
        W, H = frame.size
        lay = Image.new("RGBA", frame.size)
        d = ImageDraw.Draw(lay)
        a = int(255 * alpha)
        bw, bh, y = 640, 34, 70
        for side, hp, lag, sgn in ((self.L, hp_l, lag_l, -1), (self.R, hp_r, lag_r, 1)):
            cx = W / 2 + sgn * 120                      # ゲージの内側の端（中央寄り）
            x_in, x_out = cx, cx + sgn * bw
            # 枠
            d.polygon([(x_in, y - 6), (x_out + sgn * 20, y - 6), (x_out, y + bh + 6), (x_in, y + bh + 6)],
                      fill=(14, 14, 34, int(a * 0.85)), outline=(200, 180, 120, a))
            # 減った分（遅れて減る赤）と今の体力（緑→水色）。外側から減る
            # 顔アイコン側に寄せて満たし、中央側から減っていく（格闘ゲームの慣例）
            def bar(v, col, hl=False):
                if v <= 0:
                    return
                xs = x_out - sgn * bw * v
                pts = [(xs, y), (x_out + sgn * 20, y), (x_out, y + (10 if hl else bh)), (xs, y + (10 if hl else bh))]
                d.polygon(pts, fill=col + (a if not hl else int(a * 0.8),))
            bar(lag, (230, 70, 80))
            bar(hp, (120, 230, 170) if hp > 0.3 else (250, 200, 90))
            bar(hp, (200, 255, 235), hl=True)
            # 顔アイコン（六角）
            ix = x_out + sgn * 70
            d.polygon(hexagon(ix, y + 30, 76), fill=(20, 22, 50, a), outline=(220, 196, 130, a))
            d.polygon(hexagon(ix, y + 30, 70), outline=side["color"] + (a,))
            # 名前
            f = font(MINCHO, 44)
            tw = d.textlength(side["name"], font=f)
            nx = x_out + sgn * (-96) - (tw if sgn > 0 else 0)   # 顔アイコンから離す
            d.text((nx, y - 56), side["name"], font=f, fill=(240, 240, 250, a), stroke_width=4, stroke_fill=(10, 10, 30, a))
            # 勝ち星の枠（ひし形2つ）
            for k in range(2):
                dx = cx + sgn * (60 + k * 40)
                d.polygon([(dx, y + bh + 14), (dx + 12, y + bh + 26), (dx, y + bh + 38), (dx - 12, y + bh + 26)],
                          outline=(220, 230, 255, a), fill=(60, 200, 230, int(a * 0.5)))
        # 残り時間
        d.polygon(hexagon(W / 2, y + 17, 84), fill=(16, 18, 44, a), outline=(220, 196, 130, a))
        f = font(HEAVY, 78)
        txt = f"{max(0, int(timer)):02d}"
        tw = d.textlength(txt, font=f)
        d.text((W / 2, y + 17), txt, font=f, fill=(250, 250, 255, a), stroke_width=4, stroke_fill=(10, 10, 30, a),
               anchor="mm")
        frame.alpha_composite(lay)
        for side, sgn in ((self.L, -1), (self.R, 1)):
            ic = side["icon"]
            ix = W / 2 + sgn * (120 + bw + 70)
            m = Image.new("L", ic.size, 0)
            ImageDraw.Draw(m).polygon(hexagon(ic.width / 2, ic.height / 2, 64), fill=int(255 * alpha))
            frame.paste(ic, (int(ix - ic.width / 2), int(y + 30 - ic.height / 2 + 6)), Image.composite(ic, Image.new("RGBA", ic.size), m))


def _skew(im, k):
    """斜体：横へずらす（k>0 で右上がりに傾く）"""
    w, h = im.size
    return im.transform((w + int(abs(k) * h), h), Image.AFFINE, (1, k, -abs(k) * h if k > 0 else 0, 0, 1, 0),
                        resample=Image.BICUBIC)


def callout(frame, t, t0, attr, name, side, color, big=False, hold=0.75, y=None):
    """技名：「〇〇魔法」の小さな行＋大きな技名。side=-1 は左の人（左から入る）、+1 は右の人"""
    u = t - t0
    if u < 0 or u > hold + 0.25:
        return
    W, H = frame.size
    size = 150 if big else 104
    fa, fb = font(FONT_B, size // 2.6 if False else int(size * 0.42)), font(FONT_B, size)
    lay = Image.new("RGBA", (1400, int(size * 1.9)))
    d = ImageDraw.Draw(lay)
    a = 255 if u < hold else int(255 * (1 - (u - hold) / 0.25))
    d.text((40, 6), attr, font=fa, fill=color + (a,), stroke_width=6, stroke_fill=(8, 8, 24, a))
    d.text((24, int(size * 0.5)), f"「{name}」", font=fb, fill=(255, 255, 255, a), stroke_width=10, stroke_fill=color + (a,))
    d.text((24, int(size * 0.5)), f"「{name}」", font=fb, fill=(255, 255, 255, a), stroke_width=4, stroke_fill=(8, 8, 24, a))
    lay = _skew(lay, 0.22)
    bb = lay.getbbox()
    if not bb:
        return
    lay = lay.crop(bb)
    # 入り方：唱えた側から速く滑り込み、少し行き過ぎて止まる
    k = min(1.0, u / 0.12)
    slide = (1 - k) ** 3 * 700
    yy = y if y is not None else (190 if not big else 230)
    if side < 0:
        x = 70 - slide
    else:
        x = W - 70 - lay.width + slide
    # 背後の流線（スピード線）
    streak = Image.new("RGBA", frame.size)
    sd = ImageDraw.Draw(streak)
    rng = np.random.default_rng(int(t0 * 100))
    for j in range(14):
        ly = yy + rng.uniform(0, lay.height)
        L = rng.uniform(200, 700)
        x0 = x - 40 if side < 0 else x + lay.width + 40 - L
        sd.line([(x0, ly), (x0 + L, ly)], fill=color + (int(a * rng.uniform(0.2, 0.6)),), width=int(rng.uniform(2, 6)))
    frame.alpha_composite(streak)
    frame.alpha_composite(lay, (int(x), int(yy)))


def fight_card(frame, u):
    """FIGHT!：魔法陣を背に、大きく叩きつけてから少し縮む。u は表示開始からの秒"""
    W, H = frame.size
    lay = Image.new("RGBA", frame.size)
    d = ImageDraw.Draw(lay)
    a = 255 if u < 0.32 else int(255 * max(0, 1 - (u - 0.32) / 0.12))
    cx, cy = W / 2, H / 2 - 40
    r = 260 * (0.6 + 0.4 * min(1, u / 0.1))
    rot = u * 1.2
    for rr in (r, r * 0.86, r * 0.62):                 # 魔法陣
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(120, 200, 255, int(a * 0.8)), width=4)
    for tri in (0, 1):
        pts = [(cx + math.cos(rot + tri * math.pi / 3 + k * math.tau / 3) * r * 0.86,
                cy + math.sin(rot + tri * math.pi / 3 + k * math.tau / 3) * r * 0.86) for k in range(3)]
        d.polygon(pts, outline=(120, 200, 255, int(a * 0.7)))
    for k in range(24):
        ang = k * math.tau / 24 + rot
        d.line([(cx + math.cos(ang) * r * 0.86, cy + math.sin(ang) * r * 0.86), (cx + math.cos(ang) * r, cy + math.sin(ang) * r)],
               fill=(160, 220, 255, int(a * 0.6)), width=3)
    frame.alpha_composite(lay)
    sc = 1 + 1.4 * max(0, 1 - u / 0.08) ** 2
    f = font(FONT_B, int(230 * sc))
    t = Image.new("RGBA", (int(1800 * sc), int(400 * sc)))
    td = ImageDraw.Draw(t)
    td.text((30, 30), "FIGHT!", font=f, fill=(236, 246, 255, a), stroke_width=14, stroke_fill=(60, 140, 255, a))
    td.text((30, 30), "FIGHT!", font=f, fill=(236, 246, 255, a), stroke_width=5, stroke_fill=(10, 20, 60, a))
    t = _skew(t, 0.25)
    bb = t.getbbox()
    if bb:
        t = t.crop(bb)
        frame.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
