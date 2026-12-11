# -*- coding: utf-8 -*-
"""墨崎 結（墨属性）の技名：文字も紙も飛沫もにじみも、すべてドット絵で描く。

  低い解像度（1 ドット＝q px）で毎フレーム描いて、にじませずに拡大する。フレーム番号だけで絵が決まる。

  動き（i＝出始めてからのフレーム）
    0–6    結の側から太い筆が走り、破れた和紙の帯と墨の文字を描いていく（筆の頭は黒い塊）
    6–12   一瞬大きく → 定位置。同時に墨の飛沫が飛び散って、紙と周りに点々と付く
    保持    墨が紙ににじんで少しずつ広がる（網目の灰）。青緑の光が筆の線を走る
    最後    文字が上から溶けて下へ垂れ、墨の筋になって消える（墨に沈む結の能力と同じ）
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ui_kit

INK = (12, 12, 16)
INK2 = (44, 46, 52)          # かすれ
PAPER = (236, 230, 214)
PAPER2 = (214, 206, 188)
TEAL = (64, 200, 172)
SILVER = (214, 224, 230)


def _dilate(m):
    o = m.copy()
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


class InkTitle:
    IN, PUNCH, OUT = 6, 12, 14

    def __init__(self, name, attr="墨術", q=4, size=32, seed=3):
        self.q = q
        f = ImageFont.truetype(ui_kit.BRUSH, size)
        l, t, r, b = f.getbbox(name)
        gap = max(1, size // 10)
        tw = int(sum(f.getlength(c) for c in name) + gap * (len(name) - 1)) + 2
        th = b - t + 2
        m = Image.new("L", (tw, th))
        d = ImageDraw.Draw(m)
        x = 1
        for c in name:
            d.text((x - l, 1 - t), c, font=f, fill=255)
            x += f.getlength(c) + gap
        body = np.asarray(m) > 100
        body = body | np.roll(body, 1, 1)                     # 筆圧：線を 1 ドット太く（右へ）
        self.pad_x, self.pad_top, self.room = 12, 8, 14
        self.seal_w = 16                                       # 右端の落款（青緑の印）の場所
        W, H = tw + 2 * self.pad_x + self.seal_w, th + self.pad_top + self.room
        self.W, self.H, self.th = W, H, th
        self.mask = np.zeros((H, W), bool)
        self.mask[self.pad_top:self.pad_top + th, self.pad_x:self.pad_x + tw] = body
        rng = np.random.default_rng(seed)
        self.rng_seed = seed
        # 文字：墨の黒。横向きのかすれ（筆の毛の筋）を少し
        rgb = np.zeros((H, W, 3), np.uint8)
        rgb[:] = INK
        streak = rng.random(H) < 0.22
        for y in np.nonzero(streak)[0]:
            row = self.mask[y]
            xs = np.nonzero(row)[0]
            if len(xs):
                x0 = int(rng.choice(xs))
                rgb[y, x0:x0 + int(rng.integers(2, 6))] = INK2
        self.rgb = rgb
        self.edge = _dilate(self.mask) & ~self.mask
        # 紙の帯：破れた端（左右はぎざぎざ、上下も少し波打つ）
        y0, y1 = self.pad_top - 3, self.pad_top + th + 3
        paper = np.zeros((H, W), bool)
        for y in range(y0, y1):
            a = 3 + int(rng.integers(0, 4)) + (2 if rng.random() < 0.2 else 0)
            b_ = W - 3 - int(rng.integers(0, 4)) - (2 if rng.random() < 0.2 else 0)
            paper[y, a:b_] = True
        for x in range(W):                                   # 上下の縁を少し欠く
            if rng.random() < 0.25:
                paper[y0, x] = False
            if rng.random() < 0.25:
                paper[y1 - 1, x] = False
        self.paper = paper
        self.paper_edge = _dilate(paper) & ~paper
        self.fiber = paper & (rng.random((H, W)) < 0.05)     # 紙の繊維
        self.y0, self.y1 = y0, y1
        # にじみ（時間とともに 1 → 2 ドット広がる）
        d1 = _dilate(self.mask)
        d2 = _dilate(d1)
        self.bleed1 = d1 & ~self.mask & paper
        self.bleed2 = d2 & ~d1 & paper
        # 筆で描く順番（左から。行ごとに少しずれる）
        self.front_jit = rng.integers(-3, 4, H)
        # 飛沫
        cx, cy = W * 0.5, self.pad_top + th * 0.5
        self.splats = []
        for k in range(26):
            ang = rng.uniform(-math.pi, math.pi)
            sp = rng.uniform(0.8, 2.6)
            sx = rng.uniform(self.pad_x, W - self.pad_x)
            self.splats.append(dict(x=sx, y=cy + rng.uniform(-th * 0.3, th * 0.3), vx=math.cos(ang) * sp * 1.6,
                                    vy=math.sin(ang) * sp - 0.8, life=int(rng.integers(5, 11)),
                                    big=rng.random() < 0.35))
        # 溶ける順（列ごとの速さを少し変える）
        self.melt_speed = 0.8 + 0.4 * rng.random(W)
        # 落款：青緑の四角に、紙色で「結」（ドット文字）
        n = 12
        sm = Image.new("L", (n, n))
        ImageDraw.Draw(sm).text((n // 2, n // 2), "結", font=ImageFont.truetype(ui_kit.DOT, 11), fill=255, anchor="mm")
        g = np.asarray(sm) > 100
        seal = np.zeros((n + 2, n + 2, 4), np.uint8)
        seal[:] = TEAL + (255,)
        seal[0, :] = seal[-1, :] = seal[:, 0] = seal[:, -1] = (24, 110, 94, 255)
        seal[1:-1, 1:-1][g] = PAPER + (255,)
        seal[0, 0] = seal[0, -1] = seal[-1, 0] = seal[-1, -1] = (0, 0, 0, 0)
        self.seal = seal
        self.seal_xy = (W - self.pad_x - self.seal_w + 1, self.y1 - (n + 2) - 2)
        self.attr = ui_kit.dot_label(attr, int(30 * q / 4), (255, 255, 255), bg=(40, 150, 130))

    def _px(self, cv, x, y, col, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.W and 0 <= y < self.H:
            cv[y, x, :3] = col
            cv[y, x, 3] = max(cv[y, x, 3], al)

    def render(self, i, hold):
        end = self.PUNCH + hold
        if i < 0 or i >= end + self.OUT:
            return None
        W, H = self.W, self.H
        cv = np.zeros((H, W, 4), np.uint8)
        live = i < end
        v = 0.0 if live else (i - end) / self.OUT
        # 筆の進み（描き終わった範囲）
        prog = min(1.0, (i + 1) / self.IN)
        xs = np.arange(W)[None, :]
        front = prog * (W + 6) + self.front_jit[:, None]
        drawn = xs <= front
        # ---- 紙
        pal = 1.0 if live else max(0.0, 1 - v * 1.4)
        pp = self.paper & drawn
        cv[pp] = PAPER + (int(235 * pal),)
        cv[self.fiber & drawn] = PAPER2 + (int(235 * pal),)
        pe = self.paper_edge & drawn
        cv[pe] = (30, 30, 34, int(200 * pal))
        # 紙の下の青緑と銀の細線
        if pal > 0:
            for x in range(4, int(min(W - 6, front[self.y1, 0] if self.y1 < H else W))):
                self._px(cv, x, self.y1 + 1, TEAL, int(255 * pal))
            for x in range(10, int(min(W * 0.55, front[self.y1, 0] if self.y1 < H else W))):
                self._px(cv, x, self.y1 + 2, SILVER, int(255 * pal))
        # ---- にじみ（網目の灰。時間で広がる）
        if live and i >= self.PUNCH + 8:
            yy, xx = np.mgrid[0:H, 0:W]
            chk = (xx + yy) % 2 == 0
            chk = (xx * 3 + yy * 5) % 4 == 0
            cv[self.bleed1 & chk] = (150, 146, 138, 255)
            if i >= self.PUNCH + 34:
                chk2 = (xx * 5 + yy * 3) % 7 == 0
                cv[self.bleed2 & chk2] = (176, 170, 158, 255)
        # ---- 文字（溶ける）
        letters = self.mask & drawn
        if not live:
            # 上から溶ける：各列で「溶けた線」より上は消え、その分が下へ垂れる
            top = self.pad_top + (v * 1.3 * self.th) * self.melt_speed[None, :]
            yy = np.arange(H)[:, None]
            letters = letters & (yy >= top)
        cv[letters & _dilate(letters) & ~letters] = (0, 0, 0, 0)
        e = _dilate(letters) & ~letters & ~self.paper
        cv[e] = (240, 236, 226, 255)                               # 紙の外にはみ出た部分は白い縁
        cv[letters, :3] = self.rgb[letters]
        cv[letters, 3] = 255
        if i < self.IN:                                            # 筆の頭：太い黒い塊
            for y in range(self.y0 - 1, self.y1 + 1):
                fx = int(front[y, 0])
                for dx in range(-3, 1):
                    self._px(cv, fx + dx, y, INK)
            for y in range(self.y0 + 2, self.y1 - 2, 3):           # 筆の尻から飛ぶ細かい点
                self._px(cv, int(front[y, 0]) - 6 - (y % 5), y + 1, INK, 200)
        if not live:                                               # 溶けた墨が下へ垂れる筋
            for x in range(self.pad_x, W - self.pad_x):
                col = np.nonzero(self.mask[:, x])[0]
                if not len(col):
                    continue
                low = col.max()
                L = int(v * 1.6 * self.room * self.melt_speed[x])
                if x % 3 == 0 and L > 0:
                    for j in range(L):
                        self._px(cv, x, low + 1 + j, INK, int(255 * (1 - j / (L + 2)) * (1 - v * 0.6)))
        # ---- 落款（叩きつけと同時に押す。最初は 1 ドット大きく）
        if i >= self.IN:
            sx, sy = self.seal_xy
            sl = self.seal
            if i < self.IN + 3:
                sl = np.asarray(Image.fromarray(sl, "RGBA").resize((sl.shape[1] + 2, sl.shape[0] + 2), Image.NEAREST))
                sx, sy = sx - 1, sy - 1
            al = 1.0 if live else max(0.0, 1 - v * 1.3)
            hh, ww = sl.shape[:2]
            sub = cv[sy:sy + hh, sx:sx + ww]
            m_ = sl[:hh, :ww, 3] > 0
            sub[m_, :3] = sl[m_, :3]
            sub[m_, 3] = int(255 * al)
        # ---- 青緑の光が筆の線をなでる（保持の間、周期で）
        if live and i >= self.PUNCH:
            per = 70
            k = (i - self.PUNCH) % per
            if k < 22:
                gx = self.pad_x + (W - 2 * self.pad_x) * k / 22
                band = np.abs(np.arange(W) - gx) < 2
                topm = letters & ~np.roll(letters, 1, 0)           # 文字の上端
                sel = topm & band[None, :]
                cv[sel] = TEAL + (255,)
        # ---- 墨の飛沫（叩きつけた瞬間に飛び、付いたら残る）
        if i >= self.IN:
            k = i - self.IN
            for s in self.splats:
                t_ = min(k, s["life"])
                x = s["x"] + s["vx"] * t_
                y = s["y"] + s["vy"] * t_ + 0.12 * t_ * t_
                if self.mask[int(y) % H, int(x) % W]:
                    continue
                al = int(255 * (1 - v)) if not live else 255
                if k < s["life"]:
                    self._px(cv, x, y, INK, al)
                    self._px(cv, x - s["vx"] * 0.5, y - s["vy"] * 0.5, INK2, 150)
                else:                                              # 付いた跡（大きいのは十字）
                    self._px(cv, x, y, INK, al)
                    if s["big"]:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            self._px(cv, x + dx, y + dy, INK, al)
        return cv

    def frame(self, i, hold):
        cv = self.render(i, hold)
        if cv is None:
            return None
        im = Image.fromarray(cv, "RGBA")
        if self.IN <= i < self.PUNCH:                              # 一瞬大きく
            u = (i - self.IN) / (self.PUNCH - self.IN)
            s = 1 + 0.18 * (1 - u) ** 2
            w2, h2 = int(im.width * s), int(im.height * s)
            big = im.resize((w2, h2), Image.NEAREST)
            im = big.crop(((w2 - im.width) // 2, (h2 - im.height) // 2,
                           (w2 - im.width) // 2 + im.width, (h2 - im.height) // 2 + im.height))
        return im.resize((im.width * self.q, im.height * self.q), Image.NEAREST)

    def draw(self, frame, i, hold, side=-1, y=150, margin=30):
        im = self.frame(i, hold)
        if im is None:
            return
        W = frame.width
        x = margin if side < 0 else W - margin - im.width
        frame.alpha_composite(im, (int(x), int(y)))
        if self.IN <= i < self.PUNCH + hold:
            ax = x + self.pad_x * self.q + 6
            frame.alpha_composite(self.attr, (int(ax), int(y + (self.y0 - 1) * self.q - self.attr.height)))


if __name__ == "__main__":
    import os
    HERE = os.path.dirname(os.path.abspath(__file__))
    a = InkTitle("墨化・潜行", "墨の操作")
    b = InkTitle("墨華繚乱", "必殺", q=6, size=30)
    frames = [2, 5, 8, 14, 30, 50, 62, 70, 78, 84, 90, 96]
    sheet = Image.new("RGB", (960 * 3, 300 * 4))
    for j, i in enumerate(frames):
        bg = Image.new("RGBA", (1920, 600), (198, 194, 186, 255))
        a.draw(bg, i, 70, side=-1, y=30)
        b.draw(bg, i, 70, side=1, y=230)
        sheet.paste(bg.convert("RGB").resize((960, 300)), ((j % 3) * 960, (j // 3) * 300))
        if i == 50:
            bg.crop((0, 0, 1920, 600)).convert("RGB").resize((1280, 400)).save(os.path.join(HERE, "out", "ink_title_zoom.png"))
    sheet.save(os.path.join(HERE, "out", "ink_title_check.png"))
